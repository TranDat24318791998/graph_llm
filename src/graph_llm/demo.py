"""Interactive demo of the M1 and M3T context builders. Not an experiment.

The demo answers one question at a time with the settings of an experiment config
(corpus, context budget, answering prompt, endpoints) and shows each step: the context
given to the LLM, the raw answer, and, for a benchmark question, the score. It writes
no run directory and uses its own response cache, so it never touches the results of a
run. A free-text question has no reference answer and is therefore not scored.

``scripts/demo_streamlit.py`` is the user interface; everything else lives here.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path

import yaml

from graph_llm.evaluation.answering import build_messages, parse_answer
from graph_llm.evaluation.runner import (
    PROCESSED_DATA_DIRECTORY,
    RAW_DATA_DIRECTORY,
    attribute_error,
    embedding_endpoint,
    evidence_recall,
    first_per_specification,
    load_corpus_for,
    load_questions,
    v0_4_resources,
)
from graph_llm.evaluation.scoring import score_answer, strip_ward_prefix
from graph_llm.graph.ward_layer import WardView
from graph_llm.llm.client import LLMClient
from graph_llm.names.normalize import name_key
from graph_llm.questions.graph_view import GraphView, load_graph_view
from graph_llm.representations.corpus_store import Corpus
from graph_llm.representations.graph_linked_text import graph_linked_context
from graph_llm.representations.linker import QuestionLinker, StreetLinker
from graph_llm.representations.text_rag import retrieve_chunk_context
from graph_llm.schemas.experiment import ExperimentConfig
from graph_llm.schemas.prompt import AnswerPromptConfig
from graph_llm.schemas.question import Answer, EdgeRef, Question
from graph_llm.schemas.run import ErrorStage, Representation

DEMO_CACHE_PATH = Path(".cache/llm_cache_demo.sqlite")
DEMO_REPRESENTATIONS = (Representation.M1_TEXT_RAG, Representation.M3_GRAPH_LINKED_TEXT)


@dataclass(frozen=True)
class DemoResources:
    """Everything the demo loads once: settings, graph, ward layer, corpus and questions.

    It holds no client: an ``LLMClient`` owns a SQLite connection that must stay in the
    thread that opened it, so clients are created per call.
    """

    config: ExperimentConfig
    prompt: AnswerPromptConfig
    view: GraphView
    wards: WardView
    corpus: Corpus
    question_linker: QuestionLinker
    scoring_linker: StreetLinker
    ward_ids_by_name: dict[str, int]
    questions: list[Question]


@dataclass(frozen=True)
class DemoContext:
    """The context of one question under one representation, and how it was found."""

    representation: Representation
    text: str
    covered_edges: set[EdgeRef]
    truncated: bool
    linked_street_ids: set[str] | None
    linked_ward_ids: set[int] | None
    linked_street_names: list[str]
    linked_ward_names: list[str]
    seconds: float


@dataclass(frozen=True)
class DemoAnswer:
    """The LLM's answer to one question with one context."""

    raw_response: str
    parsed: Answer | None
    prompt_tokens: int
    completion_tokens: int
    latency_s: float
    cached: bool


@dataclass(frozen=True)
class DemoEvaluation:
    """The score of one answer to a benchmark question."""

    is_correct: bool
    score: float
    sub_scores: dict[str, float]
    evidence_recall: float | None
    error_stage: ErrorStage


def load_demo_resources(config_path: Path) -> DemoResources:
    """Load the experiment settings and the frozen data they name.

    Raises:
        ValueError: If the config names no ward layer (the demo supports benchmark v0.4
            and later), or the corpus was embedded by another model than the endpoint's.
    """
    config = ExperimentConfig.model_validate(
        yaml.safe_load(config_path.read_text(encoding="utf-8"))
    )
    prompt = AnswerPromptConfig.model_validate(
        yaml.safe_load(Path(config.prompt_config_path).read_text(encoding="utf-8"))
    )
    view = load_graph_view(PROCESSED_DATA_DIRECTORY, RAW_DATA_DIRECTORY, config.graph_version)
    resources = v0_4_resources(config, view)
    wards = resources.wards
    ward_ids_by_name = {
        name_key(strip_ward_prefix(wards.ward_name(ward_id))): ward_id for ward_id in wards.wards
    }
    return DemoResources(
        config=config,
        prompt=prompt,
        view=view,
        wards=wards,
        corpus=load_corpus_for(config),
        question_linker=resources.question_linker,
        scoring_linker=StreetLinker.from_view(view),
        ward_ids_by_name=ward_ids_by_name,
        questions=load_questions(config.benchmark_version),
    )


def sample_questions(resources: DemoResources) -> list[Question]:
    """Return one benchmark question per specification, in benchmark order."""
    return first_per_specification(resources.questions, 1)


def answer_kinds(resources: DemoResources) -> list[str]:
    """Return the answer kinds the answering prompt has a format for."""
    return sorted(resources.prompt.answer_formats)


def build_context(
    resources: DemoResources, representation: Representation, question_text: str
) -> DemoContext:
    """Build the context of a question as the runner does for M1 or M3T.

    M1 embeds the question through the embedding endpoint and takes the most similar
    chunks. M3T links the streets and wards named in the question and reads the corpus
    documents in graph order. Both stop at the experiment's context budget.

    Raises:
        ValueError: If the representation is not M1 or M3T.
    """
    config = resources.config
    started = time.perf_counter()
    if representation is Representation.M1_TEXT_RAG:
        embedding_client = LLMClient(embedding_endpoint(config), DEMO_CACHE_PATH)
        retrieved = retrieve_chunk_context(
            embedding_client,
            resources.corpus.manifest.embedding_model,
            resources.corpus,
            question_text,
            config.m1_top_k,
            config.context_budget_characters,
        )
        street_ids: set[str] | None = None
        ward_ids: set[int] | None = None
    elif representation is Representation.M3_GRAPH_LINKED_TEXT:
        links = resources.question_linker.link(question_text)
        street_ids, ward_ids = links.street_ids, links.ward_ids
        retrieved = graph_linked_context(
            resources.view,
            resources.corpus,
            street_ids,
            config.m3t_hops,
            config.context_budget_characters,
            resources.wards,
            ward_ids,
        )
    else:
        raise ValueError(f"The demo covers M1 and M3T, not {representation.value}.")
    return DemoContext(
        representation=representation,
        text=retrieved.text,
        covered_edges=retrieved.covered,
        truncated=retrieved.truncated,
        linked_street_ids=street_ids,
        linked_ward_ids=ward_ids,
        linked_street_names=sorted(
            resources.view.streets[street_id].display_name for street_id in street_ids or ()
        ),
        linked_ward_names=sorted(resources.wards.ward_name(ward_id) for ward_id in ward_ids or ()),
        seconds=time.perf_counter() - started,
    )


def answer_messages(
    prompt: AnswerPromptConfig, question_text: str, answer_kind: str, context_text: str
) -> list[dict[str, str]]:
    """Return the chat messages for a free-text question, in the shared prompt's form."""
    user = prompt.user.format(
        context=context_text.strip() or prompt.empty_context,
        question=question_text,
        answer_format=prompt.answer_formats[answer_kind],
    )
    return [{"role": "system", "content": prompt.system}, {"role": "user", "content": user}]


def ask(
    resources: DemoResources,
    question: Question | None,
    question_text: str,
    answer_kind: str,
    context_text: str,
) -> DemoAnswer:
    """Ask the answering LLM and parse its output.

    A benchmark question goes through the runner's own ``build_messages``; a free-text
    question (``question`` is None) uses the same prompt with the chosen answer kind.
    """
    kind: str = question.answer.kind if question is not None else answer_kind
    if question is not None:
        messages = build_messages(resources.prompt, question, context_text)
    else:
        messages = answer_messages(resources.prompt, question_text, kind, context_text)
    client = LLMClient(resources.config.answer_llm, DEMO_CACHE_PATH)
    result = client.chat(messages)
    return DemoAnswer(
        raw_response=result.text,
        parsed=parse_answer(kind, result.text),
        prompt_tokens=result.prompt_tokens,
        completion_tokens=result.completion_tokens,
        latency_s=result.latency_s,
        cached=result.cached,
    )


def evaluate(
    resources: DemoResources, question: Question, context: DemoContext, answer: DemoAnswer
) -> DemoEvaluation:
    """Score an answer to a benchmark question and name the stage of a wrong answer."""
    correct, score, sub_scores = score_answer(
        resources.view, resources.scoring_linker, question, answer.parsed
    )
    recall = evidence_recall(question, context.covered_edges)
    stage = attribute_error(
        context.representation,
        question,
        answer.parsed is not None,
        correct,
        recall,
        context.linked_street_ids,
        resources.scoring_linker,
        context.linked_ward_ids,
        resources.ward_ids_by_name,
    )
    return DemoEvaluation(correct, score, sub_scores, recall, stage)
