"""Benchmark v0.4: the eleven L5 specifications on the hand-built map of tests/v0_4_map.py.

Ward facts used here (from the map docstring):
    lying entirely in Bến Thành: Nguyễn Huệ (221 m, divided), Đường Số 7 (221 m, two-way)
    lying entirely in Sài Gòn: Hai Bà Trưng 221, Tôn Đức Thắng 66, Lý Tự Trọng 44,
        Cầu Kiệu 55 (all two-way)
    lying entirely in Tân Định: Võ Thị Sáu 109 (one-way), Bà Huyện Thanh Quan 150 (two-way)
    totals: Bến Thành 442 m, Sài Gòn 386 m, Tân Định 259 m
    passing through Bến Thành: Pasteur, Lê Lợi, Nguyễn Huệ, Đường Số 7, Trần Hưng Đạo
    passing through Sài Gòn: Pasteur, Lê Lợi, Hai Bà Trưng, Tôn Đức Thắng, Lý Tự Trọng,
        Cầu Kiệu, Trần Hưng Đạo
"""

import pytest

from graph_llm.graph.ward_layer import WardView
from graph_llm.questions.graph_view import GraphView
from graph_llm.questions.v0_4.candidates import REGISTRY, Candidate
from graph_llm.schemas.question import (
    NumberAnswer,
    StreetNameAnswer,
    StreetSetAnswer,
    WardNameAnswer,
)
from v0_4_map import build_map

World = tuple[GraphView, WardView]
ONE_WAY = "đường một chiều trên toàn tuyến"
TWO_WAY = "đường hai chiều trên toàn tuyến (kể cả đường đôi có dải phân cách)"
DIVIDED = "đường hai chiều có ít nhất một đoạn có dải phân cách"


@pytest.fixture(scope="module")
def world() -> World:
    return build_map()


def candidates(world: World, specification_id: str) -> list[Candidate]:
    view, wards = world
    return REGISTRY.get(specification_id).enumerate(view, wards)


def value(candidate: Candidate) -> float:
    assert isinstance(candidate.answer, NumberAnswer)
    return candidate.answer.value


def by_slots(found: list[Candidate], *slots: str) -> dict[tuple[str, ...], Candidate]:
    result = {}
    for candidate in found:
        key = tuple(str(candidate.slots[slot]) for slot in slots)
        assert key not in result
        result[key] = candidate
    return result


def test_count_by_direction(world: World) -> None:
    found = by_slots(candidates(world, "L5_count_by_direction"), "ward", "direction_class")
    expected = {
        ("Bến Thành", ONE_WAY): 0,
        ("Bến Thành", TWO_WAY): 2,
        ("Bến Thành", DIVIDED): 1,
        ("Sài Gòn", ONE_WAY): 0,
        ("Sài Gòn", TWO_WAY): 4,
        ("Sài Gòn", DIVIDED): 0,
        ("Tân Định", ONE_WAY): 1,
        ("Tân Định", TWO_WAY): 1,
        ("Tân Định", DIVIDED): 0,
    }
    assert {key: value(c) for key, c in found.items()} == expected
    assert found[("Sài Gòn", ONE_WAY)].stratum == "zero"


def test_count_longer_than(world: World) -> None:
    found = by_slots(candidates(world, "L5_count_longer_than"), "ward", "threshold_m")
    # Tân Định has Võ Thị Sáu at 109 m, within 10% of 100: never asked with T = 100.
    assert {key: value(c) for key, c in found.items()} == {
        ("Bến Thành", "100"): 2,
        ("Bến Thành", "200"): 2,
        ("Sài Gòn", "100"): 1,
        ("Sài Gòn", "200"): 1,
    }


def test_count_in_ward_meeting(world: World) -> None:
    found = by_slots(candidates(world, "L5_count_in_ward_meeting"), "ward", "street")
    assert value(found[("Sài Gòn", "Pasteur")]) == 3  # Hai Bà Trưng, Tôn Đức Thắng, Lý Tự Trọng
    assert value(found[("Bến Thành", "Pasteur")]) == 2  # Đường Số 7, Nguyễn Huệ
    assert value(found[("Sài Gòn", "Tôn Đức Thắng")]) == 4  # the bridge counts
    assert value(found[("Sài Gòn", "Lê Lợi")]) == 1
    assert ("Bến Thành", "Trần Hưng Đạo") not in found  # meets nothing: count 0
    assert found[("Sài Gòn", "Tôn Đức Thắng")].stratum == "3-5"


def test_compare_wards(world: World) -> None:
    found = candidates(world, "L5_compare_wards")
    answers = {(c.slots["ward_a"], c.slots["ward_b"], c.slots["measure"]): c.answer for c in found}
    count, length = "nhiều đường hơn", "tổng chiều dài đường lớn hơn"
    # One-way counts 0 / 0 / 1 never differ by 2; street counts 2 / 4 / 2; lengths 442 /
    # 386 / 259 differ by at least 10% in every pair.
    assert answers == {
        ("Bến Thành", "Sài Gòn", count): WardNameAnswer(ward_name="Sài Gòn"),
        ("Sài Gòn", "Bến Thành", count): WardNameAnswer(ward_name="Sài Gòn"),
        ("Sài Gòn", "Tân Định", count): WardNameAnswer(ward_name="Sài Gòn"),
        ("Tân Định", "Sài Gòn", count): WardNameAnswer(ward_name="Sài Gòn"),
        ("Bến Thành", "Sài Gòn", length): WardNameAnswer(ward_name="Bến Thành"),
        ("Sài Gòn", "Bến Thành", length): WardNameAnswer(ward_name="Bến Thành"),
        ("Bến Thành", "Tân Định", length): WardNameAnswer(ward_name="Bến Thành"),
        ("Tân Định", "Bến Thành", length): WardNameAnswer(ward_name="Bến Thành"),
        ("Sài Gòn", "Tân Định", length): WardNameAnswer(ward_name="Sài Gòn"),
        ("Tân Định", "Sài Gòn", length): WardNameAnswer(ward_name="Sài Gòn"),
    }
    first = [
        c for c in found if c.slots["ward_a"] == "Bến Thành" and c.slots["ward_b"] == "Sài Gòn"
    ]
    assert {c.stratum for c in first} == {"Sài Gòn/second", "Bến Thành/first"}
    # Both orders of a comparison share one main entity, so only one can be drawn.
    assert len({c.main_entities for c in found}) == 5


def test_ward_with_most(world: World) -> None:
    found = candidates(world, "L5_ward_with_most")
    winners = {(c.slots["measure_most"], c.answer) for c in found}
    assert winners == {
        ("nhiều đường nhất", WardNameAnswer(ward_name="Sài Gòn")),
        ("tổng chiều dài đường lớn nhất", WardNameAnswer(ward_name="Bến Thành")),
    }
    assert len(found) == 12  # 2 measures x 6 orders of the three wards
    positions = {c.stratum.split("/")[1] for c in found}
    assert positions == {"first", "second", "third"}


def test_shared_by_wards(world: World) -> None:
    found = candidates(world, "L5_shared_by_wards")
    assert len(found) == 1
    assert {found[0].slots["ward_a"], found[0].slots["ward_b"]} == {"Bến Thành", "Sài Gòn"}
    assert found[0].answer == StreetSetAnswer(street_names=["Lê Lợi", "Pasteur", "Trần Hưng Đạo"])


def test_longest_in_ward(world: World) -> None:
    found = by_slots(candidates(world, "L5_longest_in_ward"), "ward", "longest_class")
    # Bến Thành: two streets of 221 m tie; Tân Định has a single one-way street.
    assert {key: c.answer for key, c in found.items()} == {
        ("Sài Gòn", "đường"): StreetNameAnswer(street_name="Hai Bà Trưng"),
        ("Tân Định", "đường"): StreetNameAnswer(street_name="Bà Huyện Thanh Quan"),
    }


def test_total_length(world: World) -> None:
    found = by_slots(candidates(world, "L5_total_length"), "ward")
    assert {key: c.answer for key, c in found.items()} == {
        ("Bến Thành",): NumberAnswer(value=442.0, relative_tolerance=0.1),
        ("Sài Gòn",): NumberAnswer(value=386.0, relative_tolerance=0.1),
        ("Tân Định",): NumberAnswer(value=259.0, relative_tolerance=0.1),
    }


def test_boundary_streets(world: World) -> None:
    found = candidates(world, "L5_boundary_streets")
    assert len(found) == 1
    assert found[0].answer == StreetSetAnswer(street_names=["Trần Hưng Đạo"])
    assert len(found[0].evidence.edges) == 2


def test_two_way_neighbours(world: World) -> None:
    found = by_slots(candidates(world, "L5_two_way_neighbours"), "street")
    assert value(found[("Pasteur",)]) == 5  # all five are two-way or divided
    assert value(found[("Lê Lợi",)]) == 3
    assert value(found[("Nguyễn Huệ",)]) == 1  # Pasteur is one-way
    assert value(found[("Tôn Đức Thắng",)]) == 3  # Hai Bà Trưng, Lý Tự Trọng, Cầu Kiệu
    assert ("Võ Thị Sáu",) not in found  # meets one street only (v0.3 rule: 2 to 8)
    assert not found[("Nguyễn Huệ",)].features.uses_ward_membership


def test_common_neighbour_count(world: World) -> None:
    found = candidates(world, "L5_common_neighbour_count")
    pairs = {frozenset((c.slots["street_a"], c.slots["street_b"])): value(c) for c in found}
    assert pairs[frozenset(("Pasteur", "Lê Lợi"))] == 3
    assert pairs[frozenset(("Nguyễn Huệ", "Hai Bà Trưng"))] == 2
    assert frozenset(("Pasteur", "Nguyễn Huệ")) not in pairs  # they meet


def test_ward_aggregates_count_streets_that_are_not_nameable(world: World) -> None:
    found = by_slots(candidates(world, "L5_count_by_direction"), "ward", "direction_class")
    # The bridge Cầu Kiệu is never named but is one of the four two-way streets of Sài Gòn.
    assert value(found[("Sài Gòn", TWO_WAY)]) == 4
