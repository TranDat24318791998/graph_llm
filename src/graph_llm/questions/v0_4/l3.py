"""The ten L3 specifications of benchmark v0.4: order along a street and direction of travel.

Definitions (docs/question_set_v0_4_design.md, Section 9; capacity note
docs/notes/question_capacity_L3_L4.md, reading (a)):

- A stop of street Y is a junction where Y meets at least one other regular street.
  Stops are ordered along Y at junction level: consecutive nodes of one junction are
  one stop. A stop's position is the mean along-path distance of its nodes.
- One-way specifications use nameable streets with status ``one_way`` whose edges form
  one simple directed path (``one_way_path``); the driving order is the path order.
- A named junction "Y with A" is a clean intersection (``GraphView.clean_intersection``)
  and A is nameable. Where the answer is one street, the answer stop has exactly one
  other regular street name. Answers may be any regular street.
- Lengths are centre-line lengths in whole metres, scored within 10%. On a one-way
  street the path length is the centre-line length.
- ``depends_on_edge_direction`` is computed: the answer is recomputed with Y's edges
  reversed and compared.
- L3_turn_allowed is answered by routing inside the junction, not by reading a
  restriction tag (``turn_cases``).
"""

from __future__ import annotations

import heapq
import itertools
import math
from collections.abc import Sequence
from dataclasses import dataclass

from graph_llm.graph.carriageways import EdgeDirection, StreetDirection, edge_polyline, to_metres
from graph_llm.graph.ward_layer import WardView
from graph_llm.questions.generate import junction_street_edges
from graph_llm.questions.graph_view import GraphView
from graph_llm.questions.turns import TurnRules
from graph_llm.questions.v0_4.candidates import (
    REGISTRY,
    Candidate,
    is_nameable,
    make_evidence,
    nameable_street_ids,
)
from graph_llm.schemas.question import (
    BooleanAnswer,
    EdgeRef,
    NumberAnswer,
    QuestionFeatures,
    QuestionType,
    StreetNameAnswer,
    StreetSetAnswer,
)

L3 = QuestionType.L3_MULTI_STEP
SET_MAX = 12
LENGTH_TOLERANCE = 0.10
MIN_LENGTH_BETWEEN_M = 100.0
# A length question is kept only if junction width changes the length by at most this share.
JUNCTION_SPREAD_SHARE = 0.05
TWO_WAY_STATUSES = (StreetDirection.TWO_WAY, StreetDirection.TWO_WAY_DIVIDED)
# Turn angles, in degrees, counter-clockwise positive (x east, y north): a left turn
# rotates the heading counter-clockwise, so it is positive.
LEFT_TURN = (30.0, 150.0)
RIGHT_TURN = (-150.0, -30.0)
TURN_WORDS = {"left": "rẽ trái", "right": "rẽ phải"}
RESTRICTION_KIND_OF_TURN = {"left": "no_left_turn", "right": "no_right_turn"}
MAX_INTERNAL_STEPS = 8

# An oriented edge: (tail, head, length, the graph edge). Reversing a street swaps
# tail and head but keeps the graph edge for evidence.
Oriented = tuple[int, int, float, EdgeRef]


@dataclass(frozen=True)
class Stop:
    """A junction where a street meets other regular streets, on a path along the street."""

    junction_key: str
    nodes: tuple[int, ...]
    street_ids: frozenset[str]
    position_m: float
    first_index: int
    last_index: int


def junction_key(view: GraphView, node: int) -> str:
    """Return the junction id of a node, or a key of its own if it is in no junction."""
    return view.junction_id_of_node.get(node, f"n{node}")


def other_streets(view: GraphView, node: int, street_id: str) -> set[str]:
    """Return the regular streets other than ``street_id`` that reach the junction of a node."""
    return view.regular_street_ids_at(node) - {street_id}


def stops_on_path(view: GraphView, street_id: str, path: Sequence[Oriented]) -> list[Stop]:
    """Return the stops of a street along an oriented path, in path order."""
    if not path:
        return []
    nodes = [path[0][0]] + [step[1] for step in path]
    distances = [0.0]
    for step in path:
        distances.append(distances[-1] + step[2])
    stops: list[Stop] = []
    index = 0
    while index < len(nodes):
        key = junction_key(view, nodes[index])
        end = index
        while end + 1 < len(nodes) and junction_key(view, nodes[end + 1]) == key:
            end += 1
        group = range(index, end + 1)
        streets = set().union(*(other_streets(view, nodes[i], street_id) for i in group))
        if streets:
            stops.append(
                Stop(
                    junction_key=key,
                    nodes=tuple(nodes[i] for i in group),
                    street_ids=frozenset(streets),
                    position_m=sum(distances[i] for i in group) / len(group),
                    first_index=index,
                    last_index=end,
                )
            )
        index = end + 1
    return stops


def oriented_edges(view: GraphView, street_id: str, reverse: bool) -> list[Oriented]:
    """Return a street's edges as oriented edges, reversed if asked."""
    result = []
    for edge in view.streets[street_id].edges:
        tail, head = edge.source_node_id, edge.target_node_id
        if reverse:
            tail, head = head, tail
        result.append((tail, head, view.edge_length_m(edge), edge))
    return result


def one_way_path(view: GraphView, street_id: str, reverse: bool = False) -> list[Oriented] | None:
    """Return the edges of a one-way street as one simple directed path, or None.

    None if the street has several starts, branches, or edges off the path.
    """
    edges = oriented_edges(view, street_id, reverse)
    heads = {step[1] for step in edges}
    starts = {step[0] for step in edges} - heads
    if len(starts) != 1:
        return None
    outgoing: dict[int, list[Oriented]] = {}
    for step in edges:
        outgoing.setdefault(step[0], []).append(step)
    path: list[Oriented] = []
    node = starts.pop()
    while node in outgoing:
        if len(outgoing[node]) != 1:
            return None
        step = outgoing[node][0]
        path.append(step)
        node = step[1]
        if len(path) > len(edges):
            return None
    return path if len(path) == len(edges) else None


def names_of(view: GraphView, street_ids: frozenset[str] | set[str]) -> list[str]:
    """Return the sorted distinct display names of streets."""
    return sorted({view.streets[s].display_name for s in street_ids})


def single_name(view: GraphView, stop: Stop, excluded: set[str] | None = None) -> str | None:
    """Return the one street name at a stop (excluded streets left out), if there is one."""
    names = names_of(view, set(stop.street_ids) - (excluded or set()))
    return names[0] if len(names) == 1 else None


def named_stop_index(
    view: GraphView, street_id: str, stops: Sequence[Stop], other_id: str
) -> int | None:
    """Return the index of the stop where a nameable street meets the street cleanly."""
    if not is_nameable(view, other_id) or view.clean_intersection(street_id, other_id) is None:
        return None
    indices = [i for i, stop in enumerate(stops) if other_id in stop.street_ids]
    return indices[0] if len(indices) == 1 else None


def nameable_one_way_streets(view: GraphView) -> list[str]:
    """Return the nameable streets with status one_way."""
    return [s for s in nameable_street_ids(view) if view.direction(s) is StreetDirection.ONE_WAY]


@dataclass(frozen=True)
class OneWayStreet:
    """A one-way street with its path and stops in driving order and in reverse."""

    street_id: str
    path: list[Oriented]
    stops: list[Stop]
    reversed_stops: list[Stop]

    def named(self, view: GraphView) -> list[tuple[int, str]]:
        """Return (stop index, street id) of every nameable street met at a clean intersection."""
        result = []
        for index, stop in enumerate(self.stops):
            for other_id in sorted(stop.street_ids):
                if named_stop_index(view, self.street_id, self.stops, other_id) == index:
                    result.append((index, other_id))
        return result


def one_way_streets(view: GraphView) -> list[OneWayStreet]:
    """Return every nameable one-way street that is one simple path, with its stops."""
    result = []
    for street_id in nameable_one_way_streets(view):
        path = one_way_path(view, street_id)
        reverse = one_way_path(view, street_id, reverse=True)
        if path is None or reverse is None:
            continue
        result.append(
            OneWayStreet(
                street_id,
                path,
                stops_on_path(view, street_id, path),
                stops_on_path(view, street_id, reverse),
            )
        )
    return result


def path_edges_between(path: Sequence[Oriented], first: Stop, last: Stop) -> list[EdgeRef]:
    """Return the graph edges of a path from the first node of one stop to the last of another."""
    low = min(first.first_index, last.first_index)
    high = max(first.last_index, last.last_index)
    return [step[3] for step in path[low:high]]


def stop_edges(view: GraphView, stop: Stop, street_ids: Sequence[str]) -> list[EdgeRef]:
    """Return the edges of the given streets that touch a stop's junction."""
    nodes = set(stop.nodes)
    junction = view.junction_id_of_node.get(stop.nodes[0])
    if junction is not None:
        nodes |= set(view.junctions[junction].node_ids)
    return [edge for s in street_ids for edge in junction_street_edges(view, nodes, s)]


def l3_features(
    *, hop_count: int, depends: bool, computation: bool = False, named: int
) -> QuestionFeatures:
    """Return the features of an L3 question."""
    return QuestionFeatures(
        hop_count=hop_count,
        requires_computation=computation,
        depends_on_edge_direction=depends,
        named_entity_count=named,
    )


def answer_at_offset(view: GraphView, stops: Sequence[Stop], index: int, offset: int) -> str | None:
    """Return the single street name at the stop ``offset`` stops after ``index``, if any."""
    target = index + offset
    if not 0 <= target < len(stops):
        return None
    return single_name(view, stops[target])


def offset_candidates(view: GraphView, specification_id: str, offset: int) -> list[Candidate]:
    """Candidates of next (offset 1), second next (2) and previous (-1) on a one-way street."""
    candidates = []
    for street in one_way_streets(view):
        for index, named_id in street.named(view):
            answer = answer_at_offset(view, street.stops, index, offset)
            if answer is None:
                continue
            reverse_index = len(street.stops) - 1 - index
            reversed_answer = answer_at_offset(view, street.reversed_stops, reverse_index, offset)
            target = street.stops[index + offset]
            answer_ids = sorted(target.street_ids)
            edges = path_edges_between(street.path, street.stops[index], target)
            edges += stop_edges(view, street.stops[index], [street.street_id, named_id])
            edges += stop_edges(view, target, [street.street_id, *answer_ids])
            candidates.append(
                Candidate(
                    specification_id=specification_id,
                    slots={
                        "street_a": view.streets[named_id].display_name,
                        "oneway_street": view.streets[street.street_id].display_name,
                    },
                    answer=StreetNameAnswer(street_name=answer),
                    evidence=make_evidence(edges),
                    features=l3_features(
                        hop_count=len(edges), depends=reversed_answer != answer, named=2
                    ),
                    main_entities=(street.street_id,),
                )
            )
    return candidates


@REGISTRY.register("L3_next_on_oneway", L3)
def next_on_oneway(view: GraphView, wards: WardView) -> list[Candidate]:
    """From the junction of A and one-way Y, driving legally along Y, which street comes next?"""
    return offset_candidates(view, "L3_next_on_oneway", 1)


@REGISTRY.register("L3_second_next_on_oneway", L3)
def second_next_on_oneway(view: GraphView, wards: WardView) -> list[Candidate]:
    """Same, the second stop after the named junction."""
    return offset_candidates(view, "L3_second_next_on_oneway", 2)


@REGISTRY.register("L3_previous_on_oneway", L3)
def previous_on_oneway(view: GraphView, wards: WardView) -> list[Candidate]:
    """Driving legally along one-way Y to the junction with A, which stop came just before?"""
    return offset_candidates(view, "L3_previous_on_oneway", -1)


def ordered_pairs(view: GraphView, street: OneWayStreet) -> list[tuple[int, str, int, str]]:
    """Return (index A, A, index B, B) for two named streets at different stops of Y."""
    named = street.named(view)
    return [(i, a, j, b) for (i, a), (j, b) in itertools.permutations(named, 2) if i != j]


def pair_slots(
    view: GraphView, street_id: str, first: str, second: str
) -> dict[str, str | Sequence[str]]:
    """Return the slots of a one-way street and two named streets."""
    return {
        "oneway_street": view.streets[street_id].display_name,
        "street_a": view.streets[first].display_name,
        "street_b": view.streets[second].display_name,
    }


def pair_edges(
    view: GraphView, street: OneWayStreet, i: int, a: str, j: int, b: str
) -> list[EdgeRef]:
    """Return the path edges between two stops and the meeting edges at both."""
    edges = path_edges_between(street.path, street.stops[i], street.stops[j])
    edges += stop_edges(view, street.stops[i], [street.street_id, a])
    edges += stop_edges(view, street.stops[j], [street.street_id, b])
    return edges


@REGISTRY.register("L3_can_drive_along", L3)
def can_drive_along(view: GraphView, wards: WardView) -> list[Candidate]:
    """On one-way Y, can a car drive from the junction with A to that with B? Strata: yes, no."""
    candidates = []
    for street in one_way_streets(view):
        for i, a, j, b in ordered_pairs(view, street):
            yes = i < j
            candidates.append(
                Candidate(
                    specification_id="L3_can_drive_along",
                    slots=pair_slots(view, street.street_id, a, b),
                    answer=BooleanAnswer(value=yes),
                    evidence=make_evidence(pair_edges(view, street, i, a, j, b)),
                    # Reversing Y always swaps the answer.
                    features=l3_features(hop_count=abs(j - i), depends=True, named=3),
                    main_entities=(street.street_id,),
                    stratum="yes" if yes else "no",
                )
            )
    return candidates


@REGISTRY.register("L3_which_first", L3)
def which_first(view: GraphView, wards: WardView) -> list[Candidate]:
    """Driving legally along one-way Y, which is reached first, A or B?

    Strata: first_named (the answer is A) and second_named (the answer is B).
    """
    candidates = []
    for street in one_way_streets(view):
        for i, a, j, b in ordered_pairs(view, street):
            first_id = a if i < j else b
            candidates.append(
                Candidate(
                    specification_id="L3_which_first",
                    slots=pair_slots(view, street.street_id, a, b),
                    answer=StreetNameAnswer(street_name=view.streets[first_id].display_name),
                    evidence=make_evidence(pair_edges(view, street, i, a, j, b)),
                    features=l3_features(hop_count=abs(j - i), depends=True, named=3),
                    main_entities=(street.street_id,),
                    stratum="first_named" if first_id == a else "second_named",
                )
            )
    return candidates


@REGISTRY.register("L3_streets_between", L3)
def streets_between(view: GraphView, wards: WardView) -> list[Candidate]:
    """Driving legally along one-way Y from A to B, which streets are crossed in between?

    A comes before B with at least one stop in between; the answer is every regular
    street at those stops, without A, B and Y; 1 to 12 names. Strata: 1-2, 3+.
    """
    candidates = []
    for street in one_way_streets(view):
        for i, a, j, b in ordered_pairs(view, street):
            if j - i < 2:
                continue
            between = set().union(*(street.stops[k].street_ids for k in range(i + 1, j))) - {a, b}
            names = names_of(view, between)
            if not 1 <= len(names) <= SET_MAX:
                continue
            edges = pair_edges(view, street, i, a, j, b)
            for k in range(i + 1, j):
                edges += stop_edges(view, street.stops[k], sorted(street.stops[k].street_ids))
            last = len(street.stops) - 1
            reversed_between = names_of(
                view,
                set().union(
                    *(street.reversed_stops[k].street_ids for k in range(last - j + 1, last - i))
                )
                - {a, b},
            )
            candidates.append(
                Candidate(
                    specification_id="L3_streets_between",
                    slots=pair_slots(view, street.street_id, a, b),
                    answer=StreetSetAnswer(street_names=names),
                    evidence=make_evidence(edges),
                    # The streets between A and B are the same in either direction, so the
                    # flag comes out false; the legal direction matters to the question
                    # wording ("chạy đúng chiều"), not to the set.
                    features=l3_features(
                        hop_count=j - i, depends=reversed_between != names, named=3
                    ),
                    main_entities=(street.street_id,),
                    stratum="1-2" if len(names) <= 2 else "3+",
                )
            )
    return candidates


def path_distances(path: Sequence[Oriented]) -> list[float]:
    """Return the distance from the start of a path to each of its nodes."""
    distances = [0.0]
    for step in path:
        distances.append(distances[-1] + step[2])
    return distances


def node_distance_range(
    distances: Sequence[float], first: Stop, second: Stop
) -> tuple[float, float]:
    """Return the nearest and the farthest along-path distance between the nodes of two stops."""
    gaps = [
        abs(distances[k] - distances[m])
        for m in range(first.first_index, first.last_index + 1)
        for k in range(second.first_index, second.last_index + 1)
    ]
    return min(gaps), max(gaps)


@REGISTRY.register("L3_length_between", L3)
def length_between(view: GraphView, wards: WardView) -> list[Candidate]:
    """Driving legally along one-way Y from A to B, how many metres? At least 100 m apart.

    The gold length is measured between the mean along-street positions of the two
    junctions' nodes. A junction with several nodes makes that choice matter, so a
    candidate is kept only if measuring between the nearest or the farthest nodes of
    the two junctions stays within 5% of the gold length.
    """
    candidates = []
    for street in one_way_streets(view):
        distances = path_distances(street.path)
        for i, a, j, b in ordered_pairs(view, street):
            if j < i:
                continue
            distance = street.stops[j].position_m - street.stops[i].position_m
            if distance < MIN_LENGTH_BETWEEN_M:
                continue
            nearest, farthest = node_distance_range(distances, street.stops[i], street.stops[j])
            if max(distance - nearest, farthest - distance) > JUNCTION_SPREAD_SHARE * distance:
                continue
            candidates.append(
                Candidate(
                    specification_id="L3_length_between",
                    slots=pair_slots(view, street.street_id, a, b),
                    answer=NumberAnswer(
                        value=float(round(distance)), relative_tolerance=LENGTH_TOLERANCE
                    ),
                    evidence=make_evidence(pair_edges(view, street, i, a, j, b)),
                    # Reversed, the drive from A to B is not possible on Y at all.
                    features=l3_features(hop_count=j - i, depends=True, computation=True, named=3),
                    main_entities=(street.street_id,),
                )
            )
    return candidates


@REGISTRY.register("L3_oneway_exit", L3)
def oneway_exit(view: GraphView, wards: WardView) -> list[Candidate]:
    """At which street(s) does one-way Y end? The last stop must be the end of Y."""
    candidates = []
    for street in one_way_streets(view):
        if not street.stops:
            continue
        last = street.stops[-1]
        if last.last_index != len(street.path):
            continue
        names = names_of(view, set(last.street_ids))
        if not 1 <= len(names) <= SET_MAX:
            continue
        reversed_first = street.reversed_stops[-1] if street.reversed_stops else None
        reversed_names = names_of(view, set(reversed_first.street_ids)) if reversed_first else []
        edges = [street.path[-1][3]] + stop_edges(
            view, last, [street.street_id, *sorted(last.street_ids)]
        )
        candidates.append(
            Candidate(
                specification_id="L3_oneway_exit",
                slots={"oneway_street": view.streets[street.street_id].display_name},
                answer=StreetSetAnswer(street_names=names),
                evidence=make_evidence(edges),
                features=l3_features(
                    hop_count=len(street.path), depends=reversed_names != names, named=1
                ),
                main_entities=(street.street_id,),
            )
        )
    return candidates


@REGISTRY.register("L3_oneway_entry", L3)
def oneway_entry(view: GraphView, wards: WardView) -> list[Candidate]:
    """At which street(s) does one-way Y start? The first stop must be the start of Y.

    The mirror of L3_oneway_exit: the regular streets other than Y at the first stop
    in driving order, where no edge of Y leads into that stop from before.
    """
    candidates = []
    for street in one_way_streets(view):
        if not street.stops:
            continue
        first = street.stops[0]
        if first.first_index != 0:
            continue
        names = names_of(view, set(first.street_ids))
        if not 1 <= len(names) <= SET_MAX:
            continue
        reversed_first = street.reversed_stops[0] if street.reversed_stops else None
        reversed_names = names_of(view, set(reversed_first.street_ids)) if reversed_first else []
        edges = [street.path[0][3]]
        edges += stop_edges(view, first, [street.street_id, *sorted(first.street_ids)])
        candidates.append(
            Candidate(
                specification_id="L3_oneway_entry",
                slots={"oneway_street": view.streets[street.street_id].display_name},
                answer=StreetSetAnswer(street_names=names),
                evidence=make_evidence(edges),
                features=l3_features(
                    hop_count=len(street.path), depends=reversed_names != names, named=1
                ),
                main_entities=(street.street_id,),
            )
        )
    return candidates


def walk_from(
    view: GraphView,
    street_id: str,
    edges: Sequence[Oriented],
    start_nodes: set[int],
    first: Oriented,
) -> list[Oriented]:
    """Follow oriented edges of a street from a first edge, never turning back.

    The walk continues while exactly one edge leaves the current node without going
    straight back, and stops at a branch, at the end, or on a revisited node.
    """
    outgoing: dict[int, list[Oriented]] = {}
    for step in edges:
        outgoing.setdefault(step[0], []).append(step)
    path = [first]
    visited = set(start_nodes) | {first[1]}
    previous, node = first[0], first[1]
    while True:
        onward = [step for step in outgoing.get(node, []) if step[1] != previous]
        if len(onward) != 1 or onward[0][1] in visited:
            return path
        path.append(onward[0])
        visited.add(onward[0][1])
        previous, node = node, onward[0][1]


def two_way_walks(
    view: GraphView, street_id: str, start_nodes: set[int], reverse: bool
) -> list[tuple[list[Oriented], list[Stop]]]:
    """Return every walk out of a junction along a street, with its stops after the junction."""
    edges = oriented_edges(view, street_id, reverse)
    start_key = junction_key(view, next(iter(start_nodes)))
    walks = []
    for step in edges:
        if step[0] in start_nodes and step[1] not in start_nodes:
            path = walk_from(view, street_id, edges, start_nodes, step)
            stops = [s for s in stops_on_path(view, street_id, path) if s.junction_key != start_key]
            walks.append((path, stops))
    return walks


def stop_after(
    view: GraphView, street_id: str, start_nodes: set[int], b_id: str, reverse: bool
) -> tuple[str, list[Oriented], list[Stop]] | None:
    """Walk from a junction towards B (the first stop); return the single street after B."""
    for path, stops in two_way_walks(view, street_id, start_nodes, reverse):
        if len(stops) >= 2 and stops[0].street_ids == frozenset({b_id}):
            answer = single_name(view, stops[1])
            if answer is not None:
                return answer, path, stops
    return None


@REGISTRY.register("L3_next_on_twoway", L3)
def next_on_twoway(view: GraphView, wards: WardView) -> list[Candidate]:
    """On two-way Y, from the junction with A towards the next one (with B), what follows B?

    A and B are consecutive stops; B is the only street at its stop and nameable,
    meeting Y at a clean intersection. This is the control for direction dependence:
    the answer is recomputed with Y's edges reversed, and a candidate is kept only if
    the recomputation gives the same answer. On divided roads the carriageway walk can
    break where the carriageways split, so some candidates cannot be confirmed and are
    dropped. A slot combination reached by two carriageways is kept once.
    """
    candidates = []
    seen: set[tuple[str, str, str]] = set()
    for street_id in nameable_street_ids(view):
        if view.direction(street_id) not in TWO_WAY_STATUSES:
            continue
        for a_id in sorted(view.regular_neighbours(street_id)):
            start = view.clean_intersection(street_id, a_id) if is_nameable(view, a_id) else None
            if start is None:
                continue
            for path, stops in two_way_walks(view, street_id, start, reverse=False):
                if len(stops) < 2 or len(stops[0].street_ids) != 1:
                    continue
                (b_id,) = stops[0].street_ids
                if not is_nameable(view, b_id) or view.clean_intersection(street_id, b_id) is None:
                    continue
                answer = single_name(view, stops[1])
                if answer is None:
                    continue
                reversed_result = stop_after(view, street_id, start, b_id, reverse=True)
                reversed_answer = reversed_result[0] if reversed_result else None
                if reversed_answer != answer or (street_id, a_id, b_id) in seen:
                    continue
                seen.add((street_id, a_id, b_id))
                edges = [step[3] for step in path[: stops[1].last_index]]
                edges += stop_edges(view, stops[0], [street_id, b_id])
                edges += stop_edges(view, stops[1], [street_id, *sorted(stops[1].street_ids)])
                candidates.append(
                    Candidate(
                        specification_id="L3_next_on_twoway",
                        slots={
                            "street": view.streets[street_id].display_name,
                            "street_a": view.streets[a_id].display_name,
                            "street_b": view.streets[b_id].display_name,
                        },
                        answer=StreetNameAnswer(street_name=answer),
                        evidence=make_evidence(edges),
                        features=l3_features(
                            hop_count=stops[1].last_index,
                            depends=reversed_answer != answer,
                            named=3,
                        ),
                        main_entities=(street_id,),
                    )
                )
    return candidates


# ---------------------------------------------------------------- turns


def heading(points: Sequence[tuple[float, float]], at_end: bool) -> float:
    """Return the heading (radians, counter-clockwise from east) at either end of a polyline."""
    first, second = (points[-2], points[-1]) if at_end else (points[0], points[1])
    x1, y1 = to_metres(first, first)
    x2, y2 = to_metres(second, first)
    return math.atan2(y2 - y1, x2 - x1)


def turn_angle_degrees(view: GraphView, in_edge: EdgeRef, out_edge: EdgeRef) -> float:
    """Return the signed turn angle in degrees, counter-clockwise positive (left > 0)."""
    before = heading(edge_polyline(view.graph, in_edge), at_end=True)
    after = heading(edge_polyline(view.graph, out_edge), at_end=False)
    angle = math.degrees(after - before)
    while angle <= -180.0:
        angle += 360.0
    while angle > 180.0:
        angle -= 360.0
    return angle


def turn_word(angle: float) -> str | None:
    """Return "left" or "right" for a clear turn angle, None otherwise."""
    if LEFT_TURN[0] <= angle <= LEFT_TURN[1]:
        return "left"
    if RIGHT_TURN[0] <= angle <= RIGHT_TURN[1]:
        return "right"
    return None


def junction_path(
    view: GraphView, in_edge: EdgeRef, out_edge: EdgeRef, nodes: set[int], rules: TurnRules
) -> list[EdgeRef] | None:
    """Return the shortest path from an in-edge to an out-edge that stays inside a junction.

    The path obeys the given turn rules; the edges between are internal (both ends in
    the junction). None if there is no such path.
    """
    start = rules.step(frozenset(), in_edge)
    if start is None:
        return None
    counter = itertools.count()
    queue: list[tuple[float, int, EdgeRef, frozenset[int], tuple[EdgeRef, ...]]] = [
        (0.0, next(counter), in_edge, start, (in_edge,))
    ]
    settled: set[tuple[EdgeRef, frozenset[int]]] = set()
    while queue:
        length, _, edge, active, path = heapq.heappop(queue)
        if (edge, active) in settled or len(path) > MAX_INTERNAL_STEPS:
            continue
        settled.add((edge, active))
        node = edge.target_node_id
        for _, target, key in view.graph.out_edges(node, keys=True):
            following = EdgeRef(source_node_id=node, target_node_id=target, key=key)
            if following != out_edge and target not in nodes:
                continue
            stepped = rules.step(active, following)
            if stepped is None:
                continue
            if following == out_edge:
                return [*path, following]
            heapq.heappush(
                queue,
                (
                    length + view.edge_length_m(following),
                    next(counter),
                    following,
                    stepped,
                    (*path, following),
                ),
            )
    return None


def blocking_restrictions(view: GraphView, path: Sequence[EdgeRef]) -> list[tuple[int, str]]:
    """Return (relation id, kind) of the unconditional restrictions that forbid part of a path."""
    found = []
    for mapped in view.mapped_restrictions:
        if not mapped.restriction.is_unconditional:
            continue
        for sequence in mapped.forbidden_sequences:
            size = len(sequence)
            if any(tuple(path[i : i + size]) == sequence for i in range(len(path) - size + 1)):
                found.append((mapped.restriction.relation_id, mapped.restriction.kind))
                break
    return found


@dataclass(frozen=True)
class TurnCase:
    """One turn from street X into street Y at a clean intersection, with its outcome.

    ``status`` is "candidate" or the reason the case is not used.
    """

    junction_id: str
    from_id: str
    approach_id: str
    to_id: str
    turn: str
    in_edge: EdgeRef
    out_edge: EdgeRef
    allowed: bool
    path: tuple[EdgeRef, ...]
    blocking: tuple[tuple[int, str], ...]
    status: str


def approach_street(
    view: GraphView, from_id: str, in_edge: EdgeRef, junction_nodes: set[int]
) -> str | None:
    """Return the single nameable street at the previous stop of X before an in-edge, if any."""
    edges = oriented_edges(view, from_id, reverse=True)
    first = next(step for step in edges if step[3] == in_edge)
    path = walk_from(view, from_id, edges, junction_nodes, first)
    start_key = junction_key(view, next(iter(junction_nodes)))
    stops = [s for s in stops_on_path(view, from_id, path) if s.junction_key != start_key]
    if not stops or len(stops[0].street_ids) != 1:
        return None
    (approach_id,) = stops[0].street_ids
    return approach_id if is_nameable(view, approach_id) else None


def turn_cases(view: GraphView) -> list[TurnCase]:
    """Return every left or right turn between two nameable streets at a clean intersection.

    For each in-edge of X entering the junction (with a nameable approach street) and
    each turn word, the out-edge of Y on that side must be unique. The answer comes
    from routing inside the junction: allowed if a legal path exists under the
    unconditional car rules; forbidden if a path exists only without turn rules.
    """
    no_rules = TurnRules([])
    cases = []
    for from_id in nameable_street_ids(view):
        for to_id in sorted(view.regular_neighbours(from_id)):
            if to_id == from_id or not is_nameable(view, to_id):
                continue
            nodes = view.clean_intersection(from_id, to_id)
            if nodes is None:
                continue
            junction_id = view.meeting_junctions(from_id, to_id)[0].junction_id
            ins = [
                e
                for e in view.streets[from_id].edges
                if e.target_node_id in nodes and e.source_node_id not in nodes
            ]
            outs = [
                e
                for e in view.streets[to_id].edges
                if e.source_node_id in nodes and e.target_node_id not in nodes
            ]
            for in_edge in sorted(ins, key=lambda e: (e.source_node_id, e.target_node_id, e.key)):
                approach_id = approach_street(view, from_id, in_edge, nodes)
                if approach_id is None or approach_id == to_id:
                    continue
                by_word: dict[str, list[EdgeRef]] = {}
                for out_edge in outs:
                    word = turn_word(turn_angle_degrees(view, in_edge, out_edge))
                    if word is not None:
                        by_word.setdefault(word, []).append(out_edge)
                for word, out_edges in sorted(by_word.items()):
                    if len(out_edges) != 1:
                        continue
                    out_edge = out_edges[0]
                    legal = junction_path(view, in_edge, out_edge, nodes, view.always_rules)
                    free = junction_path(view, in_edge, out_edge, nodes, no_rules)
                    path = legal or free
                    blocking: tuple[tuple[int, str], ...] = ()
                    if free is None:
                        status = "impossible without rules"
                    elif view.timed_rules.route_violates(free) or (
                        legal is not None and view.timed_rules.route_violates(legal)
                    ):
                        status = "time-conditional restriction"
                    elif legal is not None:
                        status = "candidate"
                    else:
                        blocking = tuple(blocking_restrictions(view, free))
                        kinds = {kind for _, kind in blocking}
                        if kinds == {RESTRICTION_KIND_OF_TURN[word]}:
                            status = "candidate"
                        else:
                            status = f"restriction kind {sorted(kinds)} disagrees with {word}"
                    cases.append(
                        TurnCase(
                            junction_id=junction_id,
                            from_id=from_id,
                            approach_id=approach_id,
                            to_id=to_id,
                            turn=word,
                            in_edge=in_edge,
                            out_edge=out_edge,
                            allowed=legal is not None,
                            path=tuple(path or (in_edge, out_edge)),
                            blocking=blocking,
                            status=status,
                        )
                    )
    return cases


@REGISTRY.register("L3_turn_allowed", L3)
def turn_allowed(view: GraphView, wards: WardView) -> list[Candidate]:
    """May a car arriving on X from the approach street turn left/right into Y? Strata: yes, no."""
    candidates = []
    for case in turn_cases(view):
        if case.status != "candidate":
            continue
        labels = view.edge_labels[case.to_id]
        candidates.append(
            Candidate(
                specification_id="L3_turn_allowed",
                slots={
                    "from_street": view.streets[case.from_id].display_name,
                    "approach_street": view.streets[case.approach_id].display_name,
                    "to_street": view.streets[case.to_id].display_name,
                    "turn": TURN_WORDS[case.turn],
                },
                answer=BooleanAnswer(value=case.allowed),
                evidence=make_evidence(list(case.path)),
                features=QuestionFeatures(
                    hop_count=len(case.path),
                    requires_computation=False,
                    # Reversing Y matters when its out-edge is one-way: the turn would
                    # then lead against the direction of Y.
                    depends_on_edge_direction=labels[case.out_edge] is not EdgeDirection.TWO_WAY,
                    uses_turn_restrictions=True,
                    named_entity_count=3,
                ),
                main_entities=(case.junction_id,),
                stratum="yes" if case.allowed else "no",
            )
        )
    return candidates
