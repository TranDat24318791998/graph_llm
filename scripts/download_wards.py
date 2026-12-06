"""Download and freeze the OSM ward boundaries (admin_level 6) of a study area.

Writes data/raw/<area_id>_wards/. The query is dated at the snapshot's download
time, so the snapshot must already exist. Done once per area id, never repeated.

Usage:
    uv run python scripts/download_wards.py configs/areas/hcmc_district1_v3.yaml
"""

import argparse
from pathlib import Path

from graph_llm.graph.snapshot import load_study_area
from graph_llm.graph.wards import download_wards

RAW_DATA_DIRECTORY = Path("data/raw")


def main() -> None:
    """Parse arguments and download the wards."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("area_config", type=Path)
    arguments = parser.parse_args()
    metadata = download_wards(load_study_area(arguments.area_config), RAW_DATA_DIRECTORY)
    print(f"Stored {metadata.ward_count} wards from {metadata.endpoint}")
    print(
        f"Query date: {metadata.query_date}; Overpass data timestamp: {metadata.osm_base_timestamp}"
    )


if __name__ == "__main__":
    main()
