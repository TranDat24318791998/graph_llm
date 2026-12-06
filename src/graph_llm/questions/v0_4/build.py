"""Build benchmark v0.4 questions: enumerate, sample, render, check.

No LLM is involved: answers and evidence come from the enumerators, the text from
the surface forms. The automatic checks always run and fail loudly.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Collection, Mapping
from dataclasses import dataclass
from pathlib import Path

import yaml

import graph_llm.questions.v0_4.l1  # noqa: F401  (registers the L1 specifications)
import graph_llm.questions.v0_4.l2  # noqa: F401  (registers the L2 specifications)
import graph_llm.questions.v0_4.l3  # noqa: F401  (registers the L3 specifications)
import graph_llm.questions.v0_4.l4  # noqa: F401  (registers the L4 specifications)
import graph_llm.questions.v0_4.l5  # noqa: F401  (registers the L5 specifications)
from graph_llm.graph.ward_layer import WardView
from graph_llm.questions.graph_view import GraphView
from graph_llm.questions.v0_4.candidates import REGISTRY, Candidate
from graph_llm.questions.v0_4.checks import check_questions
from graph_llm.questions.v0_4.sampling import assign_forms, sample_specification
from graph_llm.questions.wording import render_question
from graph_llm.schemas.benchmark_v0_4 import (
    BenchmarkV04Config,
    BuildReport,
    SpecificationPlan,
    SpecificationReport,
)
from graph_llm.schemas.question import Question, QuestionType
from graph_llm.schemas.wording import SpecificationWording


def load_benchmark_v0_4_config(path: Path) -> BenchmarkV04Config:
    """Read and validate a benchmark v0.4 config."""
    return BenchmarkV04Config.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))


@dataclass(frozen=True)
class BuildResult:
    """The questions of a build and its report."""

    questions: list[Question]
    report: BuildReport


def type_of(plan: SpecificationPlan) -> QuestionType:
    """Return the question type of a planned specification."""
    return REGISTRY.get(plan.specification_id).question_type


def make_question(
    config: BenchmarkV04Config,
    question_type: QuestionType,
    wording: SpecificationWording,
    candidate: Candidate,
    number: int,
    form_index: int,
) -> Question:
    """Render one drawn candidate into a question record."""
    rendered = render_question(wording, form_index, candidate.slots)
    return Question(
        question_id=f"{candidate.specification_id}_{number:03d}",
        benchmark_version=config.benchmark_version,
        question_type=question_type,
        template_id=candidate.specification_id,
        template_text=rendered.form,
        text=rendered.text,
        slots=candidate.stored_slots(),
        answer=candidate.answer,
        evidence=candidate.evidence,
        features=candidate.features,
        surface_form_index=rendered.surface_form_index,
    )


def build_questions(
    config: BenchmarkV04Config,
    view: GraphView,
    wards: WardView,
    wordings: Mapping[str, SpecificationWording],
    question_types: Collection[QuestionType] | None = None,
) -> BuildResult:
    """Build the planned questions of the given types (all types if None) and check them.

    Raises:
        ValueError: If a stratum is short of candidates.
        QuestionCheckError: If an automatic check fails.
    """
    plans = [
        plan
        for plan in config.specifications
        if question_types is None or type_of(plan) in question_types
    ]
    ids_by_type: dict[QuestionType, list[str]] = defaultdict(list)
    for plan in config.specifications:
        ids_by_type[type_of(plan)].append(plan.specification_id)
    questions: list[Question] = []
    drawn: dict[str, list[Candidate]] = {}
    partial_reports: dict[str, SpecificationReport] = {}
    for plan in plans:
        question_type = type_of(plan)
        candidates = REGISTRY.get(plan.specification_id).enumerate(view, wards)
        result = sample_specification(plan, candidates, config.seed, ids_by_type[question_type])
        wording = wordings[plan.specification_id]
        forms = assign_forms(
            config.seed, plan.specification_id, len(result.chosen), len(wording.forms)
        )
        for number, (candidate, form_index) in enumerate(
            zip(result.chosen, forms, strict=True), start=1
        ):
            questions.append(
                make_question(config, question_type, wording, candidate, number, form_index)
            )
        drawn[plan.specification_id] = result.chosen
        partial_reports[plan.specification_id] = SpecificationReport(
            specification_id=plan.specification_id,
            candidate_count=len(candidates),
            candidates_by_stratum=dict(sorted(Counter(c.stratum for c in candidates).items())),
            drawn_by_stratum=dict(sorted(Counter(c.stratum for c in result.chosen).items())),
            drawn_from_other_specifications=result.drawn_from_other_specifications,
            reused_within_type=0,
            forms_used=dict(sorted(Counter(forms).items())),
        )
    check_unique_entities_across_type(plans, drawn)
    reports = []
    for plan in plans:
        reused = reuse_within_type(plan.specification_id, drawn, ids_by_type[type_of(plan)])
        reports.append(
            partial_reports[plan.specification_id].model_copy(update={"reused_within_type": reused})
        )
    check_questions(questions, view, wards, wordings)
    report = BuildReport(
        benchmark_version=config.benchmark_version,
        question_count=len(questions),
        specifications=reports,
    )
    return BuildResult(questions=questions, report=report)


def reuse_within_type(
    specification_id: str, drawn: Mapping[str, list[Candidate]], type_ids: Collection[str]
) -> int:
    """Count the questions of a specification whose main entity another specification also uses."""
    elsewhere = {
        entity
        for other_id in type_ids
        if other_id != specification_id and other_id in drawn
        for candidate in drawn[other_id]
        for entity in candidate.main_entities
    }
    return sum(
        1 for candidate in drawn[specification_id] if elsewhere & set(candidate.main_entities)
    )


# Question types in which a main entity may be used by at most one question of the whole
# type (an L4 endpoint pair is asked about once across L4).
STRICT_TYPES = frozenset({QuestionType.L4_ROUTE})


def check_unique_entities_across_type(
    plans: Collection[SpecificationPlan], drawn: Mapping[str, list[Candidate]]
) -> None:
    """Fail if two specifications of a strict type drew the same main entity.

    Raises:
        ValueError: Listing the shared entities.
    """
    owners: dict[tuple[QuestionType, str], set[str]] = defaultdict(set)
    for plan in plans:
        question_type = type_of(plan)
        if question_type not in STRICT_TYPES:
            continue
        for candidate in drawn[plan.specification_id]:
            for entity in candidate.main_entities:
                owners[(question_type, entity)].add(plan.specification_id)
    shared = {key: ids for key, ids in owners.items() if len(ids) > 1}
    if shared:
        raise ValueError(f"Main entities used by several specifications of a type: {shared}")
