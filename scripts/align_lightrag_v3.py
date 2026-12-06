"""A2: align the LightRAG graph of an experiment (corpus text v3) with the reference graph.

Writes <output_dir>/a2_alignment.md and <output_dir>/a2_alignment.csv. Reads the index's
GraphML file only; LightRAG is not started and no model is called.

Usage:
    uv run python scripts/align_lightrag_v3.py configs/experiments/exp004.yaml \
        experiments/EXP-004-phase1-round1/results
"""

import argparse
from pathlib import Path

import yaml

from graph_llm.analysis.lightrag_alignment_v3 import (
    align_v3,
    load_lightrag_graph,
    render_markdown,
    write_csv,
)
from graph_llm.evaluation.runner import (
    LIGHTRAG_DIRECTORY,
    PROCESSED_DATA_DIRECTORY,
    RAW_DATA_DIRECTORY,
)
from graph_llm.graph.ward_layer import load_ward_view
from graph_llm.questions.graph_view import load_graph_view
from graph_llm.representations.corpus_store import load_corpus
from graph_llm.schemas.experiment import ExperimentConfig


def main() -> None:
    """Parse arguments, align the graph and write the report."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    parser.add_argument("output_directory", type=Path)
    arguments = parser.parse_args()
    config = ExperimentConfig.model_validate(
        yaml.safe_load(arguments.config.read_text(encoding="utf-8"))
    )
    if config.ward_layer_id is None:
        parser.error("The A2 alignment for corpus text v3 needs a ward layer in the config.")
    view = load_graph_view(PROCESSED_DATA_DIRECTORY, RAW_DATA_DIRECTORY, config.graph_version)
    wards = load_ward_view(PROCESSED_DATA_DIRECTORY, RAW_DATA_DIRECTORY, config.ward_layer_id)
    corpus = load_corpus(config.corpus_id)
    street_ids = [document.street_id for document in corpus.documents]
    graph = load_lightrag_graph(LIGHTRAG_DIRECTORY / config.lightrag_index_id)
    report = align_v3(config.lightrag_index_id, view, wards, street_ids, graph)
    arguments.output_directory.mkdir(parents=True, exist_ok=True)
    notes = [
        f"Corpus `{config.corpus_id}` ({len(street_ids)} street documents), graph "
        f"`{config.graph_version}`, ward layer `{config.ward_layer_id}`.",
        "",
    ]
    (arguments.output_directory / "a2_alignment.md").write_text(
        render_markdown(report, notes), encoding="utf-8"
    )
    write_csv(report, arguments.output_directory / "a2_alignment.csv")
    print(f"Wrote {arguments.output_directory / 'a2_alignment.md'}")


if __name__ == "__main__":
    main()
