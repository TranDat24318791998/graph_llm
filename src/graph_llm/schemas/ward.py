"""Schemas of OSM administrative ward boundaries, frozen next to a road graph snapshot."""

from datetime import datetime
from enum import StrEnum

from pydantic import Field

from graph_llm.schemas.base import StrictModel
from graph_llm.schemas.question import EdgeRef

# One position as (longitude, latitude) in WGS 84 degrees, the order used by GeoJSON.
Position = tuple[float, float]

# A closed ring: the first and the last position are equal.
Ring = list[Position]


class Ward(StrictModel):
    """One administrative area (an OSM boundary relation) with its polygon.

    The polygon is given as closed rings assembled from the relation's member ways.
    A point lies in the ward if it lies inside an odd number of rings (outer and
    inner rings together), which also covers wards made of several parts.
    """

    relation_id: int
    name: str
    admin_level: int
    tags: dict[str, str] = Field(description="All OSM tags of the relation, as downloaded.")
    outer_rings: list[Ring] = Field(min_length=1)
    inner_rings: list[Ring]


class WardSnapshotMetadata(StrictModel):
    """Provenance of one frozen download of ward boundaries."""

    area_id: str = Field(description="Snapshot area whose rectangle was queried.")
    admin_level: int
    query: str
    query_date: datetime = Field(
        description="OSM state requested from Overpass (attic query): the snapshot download time."
    )
    downloaded_at: datetime
    endpoint: str
    osm_base_timestamp: str = Field(description="Data timestamp reported by the Overpass server.")
    ward_count: int
    raw_response_sha256: str
    wards_sha256: str


class AskableWard(StrictModel):
    """A ward that ward-level questions may name."""

    relation_id: int
    name: str


class WardLayerConfig(StrictModel):
    """Everything that defines how a reference graph is assigned to wards."""

    layer_id: str = Field(pattern=r"^[a-z0-9_]+$")
    graph_version: str
    ward_area_id: str = Field(description="Snapshot area whose frozen ward boundaries are used.")
    boundary_tolerance_m: float = Field(
        gt=0.0, description="Distance from a shared ward boundary within which an edge lies on it."
    )
    boundary_share: float = Field(
        gt=0.0,
        le=1.0,
        description="Share of an edge's length that must lie on a shared boundary.",
    )
    min_length_in_ward_m: float = Field(
        gt=0.0, description="Length an edge must have inside a ward to belong to it."
    )
    min_street_length_in_ward_m: float | None = Field(
        default=None,
        gt=0.0,
        description="Centre-line length a street must have inside a ward to pass through it "
        "(from layer v2 on). None: every ward of one of its edges counts (layer v1).",
    )
    askable_wards: list[AskableWard]
    askable_reason: str


class EdgeWardClass(StrEnum):
    """Which part of the assignment rule decided the wards of an edge."""

    SINGLE_WARD = "single_ward"
    SEVERAL_WARDS_BY_LENGTH = "several_wards_by_length"
    BOUNDARY = "boundary"
    MIDPOINT_FALLBACK = "midpoint_fallback"


class EdgeWardAssignment(StrictModel):
    """The wards one directed edge of the road graph belongs to."""

    edge: EdgeRef
    ward_ids: list[int] = Field(min_length=1, description="Relation ids, ascending.")
    assignment_class: EdgeWardClass = Field(description="Rule that decided the edge's own wards.")
    boundary_pairs: list[tuple[int, int]] = Field(
        description="Pairs of wards (smaller relation id first) whose shared boundary it lies on."
    )
    widened_by_partner: bool = Field(
        description="True if a partner carriageway (divided road, or a reverse edge drawn as a "
        "separate way) added wards to the edge."
    )


class StreetWardLength(StrictModel):
    """Centre-line length of one street inside one ward."""

    ward_id: int
    length_m: float = Field(
        description="Centre-line length of the street's edges that belong to the ward."
    )
    shared_length_m: float = Field(
        description="Part of length_m on edges that also belong to another ward, so it is "
        "counted in each of those wards."
    )


class StreetWardFacts(StrictModel):
    """Ward facts of one street, derived from the wards of its edges."""

    street_id: str
    ward_ids: list[int] = Field(description="Wards the street passes through, ascending.")
    entirely_in_ward_id: int | None = Field(
        description="The ward if the street passes through that ward only."
    )
    boundary_pairs: list[tuple[int, int]] = Field(
        description="Ward pairs whose shared boundary some edge of the street lies on."
    )
    lengths: list[StreetWardLength] = Field(description="One entry per ward in ward_ids.")
    dropped_lengths: list[StreetWardLength] = Field(
        default_factory=list,
        description="Wards that some edge of the street belongs to but where the street is "
        "shorter than min_street_length_in_ward_m, so it does not pass through them.",
    )


class WardLayerMetadata(StrictModel):
    """Provenance of one frozen ward layer."""

    config: WardLayerConfig
    created_at: datetime
    graph_graphml_sha256: str = Field(description="Checksum of the reference graph's GraphML.")
    graph_streets_sha256: str
    ward_snapshot: WardSnapshotMetadata
    edge_count: int
    street_count: int
    edge_wards_sha256: str
    street_wards_sha256: str
