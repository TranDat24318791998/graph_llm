"""Assign the edges and streets of a frozen reference graph to wards, and freeze the layer.

Writes data/processed/<layer_id>/. Done once per layer id, never overwritten.

Usage:
    uv run python scripts/build_ward_layer.py configs/wards/hcmc_district1_v3_p2_wards_v1.yaml
"""

import argparse
from pathlib import Path

from graph_llm.graph.ward_layer import build_and_freeze_ward_layer, load_ward_layer_config

PROCESSED_DATA_DIRECTORY = Path("data/processed")
RAW_DATA_DIRECTORY = Path("data/raw")


def main() -> None:
    """Parse arguments and build the ward layer."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    arguments = parser.parse_args()
    config = load_ward_layer_config(arguments.config)
    metadata = build_and_freeze_ward_layer(config, PROCESSED_DATA_DIRECTORY, RAW_DATA_DIRECTORY)
    print(
        f"Stored ward layer {config.layer_id}: {metadata.edge_count} edges, "
        f"{metadata.street_count} streets"
    )


if __name__ == "__main__":
    main()
