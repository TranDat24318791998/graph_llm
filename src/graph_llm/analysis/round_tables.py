"""Result tables of a benchmark v0.4 round (EXP-004 onward), from its run directories.

Every table is written twice: as a Markdown section of ``results.md`` and as one CSV
file in long form (one row per level and group), so that later analysis reads numbers,
not Markdown. The tables:

1. ``accuracy_by_type``: share correct with the 95% Wilson interval and mean partial
   score, per level and question type, and overall.
2. ``accuracy_by_specification``: the same per level and specification.
3. ``evidence_by_type``: mean evidence recall, share with full recall, share of
   truncated contexts.
4. ``error_stages_by_type``: counts of wrong answers per error stage.
5. ``accuracy_given_full_recall``: correct among the questions whose context held all
   required evidence, which separates usage errors from retrieval errors.
6. ``route_components``: the L4 route sub-scores per level.
7. ``cost``: mean and median prompt and completion tokens, LLM calls, latency and context
   characters per question; ``index_cost`` the M2 index manifest numbers.
8. ``paired_comparisons``: both right / only first / only second / both wrong and the
   exact McNemar p-value, per pair of levels and type (descriptive, no correction).
9. ``answer_sanity``: unparseable answers and answers that are local node ids.
"""

from __future__ import annotations

import csv
import itertools
import statistics
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from graph_llm.analysis.experiment_report import (
    ERROR_STAGES,
    NODE_ID_ANSWER,
    QUESTION_TYPES,
    LoadedRun,
)
from graph_llm.analysis.statistics import mcnemar_exact_p_value, wilson_interval
from graph_llm.schemas.question import Question
from graph_llm.schemas.run import Representation

ALL_TYPES = "All"
ROUTE_COMPONENTS = [
    "all_streets_known",
    "legal",
    "breaks_direction_or_turn_rule",
    "optimal",
    "length_within_10_percent",
    "sequence_exact",
]
INDEX_COST_KEYS = [
    "wall_clock_seconds",
    "llm_calls",
    "llm_prompt_tokens",
    "llm_completion_tokens",
    "llm_seconds",
    "document_packs",
]
Cell = str | int | float | None


@dataclass(frozen=True)
class Table:
    """One result table: a Markdown section and its machine-readable rows."""

    name: str
    title: str
    note: str
    columns: list[str]
    rows: list[list[Cell]]
    markdown_columns: list[str] = field(default_factory=list)
    markdown_rows: list[list[str]] = field(default_factory=list)

    def markdown(self) -> list[str]:
        """Return the Markdown section; the long rows when no wide form was given."""
        columns = self.markdown_columns or self.columns
        rows = self.markdown_rows or [[format_cell(cell) for cell in row] for row in self.rows]
        lines = [f"## {self.title}", "", self.note, "", f"Data: `tables/{self.name}.csv`.", ""]
        lines.append("| " + " | ".join(columns) + " |")
        lines.append("|" + "---|" * len(columns))
        lines += ["| " + " | ".join(row) + " |" for row in rows]
        return lines + [""]

    def write_csv(self, path: Path) -> None:
        """Write the long rows as CSV (empty cell for a missing value)."""
        with path.open("w", encoding="utf-8", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(self.columns)
            for row in self.rows:
                writer.writerow(["" if cell is None else cell for cell in row])


def format_cell(cell: Cell) -> str:
    """Format a cell for Markdown: floats with three decimals, None as '-'."""
    if cell is None:
        return "-"
    if isinstance(cell, float):
        return f"{cell:.3f}"
    return str(cell)


def percent(value: float | None) -> str:
    """Format a share as a percentage with one decimal, or '-'."""
    return "-" if value is None else f"{100 * value:.1f}"


def share(numerator: int, denominator: int) -> float | None:
    """Return numerator / denominator, or None for an empty group."""
    return numerator / denominator if denominator else None


def level_order(runs: Sequence[LoadedRun]) -> list[LoadedRun]:
    """Return the runs in the order of the Representation enum (M0, M1, ..., A1G)."""
    order = {representation: index for index, representation in enumerate(Representation)}
    return sorted(runs, key=lambda run: order[run.manifest.representation])


@dataclass(frozen=True)
class Groups:
    """Question ids by type (with 'All') and by specification, in benchmark order."""

    by_type: dict[str, list[str]]
    by_specification: dict[str, list[str]]
    route_ids: list[str]

    @staticmethod
    def of(questions: Sequence[Question]) -> Groups:
        """Group the questions."""
        by_type = {
            question_type: [
                q.question_id for q in questions if q.question_type.value == question_type
            ]
            for question_type in QUESTION_TYPES
        }
        by_type[ALL_TYPES] = [q.question_id for q in questions]
        by_specification: dict[str, list[str]] = {}
        for question in questions:
            by_specification.setdefault(question.template_id, []).append(question.question_id)
        route_ids = [q.question_id for q in questions if q.answer.kind == "route"]
        return Groups(by_type, dict(sorted(by_specification.items())), route_ids)

    def types(self) -> list[tuple[str, list[str]]]:
        """Return the non-empty type groups, then 'All'."""
        return [(name, ids) for name, ids in self.by_type.items() if ids]


def accuracy_row(run: LoadedRun, group: str, ids: list[str]) -> list[Cell]:
    """Return level, group, n, correct, accuracy, Wilson bounds and mean score."""
    correct = sum(run.scores[q].is_correct for q in ids)
    low, high = wilson_interval(correct, len(ids))
    mean_score = sum(run.scores[q].score for q in ids) / len(ids)
    return [run.name, group, len(ids), correct, correct / len(ids), low, high, mean_score]


ACCURACY_COLUMNS = ["accuracy", "ci95_low", "ci95_high", "mean_score"]


def accuracy_table(
    name: str,
    title: str,
    group_label: str,
    groups: list[tuple[str, list[str]]],
    runs: list[LoadedRun],
) -> Table:
    """Return an accuracy table over groups, wide in Markdown (one column per level)."""
    rows = [accuracy_row(run, group, ids) for group, ids in groups for run in runs]
    markdown_rows = []
    for group, ids in groups:
        cells = [group, str(len(ids))]
        for run in runs:
            _, _, _, _, accuracy, low, high, mean_score = accuracy_row(run, group, ids)
            assert isinstance(accuracy, float) and isinstance(low, float)
            assert isinstance(high, float) and isinstance(mean_score, float)
            cells.append(
                f"{percent(accuracy)} [{percent(low)}, {percent(high)}] ({percent(mean_score)})"
            )
        markdown_rows.append(cells)
    return Table(
        name=name,
        title=title,
        note="Accuracy in percent with the 95% Wilson interval; mean partial score in "
        "parentheses (L2 street sets: set F1; otherwise equal to accuracy).",
        columns=["level", group_label, "n", "correct", *ACCURACY_COLUMNS],
        rows=rows,
        markdown_columns=[group_label, "n", *(run.name for run in runs)],
        markdown_rows=markdown_rows,
    )


def evidence_table(groups: Groups, runs: list[LoadedRun]) -> Table:
    """Return mean evidence recall, share with full recall and share truncated."""
    rows: list[list[Cell]] = []
    for run in runs:
        for group, ids in groups.types():
            recalls = [r for q in ids if (r := run.scores[q].evidence_recall) is not None]
            flags = [t for q in ids if (t := run.predictions[q].context_truncated) is not None]
            rows.append(
                [
                    run.name,
                    group,
                    len(ids),
                    len(recalls),
                    sum(recalls) / len(recalls) if recalls else None,
                    share(sum(r == 1.0 for r in recalls), len(recalls)),
                    share(sum(flags), len(flags)),
                ]
            )
    markdown_rows = [
        [str(row[0]), str(row[1])]
        + [percent(value if isinstance(value, float) else None) for value in row[4:]]
        for row in rows
    ]
    return Table(
        name="evidence_by_type",
        title="Evidence in the context",
        note="Percent of questions with a recorded value. Recall is the share of required "
        "evidence edges present in the context (none for M0); truncated means the context "
        "builder left out material because of the budget.",
        columns=[
            "level",
            "type",
            "n",
            "n_with_recall",
            "mean_evidence_recall",
            "share_full_recall",
            "share_truncated",
        ],
        rows=rows,
        markdown_columns=["Level", "Type", "Mean recall", "Full recall", "Truncated"],
        markdown_rows=markdown_rows,
    )


def error_stage_table(groups: Groups, runs: list[LoadedRun]) -> Table:
    """Return the number of wrong answers per error stage, per level and type."""
    rows: list[list[Cell]] = []
    for run in runs:
        for group, ids in groups.types():
            stages = [run.scores[q].error_stage.value for q in ids]
            wrong = sum(stage != "none" for stage in stages)
            counts: list[Cell] = [stages.count(stage) for stage in ERROR_STAGES]
            rows.append([run.name, group, len(ids), wrong, *counts])
    return Table(
        name="error_stages_by_type",
        title="Error stages of wrong answers",
        note="Counts. A wrong answer goes to the first stage that failed: output format, no "
        "context (M0), entity linking (a named street or ward was not linked), retrieval "
        "(evidence recall below 1), usage (all evidence present).",
        columns=["level", "type", "n", "wrong", *ERROR_STAGES],
        rows=rows,
    )


def conditional_accuracy_table(groups: Groups, runs: list[LoadedRun]) -> Table:
    """Return accuracy among questions whose context held all required evidence."""
    rows: list[list[Cell]] = []
    for run in runs:
        for group, ids in groups.types():
            full = [q for q in ids if run.scores[q].evidence_recall == 1.0]
            correct = sum(run.scores[q].is_correct for q in full)
            low, high = wilson_interval(correct, len(full)) if full else (None, None)
            rows.append(
                [
                    run.name,
                    group,
                    len(ids),
                    len(full),
                    correct,
                    share(correct, len(full)),
                    low,
                    high,
                ]
            )
    markdown_rows = [
        [
            str(row[0]),
            str(row[1]),
            f"{row[4]}/{row[3]}",
            percent(row[5] if isinstance(row[5], float) else None),
        ]
        for row in rows
    ]
    return Table(
        name="accuracy_given_full_recall",
        title="Accuracy when all evidence is in the context",
        note="Correct / questions with full evidence recall. For the non-oracle levels this "
        "is the usage side of the error funnel; M0 has no recall.",
        columns=[
            "level",
            "type",
            "n",
            "n_full_recall",
            "correct_with_full_recall",
            "accuracy_given_full_recall",
            "ci95_low",
            "ci95_high",
        ],
        rows=rows,
        markdown_columns=["Level", "Type", "Correct / full recall", "Accuracy"],
        markdown_rows=markdown_rows,
    )


def route_table(groups: Groups, runs: list[LoadedRun]) -> Table:
    """Return the mean route sub-scores of the L4 route questions per level."""
    ids = groups.route_ids
    rows: list[list[Cell]] = []
    for run in runs:
        values = [
            sum(run.scores[q].sub_scores.get(c, 0.0) for q in ids) / len(ids) if ids else None
            for c in ROUTE_COMPONENTS
        ]
        rows.append([run.name, len(ids), *values])
    return Table(
        name="route_components",
        title="L4 route questions: route components",
        note="Share of route questions (answer kind 'route'). Breaks direction or turn rule: "
        "the streets can be followed in that order only against a one-way direction or "
        "through a forbidden turn.",
        columns=["level", "n", *ROUTE_COMPONENTS],
        rows=rows,
        markdown_columns=["Level", "n", *ROUTE_COMPONENTS],
        markdown_rows=[
            [str(row[0]), str(row[1])]
            + [percent(v if isinstance(v, float) else None) for v in row[2:]]
            for row in rows
        ],
    )


COST_MEASURES: list[tuple[str, Callable[..., float]]] = [
    ("prompt_tokens", lambda p: float(p.prompt_tokens)),
    ("completion_tokens", lambda p: float(p.completion_tokens)),
    ("llm_calls", lambda p: float(p.llm_call_count)),
    ("latency_s", lambda p: float(p.latency_s)),
    ("context_characters", lambda p: float(len(p.context))),
]


def cost_table(runs: list[LoadedRun]) -> Table:
    """Return mean and median cost per question per level."""
    rows: list[list[Cell]] = []
    for run in runs:
        predictions = list(run.predictions.values())
        row: list[Cell] = [run.name, len(predictions)]
        for _, measure in COST_MEASURES:
            values = [measure(p) for p in predictions]
            row += [statistics.fmean(values), statistics.median(values)]
        rows.append(row)
    columns = ["level", "n"] + [
        f"{name}_{kind}" for name, _ in COST_MEASURES for kind in ("mean", "median")
    ]
    markdown_rows = [
        [str(row[0])]
        + [
            f"{row[2 + 2 * i]:.1f} / {row[3 + 2 * i]:.1f}"
            if name in ("llm_calls", "latency_s")
            else f"{row[2 + 2 * i]:.0f} / {row[3 + 2 * i]:.0f}"
            for i, (name, _) in enumerate(COST_MEASURES)
        ]
        for row in rows
        if all(isinstance(cell, float) for cell in row[2:])
    ]
    return Table(
        name="cost",
        title="Cost per question",
        note="Mean / median per question. Tokens and calls include M2's own LightRAG "
        "query calls; latency includes context building.",
        columns=columns,
        rows=rows,
        markdown_columns=["Level", *(name for name, _ in COST_MEASURES)],
        markdown_rows=markdown_rows,
    )


def index_cost_table(index_manifest: dict[str, object]) -> Table:
    """Return the M2 index building cost from its manifest."""
    rows: list[list[Cell]] = []
    for key in INDEX_COST_KEYS:
        value = index_manifest.get(key)
        rows.append([key, value if isinstance(value, int | float | str) else None])
    return Table(
        name="index_cost",
        title="M2 index building cost",
        note=f"From the index manifest of `{index_manifest.get('index_id', '?')}`.",
        columns=["quantity", "value"],
        rows=rows,
    )


def paired_table(groups: Groups, runs: list[LoadedRun]) -> Table:
    """Return the paired outcome counts and exact McNemar p-values per pair and type."""
    rows: list[list[Cell]] = []
    markdown_rows: list[list[str]] = []
    for first, second in itertools.combinations(runs, 2):
        cells = [f"{first.name} vs {second.name}"]
        for group, ids in groups.types():
            a = [first.scores[q].is_correct for q in ids]
            b = [second.scores[q].is_correct for q in ids]
            both = sum(x and y for x, y in zip(a, b, strict=True))
            only_first = sum(x and not y for x, y in zip(a, b, strict=True))
            only_second = sum(y and not x for x, y in zip(a, b, strict=True))
            neither = len(ids) - both - only_first - only_second
            p_value = mcnemar_exact_p_value(only_first, only_second)
            rows.append(
                [
                    first.name,
                    second.name,
                    group,
                    len(ids),
                    both,
                    only_first,
                    only_second,
                    neither,
                    p_value,
                ]
            )
            cells.append(f"{both}/{only_first}/{only_second}/{neither} p={p_value:.3f}")
        markdown_rows.append(cells)
    return Table(
        name="paired_comparisons",
        title="Paired comparisons",
        note="Per cell: both right / only the first / only the second / both wrong, and the "
        "two-sided exact McNemar p-value on the discordant counts. Descriptive, with no "
        "correction for multiple comparisons.",
        columns=[
            "first",
            "second",
            "type",
            "n",
            "both_correct",
            "only_first",
            "only_second",
            "both_wrong",
            "mcnemar_p",
        ],
        rows=rows,
        markdown_columns=["Pair", *(group for group, _ in groups.types())],
        markdown_rows=markdown_rows,
    )


def sanity_table(runs: list[LoadedRun]) -> Table:
    """Return the number of unparseable answers and of node-id answers per level."""
    rows: list[list[Cell]] = []
    for run in runs:
        predictions = list(run.predictions.values())
        rows.append(
            [
                run.name,
                len(predictions),
                sum(p.parsed_answer is None for p in predictions),
                sum(bool(NODE_ID_ANSWER.search(p.raw_response)) for p in predictions),
            ]
        )
    return Table(
        name="answer_sanity",
        title="Answer sanity",
        note="Unparseable: no answer of the expected kind could be read. Node id: the raw "
        'answer contains a quoted local node id such as "n7" instead of a name.',
        columns=["level", "n", "unparseable", "node_id_answers"],
        rows=rows,
    )


def round_tables(
    questions: Sequence[Question],
    runs: Sequence[LoadedRun],
    index_manifest: dict[str, object] | None,
) -> list[Table]:
    """Return all tables of a round, levels in enum order."""
    ordered = level_order(runs)
    groups = Groups.of(questions)
    tables = [
        accuracy_table(
            "accuracy_by_type", "Accuracy by question type", "type", groups.types(), ordered
        ),
        accuracy_table(
            "accuracy_by_specification",
            "Accuracy by specification",
            "specification",
            list(groups.by_specification.items()),
            ordered,
        ),
        evidence_table(groups, ordered),
        error_stage_table(groups, ordered),
        conditional_accuracy_table(groups, ordered),
        route_table(groups, ordered),
        cost_table(ordered),
    ]
    if index_manifest is not None:
        tables.append(index_cost_table(index_manifest))
    tables += [paired_table(groups, ordered), sanity_table(ordered)]
    return tables


def check_runs(
    questions: Sequence[Question], runs: Sequence[LoadedRun], allow_smoke: bool
) -> list[Question]:
    """Check the runs belong together and return the questions they answer.

    Raises:
        ValueError: If a run is a smoke run and ``allow_smoke`` is False, if two runs
            share a level, if runs come from different experiments or benchmarks, or if a
            run does not answer the same questions as the others (all questions of the
            benchmark, unless smoke runs are allowed).
    """
    if not runs:
        raise ValueError("No run directory given.")
    smoke = [run.manifest.run_id for run in runs if run.manifest.smoke]
    if smoke and not allow_smoke:
        raise ValueError(
            f"Smoke runs are not results: {', '.join(smoke)}. Pass --allow-smoke to "
            "tabulate them anyway (never into a results directory of record)."
        )
    levels = [run.manifest.representation for run in runs]
    if len(set(levels)) != len(levels):
        raise ValueError(f"Two runs of the same level: {[level.value for level in levels]}.")
    for attribute in ("experiment_id", "benchmark_version"):
        values = {getattr(run.manifest, attribute) for run in runs}
        if len(values) != 1:
            raise ValueError(f"Runs mix {attribute}: {sorted(values)}.")
    answered = set(runs[0].scores)
    for run in runs:
        if set(run.scores) != answered or set(run.predictions) != answered:
            raise ValueError(f"{run.manifest.run_id} answers other questions than the rest.")
    known = {q.question_id for q in questions}
    if not answered <= known:
        raise ValueError("Runs answer questions that are not in the benchmark.")
    if answered != known and not allow_smoke:
        raise ValueError(f"Runs answer {len(answered)} of the {len(known)} benchmark questions.")
    return [q for q in questions if q.question_id in answered]


def write_round_results(
    directory: Path,
    experiment_id: str,
    questions: Sequence[Question],
    runs: Sequence[LoadedRun],
    index_manifest: dict[str, object] | None,
) -> list[Table]:
    """Write results.md and tables/<name>.csv for every table; return the tables."""
    tables = round_tables(questions, runs, index_manifest)
    table_directory = directory / "tables"
    table_directory.mkdir(parents=True, exist_ok=True)
    smoke = any(run.manifest.smoke for run in runs)
    lines = [
        f"# {experiment_id} results",
        "",
        "Generated by `scripts/analyze_experiment.py` from the runs below. Do not edit by hand.",
        "",
    ]
    if smoke:
        lines += ["**SMOKE RUNS: first questions only. These numbers are not results.**", ""]
    lines += [f"Questions: {len(questions)}. Runs:", ""]
    lines += [f"- {run.name}: `{run.manifest.run_id}`" for run in level_order(runs)]
    lines.append("")
    for item in tables:
        lines += item.markdown()
        item.write_csv(table_directory / f"{item.name}.csv")
    (directory / "results.md").write_text("\n".join(lines), encoding="utf-8")
    return tables
