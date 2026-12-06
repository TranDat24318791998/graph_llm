"""Benchmark v0.4: the nine L4 specifications on the hand-built map of tests/v0_4_l4_map.py.

Endpoints by node: 1 Lê Lợi x Pasteur, 2 Lê Lợi x Đồng Khởi, 3 Lê Lợi x Hai Bà Trưng,
7 Lê Lợi x Tôn Đức Thắng, 4 Nguyễn Du x Pasteur, 5 Nguyễn Du x Đồng Khởi,
6 Nguyễn Du x Hai Bà Trưng, 8 Nguyễn Du x Tôn Đức Thắng.
"""

import pytest

from graph_llm.evaluation.scoring import score_answer
from graph_llm.graph.ward_layer import WardView
from graph_llm.questions.graph_view import GraphView
from graph_llm.questions.v0_4.candidates import REGISTRY, Candidate
from graph_llm.questions.v0_4.l4 import RoutePair, route_pairs
from graph_llm.representations.linker import StreetLinker
from graph_llm.schemas.question import (
    BooleanAnswer,
    ChoiceAnswer,
    Evidence,
    NumberAnswer,
    Question,
    QuestionType,
    RouteAnswer,
    StreetNameAnswer,
)
from v0_4_l4_map import build_l4_map

World = tuple[GraphView, WardView]


@pytest.fixture(scope="module")
def world() -> World:
    return build_l4_map()


def pair(world: World, start: int, end: int) -> RoutePair:
    view, _ = world
    found = [
        p
        for p in route_pairs(view)
        if p.start.nodes == frozenset({start}) and p.end.nodes == frozenset({end})
    ]
    assert len(found) == 1, (start, end)
    return found[0]


def for_pair(world: World, specification_id: str, start: int, end: int) -> list[Candidate]:
    view, wards = world
    key = pair(world, start, end).key
    return [
        c
        for c in REGISTRY.get(specification_id).enumerate(view, wards)
        if c.main_entities == (key,)
        and c.hidden_slots["start_node_ids"] == str(start)
        and c.hidden_slots["end_node_ids"] == str(end)
    ]


def test_turn_restriction_changes_the_route(world: World) -> None:
    found = pair(world, 1, 5)
    assert found.route.sequence == ("Pasteur", "Nguyễn Du")
    assert found.route.length_m == pytest.approx(1436.0)
    assert found.turns_matter
    assert not found.directions_matter


def test_one_way_street_changes_the_route(world: World) -> None:
    found = pair(world, 6, 4)
    assert found.route.sequence == ("Hai Bà Trưng", "Lê Lợi", "Pasteur")
    assert found.route.length_m == pytest.approx(2644.0)
    assert found.directions_matter
    assert not found.turns_matter


def test_route_and_length(world: World) -> None:
    (candidate,) = for_pair(world, "L4_route_and_length", 1, 5)
    assert isinstance(candidate.answer, RouteAnswer)
    assert candidate.answer.street_names == ["Pasteur", "Nguyễn Du"]
    assert candidate.answer.length_m == 1436.0
    assert candidate.stratum == "turn_rules"
    assert candidate.features.uses_turn_restrictions
    assert candidate.features.answer_changes_without_turn_rules
    assert candidate.features.answer_changes_without_directions is False
    # The existing route scorer accepts the gold route through the hidden node-id slots.
    view, _ = world
    question = Question(
        question_id="q",
        benchmark_version="test",
        question_type=QuestionType.L4_ROUTE,
        template_id="L4_route_and_length",
        template_text="t",
        text="t",
        slots=candidate.stored_slots(),
        answer=candidate.answer,
        evidence=Evidence(),
        features=candidate.features,
    )
    correct, _, _ = score_answer(view, StreetLinker.from_view(view), question, candidate.answer)
    assert correct


def test_route_length(world: World) -> None:
    (candidate,) = for_pair(world, "L4_route_length", 6, 4)
    assert candidate.answer == NumberAnswer(value=2644.0, relative_tolerance=0.1)
    assert candidate.stratum == "2-3"


def test_first_turn(world: World) -> None:
    (candidate,) = for_pair(world, "L4_first_turn", 6, 4)
    assert candidate.answer == StreetNameAnswer(street_name="Lê Lợi")


def test_street_count(world: World) -> None:
    (candidate,) = for_pair(world, "L4_street_count", 6, 4)
    assert candidate.answer == NumberAnswer(value=3.0)
    assert candidate.stratum == "3"


def test_is_legal(world: World) -> None:
    found = {c.stratum: c for c in for_pair(world, "L4_is_legal", 7, 4)}
    assert found["yes"].slots["route"] == ["Lê Lợi", "Pasteur"]
    assert found["yes"].answer == BooleanAnswer(value=True)
    assert found["no"].slots["route"] == ["Tôn Đức Thắng", "Nguyễn Du"]
    assert found["no"].answer == BooleanAnswer(value=False)
    # The turn-restricted pair has no "no" case: Lê Lợi, Đồng Khởi can still be followed
    # legally with a U-turn at node 3.
    assert {c.stratum for c in for_pair(world, "L4_is_legal", 1, 5)} == {"yes"}


def test_which_is_shorter(world: World) -> None:
    found = {c.stratum: c for c in for_pair(world, "L4_which_is_shorter", 1, 5)}
    assert found["a"].slots["route_a"] == ["Pasteur", "Nguyễn Du"]
    assert found["a"].slots["route_b"] == ["Lê Lợi", "Đồng Khởi"]
    assert found["a"].answer == ChoiceAnswer(label="a", labels=["a", "b"])
    assert found["b"].slots["route_b"] == ["Pasteur", "Nguyễn Du"]
    assert found["b"].answer == ChoiceAnswer(label="b", labels=["a", "b"])


def test_return_longer(world: World) -> None:
    (yes,) = for_pair(world, "L4_return_longer", 4, 7)
    assert yes.answer == BooleanAnswer(value=True)
    (no,) = for_pair(world, "L4_return_longer", 7, 4)
    assert no.answer == BooleanAnswer(value=False)


def test_within_distance(world: World) -> None:
    found = {c.slots["distance_m"]: c.answer for c in for_pair(world, "L4_within_distance", 7, 4)}
    # 2,800 m: 3,000 is within 20% and is not asked.
    assert found == {
        "500": BooleanAnswer(value=False),
        "1000": BooleanAnswer(value=False),
        "1500": BooleanAnswer(value=False),
        "2000": BooleanAnswer(value=False),
        "4000": BooleanAnswer(value=True),
    }


def test_route_uses_street(world: World) -> None:
    found = {c.stratum: c for c in for_pair(world, "L4_route_uses_street", 6, 4)}
    assert found["yes"].slots["street"] == "Lê Lợi"
    assert found["no"].slots["street"] in {"Đồng Khởi", "Tôn Đức Thắng"}
    assert found["no"].answer == BooleanAnswer(value=False)


def test_a_pair_is_one_main_entity_in_either_order(world: World) -> None:
    assert pair(world, 4, 7).key == pair(world, 7, 4).key


def test_shown_routes_must_join_the_named_junctions(world: World) -> None:
    from graph_llm.questions.v0_4.l4 import Route, joins_endpoints

    view, _ = world
    found = pair(world, 1, 5)  # start Lê Lợi x Pasteur, end Nguyễn Du x Đồng Khởi
    assert joins_endpoints(view, found, found.route)
    stray = Route(found.route.edges, found.route.length_m, ("Hai Bà Trưng", "Nguyễn Du"))
    assert not joins_endpoints(view, found, stray)
