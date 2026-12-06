"""Round result tables (benchmark v0.4) on small synthetic runs; no real run is read."""

import csv
from datetime import UTC, datetime
from pathlib import Path

import pytest

from graph_llm.analysis.experiment_report import LoadedRun
from graph_llm.analysis.round_tables import Table, check_runs, round_tables, write_round_results
from graph_llm.schemas.question import (
    BooleanAnswer,
    Evidence,
    Question,
    QuestionFeatures,
    QuestionType,
    RouteAnswer,
)
from graph_llm.schemas.run import ErrorStage, Prediction, Representation, RunManifest, Score


def question(question_id: str, question_type: QuestionType, specification: str) -> Question:
    route = question_type is QuestionType.L4_ROUTE
    answer = (
        RouteAnswer(street_names=["Pasteur"], length_m=100.0, node_path=[1, 2])
        if route
        else BooleanAnswer(value=True)
    )
    return Question(
        question_id=question_id,
        benchmark_version="vt",
        question_type=question_type,
        template_id=specification,
        template_text="t",
        text="t",
        slots={},
        answer=answer,
        evidence=Evidence(),
        features=QuestionFeatures(
            hop_count=1, requires_computation=False, depends_on_edge_direction=False
        ),
    )


QUESTIONS = [
    question("a1", QuestionType.L1_ATTRIBUTE, "L1_a"),
    question("a2", QuestionType.L1_ATTRIBUTE, "L1_a"),
    question("b1", QuestionType.L1_ATTRIBUTE, "L1_b"),
    question("r1", QuestionType.L4_ROUTE, "L4_route"),
]


def run(
    representation: Representation,
    outcomes: dict[str, tuple[bool, float | None, bool | None]],
    smoke: bool = False,
    raw: str = '{"answer": true}',
) -> LoadedRun:
    """Outcomes: question id -> (correct, evidence recall, context truncated)."""
    run_id = f"EXP-T_{representation.value}"
    manifest = RunManifest(
        run_id=run_id,
        experiment_id="EXP-T",
        representation=representation,
        model_name="m",
        benchmark_version="vt",
        graph_version="g",
        git_commit="c",
        seed=0,
        config={},
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
        smoke=smoke,
    )
    predictions, scores = {}, {}
    for number, (question_id, (correct, recall, truncated)) in enumerate(outcomes.items()):
        predictions[question_id] = Prediction(
            run_id=run_id,
            question_id=question_id,
            context="x" * (10 * number),
            raw_response=raw if question_id != "b1" else "garbage",
            parsed_answer=BooleanAnswer(value=True) if question_id != "b1" else None,
            prompt_tokens=100 + number,
            completion_tokens=10,
            llm_call_count=1,
            latency_s=1.0,
            context_truncated=truncated,
        )
        stage = ErrorStage.NONE
        if not correct:
            stage = ErrorStage.RETRIEVAL if recall is not None and recall < 1 else ErrorStage.USAGE
        sub_scores = {"legal": 1.0, "optimal": float(correct)} if question_id == "r1" else {}
        scores[question_id] = Score(
            run_id=run_id,
            question_id=question_id,
            is_correct=correct,
            score=float(correct),
            evidence_recall=recall,
            error_stage=stage,
            sub_scores=sub_scores,
        )
    return LoadedRun(manifest, predictions, scores)


def runs() -> list[LoadedRun]:
    a1g = run(
        Representation.A1G_ORACLE_GRAPH,
        {
            "a1": (True, 1.0, False),
            "a2": (True, 1.0, False),
            "b1": (False, 1.0, False),
            "r1": (True, 1.0, False),
        },
    )
    m3 = run(
        Representation.M3_SUBGRAPH,
        {
            "a1": (True, 1.0, False),
            "a2": (False, 0.5, True),
            "b1": (False, 1.0, False),
            "r1": (False, 0.0, True),
        },
        raw='{"answer": "n7"}',
    )
    return [a1g, m3]


def by_name(tables: list[Table]) -> dict[str, Table]:
    return {item.name: item for item in tables}


def test_tables_in_level_order_with_expected_numbers() -> None:
    tables = by_name(round_tables(QUESTIONS, runs(), {"index_id": "i", "llm_calls": 5}))
    assert list(tables) == [
        "accuracy_by_type",
        "accuracy_by_specification",
        "evidence_by_type",
        "error_stages_by_type",
        "accuracy_given_full_recall",
        "route_components",
        "cost",
        "index_cost",
        "paired_comparisons",
        "answer_sanity",
    ]
    accuracy = tables["accuracy_by_type"].rows
    # Grouped by type, levels in enum order (M3 before A1G); types without questions are left out.
    assert [(row[0], row[1], row[3]) for row in accuracy] == [
        ("M3", "L1", 1),
        ("A1G", "L1", 2),
        ("M3", "L4", 0),
        ("A1G", "L4", 1),
        ("M3", "All", 1),
        ("A1G", "All", 3),
    ]
    assert len(tables["accuracy_by_specification"].rows) == 6
    m3_l1_evidence = tables["evidence_by_type"].rows[0]
    assert m3_l1_evidence[4:] == [
        pytest.approx(2.5 / 3),
        pytest.approx(2 / 3),
        pytest.approx(1 / 3),
    ]
    conditional = tables["accuracy_given_full_recall"].rows[0]
    assert conditional[3:6] == [2, 1, 0.5]
    errors = tables["error_stages_by_type"].rows[0]
    assert errors[3] == 2 and errors[4 + 3] == 1 and errors[4 + 4] == 1  # wrong, retrieval, usage
    route = tables["route_components"].rows
    assert route[0][:2] == ["M3", 1] and route[0][2 + 3] == 0.0 and route[1][2 + 3] == 1.0
    paired = [row for row in tables["paired_comparisons"].rows if row[2] == "All"][0]
    assert paired[:2] == ["M3", "A1G"] and paired[4:8] == [1, 0, 2, 1]
    assert paired[8] == pytest.approx(0.5)
    sanity = tables["answer_sanity"].rows
    assert sanity == [["M3", 4, 1, 3], ["A1G", 4, 1, 0]]
    cost = tables["cost"].rows[0]
    assert cost[2] == pytest.approx(101.5)  # mean prompt tokens


def test_written_files(tmp_path: Path) -> None:
    write_round_results(tmp_path, "EXP-T", QUESTIONS, runs(), None)
    text = (tmp_path / "results.md").read_text(encoding="utf-8")
    assert text.startswith("# EXP-T results") and "SMOKE" not in text
    assert "## Paired comparisons" in text and "index_cost" not in text
    with (tmp_path / "tables" / "accuracy_by_type.csv").open(encoding="utf-8") as file:
        rows = list(csv.reader(file))
    assert rows[0] == [
        "level",
        "type",
        "n",
        "correct",
        "accuracy",
        "ci95_low",
        "ci95_high",
        "mean_score",
    ]
    assert len(rows) == 7


def test_check_runs_refuses_smoke_and_partial_runs() -> None:
    complete = runs()
    assert check_runs(QUESTIONS, complete, False) == QUESTIONS
    smoke = [
        run(
            Representation.M0_NO_RETRIEVAL,
            {"a1": (True, None, False), "r1": (False, None, False)},
            smoke=True,
        )
    ]
    with pytest.raises(ValueError, match="Smoke runs"):
        check_runs(QUESTIONS, smoke, False)
    assert [q.question_id for q in check_runs(QUESTIONS, smoke, True)] == ["a1", "r1"]
    partial = run(Representation.M0_NO_RETRIEVAL, {"a1": (True, None, False)})
    with pytest.raises(ValueError, match="1 of the 4"):
        check_runs(QUESTIONS, [partial], False)
    with pytest.raises(ValueError, match="other questions"):
        check_runs(QUESTIONS, [*complete, partial], False)
    with pytest.raises(ValueError, match="same level"):
        check_runs(QUESTIONS, [complete[0], complete[0]], False)
