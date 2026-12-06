"""Benchmark v0.4: L1 specifications, sampler and automatic checks, on the hand-built map
of tests/v0_4_map.py (see its docstring for the hand-checked facts)."""

import pytest

from graph_llm.graph.ward_layer import WardView
from graph_llm.questions.graph_view import GraphView
from graph_llm.questions.v0_4.build import build_questions
from graph_llm.questions.v0_4.candidates import REGISTRY, Candidate, make_evidence
from graph_llm.questions.v0_4.checks import QuestionCheckError, check_questions
from graph_llm.questions.v0_4.sampling import (
    assign_forms,
    entity_owner,
    sample_specification,
)
from graph_llm.questions.wording import load_wordings
from graph_llm.schemas.benchmark_v0_4 import BenchmarkV04Config, SpecificationPlan
from graph_llm.schemas.question import (
    BooleanAnswer,
    ChoiceAnswer,
    EdgeRef,
    Evidence,
    NumberAnswer,
    Question,
    QuestionFeatures,
    StreetNameAnswer,
    WardNameAnswer,
)
from v0_4_map import BEN_THANH, NAMEABLE, ROOT, SAI_GON, build_map


@pytest.fixture(scope="module")
def world() -> tuple[GraphView, WardView]:
    return build_map()


def candidates(world: tuple[GraphView, WardView], specification_id: str) -> list[Candidate]:
    view, wards = world
    return REGISTRY.get(specification_id).enumerate(view, wards)


def by_street(found: list[Candidate], slot: str = "street") -> dict[str, Candidate]:
    result = {}
    for candidate in found:
        value = candidate.slots[slot]
        assert isinstance(value, str)
        result[value] = candidate
    return result


ALL_STREETS = NAMEABLE


def test_map_facts(world: tuple[GraphView, WardView]) -> None:
    view, wards = world
    names = {view.streets[s].display_name: s for s in view.streets}
    assert set(names) == NAMEABLE | {"Cầu Kiệu", "Công trường Thử"}
    assert view.is_place(names["Công trường Thử"])
    pasteur_meets = {
        view.streets[s].display_name for s in view.regular_neighbours(names["Pasteur"])
    }
    assert pasteur_meets == {
        "Đường Số 7",
        "Nguyễn Huệ",
        "Hai Bà Trưng",
        "Tôn Đức Thắng",
        "Lý Tự Trọng",
    }
    assert view.street_length_m(names["Nguyễn Huệ"]) == pytest.approx(221.0)
    assert wards.street_ward_ids(names["Pasteur"]) == {BEN_THANH, SAI_GON}
    assert wards.boundary_pairs(names["Trần Hưng Đạo"]) == [(BEN_THANH, SAI_GON)]


def test_bridges_are_never_named(world: tuple[GraphView, WardView]) -> None:
    for specification_id in REGISTRY.specifications:
        for candidate in candidates(world, specification_id):
            for value in candidate.slots.values():
                assert "Cầu Kiệu" not in ([value] if isinstance(value, str) else value)


def test_is_oneway(world: tuple[GraphView, WardView]) -> None:
    found = by_street(candidates(world, "L1_is_oneway"))
    assert set(found) == ALL_STREETS
    assert found["Pasteur"].answer == BooleanAnswer(value=True)
    assert found["Pasteur"].stratum == "yes"
    assert found["Nguyễn Huệ"].stratum == "no_divided"
    assert {found[name].stratum for name in ("Lê Lợi", "Hai Bà Trưng", "Đường Số 7")} == {
        "no_two_way"
    }
    assert found["Pasteur"].features.depends_on_edge_direction


def test_direction_status(world: tuple[GraphView, WardView]) -> None:
    found = by_street(candidates(world, "L1_direction_status"))
    labels = {name: candidate.answer for name, candidate in found.items()}
    assert labels["Pasteur"] == ChoiceAnswer(label="a", labels=["a", "b", "c"])
    assert labels["Nguyễn Huệ"] == ChoiceAnswer(label="c", labels=["a", "b", "c"])
    assert labels["Lê Lợi"] == ChoiceAnswer(label="b", labels=["a", "b", "c"])


def test_has_divided_section(world: tuple[GraphView, WardView]) -> None:
    found = by_street(candidates(world, "L1_has_divided_section"))
    assert "Pasteur" not in found
    assert found["Nguyễn Huệ"].answer == BooleanAnswer(value=True)
    assert found["Hai Bà Trưng"].answer == BooleanAnswer(value=False)


def test_length_value(world: tuple[GraphView, WardView]) -> None:
    found = by_street(candidates(world, "L1_length_value"))
    answer = found["Pasteur"].answer
    assert isinstance(answer, NumberAnswer)
    assert answer.value == pytest.approx(327.0)
    assert answer.relative_tolerance == 0.1
    # Lengths 55, 221, 221, 221, 327, 327: the shortest is in the first band, the longest
    # ones above the median.
    assert found["Trần Hưng Đạo"].stratum == "q1"
    assert found["Pasteur"].stratum in {"q3", "q4"}


def test_length_over(world: tuple[GraphView, WardView]) -> None:
    found = [c for c in candidates(world, "L1_length_over") if c.slots["street"] == "Pasteur"]
    answers = {c.slots["threshold_m"]: c.answer for c in found}
    # 327 m: 300 is within 20% and is not asked.
    assert set(answers) == {"100", "200", "500", "800", "1200", "2000"}
    assert answers["200"] == BooleanAnswer(value=True)
    assert answers["500"] == BooleanAnswer(value=False)


def test_longer_of_two(world: tuple[GraphView, WardView]) -> None:
    found = candidates(world, "L1_longer_of_two")
    pairs = {(c.slots["street_a"], c.slots["street_b"]): c for c in found}
    # 11 meeting pairs differ by >= 20%: Pasteur with Đường Số 7, Nguyễn Huệ, Hai Bà Trưng,
    # Tôn Đức Thắng, Lý Tự Trọng; Lê Lợi with Đường Số 7, Nguyễn Huệ, Hai Bà Trưng; Hai Bà
    # Trưng with Tôn Đức Thắng and Lý Tự Trọng; Tôn Đức Thắng with Lý Tự Trọng (66 / 44 m).
    # Plus Bà Huyện Thanh Quan (150 m) with Võ Thị Sáu (109 m) in Tân Định: 12 pairs.
    assert len(pairs) == 24
    candidate = pairs[("Đường Số 7", "Pasteur")]
    assert candidate.answer == StreetNameAnswer(street_name="Pasteur")
    assert candidate.stratum == "second_longer"
    assert ("Pasteur", "Lê Lợi") not in pairs  # they do not meet


def test_ward_of_street(world: tuple[GraphView, WardView]) -> None:
    found = by_street(candidates(world, "L1_ward_of_street"))
    assert set(found) == {
        "Nguyễn Huệ",
        "Đường Số 7",
        "Hai Bà Trưng",
        "Tôn Đức Thắng",
        "Lý Tự Trọng",
        "Võ Thị Sáu",
        "Bà Huyện Thanh Quan",
    }
    assert found["Võ Thị Sáu"].answer == WardNameAnswer(ward_name="Tân Định")
    assert found["Hai Bà Trưng"].answer == WardNameAnswer(ward_name="Sài Gòn")
    assert found["Nguyễn Huệ"].stratum == "Bến Thành"
    assert found["Nguyễn Huệ"].features.uses_ward_membership


def test_passes_ward(world: tuple[GraphView, WardView]) -> None:
    found = {
        (c.slots["street"], c.slots["ward"]): c.answer for c in candidates(world, "L1_passes_ward")
    }
    assert found[("Nguyễn Huệ", "Bến Thành")] == BooleanAnswer(value=True)
    assert found[("Nguyễn Huệ", "Sài Gòn")] == BooleanAnswer(value=False)
    assert found[("Hai Bà Trưng", "Bến Thành")] == BooleanAnswer(value=False)
    assert found[("Pasteur", "Sài Gòn")] == BooleanAnswer(value=True)
    # Trần Hưng Đạo meets no street, so it has no "near" negative, only its two yes cases.
    assert found[("Trần Hưng Đạo", "Bến Thành")] == BooleanAnswer(value=True)
    # Tôn Đức Thắng and Lý Tự Trọng (Sài Gòn) get a "no" for Bến Thành through Pasteur.
    assert found[("Tôn Đức Thắng", "Bến Thành")] == BooleanAnswer(value=False)
    # Võ Thị Sáu and Bà Huyện Thanh Quan: one "yes" each, no nearby other ward.
    assert len(found) == 18


def test_ward_count(world: tuple[GraphView, WardView]) -> None:
    found = by_street(candidates(world, "L1_ward_count"))
    values = {name: candidate.answer for name, candidate in found.items()}
    assert values["Pasteur"] == NumberAnswer(value=2.0)
    assert values["Nguyễn Huệ"] == NumberAnswer(value=1.0)
    assert values["Trần Hưng Đạo"] == NumberAnswer(value=2.0)


def test_is_ward_boundary(world: tuple[GraphView, WardView]) -> None:
    found = by_street(candidates(world, "L1_is_ward_boundary"))
    assert found["Trần Hưng Đạo"].answer == BooleanAnswer(value=True)
    assert all(
        found[name].answer == BooleanAnswer(value=False) for name in ALL_STREETS - {"Trần Hưng Đạo"}
    )
    assert len(found["Trần Hưng Đạo"].evidence.edges) == 2


# ---------------------------------------------------------------- sampler


def synthetic(entity: str, stratum: str) -> Candidate:
    edge = EdgeRef(source_node_id=1, target_node_id=2)
    return Candidate(
        specification_id="S",
        slots={"street": entity},
        answer=BooleanAnswer(value=stratum == "yes"),
        evidence=Evidence(node_ids=[1, 2], edges=[edge]),
        features=QuestionFeatures(
            hop_count=0, requires_computation=False, depends_on_edge_direction=False
        ),
        main_entities=(entity,),
        stratum=stratum,
    )


POOL = [synthetic(f"s{n:02d}", "yes" if n % 3 == 0 else "no") for n in range(60)]
PLAN = SpecificationPlan(specification_id="S", question_count=6, strata={"yes": 2, "no": 4})
TYPE_IDS = ["S", "T", "U"]


def test_sampler_meets_quotas_and_is_deterministic() -> None:
    first = sample_specification(PLAN, POOL, 7, TYPE_IDS)
    second = sample_specification(PLAN, POOL, 7, TYPE_IDS)
    assert first == second
    strata = [candidate.stratum for candidate in first.chosen]
    assert strata.count("yes") == 2 and strata.count("no") == 4
    assert sample_specification(PLAN, POOL, 8, TYPE_IDS) != first


def test_sampler_prefers_owned_entities_and_ignores_other_specifications() -> None:
    result = sample_specification(PLAN, POOL, 7, TYPE_IDS)
    assert result.drawn_from_other_specifications == 0
    for candidate in result.chosen:
        assert entity_owner(7, candidate.main_entities[0], TYPE_IDS) == "S"
    # The order of the type's ids does not matter; nothing else about T or U is an input.
    assert sample_specification(PLAN, POOL, 7, ["U", "T", "S"]) == result


def test_sampler_never_reuses_an_entity_within_a_specification() -> None:
    repeated = [synthetic("same", "yes") for _ in range(5)] + [synthetic("other", "yes")]
    plan = SpecificationPlan(specification_id="S", question_count=2, strata={"yes": 2})
    chosen = sample_specification(plan, repeated, 1, ["S"]).chosen
    assert sorted(c.main_entities[0] for c in chosen) == ["other", "same"]
    with pytest.raises(ValueError, match="usable candidates"):
        sample_specification(
            SpecificationPlan(specification_id="S", question_count=3, strata={"yes": 3}),
            repeated,
            1,
            ["S"],
        )


def test_forms_are_used_equally() -> None:
    forms = assign_forms(3, "S", 10, 5)
    assert sorted(forms) == [0, 0, 1, 1, 2, 2, 3, 3, 4, 4]
    assert assign_forms(3, "S", 10, 5) == forms


def test_plan_quotas_must_add_up() -> None:
    with pytest.raises(ValueError, match="sum to"):
        SpecificationPlan(specification_id="S", question_count=5, strata={"yes": 2, "no": 2})


# ---------------------------------------------------------------- build and checks


def small_build(world: tuple[GraphView, WardView]) -> list[Question]:
    view, wards = world
    config = BenchmarkV04Config(
        benchmark_version="test",
        graph_version="test",
        ward_layer_id="test",
        split="development",
        seed=1,
        wording_files=["unused"],
        specifications=[
            SpecificationPlan(
                specification_id="L1_is_oneway",
                question_count=3,
                strata={"yes": 1, "no_two_way": 1, "no_divided": 1},
            ),
            SpecificationPlan(specification_id="L1_ward_of_street", question_count=2),
        ],
    )
    wordings = load_wordings([ROOT / "configs" / "benchmark" / "v0_4_wordings_L1.yaml"])
    return build_questions(config, view, wards, wordings).questions


def test_build_renders_and_passes_the_checks(world: tuple[GraphView, WardView]) -> None:
    questions = small_build(world)
    assert len(questions) == 5
    assert {q.question_id for q in questions} >= {"L1_is_oneway_001", "L1_ward_of_street_002"}
    for question in questions:
        assert question.surface_form_index is not None
        assert question.slots["street"] in question.text or question.slots["street"].startswith(
            "Đường "
        )


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"text": "Đường Pasteur dài bao nhiêu?"}, "not the rendered surface form"),
        ({"slots": {"street": "Không Có"}}, "not a nameable street"),
        ({"answer": NumberAnswer(value=float("nan"))}, "gold answer"),
        ({"evidence": Evidence()}, "evidence has no edge"),
        (
            {"evidence": make_evidence([EdgeRef(source_node_id=1, target_node_id=12)])},
            "not in the graph",
        ),
    ],
)
def test_each_check_fails_when_it_should(
    world: tuple[GraphView, WardView], change: dict[str, object], message: str
) -> None:
    view, wards = world
    wordings = load_wordings([ROOT / "configs" / "benchmark" / "v0_4_wordings_L1.yaml"])
    questions = small_build(world)
    target = questions[0]
    broken = [q.model_copy(update=change) if q is target else q for q in questions]
    with pytest.raises(QuestionCheckError, match=message):
        check_questions(broken, view, wards, wordings)


def test_duplicates_are_rejected(world: tuple[GraphView, WardView]) -> None:
    view, wards = world
    wordings = load_wordings([ROOT / "configs" / "benchmark" / "v0_4_wordings_L1.yaml"])
    questions = small_build(world)
    duplicate = questions[0].model_copy(update={"question_id": "copy"})
    with pytest.raises(QuestionCheckError, match="duplicate specification and slots") as error:
        check_questions([*questions, duplicate], view, wards, wordings)
    assert "duplicate text" in str(error.value)


def test_project_config_plans_only_registered_specifications() -> None:
    from graph_llm.questions.v0_4.build import load_benchmark_v0_4_config

    config = load_benchmark_v0_4_config(ROOT / "configs" / "benchmark" / "v0_4.yaml")
    for plan in config.specifications:
        assert REGISTRY.get(plan.specification_id).question_type.value == plan.specification_id[:2]


def test_ward_touch_is_geometric(world: tuple[GraphView, WardView]) -> None:
    from graph_llm.questions.v0_4.l1 import WardPolygons

    view, wards = world
    polygons = WardPolygons(view, wards)
    ids = {view.streets[s].display_name: s for s in view.streets}
    assert polygons.touches_ward(ids["Pasteur"], SAI_GON)
    assert not polygons.touches_ward(ids["Nguyễn Huệ"], SAI_GON)
