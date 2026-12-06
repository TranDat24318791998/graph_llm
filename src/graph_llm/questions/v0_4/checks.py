"""Automatic checks that every benchmark v0.4 build runs (design Section 2, step 5).

The checks fail loudly: one error listing every problem found.

1. Wording: the question text is its surface form with the stored slots filled in,
   so every slot's rendered text is in the question; street slot values are
   nameable streets (``candidates.is_nameable``), ward slot values askable wards,
   place slot values names of places; list slots name regular streets.
2. Gold answer: the scorer accepts the stored answer as a prediction.
3. Evidence: non-empty, and every edge and node lies in the graph.
4. No two questions have the same specification and slot values.
5. No two questions have the same text.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from graph_llm.evaluation.scoring import score_answer, strip_ward_prefix
from graph_llm.graph.ward_layer import WardView
from graph_llm.questions.graph_view import GraphView
from graph_llm.questions.v0_4.candidates import HIDDEN_SLOTS, LIST_SLOT_SEPARATOR, is_nameable
from graph_llm.questions.wording import SlotKind, SlotValue, render_form, slot_kind
from graph_llm.representations.linker import StreetLinker
from graph_llm.schemas.question import Question
from graph_llm.schemas.wording import SpecificationWording


class QuestionCheckError(ValueError):
    """Raised when a built question set fails an automatic check."""


def slot_values(stored: Mapping[str, str]) -> dict[str, SlotValue]:
    """Turn stored slots back into render values: list slots are split on " | "."""
    values: dict[str, SlotValue] = {}
    for slot, text in stored.items():
        kind = slot_kind(slot)
        list_kinds = (SlotKind.STREET_LIST, SlotKind.ROUTE)
        values[slot] = text.split(LIST_SLOT_SEPARATOR) if kind in list_kinds else text
    return values


@dataclass(frozen=True)
class NameSets:
    """The names that slot values may take."""

    nameable_streets: set[str]
    regular_streets: set[str]
    askable_wards: set[str]
    places: set[str]


def wording_problems(
    question: Question, wordings: Mapping[str, SpecificationWording], names: NameSets
) -> list[str]:
    """Return the problems of one question's text and slot values."""
    problems = []
    wording = wordings.get(question.template_id)
    index = question.surface_form_index
    if wording is None or index is None or not 0 <= index < len(wording.forms):
        return [f"{question.question_id}: no surface form {index} for {question.template_id}"]
    if question.template_text != wording.forms[index]:
        problems.append(f"{question.question_id}: template_text is not surface form {index}")
    rendered_slots = {
        slot: text for slot, text in question.slots.items() if slot not in HIDDEN_SLOTS
    }
    if set(rendered_slots) != set(wording.slots):
        return problems + [f"{question.question_id}: slots {sorted(question.slots)} differ"]
    values = slot_values(rendered_slots)
    if render_form(question.template_text, values) != question.text:
        problems.append(f"{question.question_id}: text is not the rendered surface form")
    for slot, value in values.items():
        kind = slot_kind(slot)
        if kind is SlotKind.STREET and value not in names.nameable_streets:
            problems.append(f"{question.question_id}: {slot}={value!r} is not a nameable street")
        if kind is SlotKind.WARD and value not in names.askable_wards:
            problems.append(f"{question.question_id}: {slot}={value!r} is not an askable ward")
        if slot == "place" and value not in names.places:
            problems.append(f"{question.question_id}: {slot}={value!r} is not a place")
        if kind in (SlotKind.STREET_LIST, SlotKind.ROUTE):
            unknown = [name for name in value if name not in names.regular_streets]
            if unknown:
                problems.append(f"{question.question_id}: {slot} names unknown streets {unknown}")
    return problems


def evidence_problems(question: Question, view: GraphView) -> list[str]:
    """Return the problems of one question's evidence."""
    evidence = question.evidence
    if not evidence.edges:
        return [f"{question.question_id}: evidence has no edge"]
    problems = []
    for edge in evidence.edges:
        if not view.graph.has_edge(edge.source_node_id, edge.target_node_id, edge.key):
            problems.append(f"{question.question_id}: evidence edge {edge} is not in the graph")
    for node in evidence.node_ids:
        if node not in view.graph:
            problems.append(f"{question.question_id}: evidence node {node} is not in the graph")
    return problems


def check_questions(
    questions: Sequence[Question],
    view: GraphView,
    wards: WardView,
    wordings: Mapping[str, SpecificationWording],
) -> None:
    """Run every automatic check on a question set.

    Raises:
        QuestionCheckError: Listing every problem, if there is any.
    """
    names = NameSets(
        nameable_streets={
            street.display_name
            for street_id, street in view.streets.items()
            if is_nameable(view, street_id)
        },
        regular_streets={
            street.display_name
            for street_id, street in view.streets.items()
            if view.is_regular_street(street_id)
        },
        askable_wards={
            strip_ward_prefix(wards.ward_name(ward_id)) for ward_id in wards.askable_ward_ids
        },
        places={name for junction in view.junctions.values() for name in junction.place_names},
    )
    linker = StreetLinker.from_view(view)
    problems: list[str] = []
    for question in questions:
        problems += wording_problems(question, wordings, names)
        correct, _, _ = score_answer(view, linker, question, question.answer)
        if not correct:
            problems.append(f"{question.question_id}: the scorer rejects the gold answer")
        problems += evidence_problems(question, view)
    keys = Counter(
        (question.template_id, tuple(sorted(question.slots.items()))) for question in questions
    )
    problems += [f"duplicate specification and slots: {key}" for key, n in keys.items() if n > 1]
    texts = Counter(question.text for question in questions)
    problems += [f"duplicate text: {text!r}" for text, n in texts.items() if n > 1]
    if problems:
        raise QuestionCheckError(
            f"{len(problems)} problems in {len(questions)} questions:\n" + "\n".join(problems)
        )
