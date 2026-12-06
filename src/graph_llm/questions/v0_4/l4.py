"""The nine L4 specifications of benchmark v0.4: shortest legal routes for a car.

Definitions (docs/question_set_v0_4_design.md, Section 9; capacity note
docs/notes/question_capacity_L3_L4.md):

- Endpoints are clean intersections of two nameable streets. The order in which the two
  streets of a junction are named comes from a seeded coin.
- Endpoint pairs: a seeded sample of ``PAIR_SAMPLE`` ordered pairs (all pairs when there
  are fewer), drawn once per graph view and shared by all L4 specifications.
- A route is legal when it follows edge directions and breaks no unconditional car turn
  restriction (``routes.shortest_route``). The shortest legal route passes the filter if
  it is 400 to 3,000 m long, has 2 to 8 streets with no street named twice, does not pass
  a time-conditional restriction, and no other legal route within 1 m of its length has
  a different street sequence (``route_filter``).
- Features: ``answer_changes_without_turn_rules`` compares the legal route with the
  shortest directed route without turn rules (length differs by more than 1 m, or the
  street sequence differs); ``answer_changes_without_directions`` compares that directed
  route with the shortest undirected path (shorter by more than 1 m). The two effects are
  measured separately. ``uses_turn_restrictions`` equals the first.
- An endpoint pair (in either order) is the main entity; the build enforces that a pair
  is used once across L4.
- Lengths are rounded to whole metres in gold answers.
"""

from __future__ import annotations

import random
from collections.abc import Sequence
from dataclasses import dataclass
from typing import cast

import networkx as nx

from graph_llm.graph.types import RoadGraph
from graph_llm.graph.ward_layer import WardView
from graph_llm.questions.graph_view import GraphView
from graph_llm.questions.routes import (
    route_street_sequence,
    shortest_length_following_sequence,
    shortest_route,
)
from graph_llm.questions.turns import TurnRules, shortest_route_with_turns
from graph_llm.questions.v0_4.candidates import (
    REGISTRY,
    Candidate,
    is_nameable,
    make_evidence,
    nameable_street_ids,
    stable_random,
)
from graph_llm.questions.v0_4.l2 import ordered_pair
from graph_llm.questions.wording import SlotValue
from graph_llm.schemas.question import (
    BooleanAnswer,
    ChoiceAnswer,
    EdgeRef,
    NumberAnswer,
    QuestionFeatures,
    QuestionType,
    RouteAnswer,
    StreetNameAnswer,
)

L4 = QuestionType.L4_ROUTE
PAIR_SAMPLE = 2000
MIN_LENGTH_M, MAX_LENGTH_M = 400.0, 3000.0
MIN_STREETS, MAX_STREETS = 2, 8
SHORT_SEQUENCE_MAX = 5
TIE_TOLERANCE_M = 1.0
LENGTH_TOLERANCE = 0.10
SHORTER_GAP = 1.20
RETURN_LONGER, RETURN_NOT_LONGER = 1.20, 1.05
DISTANCES_M = (500, 1000, 1500, 2000, 3000, 4000)
DISTANCE_MARGIN = 0.20
NO_RULES = TurnRules([])


@dataclass(frozen=True)
class Endpoint:
    """A junction named by two nameable streets, in the order they are named."""

    junction_id: str
    first_id: str
    second_id: str
    nodes: frozenset[int]


@dataclass(frozen=True)
class Route:
    """A route: its edges, length and street sequence (display names)."""

    edges: tuple[EdgeRef, ...]
    length_m: float
    sequence: tuple[str, ...]

    @property
    def nodes(self) -> list[int]:
        """Return the node path."""
        if not self.edges:
            return []
        return [self.edges[0].source_node_id] + [edge.target_node_id for edge in self.edges]


@dataclass(frozen=True)
class RoutePair:
    """An ordered endpoint pair whose shortest legal route passes the filter."""

    start: Endpoint
    end: Endpoint
    route: Route
    turns_matter: bool
    directions_matter: bool
    back: Route | None
    alternative: Route | None
    negative: Route | None

    @property
    def key(self) -> str:
        """Return the main entity of the pair, the same in either order."""
        return "L4|" + "|".join(sorted((self.start.junction_id, self.end.junction_id)))


def endpoints(view: GraphView) -> list[Endpoint]:
    """Return every clean intersection of two nameable streets, ordered by junction id."""
    result = []
    for first_id in nameable_street_ids(view):
        for second_id in sorted(view.regular_neighbours(first_id)):
            if second_id <= first_id or not is_nameable(view, second_id):
                continue
            nodes = view.clean_intersection(first_id, second_id)
            if nodes is None:
                continue
            junction_id = view.meeting_junctions(first_id, second_id)[0].junction_id
            a_id, b_id = ordered_pair("L4_endpoint", first_id, second_id)
            result.append(Endpoint(junction_id, a_id, b_id, frozenset(nodes)))
    return sorted(result, key=lambda e: (e.junction_id, e.first_id, e.second_id))


def as_route(view: GraphView, edges: Sequence[EdgeRef], length_m: float) -> Route | None:
    """Return a route with its street sequence, or None if the sequence is not defined."""
    sequence = route_street_sequence(view, list(edges))
    if sequence is None:
        return None
    return Route(tuple(edges), length_m, tuple(sequence))


def stages_of(view: GraphView, sequence: Sequence[str]) -> list[set[str]]:
    """Return, for each street name, the regular street ids it can stand for."""
    return [
        {
            s
            for s, street in view.streets.items()
            if street.display_name == name and view.is_regular_street(s)
        }
        for name in sequence
    ]


def dijkstra(
    graph: nx.Graph[int] | nx.MultiDiGraph[int], sources: set[int]
) -> tuple[dict[int, float], dict[int, list[int]]]:
    """Return shortest distances and node paths by edge length from a set of sources."""
    distances: dict[int, float]
    paths: dict[int, list[int]]
    distances, paths = nx.multi_source_dijkstra(graph, sources, weight="length")  # type: ignore[assignment]
    return distances, paths


def has_tie(view: GraphView, sources: set[int], targets: set[int], route: Route) -> bool:
    """Return True if another legal route within 1 m has a different street sequence.

    Every edge off the route whose node-based slack is at most 1 m (turn rules
    ignored) gives an alternative through it; the alternative counts if it obeys the
    unconditional rules and its sequence differs.
    """
    graph = view.graph
    dist_s, path_s = dijkstra(graph, sources)
    dist_t, path_t = dijkstra(graph.reverse(copy=False), targets)
    on_route = set(route.edges)
    for u, v, k, data in graph.edges(keys=True, data=True):
        edge = EdgeRef(source_node_id=u, target_node_id=v, key=k)
        if edge in on_route or u not in dist_s or v not in dist_t:
            continue
        if dist_s[u] + float(data["length"]) + dist_t[v] > route.length_m + TIE_TOLERANCE_M:
            continue
        first = node_path_edges(view, path_s[u])
        second = node_path_edges(view, list(reversed(path_t[v])))
        if first is None or second is None:
            continue
        alternative = [*first, edge, *second]
        if view.always_rules.route_violates(alternative):
            continue
        sequence = route_street_sequence(view, alternative)
        if sequence is not None and tuple(sequence) != route.sequence:
            return True
    return False


def node_path_edges(
    view: GraphView, nodes: Sequence[int], undirected: bool = False
) -> list[EdgeRef] | None:
    """Return the shortest edges along a node path; with ``undirected``, either direction."""
    edges = []
    for u, v in zip(nodes, nodes[1:], strict=False):
        if view.graph.has_edge(u, v):
            edges.append(view.shortest_edge(u, v))
        elif undirected and view.graph.has_edge(v, u):
            edges.append(view.shortest_edge(v, u))
        else:
            return None
    return edges


def route_filter(view: GraphView, sources: set[int], targets: set[int]) -> Route | None:
    """Return the shortest legal route if it passes the filter of the module docstring."""
    found = shortest_route(view, sources, targets)
    if found is None or view.timed_rules.route_violates(found.edges):
        return None
    route = as_route(view, found.edges, found.length_m)
    if route is None:
        return None
    if not MIN_STREETS <= len(route.sequence) <= MAX_STREETS:
        return None
    if len(set(route.sequence)) != len(route.sequence):
        return None
    if not MIN_LENGTH_M <= route.length_m <= MAX_LENGTH_M:
        return None
    if has_tie(view, sources, targets, route):
        return None
    return route


def negative_sequence(
    view: GraphView, sources: set[int], targets: set[int], route: Route
) -> Route | None:
    """Return the shortest rule-ignoring route if no legal route can follow its street sequence.

    Rules ignored: edge directions and turn restrictions (undirected shortest path). The
    sequence must have 2 to 5 streets and differ from the legal route's sequence.
    """
    undirected = view.graph.to_undirected(as_view=True)
    lengths, paths = dijkstra(undirected, sources)
    reachable = [t for t in targets if t in lengths]
    if not reachable:
        return None
    target = min(reachable, key=lambda t: lengths[t])
    edges = node_path_edges(view, paths[target], undirected=True)
    if edges is None:
        return None
    candidate = as_route(view, edges, float(lengths[target]))
    if candidate is None or candidate.sequence == route.sequence:
        return None
    if not MIN_STREETS <= len(candidate.sequence) <= SHORT_SEQUENCE_MAX:
        return None
    if len(set(candidate.sequence)) != len(candidate.sequence):
        return None
    stages = stages_of(view, candidate.sequence)
    if shortest_length_following_sequence(view, sources, targets, stages, True) is not None:
        return None
    if shortest_length_following_sequence(view, sources, targets, stages, False) is None:
        return None
    return candidate


def alternative_route(
    view: GraphView, sources: set[int], targets: set[int], route: Route
) -> Route | None:
    """Return the shortest legal route that avoids every edge of the best route's first street."""
    first_ids = {s for s in view.streets if view.streets[s].display_name == route.sequence[0]}
    removed = [
        (e.source_node_id, e.target_node_id, e.key)
        for s in first_ids
        for e in view.streets[s].edges
    ]
    restricted = cast(RoadGraph, nx.restricted_view(view.graph, [], removed))
    found = shortest_route_with_turns(restricted, sources, targets, view.always_rules)
    if found is None or view.timed_rules.route_violates(found.edges):
        return None
    alternative = as_route(view, found.edges, found.length_m)
    if alternative is None or alternative.sequence == route.sequence:
        return None
    if len(set(alternative.sequence)) != len(alternative.sequence):
        return None
    return alternative


def route_pair(view: GraphView, start: Endpoint, end: Endpoint) -> RoutePair | None:
    """Return the routes of an ordered endpoint pair, if its shortest legal route passes."""
    sources, targets = set(start.nodes), set(end.nodes)
    route = route_filter(view, sources, targets)
    if route is None:
        return None
    free = shortest_route_with_turns(view.graph, sources, targets, NO_RULES)
    assert free is not None
    free_route = as_route(view, free.edges, free.length_m)
    turns_matter = free.length_m < route.length_m - TIE_TOLERANCE_M or (
        free_route is None or free_route.sequence != route.sequence
    )
    undirected = view.graph.to_undirected(as_view=True)
    lengths, _ = dijkstra(undirected, sources)
    undirected_m = min(float(lengths[t]) for t in targets if t in lengths)
    return RoutePair(
        start=start,
        end=end,
        route=route,
        turns_matter=turns_matter,
        directions_matter=undirected_m < free.length_m - TIE_TOLERANCE_M,
        back=route_filter(view, targets, sources),
        alternative=alternative_route(view, sources, targets, route),
        negative=negative_sequence(view, sources, targets, route),
    )


_PAIR_CACHE: dict[int, tuple[GraphView, list[RoutePair]]] = {}


def route_pairs(view: GraphView) -> list[RoutePair]:
    """Return the route pairs of a graph view, computed once per view object."""
    cached = _PAIR_CACHE.get(id(view))
    if cached is not None and cached[0] is view:
        return cached[1]
    points = endpoints(view)
    ordered = [
        (i, j)
        for i in range(len(points))
        for j in range(len(points))
        if i != j and not points[i].nodes & points[j].nodes
    ]
    rng: random.Random = stable_random("L4_pairs")
    chosen = sorted(rng.sample(ordered, min(PAIR_SAMPLE, len(ordered))))
    pairs = [p for i, j in chosen if (p := route_pair(view, points[i], points[j])) is not None]
    _PAIR_CACHE[id(view)] = (view, pairs)
    return pairs


def joins_endpoints(view: GraphView, pair: RoutePair, route: Route) -> bool:
    """Return True if a route starts on a start street and ends on an end street.

    A street sequence shown in a question must read as a route between the two named
    junctions: its first street is one of the two start streets and its last street
    one of the two end streets.
    """
    start_names = {
        view.streets[s].display_name for s in (pair.start.first_id, pair.start.second_id)
    }
    end_names = {view.streets[s].display_name for s in (pair.end.first_id, pair.end.second_id)}
    return route.sequence[0] in start_names and route.sequence[-1] in end_names


def base_slots(view: GraphView, pair: RoutePair) -> dict[str, SlotValue]:
    """Return the four endpoint street slots of a pair."""
    return {
        "start_a": view.streets[pair.start.first_id].display_name,
        "start_b": view.streets[pair.start.second_id].display_name,
        "end_a": view.streets[pair.end.first_id].display_name,
        "end_b": view.streets[pair.end.second_id].display_name,
    }


def hidden_slots(pair: RoutePair) -> dict[str, str]:
    """Return the node ids of the start and end junctions, for the route scorer."""
    return {
        "start_node_ids": ",".join(str(n) for n in sorted(pair.start.nodes)),
        "end_node_ids": ",".join(str(n) for n in sorted(pair.end.nodes)),
    }


def l4_features(pair: RoutePair, edges: Sequence[EdgeRef], named: int) -> QuestionFeatures:
    """Return the features of an L4 question about a pair."""
    return QuestionFeatures(
        hop_count=len(edges),
        requires_computation=True,
        depends_on_edge_direction=pair.directions_matter,
        uses_turn_restrictions=pair.turns_matter,
        named_entity_count=named,
        answer_changes_without_turn_rules=pair.turns_matter,
        answer_changes_without_directions=pair.directions_matter,
    )


def street_band(count: int) -> str:
    """Return the band of a street count: 2-3, 4-5 or 6-8."""
    return "2-3" if count <= 3 else "4-5" if count <= 5 else "6-8"


def candidate(
    view: GraphView,
    specification_id: str,
    pair: RoutePair,
    answer: object,
    edges: Sequence[EdgeRef],
    extra_slots: dict[str, SlotValue] | None = None,
    stratum: str = "",
    named: int = 4,
) -> Candidate:
    """Return a candidate about a pair, with the endpoint slots and the hidden node ids."""
    slots = base_slots(view, pair) | (extra_slots or {})
    return Candidate(
        specification_id=specification_id,
        slots=slots,
        answer=answer,  # type: ignore[arg-type]
        evidence=make_evidence(list(edges)),
        features=l4_features(pair, edges, named),
        main_entities=(pair.key,),
        stratum=stratum,
        hidden_slots=hidden_slots(pair),
    )


def route_answer(route: Route) -> RouteAnswer:
    """Return the gold route answer: street sequence, whole metres and node path."""
    return RouteAnswer(
        street_names=list(route.sequence),
        length_m=float(round(route.length_m)),
        node_path=route.nodes,
    )


@REGISTRY.register("L4_route_and_length", L4)
def route_and_length(view: GraphView, wards: WardView) -> list[Candidate]:
    """Streets of the shortest legal route, in order, and its length.

    Strata: turn_rules (the answer changes without turn restrictions) and otherwise the
    street-count band 2-3, 4-5, 6-8.
    """
    return [
        candidate(
            view,
            "L4_route_and_length",
            pair,
            route_answer(pair.route),
            pair.route.edges,
            stratum="turn_rules" if pair.turns_matter else street_band(len(pair.route.sequence)),
        )
        for pair in route_pairs(view)
    ]


@REGISTRY.register("L4_route_length", L4)
def route_length(view: GraphView, wards: WardView) -> list[Candidate]:
    """Length of the shortest legal route, whole metres, within 10%. Strata: street-count band."""
    return [
        candidate(
            view,
            "L4_route_length",
            pair,
            NumberAnswer(
                value=float(round(pair.route.length_m)), relative_tolerance=LENGTH_TOLERANCE
            ),
            pair.route.edges,
            stratum=street_band(len(pair.route.sequence)),
        )
        for pair in route_pairs(view)
    ]


@REGISTRY.register("L4_first_turn", L4)
def first_turn(view: GraphView, wards: WardView) -> list[Candidate]:
    """The first street the route turns into: the second street of the sequence.

    Valid only if the route starts on one of the two start streets.
    """
    result = []
    for pair in route_pairs(view):
        start_names = {
            view.streets[s].display_name for s in (pair.start.first_id, pair.start.second_id)
        }
        if pair.route.sequence[0] not in start_names:
            continue
        result.append(
            candidate(
                view,
                "L4_first_turn",
                pair,
                StreetNameAnswer(street_name=pair.route.sequence[1]),
                pair.route.edges,
            )
        )
    return result


@REGISTRY.register("L4_street_count", L4)
def street_count(view: GraphView, wards: WardView) -> list[Candidate]:
    """Number of streets on the shortest legal route, exact. Strata: the count (2 to 8)."""
    return [
        candidate(
            view,
            "L4_street_count",
            pair,
            NumberAnswer(value=float(len(pair.route.sequence))),
            pair.route.edges,
            stratum=str(len(pair.route.sequence)),
        )
        for pair in route_pairs(view)
    ]


@REGISTRY.register("L4_is_legal", L4)
def is_legal(view: GraphView, wards: WardView) -> list[Candidate]:
    """Is the given street sequence from A to B legal for a car? Sequences of 2 to 5 streets.

    Yes: the sequence of the shortest legal route. No: the sequence of the shortest
    route that ignores directions and turn rules, which no legal route can follow
    (checked with the scorer's sequence-following function). Every shown sequence
    starts on a start street and ends on an end street (``joins_endpoints``).
    Strata: yes, no.
    """
    result = []
    for pair in route_pairs(view):
        if len(pair.route.sequence) <= SHORT_SEQUENCE_MAX and joins_endpoints(
            view, pair, pair.route
        ):
            result.append(
                candidate(
                    view,
                    "L4_is_legal",
                    pair,
                    BooleanAnswer(value=True),
                    pair.route.edges,
                    {"route": list(pair.route.sequence)},
                    "yes",
                    4 + len(pair.route.sequence),
                )
            )
        if pair.negative is not None and joins_endpoints(view, pair, pair.negative):
            result.append(
                candidate(
                    view,
                    "L4_is_legal",
                    pair,
                    BooleanAnswer(value=False),
                    pair.negative.edges,
                    {"route": list(pair.negative.sequence)},
                    "no",
                    4 + len(pair.negative.sequence),
                )
            )
    return result


@REGISTRY.register("L4_which_is_shorter", L4)
def which_is_shorter(view: GraphView, wards: WardView) -> list[Candidate]:
    """Which of two legal street sequences from A to B is shorter, (a) or (b)?

    The alternative is the shortest legal route avoiding the best route's first street;
    both have 2 to 5 streets, start on a start street and end on an end street; the
    gap is at least 20%. Both orders are candidates.
    Strata: a, b (the label of the shorter one).
    """
    result = []
    for pair in route_pairs(view):
        best, other = pair.route, pair.alternative
        if other is None or other.length_m < SHORTER_GAP * best.length_m:
            continue
        if len(best.sequence) > SHORT_SEQUENCE_MAX or len(other.sequence) > SHORT_SEQUENCE_MAX:
            continue
        if not (joins_endpoints(view, pair, best) and joins_endpoints(view, pair, other)):
            continue
        for label, (route_a, route_b) in (("a", (best, other)), ("b", (other, best))):
            result.append(
                candidate(
                    view,
                    "L4_which_is_shorter",
                    pair,
                    ChoiceAnswer(label=label, labels=["a", "b"]),
                    best.edges + other.edges,
                    {"route_a": list(route_a.sequence), "route_b": list(route_b.sequence)},
                    label,
                    4 + len(best.sequence) + len(other.sequence),
                )
            )
    return result


@REGISTRY.register("L4_return_longer", L4)
def return_longer(view: GraphView, wards: WardView) -> list[Candidate]:
    """Is the shortest legal route back from B to A at least 20% longer? Strata: yes, no.

    Both directions pass the filter; yes at return / outward >= 1.2, no at <= 1.05.
    """
    result = []
    for pair in route_pairs(view):
        if pair.back is None:
            continue
        ratio = pair.back.length_m / pair.route.length_m
        if RETURN_NOT_LONGER < ratio < RETURN_LONGER:
            continue
        longer = ratio >= RETURN_LONGER
        result.append(
            candidate(
                view,
                "L4_return_longer",
                pair,
                BooleanAnswer(value=longer),
                pair.route.edges + pair.back.edges,
                stratum="yes" if longer else "no",
            )
        )
    return result


@REGISTRY.register("L4_within_distance", L4)
def within_distance(view: GraphView, wards: WardView) -> list[Candidate]:
    """Is there a legal route from A to B of at most D metres? D at least 20% from the length."""
    result = []
    for pair in route_pairs(view):
        for distance in DISTANCES_M:
            if abs(pair.route.length_m - distance) < DISTANCE_MARGIN * pair.route.length_m:
                continue
            within = pair.route.length_m <= distance
            result.append(
                candidate(
                    view,
                    "L4_within_distance",
                    pair,
                    BooleanAnswer(value=within),
                    pair.route.edges,
                    {"distance_m": str(distance)},
                    "yes" if within else "no",
                )
            )
    return result


@REGISTRY.register("L4_route_uses_street", L4)
def route_uses_street(view: GraphView, wards: WardView) -> list[Candidate]:
    """Does the shortest legal route use street S? Strata: yes, no.

    Yes: a nameable street on the route that is none of the four endpoint streets. No: a
    nameable street that meets a street of the route, is not on it, and is none of the
    endpoint streets. One yes and one no per pair, chosen by a seeded generator.
    """
    result = []
    for pair in route_pairs(view):
        endpoint_ids = {
            pair.start.first_id,
            pair.start.second_id,
            pair.end.first_id,
            pair.end.second_id,
        }
        endpoint_names = {view.streets[s].display_name for s in endpoint_ids}
        on_route = set(pair.route.sequence)
        route_ids = {s for s in view.streets if view.streets[s].display_name in on_route}
        yes_ids = sorted(
            s
            for s in route_ids
            if is_nameable(view, s) and view.streets[s].display_name not in endpoint_names
        )
        no_ids = sorted(
            {
                other
                for s in route_ids
                for other in view.regular_neighbours(s)
                if is_nameable(view, other)
                and view.streets[other].display_name not in on_route | endpoint_names
            }
        )
        rng = stable_random("L4_route_uses_street", pair.start.junction_id, pair.end.junction_id)
        for answer, pool in ((True, yes_ids), (False, no_ids)):
            if not pool:
                continue
            street_id = rng.choice(pool)
            result.append(
                candidate(
                    view,
                    "L4_route_uses_street",
                    pair,
                    BooleanAnswer(value=answer),
                    pair.route.edges,
                    {"street": view.streets[street_id].display_name},
                    "yes" if answer else "no",
                    5,
                )
            )
    return result
