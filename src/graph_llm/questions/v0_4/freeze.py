"""Freeze a benchmark v0.4 build into data/benchmark/<version>/ and load it back.

A frozen benchmark is written once, like a snapshot or a graph version: the writer
refuses an existing directory, and the loader verifies the questions and the build
report against the checksums in the manifest. An expected questions checksum can be
given, so that the files are written only if the build reproduces a reviewed dry run.
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from graph_llm.graph.reference_graph import METADATA_FILE_NAME as GRAPH_METADATA_FILE_NAME
from graph_llm.graph.snapshot import compute_sha256
from graph_llm.graph.ward_layer import WardView
from graph_llm.schemas.benchmark_v0_4 import BenchmarkV04Config, BenchmarkV04Manifest, BuildReport
from graph_llm.schemas.question import Question
from graph_llm.schemas.reference_graph import ReferenceGraphMetadata

QUESTIONS_FILE_NAME = "questions.jsonl"
BUILD_REPORT_FILE_NAME = "build_report.json"
MANIFEST_FILE_NAME = "manifest.json"


def questions_text(questions: Sequence[Question]) -> str:
    """Return the questions as JSON lines, exactly as they are written to disk."""
    return "".join(question.model_dump_json() + "\n" for question in questions)


def report_text(report: BuildReport) -> str:
    """Return the build report as it is written to disk."""
    return json.dumps(report.model_dump(mode="json"), ensure_ascii=False, indent=1)


def text_sha256(text: str) -> str:
    """Return the sha256 of a text encoded as UTF-8."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class GraphChecksums:
    """The checksums of the reference graph a benchmark was built from."""

    graphml_sha256: str
    streets_sha256: str
    junctions_sha256: str


def graph_checksums(processed_data_directory: Path, graph_version: str) -> GraphChecksums:
    """Read the checksums recorded in a frozen reference graph's metadata."""
    metadata = ReferenceGraphMetadata.model_validate_json(
        (processed_data_directory / graph_version / GRAPH_METADATA_FILE_NAME).read_text(
            encoding="utf-8"
        )
    )
    return GraphChecksums(
        metadata.graphml_sha256, metadata.streets_sha256, metadata.junctions_sha256
    )


def freeze_benchmark(
    config: BenchmarkV04Config,
    config_path: Path,
    questions: Sequence[Question],
    report: BuildReport,
    wards: WardView,
    graph: GraphChecksums,
    benchmark_directory: Path,
    expected_questions_sha256: str | None = None,
) -> BenchmarkV04Manifest:
    """Write a built benchmark once and return its manifest.

    Raises:
        FileExistsError: If the benchmark directory already exists.
        ValueError: If the questions do not have the expected checksum; nothing is written.
    """
    target = benchmark_directory / config.benchmark_version
    if target.exists():
        raise FileExistsError(f"Benchmark {target} already exists; a benchmark is frozen once.")
    questions_jsonl = questions_text(questions)
    questions_sha256 = text_sha256(questions_jsonl)
    if expected_questions_sha256 is not None and questions_sha256 != expected_questions_sha256:
        raise ValueError(
            f"The build gives questions sha256 {questions_sha256}, not the expected "
            f"{expected_questions_sha256}; nothing was written."
        )
    report_json = report_text(report)
    manifest = BenchmarkV04Manifest(
        benchmark_version=config.benchmark_version,
        split=config.split,
        seed=config.seed,
        created_at=datetime.now(UTC),
        graph_version=config.graph_version,
        graph_graphml_sha256=graph.graphml_sha256,
        graph_streets_sha256=graph.streets_sha256,
        graph_junctions_sha256=graph.junctions_sha256,
        ward_layer_id=config.ward_layer_id,
        ward_edge_wards_sha256=wards.metadata.edge_wards_sha256,
        ward_street_wards_sha256=wards.metadata.street_wards_sha256,
        config_path=str(config_path),
        config_sha256=compute_sha256(config_path),
        wording_files_sha256={path: compute_sha256(Path(path)) for path in config.wording_files},
        questions_sha256=questions_sha256,
        build_report_sha256=text_sha256(report_json),
        question_count=len(questions),
        counts_by_type=dict(sorted(Counter(q.question_type.value for q in questions).items())),
        counts_by_specification=dict(sorted(Counter(q.template_id for q in questions).items())),
    )
    target.mkdir(parents=True)
    (target / QUESTIONS_FILE_NAME).write_text(questions_jsonl, encoding="utf-8")
    (target / BUILD_REPORT_FILE_NAME).write_text(report_json, encoding="utf-8")
    (target / MANIFEST_FILE_NAME).write_text(manifest.model_dump_json(indent=2), encoding="utf-8")
    return manifest


def load_frozen_benchmark(directory: Path) -> tuple[list[Question], BenchmarkV04Manifest]:
    """Load a frozen benchmark and verify the questions and build report checksums.

    Raises:
        ValueError: If a file does not match its checksum or the question count differs.
    """
    manifest = BenchmarkV04Manifest.model_validate_json(
        (directory / MANIFEST_FILE_NAME).read_text(encoding="utf-8")
    )
    for name, expected in (
        (QUESTIONS_FILE_NAME, manifest.questions_sha256),
        (BUILD_REPORT_FILE_NAME, manifest.build_report_sha256),
    ):
        if compute_sha256(directory / name) != expected:
            raise ValueError(f"{directory / name} does not match its recorded checksum.")
    lines = (directory / QUESTIONS_FILE_NAME).read_text(encoding="utf-8").splitlines()
    questions = [Question.model_validate_json(line) for line in lines]
    if len(questions) != manifest.question_count:
        raise ValueError(f"{len(questions)} questions, manifest says {manifest.question_count}.")
    return questions, manifest
