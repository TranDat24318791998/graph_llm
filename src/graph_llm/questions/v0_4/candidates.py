"""Candidate records and the registry of benchmark v0.4 specifications.

A specification (docs/question_set_v0_4_design.md, Section 2) is one kind of
question: its enumerator lists every valid slot combination on the frozen graph,
with the answer, the evidence and the features computed by code. Enumerators are
deterministic: the same graph and ward layer give the same candidates in the
same order.
"""

from __future__ import annotations

import hashlib
import random
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field

from graph_llm.graph.ward_layer import WardView
from graph_llm.questions.graph_view import GraphView
from graph_llm.questions.wording import SlotValue
from graph_llm.schemas.question import Answer, EdgeRef, Evidence, QuestionFeatures, QuestionType

LIST_SLOT_SEPARATOR = " | "
# Slots stored in a question but never rendered: the route scorer reads the node ids of
# the start and end junctions from them.
HIDDEN_SLOTS = frozenset({"start_node_ids", "end_node_ids"})

# Askable streets that are never named in a v0.4 question (decided 2026-12-06): bridges
# and bridge approaches are one or two edges and read wrongly as "đường Cầu ...", and
# "Công trường Lam Sơn" is a square name used for a street. They stay in the graph and
# may appear inside answers (sets, routes).
UNNAMEABLE_PREFIXES = ("Cầu ", "Dẫn Cầu ")
UNNAMEABLE_NAMES = frozenset({"Công trường Lam Sơn"})


def is_nameable(view: GraphView, street_id: str) -> bool:
    """Return True if a v0.4 question may name this street in a slot.

    Nameable = askable (``GraphView.is_askable``), not a bridge or bridge approach,
    and not one of ``UNNAMEABLE_NAMES``. ``GraphView.is_askable`` itself is unchanged
    because benchmark v0.3 uses it.
    """
    if not view.is_askable(street_id):
        return False
    name = view.streets[street_id].display_name
    return not name.startswith(UNNAMEABLE_PREFIXES) and name not in UNNAMEABLE_NAMES


def nameable_street_ids(view: GraphView) -> list[str]:
    """Return the nameable streets in a stable order."""
    return sorted(street_id for street_id in view.streets if is_nameable(view, street_id))


def stable_random(*parts: str) -> random.Random:
    """Return a random generator fixed by the given labels, for deterministic enumerators."""
    digest = hashlib.sha256("|".join(parts).encode("utf-8")).digest()
    return random.Random(int.from_bytes(digest[:8], "big"))


@dataclass(frozen=True)
class Candidate:
    """One valid question of a specification, before sampling and wording.

    ``main_entities`` are the street or ward ids the question is about. The
    sampler never uses an entity twice within a specification, and avoids using it
    in two specifications of the same type.
    """

    specification_id: str
    slots: dict[str, SlotValue]
    answer: Answer
    evidence: Evidence
    features: QuestionFeatures
    main_entities: tuple[str, ...]
    stratum: str = ""
    hidden_slots: dict[str, str] = field(default_factory=dict)

    def stored_slots(self) -> dict[str, str]:
        """Return the slots as stored in a Question: list values joined by " | ".

        Hidden slots (``HIDDEN_SLOTS``, for example the node ids the route scorer
        needs) are stored with them but never rendered into the text.
        """
        stored = {
            slot: value if isinstance(value, str) else LIST_SLOT_SEPARATOR.join(value)
            for slot, value in self.slots.items()
        }
        return stored | self.hidden_slots


Enumerator = Callable[[GraphView, WardView], list[Candidate]]


@dataclass(frozen=True)
class Specification:
    """A registered specification: its question type and its enumerator."""

    specification_id: str
    question_type: QuestionType
    enumerate: Enumerator


@dataclass
class Registry:
    """Specifications by id."""

    specifications: dict[str, Specification] = field(default_factory=dict)

    def register(
        self, specification_id: str, question_type: QuestionType
    ) -> Callable[[Enumerator], Enumerator]:
        """Return a decorator that registers an enumerator under a specification id."""

        def decorator(function: Enumerator) -> Enumerator:
            if specification_id in self.specifications:
                raise ValueError(f"Specification {specification_id} is registered twice.")
            self.specifications[specification_id] = Specification(
                specification_id, question_type, function
            )
            return function

        return decorator

    def get(self, specification_id: str) -> Specification:
        """Return a registered specification.

        Raises:
            KeyError: If no enumerator is registered under this id.
        """
        if specification_id not in self.specifications:
            raise KeyError(f"No enumerator is registered for {specification_id}.")
        return self.specifications[specification_id]


REGISTRY = Registry()


def make_evidence(edges: Sequence[EdgeRef]) -> Evidence:
    """Return evidence made of unique edges and their end nodes, in a stable order."""
    unique_edges = sorted(
        set(edges), key=lambda edge: (edge.source_node_id, edge.target_node_id, edge.key)
    )
    nodes = sorted(
        {node for edge in unique_edges for node in (edge.source_node_id, edge.target_node_id)}
    )
    return Evidence(node_ids=nodes, edges=unique_edges)
