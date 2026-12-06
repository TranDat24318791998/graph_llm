"""Build benchmark v0.4 questions: a dry run outside data/, or the freeze.

Enumerates, samples, renders and checks the planned questions. No LLM is involved.

Dry run (questions of some or all types, written outside data/):
    uv run python scripts/build_benchmark_v0_4.py configs/benchmark/v0_4.yaml \
        --types L1 L2 --output /path/to/scratch/dir

Freeze (all types, written once to data/benchmark/<version>/, refuses an existing
directory; with --expect-sha256 nothing is written unless the questions match):
    uv run python scripts/build_benchmark_v0_4.py configs/benchmark/v0_4.yaml \
        --freeze --expect-sha256 <sha256 of the reviewed dry run>
"""

import argparse
from pathlib import Path

from graph_llm.graph.ward_layer import load_ward_view
from graph_llm.questions.graph_view import load_graph_view
from graph_llm.questions.v0_4.build import build_questions, load_benchmark_v0_4_config
from graph_llm.questions.v0_4.freeze import (
    freeze_benchmark,
    graph_checksums,
    questions_text,
    report_text,
)
from graph_llm.questions.wording import load_wordings
from graph_llm.schemas.question import QuestionType

PROCESSED_DATA_DIRECTORY = Path("data/processed")
RAW_DATA_DIRECTORY = Path("data/raw")
BENCHMARK_DIRECTORY = Path("data/benchmark")
DATA_DIRECTORY = Path("data").resolve()


def main() -> None:
    """Parse arguments, build the questions, and write a dry run or freeze them."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    parser.add_argument("--types", nargs="+", choices=[t.value for t in QuestionType])
    parser.add_argument("--output", type=Path, help="Dry run: a directory outside data/.")
    parser.add_argument("--freeze", action="store_true", help="Write data/benchmark/<version>/.")
    parser.add_argument("--expect-sha256", help="Freeze only if questions.jsonl has this sha256.")
    arguments = parser.parse_args()
    if arguments.freeze == (arguments.output is not None):
        parser.error("Give either --output (dry run) or --freeze.")
    if arguments.freeze and arguments.types:
        parser.error("A freeze builds every planned type; --types is for dry runs.")
    if arguments.output is not None:
        output = arguments.output.resolve()
        if output == DATA_DIRECTORY or DATA_DIRECTORY in output.parents:
            parser.error("A dry run never writes under data/; use --freeze.")

    config = load_benchmark_v0_4_config(arguments.config)
    view = load_graph_view(PROCESSED_DATA_DIRECTORY, RAW_DATA_DIRECTORY, config.graph_version)
    wards = load_ward_view(PROCESSED_DATA_DIRECTORY, RAW_DATA_DIRECTORY, config.ward_layer_id)
    wordings = load_wordings(Path(path) for path in config.wording_files)
    types = {QuestionType(value) for value in arguments.types} if arguments.types else None
    result = build_questions(config, view, wards, wordings, types)

    if arguments.freeze:
        manifest = freeze_benchmark(
            config,
            arguments.config,
            result.questions,
            result.report,
            wards,
            graph_checksums(PROCESSED_DATA_DIRECTORY, config.graph_version),
            BENCHMARK_DIRECTORY,
            arguments.expect_sha256,
        )
        target = BENCHMARK_DIRECTORY / config.benchmark_version
        print(f"Froze {manifest.question_count} questions to {target}")
        print(f"questions sha256 {manifest.questions_sha256}")
        return

    output = arguments.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    (output / "questions.jsonl").write_text(questions_text(result.questions), encoding="utf-8")
    (output / "build_report.json").write_text(report_text(result.report), encoding="utf-8")
    print(f"Wrote {len(result.questions)} questions to {output / 'questions.jsonl'}")


if __name__ == "__main__":
    main()
