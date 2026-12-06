"""The eleven L5 specifications of benchmark v0.4: aggregation over a named ward.

Definitions (docs/question_set_v0_4_design.md, Sections 3 and 9):

- Wards named in a question are the askable wards of the ward layer.
- The streets lying entirely in ward P and the streets passing through P are regular
  streets (places excluded), by ward layer v2 (``entirely_in``, ``passing_through``).
  They include streets that are not nameable, because counts and sets are over the
  graph.
- Direction classes: one-way = status ``one_way``; two-way = ``two_way`` or
  ``two_way_divided``; divided = ``two_way_divided``. Mixed streets are in none.
- Lengths are centre-line lengths of the whole street; gold lengths are rounded to
  whole metres.
- Main entities are the slot combination (wards, class, threshold, measure, without
  order) and, where present, the named street, so a combination is drawn once and a
  street is named once per specification.
- Evidence of a ward aggregate: the edges in P of every street that enters the
  aggregate, including the streets a filter rejects, since both decide the count.
"""

from __future__ import annotations

import itertools
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass

from graph_llm.evaluation.scoring import strip_ward_prefix
from graph_llm.graph.carriageways import StreetDirection
from graph_llm.graph.ward_layer import WardView
from graph_llm.questions.graph_view import GraphView
from graph_llm.questions.v0_4.candidates import (
    REGISTRY,
    Candidate,
    is_nameable,
    make_evidence,
    nameable_street_ids,
)
from graph_llm.questions.v0_4.l2 import (
    distance_two,
    edges_between,
    name_set,
    neighbour_ids,
    ordered_pair,
)
from graph_llm.questions.wording import SlotValue
from graph_llm.schemas.question import (
    EdgeRef,
    NumberAnswer,
    QuestionFeatures,
    QuestionType,
    StreetNameAnswer,
    StreetSetAnswer,
    WardNameAnswer,
)

L5 = QuestionType.L5_AGGREGATION
SET_MAX = 12
TWO_WAY_STATUSES = (StreetDirection.TWO_WAY, StreetDirection.TWO_WAY_DIVIDED)
LENGTH_TOLERANCE = 0.10
THRESHOLDS_M = (100, 200, 300, 500, 800)
THRESHOLD_CLEARANCE = 0.10
COUNT_MARGIN = 2
LENGTH_MARGIN = 0.10
LONGEST_MARGIN = 0.05
V03_MIN_NEIGHBOURS, V03_MAX_NEIGHBOURS = 2, 8

DIRECTION_CLASSES: dict[str, tuple[str, tuple[StreetDirection, ...]]] = {
    "one_way": ("đường một chiều trên toàn tuyến", (StreetDirection.ONE_WAY,)),
    "two_way": (
        "đường hai chiều trên toàn tuyến (kể cả đường đôi có dải phân cách)",
        TWO_WAY_STATUSES,
    ),
    "divided": (
        "đường hai chiều có ít nhất một đoạn có dải phân cách",
        (StreetDirection.TWO_WAY_DIVIDED,),
    ),
}
LONGEST_CLASSES: dict[str, tuple[str, tuple[StreetDirection, ...] | None]] = {
    "all": ("đường", None),
    "one_way": ("đường một chiều trên toàn tuyến", (StreetDirection.ONE_WAY,)),
}


def features(
    *,
    hop_count: int = 0,
    depends_on_edge_direction: bool = False,
    uses_ward_membership: bool = True,
    named_entity_count: int,
) -> QuestionFeatures:
    """Return the features of an L5 question (every answer is computed)."""
    return QuestionFeatures(
        hop_count=hop_count,
        requires_computation=True,
        depends_on_edge_direction=depends_on_edge_direction,
        uses_ward_membership=uses_ward_membership,
        named_entity_count=named_entity_count,
    )


def askable_wards(wards: WardView) -> list[int]:
    """Return the askable ward ids in ascending order."""
    return sorted(wards.askable_ward_ids)


def ward_slot(wards: WardView, ward_id: int) -> str:
    """Return a ward's name without "Phường", as written in slots and answers."""
    return strip_ward_prefix(wards.ward_name(ward_id))


def entirely_in(view: GraphView, wards: WardView, ward_id: int) -> list[str]:
    """Return the regular streets (places excluded) lying entirely in a ward."""
    return sorted(
        street_id
        for street_id in view.streets
        if view.is_regular_street(street_id) and wards.lies_entirely_in(street_id, ward_id)
    )


def passing_through(view: GraphView, wards: WardView, ward_id: int) -> list[str]:
    """Return the regular streets (places excluded) passing through a ward."""
    return sorted(
        street_id
        for street_id in view.streets
        if view.is_regular_street(street_id) and ward_id in wards.street_ward_ids(street_id)
    )


def edges_in_ward(
    view: GraphView, wards: WardView, street_ids: Iterable[str], ward_id: int
) -> list[EdgeRef]:
    """Return the edges of the given streets that belong to a ward."""
    return [
        edge
        for street_id in street_ids
        for edge in view.streets[street_id].edges
        if ward_id in wards.edge_ward_ids(edge)
    ]


def length_m(view: GraphView, street_id: str) -> float:
    """Return a street's centre-line length."""
    return view.street_length_m(street_id)


def combination(*parts: object) -> str:
    """Return the key of a slot combination, used as a main entity."""
    return "|".join(str(part) for part in parts)


@REGISTRY.register("L5_count_by_direction", L5)
def count_by_direction(view: GraphView, wards: WardView) -> list[Candidate]:
    """How many streets lying entirely in P are of direction class C? Strata: zero, nonzero."""
    candidates = []
    for ward_id in askable_wards(wards):
        streets = entirely_in(view, wards, ward_id)
        evidence = make_evidence(edges_in_ward(view, wards, streets, ward_id))
        for class_id, (text, statuses) in DIRECTION_CLASSES.items():
            count = sum(view.direction(street_id) in statuses for street_id in streets)
            candidates.append(
                Candidate(
                    specification_id="L5_count_by_direction",
                    slots={"ward": ward_slot(wards, ward_id), "direction_class": text},
                    answer=NumberAnswer(value=float(count)),
                    evidence=evidence,
                    features=features(depends_on_edge_direction=True, named_entity_count=1),
                    main_entities=(combination("count_by_direction", ward_id, class_id),),
                    stratum="zero" if count == 0 else "nonzero",
                )
            )
    return candidates


@REGISTRY.register("L5_count_longer_than", L5)
def count_longer_than(view: GraphView, wards: WardView) -> list[Candidate]:
    """How many streets lying entirely in P are longer than T metres? Unstratified.

    Valid only if the count is above 0 and no street of the ward is within 10% of T,
    so that a length error within the tolerance of L1 cannot change the answer.
    """
    candidates = []
    for ward_id in askable_wards(wards):
        streets = entirely_in(view, wards, ward_id)
        lengths = [length_m(view, street_id) for street_id in streets]
        evidence = make_evidence(edges_in_ward(view, wards, streets, ward_id))
        for threshold in THRESHOLDS_M:
            count = sum(length > threshold for length in lengths)
            close = any(
                abs(length - threshold) < THRESHOLD_CLEARANCE * threshold for length in lengths
            )
            if count == 0 or close:
                continue
            candidates.append(
                Candidate(
                    specification_id="L5_count_longer_than",
                    slots={"ward": ward_slot(wards, ward_id), "threshold_m": str(threshold)},
                    answer=NumberAnswer(value=float(count)),
                    evidence=evidence,
                    features=features(named_entity_count=1),
                    main_entities=(combination("count_longer_than", ward_id, threshold),),
                )
            )
    return candidates


def value_band(value: int, bands: Sequence[tuple[int, int, str]]) -> str:
    """Return the label of the band that contains a value."""
    for low, high, label in bands:
        if low <= value <= high:
            return label
    raise ValueError(f"No band for value {value}.")


@REGISTRY.register("L5_count_in_ward_meeting", L5)
def count_in_ward_meeting(view: GraphView, wards: WardView) -> list[Candidate]:
    """How many streets passing through P meet S (S excluded)? S nameable, passing through P.

    Evidence: the meeting edges of S with every street it meets; for the streets
    counted, their edges in P; for the others, all their edges (they show that the
    street does not pass through P). Strata: 1-2, 3-5, 6-9, 10+.
    """
    bands = [(1, 2, "1-2"), (3, 5, "3-5"), (6, 9, "6-9"), (10, 10**6, "10+")]
    candidates = []
    for ward_id in askable_wards(wards):
        inside = set(passing_through(view, wards, ward_id))
        for street_id in nameable_street_ids(view):
            if street_id not in inside:
                continue
            met = neighbour_ids(view, street_id)
            counted = met & inside
            count = len(name_set(view, counted))
            if count == 0:
                continue
            edges = edges_between(view, street_id, met)
            edges += edges_in_ward(view, wards, sorted(counted), ward_id)
            edges += [e for other in sorted(met - counted) for e in view.streets[other].edges]
            candidates.append(
                Candidate(
                    specification_id="L5_count_in_ward_meeting",
                    slots={
                        "ward": ward_slot(wards, ward_id),
                        "street": view.streets[street_id].display_name,
                    },
                    answer=NumberAnswer(value=float(count)),
                    evidence=make_evidence(edges),
                    features=features(hop_count=1, named_entity_count=2),
                    main_entities=(
                        combination("count_in_ward_meeting", ward_id, street_id),
                        street_id,
                    ),
                    stratum=value_band(count, bands),
                )
            )
    return candidates


@dataclass(frozen=True)
class Measure:
    """A per-ward measure over the streets lying entirely in the ward."""

    measure_id: str
    comparative: str
    superlative: str
    is_length: bool
    value: Callable[[GraphView, WardView, int], float]


def one_way_count(view: GraphView, wards: WardView, ward_id: int) -> float:
    """Return the number of one-way streets lying entirely in a ward."""
    return float(
        sum(
            view.direction(street_id) is StreetDirection.ONE_WAY
            for street_id in entirely_in(view, wards, ward_id)
        )
    )


def street_count(view: GraphView, wards: WardView, ward_id: int) -> float:
    """Return the number of streets lying entirely in a ward."""
    return float(len(entirely_in(view, wards, ward_id)))


def total_length(view: GraphView, wards: WardView, ward_id: int) -> float:
    """Return the total centre-line length of the streets lying entirely in a ward."""
    return sum(length_m(view, street_id) for street_id in entirely_in(view, wards, ward_id))


MEASURES = [
    Measure(
        "one_way_count",
        "nhiều đường một chiều trên toàn tuyến hơn",
        "nhiều đường một chiều trên toàn tuyến nhất",
        False,
        one_way_count,
    ),
    Measure("street_count", "nhiều đường hơn", "nhiều đường nhất", False, street_count),
    Measure(
        "total_length",
        "tổng chiều dài đường lớn hơn",
        "tổng chiều dài đường lớn nhất",
        True,
        total_length,
    ),
]


def clear_winner(values: dict[int, float], is_length: bool) -> int | None:
    """Return the ward whose value beats every other by the margin, if there is one."""
    ranked = sorted(values, key=lambda ward_id: values[ward_id], reverse=True)
    best, runner_up = values[ranked[0]], values[ranked[1]]
    margin_ok = (
        best - runner_up >= LENGTH_MARGIN * best if is_length else best - runner_up >= COUNT_MARGIN
    )
    return ranked[0] if margin_ok else None


POSITION_NAMES = ("first", "second", "third")


def ward_comparison_candidates(
    view: GraphView, wards: WardView, specification_id: str, size: int
) -> list[Candidate]:
    """Return the candidates of a comparison between ``size`` wards, in every order.

    Stratum: "<winner>/<position of the winner among the named wards>".
    """
    slot_names = ["ward_a", "ward_b", "ward_c"][:size]
    measure_slot = "measure" if size == 2 else "measure_most"
    candidates = []
    for measure in MEASURES:
        values = {w: measure.value(view, wards, w) for w in askable_wards(wards)}
        for group in itertools.combinations(askable_wards(wards), size):
            winner = clear_winner({w: values[w] for w in group}, measure.is_length)
            if winner is None:
                continue
            streets = {w: entirely_in(view, wards, w) for w in group}
            evidence = make_evidence(
                [edge for w in group for edge in edges_in_ward(view, wards, streets[w], w)]
            )
            text = measure.comparative if size == 2 else measure.superlative
            for order in itertools.permutations(group):
                slots: dict[str, SlotValue] = {
                    slot: ward_slot(wards, w) for slot, w in zip(slot_names, order, strict=True)
                }
                slots[measure_slot] = text
                winner_name = ward_slot(wards, winner)
                candidates.append(
                    Candidate(
                        specification_id=specification_id,
                        slots=slots,
                        answer=WardNameAnswer(ward_name=winner_name),
                        evidence=evidence,
                        features=features(named_entity_count=size),
                        main_entities=(combination(specification_id, *group, measure.measure_id),),
                        stratum=f"{winner_name}/{POSITION_NAMES[order.index(winner)]}",
                    )
                )
    return candidates


@REGISTRY.register("L5_compare_wards", L5)
def compare_wards(view: GraphView, wards: WardView) -> list[Candidate]:
    """Which of two wards has more one-way streets / more streets / a longer total length?"""
    return ward_comparison_candidates(view, wards, "L5_compare_wards", 2)


@REGISTRY.register("L5_ward_with_most", L5)
def ward_with_most(view: GraphView, wards: WardView) -> list[Candidate]:
    """Which of three wards has the most one-way streets / streets / total length?"""
    return ward_comparison_candidates(view, wards, "L5_ward_with_most", 3)


@REGISTRY.register("L5_shared_by_wards", L5)
def shared_by_wards(view: GraphView, wards: WardView) -> list[Candidate]:
    """Which streets pass through both P and Q? 1 to 12 streets. Unstratified."""
    candidates = []
    for first, second in itertools.combinations(askable_wards(wards), 2):
        both = set(passing_through(view, wards, first)) & set(passing_through(view, wards, second))
        names = name_set(view, both)
        if not 1 <= len(names) <= SET_MAX:
            continue
        a_id, b_id = ordered_pair("L5_shared_by_wards", str(first), str(second))
        edges = edges_in_ward(view, wards, sorted(both), first)
        edges += edges_in_ward(view, wards, sorted(both), second)
        candidates.append(
            Candidate(
                specification_id="L5_shared_by_wards",
                slots={
                    "ward_a": ward_slot(wards, int(a_id)),
                    "ward_b": ward_slot(wards, int(b_id)),
                },
                answer=StreetSetAnswer(street_names=names),
                evidence=make_evidence(edges),
                features=features(named_entity_count=2),
                main_entities=(combination("shared_by_wards", first, second),),
            )
        )
    return candidates


@REGISTRY.register("L5_longest_in_ward", L5)
def longest_in_ward(view: GraphView, wards: WardView) -> list[Candidate]:
    """Longest street (or one-way street) lying entirely in P. Unstratified.

    Valid only if the class has at least two streets in the ward and the longest
    leads the second by at least 5%.
    """
    candidates = []
    for ward_id in askable_wards(wards):
        streets = entirely_in(view, wards, ward_id)
        for class_id, (text, statuses) in LONGEST_CLASSES.items():
            members = [s for s in streets if statuses is None or view.direction(s) in statuses]
            if len(members) < 2:
                continue
            ranked = sorted(members, key=lambda s: length_m(view, s), reverse=True)
            best, second = length_m(view, ranked[0]), length_m(view, ranked[1])
            if best - second < LONGEST_MARGIN * best:
                continue
            candidates.append(
                Candidate(
                    specification_id="L5_longest_in_ward",
                    slots={"ward": ward_slot(wards, ward_id), "longest_class": text},
                    answer=StreetNameAnswer(street_name=view.streets[ranked[0]].display_name),
                    evidence=make_evidence(edges_in_ward(view, wards, streets, ward_id)),
                    features=features(
                        depends_on_edge_direction=statuses is not None, named_entity_count=1
                    ),
                    main_entities=(combination("longest_in_ward", ward_id, class_id),),
                )
            )
    return candidates


@REGISTRY.register("L5_total_length", L5)
def total_length_in_ward(view: GraphView, wards: WardView) -> list[Candidate]:
    """Total length of all streets lying entirely in P, scored within 10%. Unstratified."""
    candidates = []
    for ward_id in askable_wards(wards):
        streets = entirely_in(view, wards, ward_id)
        if not streets:
            continue
        candidates.append(
            Candidate(
                specification_id="L5_total_length",
                slots={"ward": ward_slot(wards, ward_id)},
                answer=NumberAnswer(
                    value=float(round(total_length(view, wards, ward_id))),
                    relative_tolerance=LENGTH_TOLERANCE,
                ),
                evidence=make_evidence(edges_in_ward(view, wards, streets, ward_id)),
                features=features(named_entity_count=1),
                main_entities=(combination("total_length", ward_id),),
            )
        )
    return candidates


@REGISTRY.register("L5_boundary_streets", L5)
def boundary_streets(view: GraphView, wards: WardView) -> list[Candidate]:
    """Which streets run along the boundary between askable wards P and Q? Unstratified."""
    candidates = []
    for first, second in itertools.combinations(askable_wards(wards), 2):
        pair = (min(first, second), max(first, second))
        on_boundary = [
            s
            for s in view.streets
            if view.is_regular_street(s) and pair in {tuple(p) for p in wards.boundary_pairs(s)}
        ]
        names = name_set(view, on_boundary)
        if not 1 <= len(names) <= SET_MAX:
            continue
        a_id, b_id = ordered_pair("L5_boundary_streets", str(first), str(second))
        edges = [
            edge
            for s in sorted(on_boundary)
            for edge in view.streets[s].edges
            if pair in {tuple(p) for p in wards.edge_wards[edge].boundary_pairs}
        ]
        candidates.append(
            Candidate(
                specification_id="L5_boundary_streets",
                slots={
                    "ward_a": ward_slot(wards, int(a_id)),
                    "ward_b": ward_slot(wards, int(b_id)),
                },
                answer=StreetSetAnswer(street_names=names),
                evidence=make_evidence(edges),
                features=features(named_entity_count=2),
                main_entities=(combination("boundary_streets", *pair),),
            )
        )
    return candidates


@REGISTRY.register("L5_two_way_neighbours", L5)
def two_way_neighbours(view: GraphView, wards: WardView) -> list[Candidate]:
    """How many streets meeting X are two-way along their whole length (divided included)?

    As in v0.3: X meets 2 to 8 streets with distinct names. Evidence: the meeting
    edges and every edge of the streets met. Strata: 0-1, 2, 3, 4+.
    """
    bands = [(0, 1, "0-1"), (2, 2, "2"), (3, 3, "3"), (4, 10**6, "4+")]
    candidates = []
    for street_id in nameable_street_ids(view):
        met = neighbour_ids(view, street_id)
        names = name_set(view, met)
        if not V03_MIN_NEIGHBOURS <= len(names) <= V03_MAX_NEIGHBOURS or len(names) != len(met):
            continue
        count = sum(view.direction(other) in TWO_WAY_STATUSES for other in met)
        edges = edges_between(view, street_id, met)
        edges += [edge for other in sorted(met) for edge in view.streets[other].edges]
        candidates.append(
            Candidate(
                specification_id="L5_two_way_neighbours",
                slots={"street": view.streets[street_id].display_name},
                answer=NumberAnswer(value=float(count)),
                evidence=make_evidence(edges),
                features=features(
                    hop_count=1,
                    depends_on_edge_direction=True,
                    uses_ward_membership=False,
                    named_entity_count=1,
                ),
                main_entities=(street_id,),
                stratum=value_band(count, bands),
            )
        )
    return candidates


@REGISTRY.register("L5_common_neighbour_count", L5)
def common_neighbour_count(view: GraphView, wards: WardView) -> list[Candidate]:
    """How many streets meet both X and Y? X and Y do not meet. Strata: 1, 2, 3, 4+."""
    bands = [(1, 1, "1"), (2, 2, "2"), (3, 3, "3"), (4, 10**6, "4+")]
    candidates = []
    for first_id in nameable_street_ids(view):
        for second_id in distance_two(view, first_id):
            if second_id <= first_id or not is_nameable(view, second_id):
                continue
            common = neighbour_ids(view, first_id) & neighbour_ids(view, second_id)
            count = len(name_set(view, common))
            if count == 0:
                continue
            a_id, b_id = ordered_pair("L5_common_neighbour_count", first_id, second_id)
            edges = edges_between(view, a_id, common) + edges_between(view, b_id, common)
            candidates.append(
                Candidate(
                    specification_id="L5_common_neighbour_count",
                    slots={
                        "street_a": view.streets[a_id].display_name,
                        "street_b": view.streets[b_id].display_name,
                    },
                    answer=NumberAnswer(value=float(count)),
                    evidence=make_evidence(edges),
                    features=features(
                        hop_count=2, uses_ward_membership=False, named_entity_count=2
                    ),
                    main_entities=(a_id, b_id),
                    stratum=value_band(count, bands),
                )
            )
    return candidates
