"""Benchmark v0.4: the ten L2 specifications on the hand-built map of tests/v0_4_map.py.

Streets that meet (from the map docstring):
    Pasteur: Đường Số 7, Nguyễn Huệ, Hai Bà Trưng, Tôn Đức Thắng, Lý Tự Trọng
    Lê Lợi: Đường Số 7, Nguyễn Huệ, Hai Bà Trưng
    Nguyễn Huệ: Pasteur, Lê Lợi        Đường Số 7: Pasteur, Lê Lợi
    Hai Bà Trưng: Pasteur, Tôn Đức Thắng, Lý Tự Trọng, Lê Lợi
    Tôn Đức Thắng: Pasteur, Hai Bà Trưng, Lý Tự Trọng, Cầu Kiệu (bridge, not nameable)
    Lý Tự Trọng: Pasteur, Hai Bà Trưng, Tôn Đức Thắng
    Trần Hưng Đạo: none
"""

import pytest

from graph_llm.graph.ward_layer import WardView
from graph_llm.questions.graph_view import GraphView
from graph_llm.questions.v0_4.candidates import REGISTRY, Candidate
from graph_llm.schemas.question import BooleanAnswer, StreetNameAnswer, StreetSetAnswer
from v0_4_map import build_map

World = tuple[GraphView, WardView]


@pytest.fixture(scope="module")
def world() -> World:
    return build_map()


def candidates(world: World, specification_id: str) -> list[Candidate]:
    view, wards = world
    return REGISTRY.get(specification_id).enumerate(view, wards)


def street_set(candidate: Candidate) -> list[str]:
    assert isinstance(candidate.answer, StreetSetAnswer)
    return candidate.answer.street_names


def one(found: list[Candidate], **slots: str) -> Candidate:
    matches = [c for c in found if all(c.slots.get(k) == v for k, v in slots.items())]
    assert len(matches) == 1, matches
    return matches[0]


def test_neighbours(world: World) -> None:
    found = candidates(world, "L2_neighbours")
    pasteur = one(found, street="Pasteur")
    assert street_set(pasteur) == sorted(
        ["Đường Số 7", "Nguyễn Huệ", "Hai Bà Trưng", "Tôn Đức Thắng", "Lý Tự Trọng"]
    )
    assert pasteur.stratum == "3-5"
    # Answers may contain a bridge; the bridge itself is never asked about.
    assert "Cầu Kiệu" in street_set(one(found, street="Tôn Đức Thắng"))
    assert not [c for c in found if c.slots["street"] == "Trần Hưng Đạo"]


def pair_answer(found: list[Candidate], first: str, second: str) -> Candidate:
    matches = [c for c in found if {c.slots["street_a"], c.slots["street_b"]} == {first, second}]
    assert len(matches) == 1
    return matches[0]


def test_do_meet(world: World) -> None:
    found = candidates(world, "L2_do_meet")
    assert pair_answer(found, "Pasteur", "Nguyễn Huệ").answer == BooleanAnswer(value=True)
    # Lê Lợi and Pasteur share Đường Số 7, Nguyễn Huệ and Hai Bà Trưng but do not meet.
    no = pair_answer(found, "Lê Lợi", "Pasteur")
    assert no.answer == BooleanAnswer(value=False)
    assert no.stratum == "no"
    # Trần Hưng Đạo shares no neighbour with anything: never a pair.
    assert not [c for c in found if "Trần Hưng Đạo" in c.slots.values()]


def test_which_meets(world: World) -> None:
    found = [c for c in candidates(world, "L2_which_meets") if c.slots["street"] == "Nguyễn Huệ"]
    # Nguyễn Huệ meets Pasteur and Lê Lợi; its distance-two streets are Đường Số 7, Hai Bà
    # Trưng, Tôn Đức Thắng and Lý Tự Trọng: 2 correct answers x 4 positions.
    assert len(found) == 8
    for candidate in found:
        options = candidate.slots["options"]
        assert isinstance(candidate.answer, StreetNameAnswer)
        answer = candidate.answer.street_name
        assert answer in {"Pasteur", "Lê Lợi"}
        assert options[int(candidate.stratum[-1]) - 1] == answer
        distractors = set(options) - {answer}
        assert distractors <= {"Đường Số 7", "Hai Bà Trưng", "Tôn Đức Thắng", "Lý Tự Trọng"}
        assert len(distractors) == 3


def test_which_not_meets(world: World) -> None:
    found = [c for c in candidates(world, "L2_which_not_meets") if c.slots["street"] == "Lê Lợi"]
    # Lê Lợi meets exactly three nameable streets; the odd one is a distance-two street.
    assert {c.answer.street_name for c in found if isinstance(c.answer, StreetNameAnswer)} == {
        "Pasteur",
        "Tôn Đức Thắng",
        "Lý Tự Trọng",
    }
    for candidate in found:
        assert isinstance(candidate.answer, StreetNameAnswer)
        others = set(candidate.slots["options"]) - {candidate.answer.street_name}
        assert others == {"Đường Số 7", "Nguyễn Huệ", "Hai Bà Trưng"}


def test_streets_at_junction(world: World) -> None:
    found = candidates(world, "L2_streets_at_junction")
    # Only the place junction has more than two streets: the 6 pairs of its four streets.
    assert len(found) == 6
    assert len({c.main_entities[2] for c in found}) == 1
    candidate = pair_answer(found, "Pasteur", "Hai Bà Trưng")
    assert street_set(candidate) == ["Lý Tự Trọng", "Tôn Đức Thắng"]
    assert candidate.stratum == "2-3"


def test_streets_at_place(world: World) -> None:
    found = candidates(world, "L2_streets_at_place")
    assert len(found) == 1
    assert found[0].slots == {"place": "Công trường Thử"}
    assert street_set(found[0]) == sorted(
        ["Pasteur", "Hai Bà Trưng", "Tôn Đức Thắng", "Lý Tự Trọng"]
    )


def test_common_neighbours(world: World) -> None:
    found = candidates(world, "L2_common_neighbours")
    candidate = pair_answer(found, "Pasteur", "Lê Lợi")
    assert street_set(candidate) == sorted(["Đường Số 7", "Nguyễn Huệ", "Hai Bà Trưng"])
    assert candidate.stratum == "2-3"
    assert street_set(pair_answer(found, "Nguyễn Huệ", "Hai Bà Trưng")) == ["Lê Lợi", "Pasteur"]
    # Pairs that meet are never asked.
    assert not [
        c for c in found if {c.slots["street_a"], c.slots["street_b"]} == {"Pasteur", "Nguyễn Huệ"}
    ]


def test_oneway_neighbours(world: World) -> None:
    found = candidates(world, "L2_oneway_neighbours")
    # Pasteur and Võ Thị Sáu are the one-way streets; Lê Lợi meets none (Nguyễn Huệ is
    # divided).
    answers = {c.slots["street"]: street_set(c) for c in found}
    assert answers == {
        "Đường Số 7": ["Pasteur"],
        "Nguyễn Huệ": ["Pasteur"],
        "Hai Bà Trưng": ["Pasteur"],
        "Tôn Đức Thắng": ["Pasteur"],
        "Lý Tự Trọng": ["Pasteur"],
        "Bà Huyện Thanh Quan": ["Võ Thị Sáu"],
    }
    assert all(c.features.depends_on_edge_direction for c in found)


def test_neighbours_in_ward(world: World) -> None:
    found = candidates(world, "L2_neighbours_in_ward")
    answers = {(c.slots["street"], c.slots["ward"]): street_set(c) for c in found}
    assert answers == {
        ("Pasteur", "Bến Thành"): ["Nguyễn Huệ", "Đường Số 7"],
        ("Pasteur", "Sài Gòn"): sorted(["Hai Bà Trưng", "Tôn Đức Thắng", "Lý Tự Trọng"]),
        ("Lê Lợi", "Bến Thành"): ["Nguyễn Huệ", "Đường Số 7"],
        ("Lê Lợi", "Sài Gòn"): ["Hai Bà Trưng"],
    }


def test_meets_all(world: World) -> None:
    found = candidates(world, "L2_meets_all")
    le_loi = [c for c in found if c.slots["street"] == "Lê Lợi"]
    yes = [c for c in le_loi if c.stratum == "yes"]
    assert len(yes) == 1
    assert {yes[0].slots[s] for s in ("street_a", "street_b", "street_c")} == {
        "Đường Số 7",
        "Nguyễn Huệ",
        "Hai Bà Trưng",
    }
    no = [c for c in le_loi if c.stratum == "no"]
    assert len(no) == 1
    named = {no[0].slots[s] for s in ("street_a", "street_b", "street_c")}
    met = {"Đường Số 7", "Nguyễn Huệ", "Hai Bà Trưng"}
    assert len(named & met) == 2
    assert (named - met) <= {"Pasteur", "Tôn Đức Thắng", "Lý Tự Trọng"}
    assert no[0].answer == BooleanAnswer(value=False)


def test_enumerators_are_deterministic(world: World) -> None:
    for specification_id in REGISTRY.specifications:
        if specification_id.startswith("L2_"):
            assert candidates(world, specification_id) == candidates(world, specification_id)
