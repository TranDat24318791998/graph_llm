"""Schemas of the benchmark v0.4 configuration and its build report."""

from datetime import datetime
from typing import Self

from pydantic import Field, model_validator

from graph_llm.schemas.base import StrictModel


class SpecificationPlan(StrictModel):
    """How many questions one specification contributes, and how they are stratified."""

    specification_id: str
    question_count: int = Field(ge=1)
    strata: dict[str, int] = Field(
        default_factory=dict,
        description="Questions per stratum; the quotas sum to question_count. Empty: one "
        "unstratified draw.",
    )

    @model_validator(mode="after")
    def quotas_add_up(self) -> Self:
        """Check that the stratum quotas are positive and sum to the question count."""
        if self.strata:
            if any(quota < 1 for quota in self.strata.values()):
                raise ValueError(f"{self.specification_id}: every stratum quota must be >= 1.")
            if sum(self.strata.values()) != self.question_count:
                raise ValueError(
                    f"{self.specification_id}: strata sum to {sum(self.strata.values())}, "
                    f"not {self.question_count}."
                )
        return self


class BenchmarkV04Config(StrictModel):
    """Everything that defines how benchmark v0.4 is generated (no LLM is involved)."""

    benchmark_version: str
    graph_version: str
    ward_layer_id: str
    split: str = Field(description="Split label of every question, for example 'development'.")
    seed: int
    wording_files: list[str] = Field(min_length=1)
    specifications: list[SpecificationPlan] = Field(min_length=1)

    @model_validator(mode="after")
    def specification_ids_are_unique(self) -> Self:
        """Check that no specification is planned twice."""
        ids = [plan.specification_id for plan in self.specifications]
        if len(set(ids)) != len(ids):
            raise ValueError(f"A specification is planned twice: {ids}.")
        return self


class SpecificationReport(StrictModel):
    """What the build did for one specification."""

    specification_id: str
    candidate_count: int
    candidates_by_stratum: dict[str, int]
    drawn_by_stratum: dict[str, int]
    drawn_from_other_specifications: int = Field(
        description="Questions whose main entity is owned by another specification of the "
        "type (the stratum ran short of the specification's own entities)."
    )
    reused_within_type: int = Field(
        description="Questions whose main entity is also a main entity of a question of "
        "another specification of the same type."
    )
    forms_used: dict[int, int]


class BuildReport(StrictModel):
    """The build report of a benchmark v0.4 run (dry run or frozen build)."""

    benchmark_version: str
    question_count: int
    specifications: list[SpecificationReport]


class BenchmarkV04Manifest(StrictModel):
    """Provenance of a frozen benchmark v0.4 directory."""

    benchmark_version: str
    split: str
    seed: int
    created_at: datetime
    graph_version: str
    graph_graphml_sha256: str
    graph_streets_sha256: str
    graph_junctions_sha256: str
    ward_layer_id: str
    ward_edge_wards_sha256: str
    ward_street_wards_sha256: str
    config_path: str
    config_sha256: str
    wording_files_sha256: dict[str, str] = Field(description="Wording file path -> sha256.")
    questions_sha256: str
    build_report_sha256: str
    question_count: int
    counts_by_type: dict[str, int]
    counts_by_specification: dict[str, int]
