"""Corpus store: frozen corpora load with their checksums; new manifest fields are optional."""

from pathlib import Path

import numpy as np
import pytest

from graph_llm.representations.corpus_store import load_corpus, save_corpus
from graph_llm.schemas.corpus import TextChunk, TextDocument

ROOT = Path(__file__).resolve().parents[1]
CORPORA = ROOT / "data" / "processed" / "corpus"


@pytest.mark.parametrize(
    "corpus_id", ["hcmc_district1_v2_p1_text_v1", "hcmc_district1_v3_p2_text_v2"]
)
def test_stored_corpora_still_load(corpus_id: str) -> None:
    if not (CORPORA / corpus_id).exists():
        pytest.skip("frozen corpus absent")
    corpus = load_corpus(corpus_id, CORPORA)
    assert corpus.manifest.text_version is None
    assert corpus.manifest.ward_layer_id is None
    assert len(corpus.chunks) == corpus.manifest.chunk_count


def test_save_records_version_and_ward_layer_and_refuses_overwrite(tmp_path: Path) -> None:
    documents = [TextDocument(document_id="street-a", street_id="a", text="Đường A.")]
    chunks = [TextChunk(chunk_id="street-a-0", document_id="street-a", text="Đường A.", edges=[])]
    embeddings = np.full((1, 4), 0.5, dtype=np.float32)
    manifest = save_corpus(
        "g_text_v3",
        "g",
        documents,
        chunks,
        embeddings,
        "bge-m3-cpu",
        tmp_path,
        text_version="v3",
        ward_layer_id="w",
    )
    loaded = load_corpus("g_text_v3", tmp_path)
    assert loaded.manifest == manifest
    assert (manifest.embedding_model, manifest.text_version, manifest.ward_layer_id) == (
        "bge-m3-cpu",
        "v3",
        "w",
    )
    with pytest.raises(FileExistsError):
        save_corpus("g_text_v3", "g", documents, chunks, embeddings, "bge-m3-cpu", tmp_path)
