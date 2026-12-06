"""LightRAG (M2): separate embedding endpoint, manifest without secrets, old index loads."""

import json
import shutil
from pathlib import Path

import pytest

from graph_llm.evaluation.runner import embedding_endpoint
from graph_llm.representations.lightrag_m2 import (
    CostLog,
    LightRAGQuerySettings,
    LightRAGRetriever,
    index_manifest,
    make_embedding_function,
)
from graph_llm.schemas.experiment import ExperimentConfig, LightRAGSettings
from graph_llm.schemas.llm import LLMEndpointConfig
from graph_llm.schemas.run import Representation

ROOT = Path(__file__).resolve().parents[1]
OLD_INDEX = ROOT / "data/processed/lightrag/hcmc_district1_v2_p1_text_v1_packed_qwen2.5-14b-ctx16k"
SHARED = LLMEndpointConfig(
    base_url="http://127.0.0.1:8200/v1", model="theracore-llm", api_key_env="VLLM_API_KEY"
)
CPU = LLMEndpointConfig(base_url="http://127.0.0.1:8212/v1", model="bge-m3-cpu")


def test_embedding_function_uses_its_own_model_name() -> None:
    function = make_embedding_function(CPU)
    assert function.model_name == "bge-m3-cpu"
    assert function.embedding_dim == 1024


def test_manifest_records_both_endpoints_but_no_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("VLLM_API_KEY", "secret-value-123")
    manifest = index_manifest(
        "i", "c", SHARED, CPU, 160, "2026-12-06T00:00:00+00:00", 1.0, CostLog()
    )
    text = json.dumps(manifest)
    assert "secret-value-123" not in text
    assert manifest["embedding_model"] == "bge-m3-cpu"
    assert manifest["llm_config"]["api_key_env"] == "VLLM_API_KEY"  # type: ignore[index]
    assert manifest["embedding_config"]["base_url"] == "http://127.0.0.1:8212/v1"  # type: ignore[index]
    assert manifest["llm_model_max_async"] == 4


def experiment(embedding_llm: LLMEndpointConfig | None) -> ExperimentConfig:
    return ExperimentConfig(
        experiment_id="x",
        benchmark_version="v0.4",
        graph_version="g",
        corpus_id="c_text_v3",
        lightrag_index_id="i",
        answer_llm=SHARED,
        prompt_config_path="p",
        embedding_model="bge-m3",
        embedding_llm=embedding_llm,
        context_budget_characters=16000,
        m1_top_k=30,
        m3_hops=2,
        lightrag=LightRAGSettings(
            mode="mix",
            top_k=10,
            chunk_top_k=5,
            max_entity_tokens=1000,
            max_relation_tokens=1000,
            max_total_tokens=4000,
        ),
        representations=[Representation.M2_LLM_BUILT_GRAPH],
    )


def test_embedding_endpoint_is_its_own_config_or_falls_back() -> None:
    assert embedding_endpoint(experiment(CPU)) == CPU
    fallback = embedding_endpoint(experiment(None))
    assert (fallback.base_url, fallback.model) == (SHARED.base_url, "bge-m3")


@pytest.mark.skipif(not (OLD_INDEX / "index_manifest.json").exists(), reason="old index absent")
def test_existing_index_and_manifest_still_load(tmp_path: Path) -> None:
    # LightRAG writes a lock file when it opens a directory, so the frozen index is
    # opened from a copy: the test must not change frozen data.
    copy = tmp_path / OLD_INDEX.name
    shutil.copytree(OLD_INDEX, copy)
    manifest = json.loads((copy / "index_manifest.json").read_text(encoding="utf-8"))
    assert manifest["embedding_model"] == "bge-m3"
    old_llm = LLMEndpointConfig.model_validate(manifest["llm_config"])
    embedding = old_llm.model_copy(update={"model": manifest["embedding_model"]})
    settings = LightRAGQuerySettings("mix", 10, 5, 1000, 1000, 4000)
    retriever = LightRAGRetriever(copy, old_llm, embedding, settings)
    retriever.close()


def directory_digest(directory: Path) -> dict[str, bytes]:
    return {
        str(path.relative_to(directory)): path.read_bytes()
        for path in directory.rglob("*")
        if path.is_file()
    }


@pytest.mark.skipif(not (OLD_INDEX / "index_manifest.json").exists(), reason="old index absent")
def test_retriever_leaves_the_index_directory_unchanged(tmp_path: Path) -> None:
    # The retriever opens its own temporary copy; the directory it is given (here a copy
    # standing in for a frozen index) must be byte-identical afterwards.
    index = tmp_path / OLD_INDEX.name
    shutil.copytree(OLD_INDEX, index)
    before = directory_digest(index)
    manifest = json.loads((index / "index_manifest.json").read_text(encoding="utf-8"))
    old_llm = LLMEndpointConfig.model_validate(manifest["llm_config"])
    embedding = old_llm.model_copy(update={"model": manifest["embedding_model"]})
    retriever = LightRAGRetriever(
        index, old_llm, embedding, LightRAGQuerySettings("mix", 10, 5, 1000, 1000, 4000)
    )
    working_root = retriever._copy_root
    assert working_root.exists()
    retriever.close()
    assert not working_root.exists()
    assert directory_digest(index) == before
