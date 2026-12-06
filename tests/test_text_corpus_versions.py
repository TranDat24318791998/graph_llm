"""Text corpus versions: v2 stays reproducible; v3 adds the facts benchmark v0.4 asks about."""

from pathlib import Path

import pytest

from graph_llm.representations.corpus_versions import (
    TextVersion,
    build_corpus_version,
    corpus_statements,
    text_version_of,
)
from graph_llm.representations.text_corpus_v3 import reference, restriction_texts, subject
from graph_llm.schemas.corpus import TextChunk, TextDocument
from v0_4_l3_map import build_l3_map
from v0_4_map import build_map

ROOT = Path(__file__).resolve().parents[1]
V2_CORPUS = ROOT / "data" / "processed" / "corpus" / "hcmc_district1_v3_p2_text_v2"
GRAPH = ROOT / "data" / "processed" / "hcmc_district1_v3_p2"


@pytest.mark.skipif(not (V2_CORPUS.exists() and GRAPH.exists()), reason="frozen data absent")
def test_v2_regenerates_the_frozen_corpus(monkeypatch: pytest.MonkeyPatch) -> None:
    from graph_llm.questions.graph_view import load_graph_view

    monkeypatch.chdir(ROOT)
    view = load_graph_view(Path("data/processed"), Path("data/raw"), "hcmc_district1_v3_p2")
    documents, chunks = build_corpus_version(view, TextVersion.V2)
    stored_documents = [
        TextDocument.model_validate_json(line)
        for line in (V2_CORPUS / "documents.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    stored_chunks = [
        TextChunk.model_validate_json(line)
        for line in (V2_CORPUS / "chunks.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    assert documents == stored_documents
    assert chunks == stored_chunks


def test_text_version_of_corpus_ids() -> None:
    assert text_version_of("hcmc_district1_v3_p2_text_v2") is TextVersion.V2
    assert text_version_of("hcmc_district1_v2_p1_text_v1") is TextVersion.V2
    assert text_version_of("hcmc_district1_v3_p2_text_v3") is TextVersion.V3
    with pytest.raises(ValueError):
        text_version_of("hcmc_district1_v3_p2")


def test_v3_needs_the_ward_layer() -> None:
    view, _ = build_map()
    with pytest.raises(ValueError, match="ward layer"):
        corpus_statements(view, TextVersion.V3)


def documents_by_name() -> dict[str, str]:
    view, wards = build_map()
    documents, _ = build_corpus_version(view, TextVersion.V3, wards)
    return {view.streets[d.street_id].display_name: d.text for d in documents}


def test_name_prefix_rule() -> None:
    assert subject("Đường Số 7") == "Đường Số 7"
    assert subject("Hẻm 12 Lê Lợi") == "Hẻm 12 Lê Lợi"
    assert subject("Pasteur") == "Đường Pasteur"
    assert reference("Pasteur") == "đường Pasteur"
    assert subject("Cầu Kiệu") == "Cầu Kiệu"
    assert reference("Cầu Calmette") == "Cầu Calmette"
    assert reference("Dẫn Cầu Calmette") == "Dẫn Cầu Calmette"
    documents = documents_by_name()
    assert documents["Đường Số 7"].startswith("Đường Số 7 là một tuyến đường.")
    assert not any("Đường Đường" in text or "Đường Hẻm" in text for text in documents.values())
    assert documents["Cầu Kiệu"].startswith("Cầu Kiệu là một tuyến đường.")


def test_length_sentence() -> None:
    documents = documents_by_name()
    assert (
        "Tổng chiều dài của đường Pasteur trong khu vực bản đồ là 327 m, tính theo tim đường."
        in documents["Pasteur"]
    )
    assert "Tổng chiều dài của Đường Số 7 trong khu vực bản đồ là 221 m" in documents["Đường Số 7"]


def test_ward_sentences() -> None:
    documents = documents_by_name()
    assert "Đường Nguyễn Huệ nằm trọn trong phường Bến Thành." in documents["Nguyễn Huệ"]
    assert "Đường Pasteur đi qua các phường: Bến Thành, Sài Gòn." in documents["Pasteur"]
    assert "Công trường Thử nằm trọn trong phường Sài Gòn." in documents["Công trường Thử"]


def test_boundary_sentence_covers_the_boundary_edges() -> None:
    view, wards = build_map()
    sentence = (
        "Một đoạn của đường Trần Hưng Đạo chạy dọc theo ranh giới giữa phường Bến Thành "
        "và phường Sài Gòn."
    )
    found = [
        edges for text, edges in corpus_statements(view, TextVersion.V3, wards) if text == sentence
    ]
    assert len(found) == 1
    assert len(found[0]) == 2


def test_segments_follow_the_driving_order_of_a_one_way_street() -> None:
    view, wards = build_l3_map()
    documents, _ = build_corpus_version(view, TextVersion.V3, wards)
    (text,) = [d.text for d in documents if view.streets[d.street_id].display_name == "Lý Tự Trọng"]
    order = [
        "Nam Kỳ Khởi Nghĩa",
        "Pasteur",
        "Đồng Khởi",
        "Hai Bà Trưng / Mạc Thị Bưởi",
        "Thái Văn Lung",
        "Tôn Đức Thắng",
    ]
    positions = [text.index(f"Đoạn Lý Tự Trọng từ giao lộ {name} đến") for name in order[:-1]]
    assert positions == sorted(positions)


def test_restriction_sentence_in_the_from_street_document() -> None:
    view, wards = build_l3_map()
    documents, _ = build_corpus_version(view, TextVersion.V3, wards)
    (text,) = [d.text for d in documents if view.streets[d.street_id].display_name == "Lê Lợi"]
    sentence = (
        "Trên đường Lê Lợi, khi đi theo hướng từ giao lộ với đường Pasteur, tại giao lộ với "
        "đường Đồng Khởi, ô tô không được rẽ trái vào đường Đồng Khởi."
    )
    assert sentence in text
    (written,) = restriction_texts(view)
    assert written.sentence == sentence
    assert [(e.source_node_id, e.target_node_id) for e in written.edges] == [(32, 33), (33, 43)]


def test_no_approach_clause_on_a_one_way_in_edge() -> None:
    from graph_llm.representations.text_corpus_v3 import approach_clause
    from graph_llm.schemas.question import EdgeRef

    view, _ = build_l3_map()
    ids = {view.streets[s].display_name: s for s in view.streets}
    one_way_in = EdgeRef(source_node_id=2, target_node_id=3)
    assert approach_clause(view, ids["Lý Tự Trọng"], one_way_in) == ""
    two_way_in = EdgeRef(source_node_id=34, target_node_id=33)
    assert approach_clause(view, ids["Lê Lợi"], two_way_in) == (
        "khi đi theo hướng từ giao lộ với đường Hai Bà Trưng, "
    )
