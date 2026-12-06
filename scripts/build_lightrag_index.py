"""Build the LightRAG (M2) index over a text corpus and record its cost.

Writes data/processed/lightrag/<index_id>/ (LightRAG files) and index_manifest.json.
The LLM endpoint does the entity extraction; the embedding endpoint has its own config
(without --embedding-config, the LLM endpoint serves "bge-m3", as for earlier indexes).

Usage (EXP-004: shared vLLM server for extraction, bge-m3 on CPU for embeddings):
    export VLLM_API_KEY=...   # in the shell only, never in a file
    uv run python scripts/build_lightrag_index.py hcmc_district1_v3_p2_text_v3 \
        configs/llm/vllm_server_qwen3_32b_index.yaml \
        --embedding-config configs/llm/cpu_bge_m3.yaml
"""

import argparse
import asyncio
import json
import time
from datetime import UTC, datetime
from pathlib import Path

import yaml

from graph_llm.representations.corpus_store import load_corpus
from graph_llm.representations.lightrag_m2 import (
    CostLog,
    build_index,
    index_manifest,
    pack_documents,
)
from graph_llm.schemas.llm import LLMEndpointConfig

LIGHTRAG_DIRECTORY = Path("data/processed/lightrag")
DEFAULT_EMBEDDING_MODEL = "bge-m3"


def load_endpoint(path: Path) -> LLMEndpointConfig:
    """Read an endpoint config."""
    return LLMEndpointConfig.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))


def main() -> None:
    """Parse arguments, build the index and write its manifest."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("corpus_id")
    parser.add_argument("llm_config", type=Path, help="LLM used for entity extraction.")
    parser.add_argument("--embedding-config", type=Path, help="Embedding endpoint config.")
    arguments = parser.parse_args()

    llm_config = load_endpoint(arguments.llm_config)
    embedding_config = (
        load_endpoint(arguments.embedding_config)
        if arguments.embedding_config
        else llm_config.model_copy(update={"model": DEFAULT_EMBEDDING_MODEL})
    )
    corpus = load_corpus(arguments.corpus_id)
    index_id = f"{arguments.corpus_id}_packed_{llm_config.model}"
    working_directory = LIGHTRAG_DIRECTORY / index_id
    if (working_directory / "index_manifest.json").exists():
        raise FileExistsError(f"{working_directory} is complete; indexes are immutable.")
    working_directory.mkdir(parents=True, exist_ok=True)

    pack_ids, pack_texts = pack_documents([document.text for document in corpus.documents])
    print(f"Index {index_id}: {len(pack_ids)} packs", flush=True)
    cost_log = CostLog()
    started = time.perf_counter()
    asyncio.run(
        build_index(working_directory, llm_config, embedding_config, pack_ids, pack_texts, cost_log)
    )
    manifest = index_manifest(
        index_id,
        arguments.corpus_id,
        llm_config,
        embedding_config,
        len(pack_ids),
        datetime.now(UTC).isoformat(),
        time.perf_counter() - started,
        cost_log,
    )
    (working_directory / "index_manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
