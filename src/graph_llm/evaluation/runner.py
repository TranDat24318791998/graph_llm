"""Run one representation over a benchmark and write an immutable run directory.

A run directory holds manifest.json, predictions.jsonl, scores.jsonl and
metrics.json (see experiments/README.md). Every representation goes through the
same steps: build a context, ask the answering LLM with the shared prompt, parse,
score, and attribute errors to a pipeline stage.
"""

from __future__ import annotations

import hashlib
import subprocess
import time
from collections import Counter, defaultdict
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import yaml

from graph_llm.evaluation.answering import build_messages, parse_answer
from graph_llm.evaluation.scoring import score_answer, strip_ward_prefix
from graph_llm.graph.ward_layer import WardView, load_ward_view
from graph_llm.llm.client import DEFAULT_CACHE_PATH, LLMClient
from graph_llm.names.normalize import name_key
from graph_llm.questions.graph_view import GraphView, load_graph_view
from graph_llm.questions.v0_4.candidates import HIDDEN_SLOTS, LIST_SLOT_SEPARATOR
from graph_llm.questions.wording import SlotKind, slot_kind
from graph_llm.representations.corpus_store import Corpus, load_corpus
from graph_llm.representations.corpus_versions import corpus_statements, text_version_of
from graph_llm.representations.graph_linked_text import graph_linked_chunks, graph_linked_context
from graph_llm.representations.lightrag_m2 import LightRAGQuerySettings, LightRAGRetriever
from graph_llm.representations.linker import QuestionLinker, StreetLinker, WardLinker
from graph_llm.representations.oracle import oracle_graph, oracle_text
from graph_llm.representations.subgraph import (
    NodeNaming,
    build_subgraph_context,
    serialize_subgraph,
)
from graph_llm.representations.text_rag import retrieve_chunk_context, retrieve_chunks
from graph_llm.schemas.experiment import ExperimentConfig, GroupMetrics, RunMetrics
from graph_llm.schemas.llm import LLMEndpointConfig
from graph_llm.schemas.prompt import AnswerPromptConfig
from graph_llm.schemas.question import EdgeRef, Question
from graph_llm.schemas.run import ErrorStage, Prediction, Representation, RunManifest, Score

PROCESSED_DATA_DIRECTORY = Path("data/processed")
RAW_DATA_DIRECTORY = Path("data/raw")
BENCHMARK_DIRECTORY = Path("data/benchmark")
LIGHTRAG_DIRECTORY = Path("data/processed/lightrag")
RUNS_DIRECTORY = Path("runs")
SMOKE_RUNS_DIRECTORY = Path("runs_smoke")
SMOKE_CACHE_PATH = Path(".cache/llm_cache_smoke.sqlite")
NON_STREET_SLOTS = {"start_node_ids", "end_node_ids", "threshold_m"}


@dataclass(frozen=True)
class RetrievedContext:
    """The context of one question and what it cost to build."""

    text: str
    covered_edges: set[EdgeRef] | None
    linked_street_ids: set[str] | None
    llm_calls: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    linked_ward_ids: set[int] | None = None
    truncated: bool | None = None


Retriever = Callable[[Question], RetrievedContext]


def load_questions(benchmark_version: str) -> list[Question]:
    """Load the questions of a benchmark version."""
    path = BENCHMARK_DIRECTORY / benchmark_version / "questions.jsonl"
    return [
        Question.model_validate_json(line) for line in path.read_text(encoding="utf-8").splitlines()
    ]


def source_tree_sha256() -> str:
    """Return one checksum over all library source files, to identify the code of a run."""
    digest = hashlib.sha256()
    for path in sorted(Path("src").rglob("*.py")):
        digest.update(str(path).encode("utf-8"))
        digest.update(path.read_bytes())
    return digest.hexdigest()


def git_commit() -> str:
    """Return the current commit, marked dirty if the working tree has changes."""
    commit = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, check=True
    ).stdout.strip()
    status = subprocess.run(
        ["git", "status", "--porcelain"], capture_output=True, text=True, check=True
    ).stdout
    return f"{commit}-dirty" if status.strip() else commit


def embedding_endpoint(config: ExperimentConfig) -> LLMEndpointConfig:
    """Return the embedding endpoint of an experiment.

    Its own config when given (``embedding_llm``); otherwise the answering endpoint with
    the embedding model name, as in EXP-001 to EXP-003.
    """
    if config.embedding_llm is not None:
        return config.embedding_llm
    return config.answer_llm.model_copy(update={"model": config.embedding_model})


def make_retriever(
    representation: Representation,
    config: ExperimentConfig,
    view: GraphView,
    linker: StreetLinker,
    client: LLMClient,
) -> tuple[Retriever, Callable[[], None]]:
    """Return the context builder of a representation and a function that releases it."""
    budget = config.context_budget_characters
    if representation is Representation.M0_NO_RETRIEVAL:
        return (lambda question: RetrievedContext("", None, None, truncated=False)), lambda: None
    if config.ward_layer_id is not None:
        return make_v0_4_retriever(representation, config, view, linker, client.cache_path)

    if representation is Representation.M1_TEXT_RAG:
        corpus = load_corpus(config.corpus_id)

        def m1(question: Question) -> RetrievedContext:
            text, covered = retrieve_chunks(client, corpus, question.text, config.m1_top_k, budget)
            return RetrievedContext(text, covered, None)

        return m1, lambda: None

    if representation is Representation.M3_SUBGRAPH:

        def m3(question: Question) -> RetrievedContext:
            linked = linker.link(question.text)
            text, covered = build_subgraph_context(view, linked, config.m3_hops, budget)
            return RetrievedContext(text, covered, linked)

        return m3, lambda: None

    if representation is Representation.M3_SUBGRAPH_NAMED_NODES:

        def m3n(question: Question) -> RetrievedContext:
            linked = linker.link(question.text)
            text, covered = build_subgraph_context(
                view, linked, config.m3_hops, budget, NodeNaming.INTERSECTION_NAMES
            )
            return RetrievedContext(text, covered, linked)

        return m3n, lambda: None

    if representation is Representation.M3_GRAPH_LINKED_TEXT:
        linked_corpus = load_corpus(config.corpus_id)

        def m3t(question: Question) -> RetrievedContext:
            linked = linker.link(question.text)
            text, covered = graph_linked_chunks(
                view, linked_corpus, linked, config.m3t_hops, budget
            )
            return RetrievedContext(text, covered, linked)

        return m3t, lambda: None

    if representation is Representation.M2_LLM_BUILT_GRAPH:
        settings = config.lightrag
        retriever = LightRAGRetriever(
            LIGHTRAG_DIRECTORY / config.lightrag_index_id,
            config.answer_llm,
            embedding_endpoint(config),
            LightRAGQuerySettings(**settings.model_dump()),
        )
        # The version of the corpus the LightRAG index was built from. A v3 corpus also
        # needs the ward layer, which the runner does not load yet: that raises here.
        statements = corpus_statements(view, text_version_of(config.corpus_id))

        def m2(question: Question) -> RetrievedContext:
            before = retriever.cost_log.snapshot()
            text = retriever.context(question.text)[:budget]
            after = retriever.cost_log.snapshot()
            covered = {edge for sentence, edges in statements if sentence in text for edge in edges}
            return RetrievedContext(
                text,
                covered,
                None,
                llm_calls=after[0] - before[0],
                prompt_tokens=after[1] - before[1],
                completion_tokens=after[2] - before[2],
            )

        return m2, retriever.close

    raise ValueError(f"Representation {representation} is not part of this experiment.")


@dataclass(frozen=True)
class V04Resources:
    """What the v0.4 context builders need besides the graph."""

    wards: WardView
    question_linker: QuestionLinker


def v0_4_resources(config: ExperimentConfig, view: GraphView) -> V04Resources:
    """Load the ward layer and build the question linker.

    The linker links streets of the configured categories and every ward of the layer.

    Raises:
        ValueError: If the config names no ward layer.
    """
    if config.ward_layer_id is None:
        raise ValueError("The experiment config names no ward layer.")
    wards = load_ward_view(PROCESSED_DATA_DIRECTORY, RAW_DATA_DIRECTORY, config.ward_layer_id)
    categories = config.question_linker_categories
    streets = StreetLinker.from_view(
        view, frozenset(categories) if categories is not None else None
    )
    names = {ward_id: strip_ward_prefix(wards.ward_name(ward_id)) for ward_id in wards.wards}
    return V04Resources(wards, QuestionLinker(streets, WardLinker.from_names(names)))


def load_corpus_for(config: ExperimentConfig) -> Corpus:
    """Load the experiment's corpus and check it was embedded by the embedding endpoint's model.

    Raises:
        ValueError: If the corpus embedding model differs from the endpoint's model.
    """
    corpus = load_corpus(config.corpus_id)
    endpoint = embedding_endpoint(config)
    if corpus.manifest.embedding_model != endpoint.model:
        raise ValueError(
            f"Corpus {config.corpus_id} was embedded with {corpus.manifest.embedding_model}, "
            f"but the embedding endpoint serves {endpoint.model}."
        )
    return corpus


def make_v0_4_retriever(
    representation: Representation,
    config: ExperimentConfig,
    view: GraphView,
    linker: StreetLinker,
    cache_path: Path = DEFAULT_CACHE_PATH,
) -> tuple[Retriever, Callable[[], None]]:
    """Return the context builder of a level for benchmark v0.4 (a ward layer is configured).

    M1 embeds questions through the embedding endpoint; M3 and M3N serialize the subgraph
    with ward labels and turn restrictions; M3T reads ward streets after the linked
    streets; A1T and A1G are built from the question's evidence and link nothing; M2's
    evidence statements come from the corpus version, with the ward layer.
    """
    budget = config.context_budget_characters
    resources = v0_4_resources(config, view)
    wards = resources.wards

    if representation is Representation.M1_TEXT_RAG:
        corpus = load_corpus_for(config)
        # Embeddings are not cached; the client shares the run's cache file only so that a
        # run opens a single cache.
        embedding_client = LLMClient(embedding_endpoint(config), cache_path)

        def m1(question: Question) -> RetrievedContext:
            context = retrieve_chunk_context(
                embedding_client,
                corpus.manifest.embedding_model,
                corpus,
                question.text,
                config.m1_top_k,
                budget,
            )
            return RetrievedContext(
                context.text, context.covered, None, truncated=context.truncated
            )

        return m1, lambda: None

    if representation in (Representation.M3_SUBGRAPH, Representation.M3_SUBGRAPH_NAMED_NODES):
        naming = (
            NodeNaming.LOCAL_IDS
            if representation is Representation.M3_SUBGRAPH
            else NodeNaming.INTERSECTION_NAMES
        )

        def m3(question: Question) -> RetrievedContext:
            links = resources.question_linker.link(question.text)
            context = serialize_subgraph(
                view,
                links.street_ids,
                config.m3_hops,
                budget,
                naming,
                wards,
                frozenset(links.ward_ids),
                restrictions=True,
            )
            return RetrievedContext(
                context.text,
                context.covered,
                links.street_ids,
                linked_ward_ids=links.ward_ids,
                truncated=context.truncated,
            )

        return m3, lambda: None

    if representation is Representation.M3_GRAPH_LINKED_TEXT:
        linked_corpus = load_corpus(config.corpus_id)

        def m3t(question: Question) -> RetrievedContext:
            links = resources.question_linker.link(question.text)
            context = graph_linked_context(
                view,
                linked_corpus,
                links.street_ids,
                config.m3t_hops,
                budget,
                wards,
                links.ward_ids,
            )
            return RetrievedContext(
                context.text,
                context.covered,
                links.street_ids,
                linked_ward_ids=links.ward_ids,
                truncated=context.truncated,
            )

        return m3t, lambda: None

    if representation in (Representation.A1T_ORACLE_TEXT, Representation.A1G_ORACLE_GRAPH):
        build = oracle_text if representation is Representation.A1T_ORACLE_TEXT else oracle_graph

        def oracle(question: Question) -> RetrievedContext:
            context = build(view, wards, question.evidence.edges, budget)
            return RetrievedContext(
                context.text, context.covered, None, truncated=context.truncated
            )

        return oracle, lambda: None

    if representation is Representation.M2_LLM_BUILT_GRAPH:
        retriever = LightRAGRetriever(
            LIGHTRAG_DIRECTORY / config.lightrag_index_id,
            config.answer_llm,
            embedding_endpoint(config),
            LightRAGQuerySettings(**config.lightrag.model_dump()),
        )
        statements = corpus_statements(view, text_version_of(config.corpus_id), wards)

        def m2(question: Question) -> RetrievedContext:
            before = retriever.cost_log.snapshot()
            full_text = retriever.context(question.text)
            after = retriever.cost_log.snapshot()
            text = full_text[:budget]
            covered = {edge for sentence, edges in statements if sentence in text for edge in edges}
            return RetrievedContext(
                text,
                covered,
                None,
                llm_calls=after[0] - before[0],
                prompt_tokens=after[1] - before[1],
                completion_tokens=after[2] - before[2],
                truncated=len(full_text) > budget,
            )

        return m2, retriever.close

    raise ValueError(f"Representation {representation} is not part of this experiment.")


def evidence_recall(question: Question, covered: set[EdgeRef] | None) -> float | None:
    """Return the share of required evidence edges present in the context."""
    if covered is None or not question.evidence.edges:
        return None
    present = sum(1 for edge in question.evidence.edges if edge in covered)
    return present / len(question.evidence.edges)


def attribute_error(
    representation: Representation,
    question: Question,
    parsed: bool,
    correct: bool,
    recall: float | None,
    linked: set[str] | None,
    linker: StreetLinker,
    linked_wards: set[int] | None = None,
    ward_ids_by_name: dict[str, int] | None = None,
) -> ErrorStage:
    """Assign a wrong answer to the first pipeline stage that failed.

    Entity linking is checked only for levels that link (``linked`` is not None). For
    benchmark v0.4 (``linked_wards`` given), every street named in a street, list or route
    slot must be linked, and every ward slot's ward must be among the linked wards.
    """
    if correct:
        return ErrorStage.NONE
    if not parsed:
        return ErrorStage.OUTPUT_FORMAT
    if representation is Representation.M0_NO_RETRIEVAL:
        return ErrorStage.NO_CONTEXT
    if linked is not None:
        if linked_wards is not None and ward_ids_by_name is not None:
            if not v0_4_slots_linked(question, linked, linked_wards, linker, ward_ids_by_name):
                return ErrorStage.ENTITY_LINKING
        else:
            for slot, value in question.slots.items():
                if slot not in NON_STREET_SLOTS and not linker.resolve(value) & linked:
                    return ErrorStage.ENTITY_LINKING
    if recall is not None and recall < 1.0:
        return ErrorStage.RETRIEVAL
    return ErrorStage.USAGE


def v0_4_slots_linked(
    question: Question,
    linked: set[str],
    linked_wards: set[int],
    linker: StreetLinker,
    ward_ids_by_name: dict[str, int],
) -> bool:
    """Return True if every street and ward a v0.4 question names was linked."""
    for slot, value in question.slots.items():
        if slot in HIDDEN_SLOTS:
            continue
        kind = slot_kind(slot)
        if kind is SlotKind.WARD:
            if ward_ids_by_name.get(name_key(value)) not in linked_wards:
                return False
        elif kind in (SlotKind.STREET, SlotKind.STREET_LIST, SlotKind.ROUTE):
            names = value.split(LIST_SLOT_SEPARATOR) if kind is not SlotKind.STREET else [value]
            if any(not linker.resolve(name) & linked for name in names):
                return False
    return True


def group_metrics(pairs: list[tuple[Prediction, Score]]) -> GroupMetrics:
    """Aggregate predictions and scores of one group."""
    count = len(pairs)
    recalls = [s.evidence_recall for _, s in pairs if s.evidence_recall is not None]
    sub_scores: dict[str, list[float]] = defaultdict(list)
    for _, score in pairs:
        for name, value in score.sub_scores.items():
            sub_scores[name].append(value)
    return GroupMetrics(
        question_count=count,
        accuracy=sum(s.is_correct for _, s in pairs) / count,
        mean_score=sum(s.score for _, s in pairs) / count,
        mean_evidence_recall=sum(recalls) / len(recalls) if recalls else None,
        parse_failure_rate=sum(p.parsed_answer is None for p, _ in pairs) / count,
        mean_prompt_tokens=sum(p.prompt_tokens for p, _ in pairs) / count,
        mean_completion_tokens=sum(p.completion_tokens for p, _ in pairs) / count,
        mean_llm_calls=sum(p.llm_call_count for p, _ in pairs) / count,
        mean_latency_s=sum(p.latency_s for p, _ in pairs) / count,
        error_stage_counts=dict(Counter(s.error_stage.value for _, s in pairs)),
        sub_score_means={name: sum(v) / len(v) for name, v in sorted(sub_scores.items())},
    )


def compute_metrics(
    run_id: str, questions: list[Question], predictions: list[Prediction], scores: list[Score]
) -> RunMetrics:
    """Aggregate a run overall, per question type and per template."""
    rows = list(zip(questions, predictions, scores, strict=True))
    by_type: dict[str, list[tuple[Prediction, Score]]] = defaultdict(list)
    by_template: dict[str, list[tuple[Prediction, Score]]] = defaultdict(list)
    for question, prediction, score in rows:
        by_type[question.question_type.value].append((prediction, score))
        by_template[question.template_id].append((prediction, score))
    return RunMetrics(
        run_id=run_id,
        overall=group_metrics([(p, s) for _, p, s in rows]),
        by_question_type={key: group_metrics(value) for key, value in sorted(by_type.items())},
        by_template={key: group_metrics(value) for key, value in sorted(by_template.items())},
    )


def first_per_specification(questions: list[Question], limit: int) -> list[Question]:
    """Return the first ``limit`` questions of each specification (template), in order."""
    taken: Counter[str] = Counter()
    chosen = []
    for question in questions:
        if taken[question.template_id] < limit:
            chosen.append(question)
            taken[question.template_id] += 1
    return chosen


def cache_path_of(config: ExperimentConfig, smoke: bool) -> Path:
    """Return a run's response cache file: the smoke cache, the experiment's, or the default."""
    if smoke:
        return SMOKE_CACHE_PATH
    if config.llm_cache_path is not None:
        return Path(config.llm_cache_path)
    return DEFAULT_CACHE_PATH


def run_representation(
    config: ExperimentConfig,
    representation: Representation,
    progress: bool = True,
    limit_per_specification: int | None = None,
) -> RunMetrics:
    """Run one representation over the benchmark and write its run directory.

    With ``limit_per_specification`` this is a smoke run: only the first questions of each
    specification,
    written under ``SMOKE_RUNS_DIRECTORY`` (outside runs/) with ``smoke`` set in the
    manifest; its outputs are not results.
    """
    prompt = AnswerPromptConfig.model_validate(
        yaml.safe_load(Path(config.prompt_config_path).read_text(encoding="utf-8"))
    )
    view = load_graph_view(PROCESSED_DATA_DIRECTORY, RAW_DATA_DIRECTORY, config.graph_version)
    linker = StreetLinker.from_view(view)
    categories = config.question_linker_categories
    question_linker = StreetLinker.from_view(
        view, frozenset(categories) if categories is not None else None
    )
    questions = load_questions(config.benchmark_version)
    smoke = limit_per_specification is not None
    client = LLMClient(config.answer_llm, cache_path_of(config, smoke))
    if limit_per_specification is not None:
        questions = first_per_specification(questions, limit_per_specification)
    ward_ids_by_name: dict[str, int] | None = None
    if config.ward_layer_id is not None:
        wards = load_ward_view(PROCESSED_DATA_DIRECTORY, RAW_DATA_DIRECTORY, config.ward_layer_id)
        ward_ids_by_name = {
            name_key(strip_ward_prefix(wards.ward_name(ward_id))): ward_id
            for ward_id in wards.wards
        }
    started_at = datetime.now(UTC)
    model_slug = config.answer_llm.model.replace(":", "-").replace("/", "-")
    run_id = (
        f"{config.experiment_id}_{representation.value}_{model_slug}_{started_at:%Y%m%dT%H%M%S}"
    )
    if smoke:
        run_id = f"SMOKE_{run_id}"
    run_directory = (SMOKE_RUNS_DIRECTORY if smoke else RUNS_DIRECTORY) / run_id
    run_directory.mkdir(parents=True)
    manifest = RunManifest(
        run_id=run_id,
        experiment_id=config.experiment_id,
        representation=representation,
        model_name=config.answer_llm.model,
        benchmark_version=config.benchmark_version,
        graph_version=config.graph_version,
        git_commit=git_commit(),
        seed=config.answer_llm.seed,
        config={
            **config.model_dump(mode="json"),
            "prompt": prompt.model_dump(),
            "source_tree_sha256": source_tree_sha256(),
        },
        created_at=started_at,
        smoke=smoke,
    )
    (run_directory / "manifest.json").write_text(
        manifest.model_dump_json(indent=2), encoding="utf-8"
    )

    retrieve, release = make_retriever(representation, config, view, question_linker, client)
    predictions: list[Prediction] = []
    scores: list[Score] = []
    predictions_file = (run_directory / "predictions.jsonl").open("w", encoding="utf-8")
    scores_file = (run_directory / "scores.jsonl").open("w", encoding="utf-8")
    try:
        for index, question in enumerate(questions, start=1):
            question_started = time.perf_counter()
            context = retrieve(question)
            retrieval_seconds = time.perf_counter() - question_started
            result = client.chat(build_messages(prompt, question, context.text))
            parsed = parse_answer(question.answer.kind, result.text)
            correct, score_value, sub_scores = score_answer(view, linker, question, parsed)
            recall = evidence_recall(question, context.covered_edges)
            prediction = Prediction(
                run_id=run_id,
                question_id=question.question_id,
                context=context.text,
                raw_response=result.text,
                parsed_answer=parsed,
                prompt_tokens=result.prompt_tokens + context.prompt_tokens,
                completion_tokens=result.completion_tokens + context.completion_tokens,
                llm_call_count=1 + context.llm_calls,
                latency_s=retrieval_seconds + result.latency_s,
                context_truncated=context.truncated,
            )
            score = Score(
                run_id=run_id,
                question_id=question.question_id,
                is_correct=correct,
                score=score_value,
                evidence_recall=recall,
                error_stage=attribute_error(
                    representation,
                    question,
                    parsed is not None,
                    correct,
                    recall,
                    context.linked_street_ids,
                    linker,
                    context.linked_ward_ids,
                    ward_ids_by_name,
                ),
                sub_scores=sub_scores,
            )
            predictions.append(prediction)
            scores.append(score)
            predictions_file.write(prediction.model_dump_json() + "\n")
            scores_file.write(score.model_dump_json() + "\n")
            predictions_file.flush()
            scores_file.flush()
            if progress and index % 25 == 0:
                done = sum(s.is_correct for s in scores)
                print(f"{run_id}: {index}/{len(questions)} done, {done} correct", flush=True)
    finally:
        predictions_file.close()
        scores_file.close()
        release()

    metrics = compute_metrics(run_id, questions, predictions, scores)
    (run_directory / "metrics.json").write_text(metrics.model_dump_json(indent=2), encoding="utf-8")
    return metrics
