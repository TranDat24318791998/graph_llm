"""Download OSM ward boundaries once, freeze them, and load them with a checksum check.

After the 2025 administrative merger the wards (phường) of Ho Chi Minh City are
OSM boundary relations with ``admin_level=6``. They are fetched with an Overpass
query over the rectangle of a snapshot area. The query is an attic query dated
at the snapshot's download time, so the boundaries describe the same OSM state
as the road graph. Like a snapshot, the download is stored with its provenance
and never repeated for the same area id.

A relation's polygon arrives as member ways in arbitrary order and orientation.
They are joined end to end into closed rings; a ring that does not close is an
error, never silently dropped.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

from graph_llm.graph.restrictions import fetch_overpass
from graph_llm.graph.snapshot import METADATA_FILE_NAME as SNAPSHOT_METADATA_FILE_NAME
from graph_llm.graph.snapshot import compute_sha256, snapshot_directory
from graph_llm.schemas.graph import SnapshotMetadata, StudyArea
from graph_llm.schemas.ward import Position, Ring, Ward, WardSnapshotMetadata

WARD_ADMIN_LEVEL = 6
RAW_FILE_NAME = "overpass_response.json"
WARDS_FILE_NAME = "wards.json"
METADATA_FILE_NAME = "metadata.json"
OUTER_ROLES = ("outer", "")
INNER_ROLES = ("inner",)

OverpassFetcher = Callable[[str], tuple[str, bytes]]


def ward_directory(raw_data_directory: Path, area_id: str) -> Path:
    """Return the directory of the frozen ward boundaries of one snapshot area."""
    return raw_data_directory / f"{area_id}_wards"


def overpass_date(moment: datetime) -> str:
    """Format a time for an Overpass ``date`` setting (whole seconds, UTC).

    Fractions of a second are dropped, so the requested state is never later than
    the given moment.
    """
    return moment.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def ward_query(area: StudyArea, query_date: datetime, admin_level: int = WARD_ADMIN_LEVEL) -> str:
    """Return the attic Overpass query for the boundary relations that touch the area."""
    box = area.bounding_box
    return (
        f'[out:json][timeout:180][date:"{overpass_date(query_date)}"];'
        f'relation["boundary"="administrative"]["admin_level"="{admin_level}"]'
        f"({box.south},{box.west},{box.north},{box.east});"
        "out geom;"
    )


def way_positions(member: dict[str, object]) -> list[Position]:
    """Return the positions of one way member of an ``out geom`` response.

    Raises:
        ValueError: If the member carries no geometry.
    """
    geometry = member.get("geometry")
    if not isinstance(geometry, list) or len(geometry) < 2:
        raise ValueError(f"Way {member.get('ref')} has no geometry in the response.")
    positions: list[Position] = []
    for point in geometry:
        if not isinstance(point, dict):
            raise ValueError(f"Way {member.get('ref')} has a malformed point: {point!r}.")
        positions.append((float(point["lon"]), float(point["lat"])))
    return positions


def assemble_rings(ways: list[list[Position]], relation_id: int) -> list[Ring]:
    """Join ways end to end into closed rings.

    Ways may come in any order and either orientation. Ends are matched by exact
    position, which is safe because consecutive ways share an OSM node.

    Raises:
        ValueError: If the ways cannot be joined into closed rings.
    """
    remaining = [list(way) for way in ways]
    rings: list[Ring] = []
    while remaining:
        ring = remaining.pop(0)
        while ring[0] != ring[-1]:
            end = ring[-1]
            match_index = next(
                (index for index, way in enumerate(remaining) if end in (way[0], way[-1])),
                None,
            )
            if match_index is None:
                raise ValueError(
                    f"Relation {relation_id}: a ring does not close (open end at {end})."
                )
            way = remaining.pop(match_index)
            if way[0] != end:
                way.reverse()
            ring.extend(way[1:])
        if len(ring) < 4:
            raise ValueError(f"Relation {relation_id}: a ring has fewer than three corners.")
        rings.append(ring)
    return rings


def parse_ward(element: dict[str, object]) -> Ward:
    """Turn one Overpass relation element (``out geom``) into a ward.

    Raises:
        ValueError: If the relation lacks a name or admin level, has no outer ring,
            or its rings do not close.
    """
    relation_id = int(str(element["id"]))
    tags = element.get("tags")
    members = element.get("members")
    if not isinstance(tags, dict) or not isinstance(members, list):
        raise ValueError(f"Relation {relation_id} has no tags or no members.")
    if "name" not in tags or "admin_level" not in tags:
        raise ValueError(f"Relation {relation_id} has no name or no admin_level.")
    outer_ways: list[list[Position]] = []
    inner_ways: list[list[Position]] = []
    for member in members:
        if not isinstance(member, dict) or member.get("type") != "way":
            continue
        role = member.get("role")
        if role in OUTER_ROLES:
            outer_ways.append(way_positions(member))
        elif role in INNER_ROLES:
            inner_ways.append(way_positions(member))
    if not outer_ways:
        raise ValueError(f"Relation {relation_id} has no outer way.")
    return Ward(
        relation_id=relation_id,
        name=str(tags["name"]),
        admin_level=int(str(tags["admin_level"])),
        tags={str(key): str(value) for key, value in tags.items()},
        outer_rings=assemble_rings(outer_ways, relation_id),
        inner_rings=assemble_rings(inner_ways, relation_id),
    )


def parse_wards(response: dict[str, object]) -> list[Ward]:
    """Parse every relation of an Overpass response, ordered by relation id."""
    elements = response.get("elements", [])
    if not isinstance(elements, list):
        raise ValueError("The Overpass response has no list of elements.")
    wards = [
        parse_ward(element)
        for element in elements
        if isinstance(element, dict) and element.get("type") == "relation"
    ]
    return sorted(wards, key=lambda ward: ward.relation_id)


def read_snapshot_metadata(raw_data_directory: Path, area_id: str) -> SnapshotMetadata:
    """Read the metadata of a frozen snapshot without loading its graph."""
    path = snapshot_directory(raw_data_directory, area_id) / SNAPSHOT_METADATA_FILE_NAME
    return SnapshotMetadata.model_validate_json(path.read_text(encoding="utf-8"))


def download_wards(
    area: StudyArea,
    raw_data_directory: Path,
    fetch: OverpassFetcher = fetch_overpass,
) -> WardSnapshotMetadata:
    """Download and freeze the ward boundaries of a snapshot area.

    The query date is the snapshot's download time, read from its metadata.

    Args:
        area: The study area; its snapshot must already be frozen.
        raw_data_directory: The directory that holds the snapshots.
        fetch: Runs an Overpass query and returns (endpoint, response body).

    Raises:
        FileExistsError: If wards for this area id are already stored.
        ValueError: If the response cannot be parsed into closed rings.
    """
    target = ward_directory(raw_data_directory, area.area_id)
    if target.exists():
        raise FileExistsError(f"Wards already exist at {target}; they are immutable.")
    snapshot_metadata = read_snapshot_metadata(raw_data_directory, area.area_id)
    query_date = snapshot_metadata.downloaded_at
    query = ward_query(area, query_date)
    endpoint, body = fetch(query)
    response = json.loads(body)
    wards = parse_wards(response)
    target.mkdir(parents=True)
    (target / RAW_FILE_NAME).write_bytes(body)
    wards_path = target / WARDS_FILE_NAME
    wards_path.write_text(
        json.dumps([ward.model_dump(mode="json") for ward in wards], ensure_ascii=False, indent=1),
        encoding="utf-8",
    )
    metadata = WardSnapshotMetadata(
        area_id=area.area_id,
        admin_level=WARD_ADMIN_LEVEL,
        query=query,
        query_date=query_date,
        downloaded_at=datetime.now(UTC),
        endpoint=endpoint,
        osm_base_timestamp=str(response.get("osm3s", {}).get("timestamp_osm_base", "")),
        ward_count=len(wards),
        raw_response_sha256=compute_sha256(target / RAW_FILE_NAME),
        wards_sha256=compute_sha256(wards_path),
    )
    (target / METADATA_FILE_NAME).write_text(metadata.model_dump_json(indent=2), encoding="utf-8")
    return metadata


def load_wards(raw_data_directory: Path, area_id: str) -> tuple[list[Ward], WardSnapshotMetadata]:
    """Load frozen ward boundaries and verify both checksums.

    Raises:
        ValueError: If the raw response or the parsed file does not match its checksum.
    """
    target = ward_directory(raw_data_directory, area_id)
    metadata = WardSnapshotMetadata.model_validate_json(
        (target / METADATA_FILE_NAME).read_text(encoding="utf-8")
    )
    checks = [
        (target / RAW_FILE_NAME, metadata.raw_response_sha256),
        (target / WARDS_FILE_NAME, metadata.wards_sha256),
    ]
    for path, expected in checks:
        if compute_sha256(path) != expected:
            raise ValueError(f"{path} does not match its recorded checksum.")
    items = json.loads((target / WARDS_FILE_NAME).read_text(encoding="utf-8"))
    return [Ward.model_validate(item) for item in items], metadata
