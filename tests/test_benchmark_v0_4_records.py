"""Benchmark v0.4 groundwork: question records, new answer kinds, scoring, parsing, wording."""

from pathlib import Path

import pytest
import yaml

from graph_llm.evaluation.answering import parse_answer
from graph_llm.evaluation.scoring import score_answer
from graph_llm.questions.graph_view import GraphView
from graph_llm.questions.wording import (
    load_wording_file,
    load_wordings,
    render_form,
    render_question,
    slot_kind,
)
from graph_llm.representations.linker import StreetLinker
from graph_llm.schemas.prompt import AnswerPromptConfig
from graph_llm.schemas.question import (
    Answer,
    ChoiceAnswer,
    Evidence,
    NumberAnswer,
    Question,
    QuestionFeatures,
    QuestionType,
    WardNameAnswer,
)
from graph_llm.schemas.wording import SpecificationWording

ROOT = Path(__file__).resolve().parents[1]
FIVE_FORMS = ["{street} a", "{street} b", "{street} c", "{street} d", "{street} e"]


@pytest.mark.parametrize("version", ["v0.2", "v0.3"])
def test_existing_benchmark_files_load_unchanged(version: str) -> None:
    path = ROOT / "data" / "benchmark" / version / "questions.jsonl"
    lines = path.read_text(encoding="utf-8").splitlines()
    questions = [Question.model_validate_json(line) for line in lines]
    assert len(questions) == len(lines) > 0
    for question in questions:
        assert question.surface_form_index is None
        assert question.features.uses_turn_restrictions is False
        assert question.features.named_entity_count is None
        if isinstance(question.answer, NumberAnswer):
            assert question.answer.relative_tolerance == 0.0


def question_with(answer: Answer) -> Question:
    return Question(
        question_id="T_001",
        benchmark_version="test",
        question_type=QuestionType.L5_AGGREGATION,
        template_id="T",
        template_text="t",
        text="t",
        answer=answer,
        evidence=Evidence(),
        features=QuestionFeatures(
            hop_count=0, requires_computation=False, depends_on_edge_direction=False
        ),
        surface_form_index=2,
    )


def test_choice_answer_checks_its_labels() -> None:
    assert ChoiceAnswer(label="b", labels=["a", "b", "c"]).label == "b"
    with pytest.raises(ValueError):
        ChoiceAnswer(label="d", labels=["a", "b", "c"])
    with pytest.raises(ValueError):
        ChoiceAnswer(label="ab")
    with pytest.raises(ValueError):
        ChoiceAnswer(label="a", labels=["a", "B"])


def test_new_record_round_trips_through_json() -> None:
    question = question_with(ChoiceAnswer(label="c", labels=["a", "b", "c"]))
    assert Question.model_validate_json(question.model_dump_json()) == question


def score(view: GraphView, expected: Answer, predicted: Answer | None) -> bool:
    correct, _, _ = score_answer(
        view, StreetLinker.from_view(view), question_with(expected), predicted
    )
    return correct


def test_ward_names_match_after_normalisation(view: GraphView) -> None:
    expected = WardNameAnswer(ward_name="Bến Thành")
    for guess in ["Bến Thành", "Phường Bến Thành", "phường  bến thành", "Ben Thanh", " BẾN THÀNH "]:
        assert score(view, expected, WardNameAnswer(ward_name=guess)), guess
    assert not score(view, expected, WardNameAnswer(ward_name="Sài Gòn"))


def test_choice_matches_by_label(view: GraphView) -> None:
    expected = ChoiceAnswer(label="b", labels=["a", "b", "c", "d"])
    assert score(view, expected, ChoiceAnswer(label="b"))
    assert not score(view, expected, ChoiceAnswer(label="c"))


def test_number_tolerance(view: GraphView) -> None:
    exact = NumberAnswer(value=7.0)
    assert score(view, exact, NumberAnswer(value=7.0))
    assert not score(view, exact, NumberAnswer(value=7.4))
    length = NumberAnswer(value=1000.0, relative_tolerance=0.1)
    assert score(view, length, NumberAnswer(value=1100.0))
    assert score(view, length, NumberAnswer(value=905.0))
    assert not score(view, length, NumberAnswer(value=1101.0))


def test_parse_ward_name_and_choice() -> None:
    assert parse_answer("ward_name", '{"answer": "Phường Bến Thành"}') == WardNameAnswer(
        ward_name="Bến Thành"
    )
    assert parse_answer("ward_name", '{"answer": "Tân Định"}') == WardNameAnswer(
        ward_name="Tân Định"
    )
    assert parse_answer("ward_name", '{"answer": "Phường"}') is None
    for raw in ['{"answer": "b"}', '{"answer": "(B)"}', '{"answer": "b."}', '{"answer": " b "}']:
        assert parse_answer("choice", raw) == ChoiceAnswer(label="b"), raw
    assert parse_answer("choice", '{"answer": "b) đường Pasteur"}') is None
    assert parse_answer("choice", '{"answer": 2}') is None


def test_answer_prompt_v2_has_every_answer_kind_and_keeps_v1() -> None:
    def load(name: str) -> AnswerPromptConfig:
        text = (ROOT / "configs" / "prompts" / name).read_text(encoding="utf-8")
        return AnswerPromptConfig.model_validate(yaml.safe_load(text))

    v1, v2 = load("answer_v1.yaml"), load("answer_v2.yaml")
    kinds = {"boolean", "number", "street_name", "street_set", "route", "ward_name", "choice"}
    assert set(v2.answer_formats) == kinds
    assert set(v1.answer_formats) == kinds - {"ward_name", "choice"}
    assert (v2.user, v2.empty_context) == (v1.user, v1.empty_context)
    # v2 adds scope sentences to the system message; every v1 line stays, in order.
    v2_lines = v2.system.splitlines()
    positions = [v2_lines.index(line) for line in v1.system.splitlines()]
    assert positions == sorted(positions)
    for kind in v1.answer_formats:
        assert v2.answer_formats[kind] == v1.answer_formats[kind]


def test_project_wording_files_are_valid() -> None:
    paths = sorted((ROOT / "configs" / "benchmark").glob("v0_4_wordings_*.yaml"))
    assert paths
    wordings = load_wordings(paths)
    assert all(len(wording.forms) == 5 for wording in wordings.values())


@pytest.mark.parametrize(
    ("forms", "message"),
    [
        (FIVE_FORMS[:4], "Expected 5 forms"),
        (FIVE_FORMS[:4] + [FIVE_FORMS[0]], "identical"),
        (FIVE_FORMS[:4] + ["{ward} e"], "uses slots"),
        (FIVE_FORMS[:4] + ["{} e"], "not a plain named slot"),
    ],
)
def test_wording_validation_fails_loudly(forms: list[str], message: str) -> None:
    with pytest.raises(ValueError, match=message):
        SpecificationWording(slots=["street"], forms=forms)


def write_wording(path: Path, specification_id: str, slot: str) -> Path:
    forms = [f"Câu {index} về {{{slot}}}?" for index in range(5)]
    path.write_text(
        yaml.safe_dump({"specifications": {specification_id: {"slots": [slot], "forms": forms}}}),
        encoding="utf-8",
    )
    return path


def test_loading_rejects_duplicate_ids_and_unknown_slots(tmp_path: Path) -> None:
    first = write_wording(tmp_path / "a.yaml", "X", "street")
    second = write_wording(tmp_path / "b.yaml", "X", "street")
    assert set(load_wording_file(first).specifications) == {"X"}
    with pytest.raises(ValueError, match="worded twice"):
        load_wordings([first, second])
    unknown = write_wording(tmp_path / "c.yaml", "Y", "colour")
    with pytest.raises(ValueError, match="no declared kind"):
        load_wordings([unknown])


def test_street_slots_drop_the_word_duong_only_after_duong() -> None:
    assert render_form("Đường {street} dài bao nhiêu?", {"street": "Đường Số 7"}) == (
        "Đường Số 7 dài bao nhiêu?"
    )
    assert render_form("Đường {street} dài bao nhiêu?", {"street": "Pasteur"}) == (
        "Đường Pasteur dài bao nhiêu?"
    )
    assert render_form(
        "Từ giao lộ {start_a} – {start_b} đi đâu?", {"start_a": "Đường Số 7", "start_b": "Pasteur"}
    ) == ("Từ giao lộ Đường Số 7 – Pasteur đi đâu?")
    assert render_form(
        "ba đường {street_a}, {street_b} và {street_c}",
        {"street_a": "Lê Lợi", "street_b": "Đường 10A", "street_c": "Pasteur"},
    ) == ("ba đường Lê Lợi, Đường 10A và Pasteur")


def test_list_route_ward_and_text_slots() -> None:
    assert render_form(
        "Trong số: {options}?", {"options": ["Lê Lợi", "Đường Số 7", "Pasteur", "Hàm Nghi"]}
    ) == ("Trong số: đường Lê Lợi, đường Số 7, đường Pasteur, đường Hàm Nghi?")
    assert render_form("đi lần lượt trên {route}.", {"route": ["Lê Lợi", "Đường 10A"]}) == (
        "đi lần lượt trên đường Lê Lợi, rồi đường 10A."
    )
    assert render_form(
        "phường {ward} dài hơn {threshold_m} mét",
        {"ward": "Phường Bến Thành", "threshold_m": "300"},
    ) == ("phường Bến Thành dài hơn 300 mét")
    assert slot_kind("oneway_street").value == "street"
    with pytest.raises(ValueError):
        render_form("{options}", {"options": "Lê Lợi"})
    with pytest.raises(ValueError):
        render_form("{street}", {"street": ["Lê Lợi"]})


def test_render_question_checks_the_slot_values() -> None:
    wording = SpecificationWording(slots=["street"], forms=FIVE_FORMS)
    rendered = render_question(wording, 3, {"street": "Đường Số 7"})
    assert (rendered.surface_form_index, rendered.form, rendered.text) == (
        3,
        "{street} d",
        "Đường Số 7 d",
    )
    with pytest.raises(ValueError, match="do not match"):
        render_question(wording, 0, {"street": "Pasteur", "ward": "Bến Thành"})
    with pytest.raises(IndexError):
        render_question(wording, 5, {"street": "Pasteur"})
