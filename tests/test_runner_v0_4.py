"""Runner: EXP-003 behaviour without a ward layer, v0.4 linking, smoke limit, configs."""

from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pytest
import yaml

from conftest import build_hand_checked_view
from graph_llm.evaluation import runner
from graph_llm.questions.graph_view import GraphView
from graph_llm.representations.corpus_store import Corpus
from graph_llm.representations.graph_linked_text import graph_linked_chunks
from graph_llm.representations.linker import StreetLinker
from graph_llm.representations.subgraph import NodeNaming, build_subgraph_context
from graph_llm.representations.text_corpus import build_corpus
from graph_llm.schemas.corpus import CorpusManifest
from graph_llm.schemas.experiment import ExperimentConfig
from graph_llm.schemas.question import (
    BooleanAnswer,
    Evidence,
    Question,
    QuestionFeatures,
    QuestionType,
)
from graph_llm.schemas.run import ErrorStage, Representation

ROOT = Path(__file__).resolve().parents[1]


def load_config(name: str) -> ExperimentConfig:
    text = (ROOT / "configs" / "experiments" / name).read_text(encoding="utf-8")
    return ExperimentConfig.model_validate(yaml.safe_load(text))


def test_configs_validate() -> None:
    exp003 = load_config("exp003.yaml")
    assert exp003.ward_layer_id is None and exp003.embedding_llm is None
    exp004 = load_config("exp004.yaml")
    assert exp004.ward_layer_id == "hcmc_district1_v3_p2_wards_v2"
    assert exp004.embedding_llm is not None and exp004.embedding_llm.model == "bge-m3-cpu"
    assert exp004.answer_llm.max_tokens == 1024
    assert [r.value for r in exp004.representations] == [
        "M0",
        "M1",
        "M2",
        "M3",
        "M3N",
        "M3T",
        "A1T",
        "A1G",
    ]


def fixture_corpus(view: GraphView, embedding_model: str = "bge-m3") -> Corpus:
    documents, chunks = build_corpus(view)
    manifest = CorpusManifest(
        corpus_id="fixture_text_v2",
        graph_version="test",
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
        document_count=len(documents),
        chunk_count=len(chunks),
        character_count=0,
        embedding_model=embedding_model,
        documents_sha256="",
        chunks_sha256="",
        embeddings_sha256="",
    )
    return Corpus(manifest, documents, chunks, np.zeros((len(chunks), 4), dtype=np.float32))


def question(slots: dict[str, str]) -> Question:
    return Question(
        question_id="q",
        benchmark_version="v0.4",
        question_type=QuestionType.L1_ATTRIBUTE,
        template_id="L1_passes_ward",
        template_text="t",
        text="Đường Pasteur có đi qua phường Bến Thành không?",
        slots=slots,
        answer=BooleanAnswer(value=True),
        evidence=Evidence(),
        features=QuestionFeatures(
            hop_count=0, requires_computation=False, depends_on_edge_direction=False
        ),
    )


def test_without_a_ward_layer_contexts_are_unchanged(monkeypatch: pytest.MonkeyPatch) -> None:
    view = build_hand_checked_view()
    corpus = fixture_corpus(view)
    monkeypatch.setattr(runner, "load_corpus", lambda corpus_id: corpus)
    config = load_config("exp003.yaml")
    linker = StreetLinker.from_view(view)
    asked = question({"street": "Pasteur"})
    linked = linker.link(asked.text)
    expected = {
        Representation.M3_SUBGRAPH: build_subgraph_context(view, linked, 2, 16000),
        Representation.M3_SUBGRAPH_NAMED_NODES: build_subgraph_context(
            view, linked, 2, 16000, NodeNaming.INTERSECTION_NAMES
        ),
        Representation.M3_GRAPH_LINKED_TEXT: graph_linked_chunks(view, corpus, linked, 2, 16000),
    }
    for representation, (text, covered) in expected.items():
        retrieve, release = runner.make_retriever(representation, config, view, linker, None)  # type: ignore[arg-type]
        context = retrieve(asked)
        release()
        assert (context.text, context.covered_edges) == (text, covered), representation
        assert context.truncated is None and context.linked_ward_ids is None


def test_v0_4_entity_linking_needs_streets_and_wards() -> None:
    view = build_hand_checked_view()
    linker = StreetLinker.from_view(view)
    asked = question({"street": "Pasteur", "ward": "Bến Thành"})
    wards = {"bến thành": 101}

    def stage(linked: set[str] | None, linked_wards: set[int] | None) -> ErrorStage:
        return runner.attribute_error(
            Representation.M3_SUBGRAPH, asked, True, False, 1.0, linked, linker, linked_wards, wards
        )

    assert stage({"pasteur"}, {101}) is ErrorStage.USAGE
    assert stage({"pasteur"}, set()) is ErrorStage.ENTITY_LINKING
    assert stage(set(), {101}) is ErrorStage.ENTITY_LINKING
    # Oracle levels link nothing: their errors are retrieval or usage.
    oracle = runner.attribute_error(
        Representation.A1T_ORACLE_TEXT, asked, True, False, 0.5, None, linker, None, wards
    )
    assert oracle is ErrorStage.RETRIEVAL


def test_first_questions_per_specification_for_a_smoke_run() -> None:
    def specified(number: int, specification: str) -> Question:
        return question({}).model_copy(
            update={"question_id": f"q{number}", "template_id": specification}
        )

    questions = [specified(i, "A" if i % 3 else "B") for i in range(10)]
    chosen = runner.first_per_specification(questions, 2)
    assert [q.question_id for q in chosen] == ["q0", "q1", "q2", "q3"]


def test_cache_files_of_full_and_smoke_runs() -> None:
    exp004 = load_config("exp004.yaml")
    assert runner.cache_path_of(exp004, smoke=False) == Path(".cache/llm_cache_exp004.sqlite")
    assert runner.cache_path_of(exp004, smoke=True) == Path(".cache/llm_cache_smoke.sqlite")
    assert runner.cache_path_of(load_config("exp003.yaml"), smoke=False) == Path(
        ".cache/llm_cache.sqlite"
    )


def test_corpus_must_match_the_embedding_endpoint(monkeypatch: pytest.MonkeyPatch) -> None:
    view = build_hand_checked_view()
    monkeypatch.setattr(runner, "load_corpus", lambda corpus_id: fixture_corpus(view, "bge-m3"))
    with pytest.raises(ValueError, match="bge-m3-cpu"):
        runner.load_corpus_for(load_config("exp004.yaml"))
    monkeypatch.setattr(runner, "load_corpus", lambda corpus_id: fixture_corpus(view, "bge-m3-cpu"))
    assert (
        runner.load_corpus_for(load_config("exp004.yaml")).manifest.embedding_model == "bge-m3-cpu"
    )
