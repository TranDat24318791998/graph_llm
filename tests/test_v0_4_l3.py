"""Benchmark v0.4: the ten L3 specifications on the hand-built map of tests/v0_4_l3_map.py.

Stops of the one-way street Lý Tự Trọng, in driving order (see the map docstring):
    0 Nam Kỳ Khởi Nghĩa, 1 Pasteur, 2 Đồng Khởi, 3 Hai Bà Trưng + Mạc Thị Bưởi,
    4 Thái Văn Lung, 5 Tôn Đức Thắng (end). Positions 0, 109, 218, 327, 436, 545 m.
"""

import pytest

from graph_llm.graph.ward_layer import WardView
from graph_llm.questions.graph_view import GraphView
from graph_llm.questions.v0_4.candidates import REGISTRY, Candidate
from graph_llm.questions.v0_4.l3 import turn_angle_degrees, turn_cases, turn_word
from graph_llm.schemas.question import (
    BooleanAnswer,
    EdgeRef,
    NumberAnswer,
    StreetNameAnswer,
    StreetSetAnswer,
)
from v0_4_l3_map import build_l3_map

World = tuple[GraphView, WardView]
Y = "Lý Tự Trọng"


@pytest.fixture(scope="module")
def world() -> World:
    return build_l3_map()


def candidates(world: World, specification_id: str) -> list[Candidate]:
    view, wards = world
    return REGISTRY.get(specification_id).enumerate(view, wards)


def answers_from(world: World, specification_id: str) -> dict[str, str]:
    result = {}
    for c in candidates(world, specification_id):
        assert c.slots["oneway_street"] == Y
        assert isinstance(c.answer, StreetNameAnswer)
        result[str(c.slots["street_a"])] = c.answer.street_name
    return result


def test_next_on_oneway(world: World) -> None:
    # Đồng Khởi is followed by a stop with two streets: not a candidate.
    assert answers_from(world, "L3_next_on_oneway") == {
        "Nam Kỳ Khởi Nghĩa": "Pasteur",
        "Pasteur": "Đồng Khởi",
        "Hai Bà Trưng": "Thái Văn Lung",
        "Mạc Thị Bưởi": "Thái Văn Lung",
        "Thái Văn Lung": "Tôn Đức Thắng",
    }
    assert all(c.features.depends_on_edge_direction for c in candidates(world, "L3_next_on_oneway"))


def test_second_next_on_oneway(world: World) -> None:
    assert answers_from(world, "L3_second_next_on_oneway") == {
        "Nam Kỳ Khởi Nghĩa": "Đồng Khởi",
        "Đồng Khởi": "Thái Văn Lung",
        "Hai Bà Trưng": "Tôn Đức Thắng",
        "Mạc Thị Bưởi": "Tôn Đức Thắng",
    }


def test_previous_on_oneway(world: World) -> None:
    assert answers_from(world, "L3_previous_on_oneway") == {
        "Pasteur": "Nam Kỳ Khởi Nghĩa",
        "Đồng Khởi": "Pasteur",
        "Hai Bà Trưng": "Đồng Khởi",
        "Mạc Thị Bưởi": "Đồng Khởi",
        "Tôn Đức Thắng": "Thái Văn Lung",
    }


def pair_answers(world: World, specification_id: str) -> dict[tuple[str, str], Candidate]:
    return {
        (str(c.slots["street_a"]), str(c.slots["street_b"])): c
        for c in candidates(world, specification_id)
    }


def test_can_drive_along(world: World) -> None:
    found = pair_answers(world, "L3_can_drive_along")
    # 7 named streets at 6 stops; Hai Bà Trưng and Mạc Thị Bưởi share a stop.
    assert len(found) == 40
    assert found[("Pasteur", "Thái Văn Lung")].answer == BooleanAnswer(value=True)
    assert found[("Thái Văn Lung", "Pasteur")].answer == BooleanAnswer(value=False)
    assert ("Hai Bà Trưng", "Mạc Thị Bưởi") not in found


def test_which_first(world: World) -> None:
    found = pair_answers(world, "L3_which_first")
    later_first = found[("Tôn Đức Thắng", "Nam Kỳ Khởi Nghĩa")]
    assert later_first.answer == StreetNameAnswer(street_name="Nam Kỳ Khởi Nghĩa")
    assert later_first.stratum == "second_named"
    assert found[("Nam Kỳ Khởi Nghĩa", "Tôn Đức Thắng")].stratum == "first_named"


def test_streets_between(world: World) -> None:
    found = pair_answers(world, "L3_streets_between")
    assert found[("Nam Kỳ Khởi Nghĩa", "Đồng Khởi")].answer == StreetSetAnswer(
        street_names=["Pasteur"]
    )
    wide = found[("Nam Kỳ Khởi Nghĩa", "Thái Văn Lung")]
    assert wide.answer == StreetSetAnswer(
        street_names=sorted(["Pasteur", "Đồng Khởi", "Hai Bà Trưng", "Mạc Thị Bưởi"])
    )
    assert wide.stratum == "3+"
    # Mạc Thị Bưởi is at the same stop as Hai Bà Trưng, so it is not between them and B.
    assert found[("Hai Bà Trưng", "Tôn Đức Thắng")].answer == StreetSetAnswer(
        street_names=["Thái Văn Lung"]
    )
    assert ("Pasteur", "Đồng Khởi") not in found  # no stop in between
    assert ("Đồng Khởi", "Nam Kỳ Khởi Nghĩa") not in found  # against the direction


def test_length_between(world: World) -> None:
    found = pair_answers(world, "L3_length_between")
    assert found[("Nam Kỳ Khởi Nghĩa", "Pasteur")].answer == NumberAnswer(
        value=109.0, relative_tolerance=0.1
    )
    assert found[("Nam Kỳ Khởi Nghĩa", "Tôn Đức Thắng")].answer == NumberAnswer(
        value=545.0, relative_tolerance=0.1
    )
    assert ("Pasteur", "Nam Kỳ Khởi Nghĩa") not in found


def test_oneway_exit(world: World) -> None:
    found = candidates(world, "L3_oneway_exit")
    assert len(found) == 1
    assert found[0].answer == StreetSetAnswer(street_names=["Tôn Đức Thắng"])


def test_next_on_twoway(world: World) -> None:
    found = {
        (c.slots["street_a"], c.slots["street_b"]): c.answer
        for c in candidates(world, "L3_next_on_twoway")
        if c.slots["street"] == "Lê Lợi"
    }
    assert found == {
        ("Nam Kỳ Khởi Nghĩa", "Pasteur"): StreetNameAnswer(street_name="Đồng Khởi"),
        ("Pasteur", "Đồng Khởi"): StreetNameAnswer(street_name="Hai Bà Trưng"),
        ("Đồng Khởi", "Pasteur"): StreetNameAnswer(street_name="Nam Kỳ Khởi Nghĩa"),
        ("Hai Bà Trưng", "Đồng Khởi"): StreetNameAnswer(street_name="Pasteur"),
    }
    assert not any(
        c.features.depends_on_edge_direction for c in candidates(world, "L3_next_on_twoway")
    )


def test_turn_geometry() -> None:
    view, _ = build_l3_map()
    east = EdgeRef(source_node_id=32, target_node_id=33)
    north = EdgeRef(source_node_id=33, target_node_id=43)
    south = EdgeRef(source_node_id=33, target_node_id=13)
    assert turn_word(turn_angle_degrees(view, east, north)) == "left"
    assert turn_word(turn_angle_degrees(view, east, south)) == "right"
    straight = EdgeRef(source_node_id=33, target_node_id=34)
    assert turn_word(turn_angle_degrees(view, east, straight)) is None


def test_turn_allowed(world: World) -> None:
    view, _ = world
    at_33 = {
        (view.streets[c.from_id].display_name, view.streets[c.approach_id].display_name, c.turn): c
        for c in turn_cases(view)
        if c.junction_id == "j33" and view.streets[c.to_id].display_name in ("Đồng Khởi", "Lê Lợi")
    }
    forbidden = at_33[("Lê Lợi", "Pasteur", "left")]
    assert forbidden.status == "candidate"
    assert not forbidden.allowed
    assert forbidden.blocking == ((1, "no_left_turn"),)
    assert at_33[("Lê Lợi", "Pasteur", "right")].allowed
    # From the east the restriction does not apply (way 503).
    assert at_33[("Lê Lợi", "Hai Bà Trưng", "right")].allowed
    assert at_33[("Lê Lợi", "Hai Bà Trưng", "left")].allowed
    # Đồng Khởi from the south, approach Lý Tự Trọng; from the north there is no approach.
    assert at_33[("Đồng Khởi", "Lý Tự Trọng", "left")].allowed
    assert len(at_33) == 6
    found = candidates(world, "L3_turn_allowed")
    no = [c for c in found if c.answer == BooleanAnswer(value=False)]
    assert len(no) == 1
    assert no[0].slots == {
        "from_street": "Lê Lợi",
        "approach_street": "Pasteur",
        "to_street": "Đồng Khởi",
        "turn": "rẽ trái",
    }
    assert no[0].features.uses_turn_restrictions
    assert no[0].stratum == "no"


def test_oneway_entry(world: World) -> None:
    found = candidates(world, "L3_oneway_entry")
    assert len(found) == 1
    assert found[0].answer == StreetSetAnswer(street_names=["Nam Kỳ Khởi Nghĩa"])
    assert found[0].features.depends_on_edge_direction


def test_length_between_measures_junction_spread() -> None:
    from graph_llm.questions.v0_4.l3 import Stop, node_distance_range

    distances = [0.0, 20.0, 150.0, 170.0]
    wide_a = Stop("a", (1, 2), frozenset({"x"}), 10.0, 0, 1)
    wide_b = Stop("b", (3, 4), frozenset({"y"}), 160.0, 2, 3)
    # Mean positions give 150 m; nearest nodes 130 m, farthest 170 m: off by 13%, so a
    # candidate with these junctions is excluded.
    assert node_distance_range(distances, wide_a, wide_b) == (130.0, 170.0)
