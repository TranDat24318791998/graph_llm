"""M3T with wards, and the oracle contexts A1T and A1G, on the hand-built maps."""

from datetime import UTC, datetime

import numpy as np

from graph_llm.representations.corpus_store import Corpus
from graph_llm.representations.corpus_versions import TextVersion, build_corpus_version
from graph_llm.representations.graph_linked_text import (
    graph_linked_chunks,
    graph_linked_context,
    ward_streets,
)
from graph_llm.representations.oracle import oracle_graph, oracle_text
from graph_llm.schemas.corpus import CorpusManifest
from graph_llm.schemas.question import EdgeRef
from graph_llm.schemas.run import Representation
from v0_4_l3_map import build_l3_map
from v0_4_map import TAN_DINH, build_map


def v3_corpus() -> Corpus:
    view, wards = build_map()
    documents, chunks = build_corpus_version(view, TextVersion.V3, wards)
    manifest = CorpusManifest(
        corpus_id="t_text_v3",
        graph_version="t",
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
        document_count=len(documents),
        chunk_count=len(chunks),
        character_count=0,
        embedding_model="none",
        documents_sha256="",
        chunks_sha256="",
        embeddings_sha256="",
    )
    return Corpus(manifest, documents, chunks, np.zeros((len(chunks), 4), dtype=np.float32))


def test_m3t_without_wards_is_unchanged() -> None:
    view, wards = build_map()
    corpus = v3_corpus()
    for budget in (300, 1200, 20000):
        old_text, old_covered = graph_linked_chunks(view, corpus, {"pasteur"}, 2, budget)
        context = graph_linked_context(view, corpus, {"pasteur"}, 2, budget, wards)
        assert (context.text, context.covered) == (old_text, old_covered)


def test_m3t_reads_ward_streets_after_the_linked_streets() -> None:
    view, wards = build_map()
    assert ward_streets(view, wards, [TAN_DINH]) == ["ba-huyen-thanh-quan", "vo-thi-sau"]
    corpus = v3_corpus()
    context = graph_linked_context(view, corpus, {"nguyen-hue"}, 0, 20000, wards, [TAN_DINH])
    first = context.text.index("Đường Nguyễn Huệ")
    assert (
        first
        < context.text.index("Đường Bà Huyện Thanh Quan")
        < context.text.index("Đường Võ Thị Sáu")
    )
    assert not context.truncated
    tight = graph_linked_context(view, corpus, {"nguyen-hue"}, 0, 400, wards, [TAN_DINH])
    assert tight.truncated


def test_oracle_text_reads_as_short_documents() -> None:
    view, wards = build_map()
    evidence = sorted(
        view.streets["pasteur"].edges, key=lambda e: (e.source_node_id, e.target_node_id)
    )
    context = oracle_text(view, wards, evidence, 20000)
    assert context.text.startswith("Đường Pasteur là một tuyến đường.")
    assert "Tổng chiều dài của đường Pasteur trong khu vực bản đồ là 327 m" in context.text
    assert "Đoạn Pasteur từ" in context.text
    assert set(evidence) <= context.covered
    assert not context.truncated
    assert oracle_text(view, wards, evidence, 100).truncated


def test_oracle_graph_has_the_evidence_and_its_restriction() -> None:
    view, wards = build_l3_map()
    evidence = [
        EdgeRef(source_node_id=32, target_node_id=33),
        EdgeRef(source_node_id=33, target_node_id=43),
    ]
    context = oracle_graph(view, wards, evidence, 20000)
    lines = context.text.splitlines()
    assert lines[1].startswith("n1 -> n2 | Lê Lợi")
    assert lines[2].startswith("n2 -> n3 | Đồng Khởi")
    assert "CẤM: n1 -> n2 -> n3" in lines
    assert context.covered == set(evidence)
    assert oracle_graph(view, wards, evidence, 50).truncated


def test_oracle_levels_in_the_enum() -> None:
    assert Representation("A1T") is Representation.A1T_ORACLE_TEXT
    assert Representation("A1G") is Representation.A1G_ORACLE_GRAPH
