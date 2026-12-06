"""Draw benchmark v0.4 questions from the candidates of each specification.

Rules (docs/question_set_v0_4_design.md, Sections 2 and 3):

- Explicit quotas per stratum; a stratum with too few usable candidates is an error.
  Strata are filled scarcest first (fewest distinct main entities), so that a broad
  stratum does not use up the entities a narrow one needs.
- Each specification has its own random generator, derived from the seed and the
  specification id, so the draw of one specification never depends on another
  specification's candidates or quotas.
- An entity (street or ward id) is a main entity of at most one question within a
  specification.
- Within a question type, entities are spread over specifications without making
  the draws depend on each other: every entity has an owning specification,
  chosen by rendezvous hashing over the specification ids of the type (the id with
  the highest hash of seed, id and entity). A specification draws candidates whose
  first main entity it owns first, and falls back to the others only when a
  stratum runs short. Whether two specifications still share an entity is
  counted after the draw. Adding or removing a specification of the type changes
  the owner of about 1/k of the entities; changing one specification's candidates
  or quotas changes nothing elsewhere.
- Surface forms are assigned so that the five forms are used equally, by a
  generator derived in the same way.
"""

from __future__ import annotations

import hashlib
import random
from collections.abc import Sequence
from dataclasses import dataclass

from graph_llm.questions.v0_4.candidates import Candidate
from graph_llm.schemas.benchmark_v0_4 import SpecificationPlan

UNSTRATIFIED = ""


def derived_random(seed: int, *parts: str) -> random.Random:
    """Return a random generator determined by the seed and the given labels only."""
    digest = hashlib.sha256("|".join([str(seed), *parts]).encode("utf-8")).digest()
    return random.Random(int.from_bytes(digest[:8], "big"))


def entity_owner(seed: int, entity: str, specification_ids: Sequence[str]) -> str:
    """Return the specification that owns an entity within its type (rendezvous hashing)."""

    def score(specification_id: str) -> bytes:
        return hashlib.sha256(f"{seed}|{specification_id}|{entity}".encode()).digest()

    return max(sorted(specification_ids), key=score)


@dataclass(frozen=True)
class SampleResult:
    """The candidates drawn for one specification."""

    chosen: list[Candidate]
    drawn_from_other_specifications: int


def stratum_pool(
    plan: SpecificationPlan, candidates: Sequence[Candidate], stratum: str
) -> list[Candidate]:
    """Return the candidates of one stratum (all candidates when the plan is unstratified)."""
    if not plan.strata:
        return list(candidates)
    return [candidate for candidate in candidates if candidate.stratum == stratum]


def strata_scarcest_first(
    plan: SpecificationPlan, candidates: Sequence[Candidate], quotas: dict[str, int]
) -> list[str]:
    """Return the strata ordered by how few distinct first main entities they offer.

    A stratum whose candidates cover few entities is filled first, so that a stratum
    with many options does not use up the entities a scarcer stratum needs (ties by
    name, so the order is deterministic).
    """

    def entity_count(stratum: str) -> int:
        return len({c.main_entities[0] for c in stratum_pool(plan, candidates, stratum)})

    return sorted(quotas, key=lambda stratum: (entity_count(stratum), stratum))


def sample_specification(
    plan: SpecificationPlan,
    candidates: Sequence[Candidate],
    seed: int,
    type_specification_ids: Sequence[str],
) -> SampleResult:
    """Draw the questions of one specification.

    Args:
        plan: The question count and stratum quotas.
        candidates: Every valid candidate of the specification, in a deterministic order.
        seed: The benchmark seed.
        type_specification_ids: The planned specification ids of the same question type.

    Raises:
        ValueError: If a stratum has fewer usable candidates than its quota.
    """
    specification_id = plan.specification_id
    rng = derived_random(seed, specification_id, "sample")
    quotas = plan.strata or {UNSTRATIFIED: plan.question_count}
    used: set[str] = set()
    chosen: list[Candidate] = []
    from_others = 0
    for stratum in strata_scarcest_first(plan, candidates, quotas):
        pool = stratum_pool(plan, candidates, stratum)
        rng.shuffle(pool)
        own = [
            candidate
            for candidate in pool
            if entity_owner(seed, candidate.main_entities[0], type_specification_ids)
            == specification_id
        ]
        others = [candidate for candidate in pool if candidate not in own]
        picked = 0
        for candidate in own + others:
            if picked == quotas[stratum]:
                break
            if used & set(candidate.main_entities):
                continue
            chosen.append(candidate)
            used |= set(candidate.main_entities)
            picked += 1
            if candidate not in own:
                from_others += 1
        if picked < quotas[stratum]:
            raise ValueError(
                f"{specification_id}: stratum {stratum!r} has {picked} usable candidates "
                f"for a quota of {quotas[stratum]} ({len(pool)} candidates in the stratum)."
            )
    derived_random(seed, specification_id, "order").shuffle(chosen)
    return SampleResult(chosen=chosen, drawn_from_other_specifications=from_others)


def assign_forms(
    seed: int, specification_id: str, question_count: int, form_count: int
) -> list[int]:
    """Return a surface form index per question, each form used equally often (up to one)."""
    indices = [number % form_count for number in range(question_count)]
    derived_random(seed, specification_id, "forms").shuffle(indices)
    return indices
