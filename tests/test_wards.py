"""Tests of ward boundary parsing and freezing; no network access."""

import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from graph_llm.graph.wards import (
    RAW_FILE_NAME,
    WARDS_FILE_NAME,
    download_wards,
    load_wards,
    parse_ward,
    ward_directory,
)
from graph_llm.schemas.graph import BoundingBox, SnapshotMetadata, StudyArea
from graph_llm.schemas.ward import Position

AREA = StudyArea(
    area_id="test_area",
    description="Test rectangle",
    bounding_box=BoundingBox(west=106.0, south=10.0, east=106.1, north=10.1),
    network_type="drive",
    simplify=False,
)
SNAPSHOT_TIME = datetime(2026, 11, 24, 17, 42, 35, 352666, tzinfo=UTC)


def way(ref: int, role: str, positions: list[Position]) -> dict[str, object]:
    return {
        "type": "way",
        "ref": ref,
        "role": role,
        "geometry": [{"lon": lon, "lat": lat} for lon, lat in positions],
    }


def relation(relation_id: int, members: list[dict[str, object]]) -> dict[str, object]:
    return {
        "type": "relation",
        "id": relation_id,
        "tags": {
            "type": "boundary",
            "boundary": "administrative",
            "admin_level": "6",
            "name": f"Phường {relation_id}",
        },
        "members": members,
    }


# A square ward 0,0 - 2,2 drawn as three ways: south edge, east+north edge, west edge.
SOUTH = [(0.0, 0.0), (1.0, 0.0), (2.0, 0.0)]
EAST_NORTH = [(2.0, 0.0), (2.0, 2.0), (0.0, 2.0)]
WEST = [(0.0, 2.0), (0.0, 0.0)]
HOLE = [(0.5, 0.5), (1.5, 0.5), (1.5, 1.5), (0.5, 0.5)]


def square_relation(relation_id: int = 1) -> dict[str, object]:
    """The square in shuffled order, with the south edge reversed, plus a label node."""
    return relation(
        relation_id,
        [
            {"type": "node", "ref": 99, "role": "label"},
            way(3, "outer", WEST),
            way(1, "outer", list(reversed(SOUTH))),
            way(2, "outer", EAST_NORTH),
        ],
    )


def test_outer_ring_is_assembled_from_shuffled_and_reversed_ways() -> None:
    ward = parse_ward(square_relation())
    assert ward.name == "Phường 1"
    assert ward.admin_level == 6
    assert ward.inner_rings == []
    assert len(ward.outer_rings) == 1
    ring = ward.outer_rings[0]
    assert ring[0] == ring[-1]
    assert len(ring) == 6  # five distinct corners, the first repeated at the end
    assert set(ring) == set(SOUTH) | set(EAST_NORTH) | set(WEST)


def test_inner_ring_is_kept_apart_from_the_outer_ring() -> None:
    element = square_relation()
    members = element["members"]
    assert isinstance(members, list)
    members.append(way(4, "inner", HOLE))
    ward = parse_ward(element)
    assert len(ward.outer_rings) == 1
    assert ward.inner_rings == [HOLE]


def test_ring_that_does_not_close_fails_loudly() -> None:
    element = relation(5, [way(1, "outer", SOUTH), way(2, "outer", EAST_NORTH)])
    with pytest.raises(ValueError, match="does not close"):
        parse_ward(element)


def write_snapshot_metadata(raw_directory: Path) -> None:
    directory = raw_directory / AREA.area_id
    directory.mkdir(parents=True)
    metadata = SnapshotMetadata(
        area=AREA,
        downloaded_at=SNAPSHOT_TIME,
        osmnx_version="2.1.2",
        node_count=0,
        edge_count=0,
        graphml_sha256="0" * 64,
    )
    (directory / "metadata.json").write_text(metadata.model_dump_json(), encoding="utf-8")


class FakeOverpass:
    """Returns a fixed response and records the queries it was given."""

    def __init__(self) -> None:
        self.queries: list[str] = []

    def __call__(self, query: str) -> tuple[str, bytes]:
        self.queries.append(query)
        response = {
            "osm3s": {"timestamp_osm_base": "2026-12-06T00:00:00Z"},
            "elements": [square_relation(2), square_relation(1)],
        }
        return "https://example.invalid/api", json.dumps(response).encode()


def test_download_dates_the_query_at_the_snapshot_and_freezes_the_result(tmp_path: Path) -> None:
    write_snapshot_metadata(tmp_path)
    fetch = FakeOverpass()
    metadata = download_wards(AREA, tmp_path, fetch)
    assert '[date:"2026-11-24T17:42:35Z"]' in fetch.queries[0]
    assert '["admin_level"="6"](10.0,106.0,10.1,106.1)' in fetch.queries[0]
    assert metadata.query_date == SNAPSHOT_TIME
    assert metadata.ward_count == 2
    assert metadata.osm_base_timestamp == "2026-12-06T00:00:00Z"
    wards, loaded_metadata = load_wards(tmp_path, AREA.area_id)
    assert [ward.relation_id for ward in wards] == [1, 2]
    assert loaded_metadata == metadata


def test_download_refuses_to_overwrite(tmp_path: Path) -> None:
    write_snapshot_metadata(tmp_path)
    download_wards(AREA, tmp_path, FakeOverpass())
    fetch = FakeOverpass()
    with pytest.raises(FileExistsError):
        download_wards(AREA, tmp_path, fetch)
    assert fetch.queries == []


@pytest.mark.parametrize("file_name", [WARDS_FILE_NAME, RAW_FILE_NAME])
def test_load_detects_a_modified_file(tmp_path: Path, file_name: str) -> None:
    write_snapshot_metadata(tmp_path)
    download_wards(AREA, tmp_path, FakeOverpass())
    path = ward_directory(tmp_path, AREA.area_id) / file_name
    path.write_text(path.read_text(encoding="utf-8") + " ", encoding="utf-8")
    with pytest.raises(ValueError, match="checksum"):
        load_wards(tmp_path, AREA.area_id)
