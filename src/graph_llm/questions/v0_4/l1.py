"""The ten L1 specifications of benchmark v0.4: one attribute of one street.

Definitions follow docs/question_set_v0_4_design.md, Sections 3 and 9. Streets
named in a question are nameable streets (``candidates.is_nameable``); wards
named or answered are the askable wards of the ward layer. Lengths in metres are
rounded to whole metres in the gold answer. Ward facts use ward layer v2: a street passes
through a ward if it has at least 20 m of centre line there, and lies entirely in
a ward if that is the only ward it passes through.
"""

from __future__ import annotations

import statistics

from graph_llm.evaluation.scoring import strip_ward_prefix
from graph_llm.graph.carriageways import StreetDirection
from graph_llm.graph.ward_layer import (
    PART_EPSILON_M,
    MetricProjection,
    WardView,
    edge_line,
    ward_polygon,
)
from graph_llm.questions.graph_view import GraphView
from graph_llm.questions.v0_4.candidates import (
    REGISTRY,
    Candidate,
    is_nameable,
    make_evidence,
    nameable_street_ids,
)
from graph_llm.schemas.question import (
    BooleanAnswer,
    ChoiceAnswer,
    EdgeRef,
    NumberAnswer,
    QuestionFeatures,
    QuestionType,
    StreetNameAnswer,
    WardNameAnswer,
)

L1 = QuestionType.L1_ATTRIBUTE
TWO_WAY_STATUSES = (StreetDirection.TWO_WAY, StreetDirection.TWO_WAY_DIVIDED)
DIRECTION_LABELS = {
    StreetDirection.ONE_WAY: "a",
    StreetDirection.TWO_WAY: "b",
    StreetDirection.TWO_WAY_DIVIDED: "c",
}
LENGTH_TOLERANCE = 0.10
LENGTH_THRESHOLDS_M = (100, 200, 300, 500, 800, 1200, 2000)
LENGTH_THRESHOLD_MARGIN = 0.20
LONGER_RATIO = 1.20


def features(
    *,
    requires_computation: bool,
    depends_on_edge_direction: bool,
    uses_ward_membership: bool,
    named_entity_count: int,
) -> QuestionFeatures:
    """Return the features of an L1 question (no edge is traversed: hop count 0)."""
    return QuestionFeatures(
        hop_count=0,
        requires_computation=requires_computation,
        depends_on_edge_direction=depends_on_edge_direction,
        uses_ward_membership=uses_ward_membership,
        named_entity_count=named_entity_count,
    )


def display(view: GraphView, street_id: str) -> str:
    """Return a street's display name (the renderer decides whether "Đường" is dropped)."""
    return view.streets[street_id].display_name


def street_edges(view: GraphView, street_id: str) -> list[EdgeRef]:
    """Return every edge of a street."""
    return list(view.streets[street_id].edges)


def street_edges_in_ward(
    view: GraphView, wards: WardView, street_id: str, ward_id: int
) -> list[EdgeRef]:
    """Return the edges of a street that belong to a ward."""
    return [edge for edge in view.streets[street_id].edges if ward_id in wards.edge_ward_ids(edge)]


def askable_ward_ids(wards: WardView) -> set[int]:
    """Return the wards that questions may name."""
    return set(wards.askable_ward_ids)


@REGISTRY.register("L1_is_oneway", L1)
def is_oneway(view: GraphView, wards: WardView) -> list[Candidate]:
    """Is street X one-way? X is one-way, two-way or two-way divided, never mixed.

    Strata: yes, no_two_way, no_divided.
    """
    strata = {
        StreetDirection.ONE_WAY: "yes",
        StreetDirection.TWO_WAY: "no_two_way",
        StreetDirection.TWO_WAY_DIVIDED: "no_divided",
    }
    candidates = []
    for street_id in nameable_street_ids(view):
        status = view.direction(street_id)
        if status is StreetDirection.MIXED:
            continue
        candidates.append(
            Candidate(
                specification_id="L1_is_oneway",
                slots={"street": display(view, street_id)},
                answer=BooleanAnswer(value=status is StreetDirection.ONE_WAY),
                evidence=make_evidence(street_edges(view, street_id)),
                features=features(
                    requires_computation=False,
                    depends_on_edge_direction=True,
                    uses_ward_membership=False,
                    named_entity_count=1,
                ),
                main_entities=(street_id,),
                stratum=strata[status],
            )
        )
    return candidates


@REGISTRY.register("L1_direction_status", L1)
def direction_status(view: GraphView, wards: WardView) -> list[Candidate]:
    """Which of three: (a) one-way; (b) two-way without a divided section; (c) two-way with one.

    The labels follow the order of the options in every surface form. Mixed streets
    are not asked. Strata: one_way, two_way, two_way_divided.
    """
    candidates = []
    for street_id in nameable_street_ids(view):
        status = view.direction(street_id)
        if status is StreetDirection.MIXED:
            continue
        candidates.append(
            Candidate(
                specification_id="L1_direction_status",
                slots={"street": display(view, street_id)},
                answer=ChoiceAnswer(label=DIRECTION_LABELS[status], labels=["a", "b", "c"]),
                evidence=make_evidence(street_edges(view, street_id)),
                features=features(
                    requires_computation=False,
                    depends_on_edge_direction=True,
                    uses_ward_membership=False,
                    named_entity_count=1,
                ),
                main_entities=(street_id,),
                stratum=status.value,
            )
        )
    return candidates


@REGISTRY.register("L1_has_divided_section", L1)
def has_divided_section(view: GraphView, wards: WardView) -> list[Candidate]:
    """Does two-way street X have a divided section? Only streets that are two-way throughout.

    Strata: yes, no.
    """
    candidates = []
    for street_id in nameable_street_ids(view):
        status = view.direction(street_id)
        if status not in TWO_WAY_STATUSES:
            continue
        divided = status is StreetDirection.TWO_WAY_DIVIDED
        candidates.append(
            Candidate(
                specification_id="L1_has_divided_section",
                slots={"street": display(view, street_id)},
                answer=BooleanAnswer(value=divided),
                evidence=make_evidence(street_edges(view, street_id)),
                features=features(
                    requires_computation=False,
                    depends_on_edge_direction=True,
                    uses_ward_membership=False,
                    named_entity_count=1,
                ),
                main_entities=(street_id,),
                stratum="yes" if divided else "no",
            )
        )
    return candidates


def length_band(length_m: float, quartiles: list[float]) -> str:
    """Return the length band q1 to q4 of a length, given the three quartile cut points."""
    for index, cut in enumerate(quartiles, start=1):
        if length_m <= cut:
            return f"q{index}"
    return "q4"


@REGISTRY.register("L1_length_value", L1)
def length_value(view: GraphView, wards: WardView) -> list[Candidate]:
    """How long is street X within the map? Centre-line length, scored within 10%.

    Strata: q1 to q4, the quartiles of the lengths of all askable streets.
    """
    street_ids = nameable_street_ids(view)
    lengths = {street_id: view.street_length_m(street_id) for street_id in street_ids}
    quartiles = statistics.quantiles(lengths.values(), n=4) if len(lengths) > 1 else []
    return [
        Candidate(
            specification_id="L1_length_value",
            slots={"street": display(view, street_id)},
            answer=NumberAnswer(
                value=float(round(lengths[street_id])), relative_tolerance=LENGTH_TOLERANCE
            ),
            evidence=make_evidence(street_edges(view, street_id)),
            features=features(
                requires_computation=True,
                depends_on_edge_direction=False,
                uses_ward_membership=False,
                named_entity_count=1,
            ),
            main_entities=(street_id,),
            stratum=length_band(lengths[street_id], quartiles),
        )
        for street_id in street_ids
    ]


@REGISTRY.register("L1_length_over", L1)
def length_over(view: GraphView, wards: WardView) -> list[Candidate]:
    """Is street X longer than T metres? T from a fixed grid, at least 20% from the length.

    One candidate per (street, T); the sampler uses a street once, so each street gets
    one T. Strata: yes, no.
    """
    candidates = []
    for street_id in nameable_street_ids(view):
        length_m = view.street_length_m(street_id)
        for threshold_m in LENGTH_THRESHOLDS_M:
            if abs(length_m - threshold_m) < LENGTH_THRESHOLD_MARGIN * length_m:
                continue
            longer = length_m > threshold_m
            candidates.append(
                Candidate(
                    specification_id="L1_length_over",
                    slots={"street": display(view, street_id), "threshold_m": str(threshold_m)},
                    answer=BooleanAnswer(value=longer),
                    evidence=make_evidence(street_edges(view, street_id)),
                    features=features(
                        requires_computation=True,
                        depends_on_edge_direction=False,
                        uses_ward_membership=False,
                        named_entity_count=1,
                    ),
                    main_entities=(street_id,),
                    stratum="yes" if longer else "no",
                )
            )
    return candidates


@REGISTRY.register("L1_longer_of_two", L1)
def longer_of_two(view: GraphView, wards: WardView) -> list[Candidate]:
    """Which is longer, street A or street B? A and B meet; lengths differ by at least 20%.

    Both orders of a pair are candidates. Strata: first_longer, second_longer.
    """
    candidates = []
    for first_id in nameable_street_ids(view):
        for second_id in sorted(view.regular_neighbours(first_id)):
            if second_id == first_id or not is_nameable(view, second_id):
                continue
            first_m, second_m = view.street_length_m(first_id), view.street_length_m(second_id)
            if max(first_m, second_m) < LONGER_RATIO * min(first_m, second_m):
                continue
            first_longer = first_m > second_m
            longer_id = first_id if first_longer else second_id
            candidates.append(
                Candidate(
                    specification_id="L1_longer_of_two",
                    slots={
                        "street_a": display(view, first_id),
                        "street_b": display(view, second_id),
                    },
                    answer=StreetNameAnswer(street_name=display(view, longer_id)),
                    evidence=make_evidence(
                        street_edges(view, first_id) + street_edges(view, second_id)
                    ),
                    features=features(
                        requires_computation=True,
                        depends_on_edge_direction=False,
                        uses_ward_membership=False,
                        named_entity_count=2,
                    ),
                    main_entities=(first_id, second_id),
                    stratum="first_longer" if first_longer else "second_longer",
                )
            )
    return candidates


@REGISTRY.register("L1_ward_of_street", L1)
def ward_of_street(view: GraphView, wards: WardView) -> list[Candidate]:
    """In which ward does street X lie? X lies entirely in one askable ward.

    Strata: the ward's name without "Phường".
    """
    askable = askable_ward_ids(wards)
    candidates = []
    for street_id in nameable_street_ids(view):
        ward_id = wards.street_facts[street_id].entirely_in_ward_id
        if ward_id is None or ward_id not in askable:
            continue
        name = strip_ward_prefix(wards.ward_name(ward_id))
        candidates.append(
            Candidate(
                specification_id="L1_ward_of_street",
                slots={"street": display(view, street_id)},
                answer=WardNameAnswer(ward_name=name),
                evidence=make_evidence(street_edges_in_ward(view, wards, street_id, ward_id)),
                features=features(
                    requires_computation=False,
                    depends_on_edge_direction=False,
                    uses_ward_membership=True,
                    named_entity_count=1,
                ),
                main_entities=(street_id,),
                stratum=name,
            )
        )
    return candidates


class WardPolygons:
    """Ward polygons in metres, to measure how much of a street lies in a ward."""

    def __init__(self, view: GraphView, wards: WardView) -> None:
        """Project the ward polygons once."""
        self.view = view
        self.projection = MetricProjection()
        self.polygons = {
            ward_id: ward_polygon(ward, self.projection) for ward_id, ward in wards.wards.items()
        }

    def length_in_ward_m(self, street_id: str, ward_id: int) -> float:
        """Return the geometric length of a street's edges inside a ward (both directions)."""
        polygon = self.polygons[ward_id]
        return sum(
            edge_line(self.view.graph, edge, self.projection).intersection(polygon).length
            for edge in self.view.streets[street_id].edges
        )

    def touches_ward(self, street_id: str, ward_id: int) -> bool:
        """Return True if any piece of a street, however short, lies inside a ward."""
        return self.length_in_ward_m(street_id, ward_id) > PART_EPSILON_M


def neighbour_ward_ids(view: GraphView, wards: WardView, street_id: str) -> set[int]:
    """Return the wards that the regular streets meeting a street pass through."""
    result: set[int] = set()
    for other_id in view.regular_neighbours(street_id):
        result |= wards.street_ward_ids(other_id)
    return result


@REGISTRY.register("L1_passes_ward", L1)
def passes_ward(view: GraphView, wards: WardView) -> list[Candidate]:
    """Does street X pass through ward P? P is askable.

    Yes: P is one of X's wards. No: P is a ward that a street meeting X passes
    through, X does not, and no part of X lies in P at all (``touches_ward``), so a
    "no" never depends on the 20 m threshold of the ward layer. Strata: yes, no.
    """
    askable = askable_ward_ids(wards)
    polygons = WardPolygons(view, wards)
    candidates = []
    for street_id in nameable_street_ids(view):
        own = wards.street_ward_ids(street_id)
        near = neighbour_ward_ids(view, wards, street_id) - own
        for ward_id in sorted((own | near) & askable):
            passes = ward_id in own
            if not passes and polygons.touches_ward(street_id, ward_id):
                continue
            edges = (
                street_edges_in_ward(view, wards, street_id, ward_id)
                if passes
                else street_edges(view, street_id)
            )
            candidates.append(
                Candidate(
                    specification_id="L1_passes_ward",
                    slots={
                        "street": display(view, street_id),
                        "ward": strip_ward_prefix(wards.ward_name(ward_id)),
                    },
                    answer=BooleanAnswer(value=passes),
                    evidence=make_evidence(edges),
                    features=features(
                        requires_computation=False,
                        depends_on_edge_direction=False,
                        uses_ward_membership=True,
                        named_entity_count=2,
                    ),
                    main_entities=(street_id,),
                    stratum="yes" if passes else "no",
                )
            )
    return candidates


@REGISTRY.register("L1_ward_count", L1)
def ward_count(view: GraphView, wards: WardView) -> list[Candidate]:
    """Through how many wards does street X pass? Only streets whose wards are all askable.

    Strata: the count as text ("1", "2", "3", ...).
    """
    askable = askable_ward_ids(wards)
    candidates = []
    for street_id in nameable_street_ids(view):
        own = wards.street_ward_ids(street_id)
        if not own or not own <= askable:
            continue
        candidates.append(
            Candidate(
                specification_id="L1_ward_count",
                slots={"street": display(view, street_id)},
                answer=NumberAnswer(value=float(len(own))),
                evidence=make_evidence(street_edges(view, street_id)),
                features=features(
                    requires_computation=True,
                    depends_on_edge_direction=False,
                    uses_ward_membership=True,
                    named_entity_count=1,
                ),
                main_entities=(street_id,),
                stratum=str(len(own)),
            )
        )
    return candidates


@REGISTRY.register("L1_is_ward_boundary", L1)
def is_ward_boundary(view: GraphView, wards: WardView) -> list[Candidate]:
    """Does street X run along the boundary between two wards? No ward is named.

    Yes: the street has a boundary pair in the ward layer; that boundary lies inside
    the map, so the answer is true whatever other wards the street touches. No: the
    street has no boundary pair and all its wards are askable, because a street in a
    clipped ward may run along a boundary outside the map. Evidence: for a yes, the
    edges that lie on one of its boundary pairs; for a no, every edge. Strata: yes, no.
    """
    askable = askable_ward_ids(wards)
    candidates = []
    for street_id in nameable_street_ids(view):
        pairs = {tuple(pair) for pair in wards.boundary_pairs(street_id)}
        on_boundary = bool(pairs)
        own = wards.street_ward_ids(street_id)
        if not on_boundary and (not own or not own <= askable):
            continue
        edges = (
            [
                edge
                for edge in view.streets[street_id].edges
                if pairs & {tuple(pair) for pair in wards.edge_wards[edge].boundary_pairs}
            ]
            if on_boundary
            else street_edges(view, street_id)
        )
        candidates.append(
            Candidate(
                specification_id="L1_is_ward_boundary",
                slots={"street": display(view, street_id)},
                answer=BooleanAnswer(value=on_boundary),
                evidence=make_evidence(edges),
                features=features(
                    requires_computation=False,
                    depends_on_edge_direction=False,
                    uses_ward_membership=True,
                    named_entity_count=1,
                ),
                main_entities=(street_id,),
                stratum="yes" if on_boundary else "no",
            )
        )
    return candidates
