"""Freezing benchmark v0.4: written once, checked on load; tmp_path only, no real data."""

from pathlib import Path

import pytest

from graph_llm.graph.ward_layer import WardView
from graph_llm.questions.graph_view import GraphView
from graph_llm.questions.v0_4.build import BuildResult, build_questions
from graph_llm.questions.v0_4.freeze import (
    QUESTIONS_FILE_NAME,
    GraphChecksums,
    freeze_benchmark,
    load_frozen_benchmark,
    questions_text,
    text_sha256,
)
from graph_llm.questions.wording import load_wordings
from graph_llm.schemas.benchmark_v0_4 import BenchmarkV04Config, SpecificationPlan
from v0_4_map import ROOT, build_map

WORDING = ROOT / "configs" / "benchmark" / "v0_4_wordings_L1.yaml"
GRAPH = GraphChecksums("a" * 64, "b" * 64, "c" * 64)
CONFIG = BenchmarkV04Config(
    benchmark_version="vtest",
    graph_version="g_test",
    ward_layer_id="w_test",
    split="development",
    seed=1,
    wording_files=[str(WORDING)],
    specifications=[
        SpecificationPlan(
            specification_id="L1_is_oneway", question_count=2, strata={"yes": 1, "no_two_way": 1}
        )
    ],
)


@pytest.fixture(scope="module")
def world() -> tuple[GraphView, WardView]:
    return build_map()


@pytest.fixture(scope="module")
def built(world: tuple[GraphView, WardView]) -> BuildResult:
    view, wards = world
    return build_questions(CONFIG, view, wards, load_wordings([WORDING]))


def config_file(tmp_path: Path) -> Path:
    path = tmp_path / "config.yaml"
    path.write_text("benchmark_version: vtest\n", encoding="utf-8")
    return path


def test_freeze_writes_once_and_loads_with_checks(
    tmp_path: Path, world: tuple[GraphView, WardView], built: BuildResult
) -> None:
    _, wards = world
    benchmarks = tmp_path / "benchmark"
    expected = text_sha256(questions_text(built.questions))
    manifest = freeze_benchmark(
        CONFIG,
        config_file(tmp_path),
        built.questions,
        built.report,
        wards,
        GRAPH,
        benchmarks,
        expected,
    )
    assert manifest.questions_sha256 == expected
    assert manifest.counts_by_specification == {"L1_is_oneway": 2}
    assert manifest.counts_by_type == {"L1": 2}
    assert manifest.graph_graphml_sha256 == "a" * 64
    assert set(manifest.wording_files_sha256) == {str(WORDING)}
    questions, loaded = load_frozen_benchmark(benchmarks / "vtest")
    assert loaded == manifest
    assert questions == built.questions
    with pytest.raises(FileExistsError):
        freeze_benchmark(
            CONFIG, config_file(tmp_path), built.questions, built.report, wards, GRAPH, benchmarks
        )
    path = benchmarks / "vtest" / QUESTIONS_FILE_NAME
    path.write_text(path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="checksum"):
        load_frozen_benchmark(benchmarks / "vtest")


def test_freeze_refuses_an_unexpected_checksum_and_writes_nothing(
    tmp_path: Path, world: tuple[GraphView, WardView], built: BuildResult
) -> None:
    _, wards = world
    benchmarks = tmp_path / "benchmark"
    with pytest.raises(ValueError, match="nothing was written"):
        freeze_benchmark(
            CONFIG,
            config_file(tmp_path),
            built.questions,
            built.report,
            wards,
            GRAPH,
            benchmarks,
            "0" * 64,
        )
    assert not benchmarks.exists()
