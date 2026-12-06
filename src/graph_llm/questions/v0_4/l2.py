"""The ten L2 specifications of benchmark v0.4: adjacency, one step from the named streets.

Definitions follow docs/question_set_v0_4_design.md, Sections 3 and 9:

- Two streets meet when they reach the same junction (``GraphView.regular_neighbours``).
- Streets named in a question are nameable (``candidates.is_nameable``); answer sets
  may contain any regular street, compared by display name, with 1 to 12 names.
- A distance-two street of X is a nameable street that does not meet X but meets a
  regular street that meets X.
- Evidence: the edges of the named streets at the junctions where the relation
  holds; for a negative, the edges of X at all its junctions with regular streets.

Choices among several valid combinations (distractors, the three streets of
L2_meets_all, the order of two named streets) are made by a generator seeded with
the specification and the street ids, so enumeration is deterministic.
"""

from __future__ import annotations

from collections.abc import Iterable

from graph_llm.evaluation.scoring import strip_ward_prefix
from graph_llm.graph.carriageways import StreetDirection
from graph_llm.graph.ward_layer import WardView
from graph_llm.questions.generate import junction_street_edges, meeting_edges
from graph_llm.questions.graph_view import GraphView
from graph_llm.questions.v0_4.candidates import (
    REGISTRY,
    Candidate,
    is_nameable,
    make_evidence,
    nameable_street_ids,
    stable_random,
)
from graph_llm.schemas.question import (
    BooleanAnswer,
    EdgeRef,
    QuestionFeatures,
    QuestionType,
    StreetNameAnswer,
    StreetSetAnswer,
)

L2 = QuestionType.L2_ADJACENCY
SET_MIN, SET_MAX = 1, 12
OPTION_COUNT = 4


def features(
    *,
    hop_count: int = 1,
    depends_on_edge_direction: bool = False,
    uses_ward_membership: bool = False,
    named_entity_count: int,
) -> QuestionFeatures:
    """Return the features of an L2 question (no arithmetic is needed)."""
    return QuestionFeatures(
        hop_count=hop_count,
        requires_computation=False,
        depends_on_edge_direction=depends_on_edge_direction,
        uses_ward_membership=uses_ward_membership,
        named_entity_count=named_entity_count,
    )


def display(view: GraphView, street_id: str) -> str:
    """Return a street's display name."""
    return view.streets[street_id].display_name


def name_set(view: GraphView, street_ids: Iterable[str]) -> list[str]:
    """Return the sorted distinct display names of streets."""
    return sorted({display(view, street_id) for street_id in street_ids})


def valid_set(names: list[str]) -> bool:
    """Return True if an answer set has an allowed size."""
    return SET_MIN <= len(names) <= SET_MAX


def size_band(size: int, bands: list[tuple[int, int, str]]) -> str:
    """Return the label of the band that contains a set size."""
    for low, high, label in bands:
        if low <= size <= high:
            return label
    raise ValueError(f"No band for size {size}.")


SMALL_SETS = [(1, 1, "1"), (2, 3, "2-3"), (4, SET_MAX, "4+")]


def neighbour_ids(view: GraphView, street_id: str) -> set[str]:
    """Return the regular streets that meet a street."""
    return set(view.regular_neighbours(street_id))


def nameable_neighbours(view: GraphView, street_id: str) -> list[str]:
    """Return the nameable streets that meet a street, sorted."""
    return sorted(other for other in neighbour_ids(view, street_id) if is_nameable(view, other))


def distance_two(view: GraphView, street_id: str) -> list[str]:
    """Return the nameable streets that do not meet a street but meet one of its neighbours."""
    near = neighbour_ids(view, street_id)
    result = {
        far
        for other in near
        for far in view.regular_neighbours(other)
        if far != street_id and far not in near and is_nameable(view, far)
    }
    return sorted(result)


def edges_between(view: GraphView, street_id: str, others: Iterable[str]) -> list[EdgeRef]:
    """Return the edges of a street and of other streets at the junctions where they meet."""
    neighbours = view.regular_neighbours(street_id)
    return meeting_edges(
        view, street_id, {other: neighbours[other] for other in others if other in neighbours}
    )


def edges_at_all_junctions(view: GraphView, street_id: str) -> list[EdgeRef]:
    """Return the edges of a street at all its junctions with regular streets."""
    nodes = (
        set().union(*view.regular_neighbours(street_id).values())
        if neighbour_ids(view, street_id)
        else set()
    )
    return [edge for node in sorted(nodes) for edge in view.incident_street_edges(node, street_id)]


def ordered_pair(specification_id: str, first: str, second: str) -> tuple[str, str]:
    """Return two street ids in an order fixed by a seeded coin, not by their ids."""
    if stable_random(specification_id, first, second).random() < 0.5:
        return first, second
    return second, first


@REGISTRY.register("L2_neighbours", L2)
def neighbours(view: GraphView, wards: WardView) -> list[Candidate]:
    """Which streets meet street X? Strata by set size: 1-2, 3-5, 6-12."""
    bands = [(1, 2, "1-2"), (3, 5, "3-5"), (6, SET_MAX, "6-12")]
    candidates = []
    for street_id in nameable_street_ids(view):
        met = neighbour_ids(view, street_id)
        names = name_set(view, met)
        if not valid_set(names):
            continue
        candidates.append(
            Candidate(
                specification_id="L2_neighbours",
                slots={"street": display(view, street_id)},
                answer=StreetSetAnswer(street_names=names),
                evidence=make_evidence(edges_between(view, street_id, met)),
                features=features(named_entity_count=1),
                main_entities=(street_id,),
                stratum=size_band(len(names), bands),
            )
        )
    return candidates


@REGISTRY.register("L2_do_meet", L2)
def do_meet(view: GraphView, wards: WardView) -> list[Candidate]:
    """Do streets A and B meet? A no is a pair that shares a neighbour. Strata: yes, no."""
    candidates = []
    for first_id in nameable_street_ids(view):
        met = neighbour_ids(view, first_id)
        far = set(distance_two(view, first_id))
        for second_id in nameable_street_ids(view):
            if second_id <= first_id or not (second_id in met or second_id in far):
                continue
            meets = second_id in met
            a_id, b_id = ordered_pair("L2_do_meet", first_id, second_id)
            edges = (
                edges_between(view, a_id, [b_id])
                if meets
                else edges_at_all_junctions(view, a_id) + edges_at_all_junctions(view, b_id)
            )
            candidates.append(
                Candidate(
                    specification_id="L2_do_meet",
                    slots={"street_a": display(view, a_id), "street_b": display(view, b_id)},
                    answer=BooleanAnswer(value=meets),
                    evidence=make_evidence(edges),
                    features=features(named_entity_count=2),
                    main_entities=(a_id, b_id),
                    stratum="yes" if meets else "no",
                )
            )
    return candidates


def options_with_answer_at(others: list[str], answer: str, position: int) -> list[str]:
    """Return the options with the answer inserted at a position (0-based)."""
    return others[:position] + [answer] + others[position:]


@REGISTRY.register("L2_which_meets", L2)
def which_meets(view: GraphView, wards: WardView) -> list[Candidate]:
    """Which one of four streets meets X? Exactly one does; the three others are distance-two.

    One candidate per (X, correct street, position of the correct street). Strata:
    position_1 to position_4.
    """
    candidates = []
    for street_id in nameable_street_ids(view):
        far = distance_two(view, street_id)
        if len(far) < OPTION_COUNT - 1:
            continue
        for correct_id in nameable_neighbours(view, street_id):
            distractors = stable_random("L2_which_meets", street_id, correct_id).sample(
                far, OPTION_COUNT - 1
            )
            edges = edges_between(view, street_id, [correct_id]) + edges_at_all_junctions(
                view, street_id
            )
            for position in range(OPTION_COUNT):
                options = options_with_answer_at(distractors, correct_id, position)
                candidates.append(
                    Candidate(
                        specification_id="L2_which_meets",
                        slots={
                            "street": display(view, street_id),
                            "options": [display(view, option) for option in options],
                        },
                        answer=StreetNameAnswer(street_name=display(view, correct_id)),
                        evidence=make_evidence(edges),
                        features=features(named_entity_count=1 + OPTION_COUNT),
                        main_entities=(street_id,),
                        stratum=f"position_{position + 1}",
                    )
                )
    return candidates


@REGISTRY.register("L2_which_not_meets", L2)
def which_not_meets(view: GraphView, wards: WardView) -> list[Candidate]:
    """Which one of four streets does not meet X? Three meet X; the odd one is distance-two.

    One candidate per (X, odd street, position of the odd street). Strata:
    position_1 to position_4.
    """
    candidates = []
    for street_id in nameable_street_ids(view):
        met = nameable_neighbours(view, street_id)
        if len(met) < OPTION_COUNT - 1:
            continue
        for odd_id in distance_two(view, street_id):
            meeting = stable_random("L2_which_not_meets", street_id, odd_id).sample(
                met, OPTION_COUNT - 1
            )
            edges = edges_between(view, street_id, meeting) + edges_at_all_junctions(
                view, street_id
            )
            for position in range(OPTION_COUNT):
                options = options_with_answer_at(meeting, odd_id, position)
                candidates.append(
                    Candidate(
                        specification_id="L2_which_not_meets",
                        slots={
                            "street": display(view, street_id),
                            "options": [display(view, option) for option in options],
                        },
                        answer=StreetNameAnswer(street_name=display(view, odd_id)),
                        evidence=make_evidence(edges),
                        features=features(named_entity_count=1 + OPTION_COUNT),
                        main_entities=(street_id,),
                        stratum=f"position_{position + 1}",
                    )
                )
    return candidates


@REGISTRY.register("L2_streets_at_junction", L2)
def streets_at_junction(view: GraphView, wards: WardView) -> list[Candidate]:
    """Which other streets come to the junction of X and Y? Clean intersections only.

    The junction is a main entity, so it is used once. Strata by set size: 1, 2-3, 4+.
    """
    candidates = []
    for first_id in nameable_street_ids(view):
        for second_id in nameable_neighbours(view, first_id):
            if second_id <= first_id or view.clean_intersection(first_id, second_id) is None:
                continue
            junction = view.meeting_junctions(first_id, second_id)[0]
            others = {
                other
                for other in junction.street_ids
                if view.is_regular_street(other) and other not in (first_id, second_id)
            }
            names = name_set(view, others)
            if not valid_set(names):
                continue
            nodes = set(junction.node_ids)
            edges = [
                edge
                for street_id in (first_id, second_id, *sorted(others))
                for edge in junction_street_edges(view, nodes, street_id)
            ]
            a_id, b_id = ordered_pair("L2_streets_at_junction", first_id, second_id)
            candidates.append(
                Candidate(
                    specification_id="L2_streets_at_junction",
                    slots={"street_a": display(view, a_id), "street_b": display(view, b_id)},
                    answer=StreetSetAnswer(street_names=names),
                    evidence=make_evidence(edges),
                    features=features(named_entity_count=2),
                    main_entities=(a_id, b_id, junction.junction_id),
                    stratum=size_band(len(names), SMALL_SETS),
                )
            )
    return candidates


@REGISTRY.register("L2_streets_at_place", L2)
def streets_at_place(view: GraphView, wards: WardView) -> list[Candidate]:
    """Which streets meet at place P (a named square or roundabout)? Unstratified."""
    place_ids_by_name = {
        view.streets[street_id].display_name: street_id
        for street_id in view.streets
        if view.is_place(street_id)
    }
    candidates = []
    for junction in sorted(view.junctions.values(), key=lambda j: j.junction_id):
        regular = {s for s in junction.street_ids if view.is_regular_street(s)}
        names = name_set(view, regular)
        if not valid_set(names):
            continue
        nodes = set(junction.node_ids)
        for place_name in junction.place_names:
            place_id = place_ids_by_name.get(place_name)
            edges = [e for s in sorted(regular) for e in junction_street_edges(view, nodes, s)]
            if place_id is not None:
                edges += view.streets[place_id].edges
            candidates.append(
                Candidate(
                    specification_id="L2_streets_at_place",
                    slots={"place": place_name},
                    answer=StreetSetAnswer(street_names=names),
                    evidence=make_evidence(edges),
                    features=features(named_entity_count=1),
                    main_entities=(junction.junction_id,),
                )
            )
    return candidates


@REGISTRY.register("L2_common_neighbours", L2)
def common_neighbours(view: GraphView, wards: WardView) -> list[Candidate]:
    """Which streets meet both X and Y? X and Y do not meet. Strata by set size: 1, 2-3, 4+."""
    candidates = []
    for first_id in nameable_street_ids(view):
        for second_id in distance_two(view, first_id):
            if second_id <= first_id:
                continue
            common = neighbour_ids(view, first_id) & neighbour_ids(view, second_id)
            names = name_set(view, common)
            if not valid_set(names):
                continue
            a_id, b_id = ordered_pair("L2_common_neighbours", first_id, second_id)
            edges = edges_between(view, a_id, common) + edges_between(view, b_id, common)
            candidates.append(
                Candidate(
                    specification_id="L2_common_neighbours",
                    slots={"street_a": display(view, a_id), "street_b": display(view, b_id)},
                    answer=StreetSetAnswer(street_names=names),
                    evidence=make_evidence(edges),
                    features=features(hop_count=2, named_entity_count=2),
                    main_entities=(a_id, b_id),
                    stratum=size_band(len(names), SMALL_SETS),
                )
            )
    return candidates


@REGISTRY.register("L2_oneway_neighbours", L2)
def oneway_neighbours(view: GraphView, wards: WardView) -> list[Candidate]:
    """Which streets that are one-way along their whole length meet X? Unstratified.

    Only status ``one_way`` counts; mixed streets are not in the answer. Evidence: the
    meeting edges with the answer streets and all edges of the answer streets (their
    direction status is a fact about the whole street).
    """
    candidates = []
    for street_id in nameable_street_ids(view):
        one_way = {
            other
            for other in neighbour_ids(view, street_id)
            if view.direction(other) is StreetDirection.ONE_WAY
        }
        names = name_set(view, one_way)
        if not valid_set(names):
            continue
        edges = edges_between(view, street_id, one_way)
        edges += [edge for other in sorted(one_way) for edge in view.streets[other].edges]
        candidates.append(
            Candidate(
                specification_id="L2_oneway_neighbours",
                slots={"street": display(view, street_id)},
                answer=StreetSetAnswer(street_names=names),
                evidence=make_evidence(edges),
                features=features(depends_on_edge_direction=True, named_entity_count=1),
                main_entities=(street_id,),
            )
        )
    return candidates


@REGISTRY.register("L2_neighbours_in_ward", L2)
def neighbours_in_ward(view: GraphView, wards: WardView) -> list[Candidate]:
    """Which streets that pass through ward P meet X? X passes through P; P is askable.

    Only cases where the ward removes at least one street that meets X. Evidence: the
    meeting edges with the answer streets and their edges in P. Unstratified.
    """
    candidates = []
    for street_id in nameable_street_ids(view):
        met = neighbour_ids(view, street_id)
        for ward_id in sorted(wards.street_ward_ids(street_id) & set(wards.askable_ward_ids)):
            inside = {other for other in met if ward_id in wards.street_ward_ids(other)}
            names = name_set(view, inside)
            if not valid_set(names) or inside == met:
                continue
            edges = edges_between(view, street_id, inside)
            edges += [
                edge
                for other in sorted(inside)
                for edge in view.streets[other].edges
                if ward_id in wards.edge_ward_ids(edge)
            ]
            ward_name = strip_ward_prefix(wards.ward_name(ward_id))
            candidates.append(
                Candidate(
                    specification_id="L2_neighbours_in_ward",
                    slots={"street": display(view, street_id), "ward": ward_name},
                    answer=StreetSetAnswer(street_names=names),
                    evidence=make_evidence(edges),
                    features=features(uses_ward_membership=True, named_entity_count=2),
                    main_entities=(street_id,),
                )
            )
    return candidates


@REGISTRY.register("L2_meets_all", L2)
def meets_all(view: GraphView, wards: WardView) -> list[Candidate]:
    """Does X meet all of A, B and C? At most one yes and one no candidate per X.

    Yes: three nameable streets that meet X. No: two that meet X and one distance-two
    street, in a seeded order. Strata: yes, no.
    """
    candidates = []
    for street_id in nameable_street_ids(view):
        met = nameable_neighbours(view, street_id)
        far = distance_two(view, street_id)
        rng = stable_random("L2_meets_all", street_id)
        choices: list[tuple[bool, list[str], list[EdgeRef]]] = []
        if len(met) >= 3:
            three = rng.sample(met, 3)
            choices.append((True, three, edges_between(view, street_id, three)))
        if len(met) >= 2 and far:
            two = rng.sample(met, 2)
            named = [*two, rng.choice(far)]
            rng.shuffle(named)
            edges = edges_between(view, street_id, two) + edges_at_all_junctions(view, street_id)
            choices.append((False, named, edges))
        for meets, named, edges in choices:
            candidates.append(
                Candidate(
                    specification_id="L2_meets_all",
                    slots={
                        "street": display(view, street_id),
                        "street_a": display(view, named[0]),
                        "street_b": display(view, named[1]),
                        "street_c": display(view, named[2]),
                    },
                    answer=BooleanAnswer(value=meets),
                    evidence=make_evidence(edges),
                    features=features(named_entity_count=4),
                    main_entities=(street_id,),
                    stratum="yes" if meets else "no",
                )
            )
    return candidates
