"""Schemas for benchmark questions, their answers and their required evidence."""

from enum import StrEnum
from typing import Annotated, Literal, Self

from pydantic import Field, model_validator

from graph_llm.schemas.base import StrictModel


class QuestionType(StrEnum):
    """The five question types of the benchmark, ordered by difficulty."""

    L1_ATTRIBUTE = "L1"
    L2_ADJACENCY = "L2"
    L3_MULTI_STEP = "L3"
    L4_ROUTE = "L4"
    L5_AGGREGATION = "L5"


class EdgeRef(StrictModel):
    """Reference to one directed edge of the ground-truth OSM graph.

    OSMnx stores the road network as a MultiDiGraph, so an edge is identified
    by its source node, target node and a key that separates parallel edges.
    """

    source_node_id: int
    target_node_id: int
    key: int = 0


class Evidence(StrictModel):
    """The nodes and edges of the ground-truth graph needed to answer a question."""

    node_ids: list[int] = Field(default_factory=list)
    edges: list[EdgeRef] = Field(default_factory=list)


class EntityLinkingChallenge(StrEnum):
    """A reason why a street named in a question is hard to match to the graph."""

    DUPLICATE_NAME = "duplicate_name"
    ABBREVIATED_NAME = "abbreviated_name"


class QuestionFeatures(StrictModel):
    """Structural properties of a question, computed by code when it is generated.

    They are recorded for every question so that any RQ4 method direction can be
    developed later without regenerating the benchmark.
    """

    hop_count: int = Field(
        ge=0,
        description="Number of edge traversals needed to reach the answer from the named entities.",
    )
    requires_computation: bool = Field(
        description="True if the answer needs arithmetic, counting or path search over the graph."
    )
    depends_on_edge_direction: bool = Field(
        description="True if reversing the direction of an evidence edge would change the answer."
    )
    entity_linking_challenges: list[EntityLinkingChallenge] = Field(default_factory=list)
    uses_turn_restrictions: bool = Field(
        default=False, description="True if the answer depends on a turn restriction (v0.4)."
    )
    uses_ward_membership: bool = Field(
        default=False, description="True if the answer depends on which ward a street is in (v0.4)."
    )
    named_entity_count: int | None = Field(
        default=None, ge=0, description="Streets, wards and places named in the question (v0.4)."
    )
    answer_changes_without_turn_rules: bool | None = Field(
        default=None,
        description="Routes: True if ignoring turn restrictions changes the answer (v0.4).",
    )
    answer_changes_without_directions: bool | None = Field(
        default=None,
        description="Routes: True if ignoring one-way directions changes the answer (v0.4).",
    )


class BooleanAnswer(StrictModel):
    """Yes/no answer, for example whether a street is one-way."""

    kind: Literal["boolean"] = "boolean"
    value: bool


class StreetNameAnswer(StrictModel):
    """A single street name."""

    kind: Literal["street_name"] = "street_name"
    street_name: str


class StreetSetAnswer(StrictModel):
    """An unordered set of street names, scored with set F1."""

    kind: Literal["street_set"] = "street_set"
    street_names: list[str]


class NumberAnswer(StrictModel):
    """A numeric answer such as a count or a length."""

    kind: Literal["number"] = "number"
    value: float
    relative_tolerance: float = Field(
        default=0.0,
        ge=0.0,
        description="Correct within this share of the expected value; 0.0 means exact.",
    )


class WardNameAnswer(StrictModel):
    """The name of one ward, without the word "phường" (for example "Bến Thành")."""

    kind: Literal["ward_name"] = "ward_name"
    ward_name: str


CHOICE_LABEL_PATTERN = r"^[a-z]$"


class ChoiceAnswer(StrictModel):
    """One of the options listed in the question text, identified by its letter."""

    kind: Literal["choice"] = "choice"
    label: str = Field(pattern=CHOICE_LABEL_PATTERN, description="One lower-case letter.")
    labels: list[str] = Field(
        default_factory=list,
        description="The valid labels of the question, in order. Ground-truth answers only.",
    )

    @model_validator(mode="after")
    def label_is_one_of_the_labels(self) -> Self:
        """Check that the labels are single letters and contain the answer."""
        for label in self.labels:
            if len(label) != 1 or not "a" <= label <= "z":
                raise ValueError(f"Choice label {label!r} is not one lower-case letter.")
        if self.labels and self.label not in self.labels:
            raise ValueError(f"Choice {self.label!r} is not among the labels {self.labels}.")
        return self


class RouteAnswer(StrictModel):
    """A route as an ordered street sequence with its total length."""

    kind: Literal["route"] = "route"
    street_names: list[str]
    length_m: float
    node_path: list[int] = Field(
        default_factory=list,
        description="Node ids along the route. Set for ground-truth answers only.",
    )


Answer = Annotated[
    BooleanAnswer
    | StreetNameAnswer
    | StreetSetAnswer
    | NumberAnswer
    | RouteAnswer
    | WardNameAnswer
    | ChoiceAnswer,
    Field(discriminator="kind"),
]


class Question(StrictModel):
    """One benchmark question with its computed answer and required evidence."""

    question_id: str
    benchmark_version: str
    question_type: QuestionType
    template_id: str = Field(description="Template id (v0.2, v0.3) or specification id (v0.4).")
    template_text: str = Field(
        description="Question as produced by the template (v0.2, v0.3), or the chosen surface "
        "form with its slots unfilled (v0.4)."
    )
    text: str = Field(description="The question shown to the LLM (paraphrased or rendered).")
    surface_form_index: int | None = Field(
        default=None, ge=0, description="Index of the surface form used (v0.4); None before."
    )
    slots: dict[str, str] = Field(
        default_factory=dict,
        description="Template slot values, for example the sampled street names.",
    )
    answer: Answer = Field(description="Ground truth, always computed from the graph by code.")
    evidence: Evidence
    features: QuestionFeatures
