"""Generate the street description corpus of a processed graph and embed its chunks.

Writes data/processed/corpus/<corpus_id>/.

Usage (embeddings from the CPU endpoint, configs/llm/cpu_bge_m3.yaml, which must run):
    uv run python scripts/build_text_corpus.py hcmc_district1_v3_p2 \
        configs/llm/cpu_bge_m3.yaml --text-version v3 \
        --ward-layer-id hcmc_district1_v3_p2_wards_v2 --embedding-model bge-m3-cpu
"""

import argparse
from pathlib import Path

import yaml

from graph_llm.graph.ward_layer import load_ward_view
from graph_llm.llm.client import LLMClient
from graph_llm.questions.graph_view import load_graph_view
from graph_llm.representations.corpus_store import CORPUS_DIRECTORY, embed_texts, save_corpus
from graph_llm.representations.corpus_versions import TextVersion, build_corpus_version
from graph_llm.schemas.llm import LLMEndpointConfig

PROCESSED_DATA_DIRECTORY = Path("data/processed")
RAW_DATA_DIRECTORY = Path("data/raw")
EMBEDDING_MODEL = "bge-m3"


def main() -> None:
    """Parse arguments, generate the corpus, embed it and write it."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("graph_version")
    parser.add_argument("llm_config", type=Path, help="Endpoint that also serves embeddings.")
    parser.add_argument(
        "--text-version",
        required=True,
        choices=[version.value for version in TextVersion],
        help="Version of the sentence generator, part of the corpus id.",
    )
    parser.add_argument("--ward-layer-id", help="Ward layer (required for text v3).")
    parser.add_argument(
        "--embedding-model",
        default=EMBEDDING_MODEL,
        help="Served embedding model name, recorded in the manifest (bge-m3-cpu on the CPU).",
    )
    arguments = parser.parse_args()
    corpus_id = f"{arguments.graph_version}_text_{arguments.text_version}"
    if (CORPUS_DIRECTORY / corpus_id).exists():
        parser.error(f"Corpus {corpus_id} already exists; corpora are immutable.")

    version = TextVersion(arguments.text_version)
    view = load_graph_view(PROCESSED_DATA_DIRECTORY, RAW_DATA_DIRECTORY, arguments.graph_version)
    wards = (
        load_ward_view(PROCESSED_DATA_DIRECTORY, RAW_DATA_DIRECTORY, arguments.ward_layer_id)
        if arguments.ward_layer_id
        else None
    )
    documents, chunks = build_corpus_version(view, version, wards)
    llm_config = LLMEndpointConfig.model_validate(
        yaml.safe_load(arguments.llm_config.read_text(encoding="utf-8"))
    )
    embeddings = embed_texts(
        LLMClient(llm_config), arguments.embedding_model, [c.text for c in chunks]
    )
    manifest = save_corpus(
        corpus_id,
        arguments.graph_version,
        documents,
        chunks,
        embeddings,
        arguments.embedding_model,
        text_version=arguments.text_version,
        ward_layer_id=arguments.ward_layer_id,
    )
    counts = f"{manifest.document_count} documents, {manifest.chunk_count} chunks"
    print(f"Wrote corpus {corpus_id}: {counts}")


if __name__ == "__main__":
    main()
