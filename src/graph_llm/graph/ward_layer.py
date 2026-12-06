"""Assign the edges and streets of a reference graph to wards, and freeze the result.

The ward layer sits next to a frozen reference graph; the graph itself is not
changed. Rule (docs/notes/ward_investigation_2026-12-06.md, decided 2026-12-06):

1. Geometry is compared in metres (UTM zone 48N).
2. Boundary edge: an edge with at least ``boundary_share`` of its length within
   ``boundary_tolerance_m`` of the boundary line shared by wards W1 and W2 belongs
   to both. Ward boundaries in this area often run along a street centre line.
3. Otherwise an edge belongs to every ward that holds at least
   ``min_length_in_ward_m`` of it. If no ward does (a short edge), it belongs to
   the single ward it lies in, or, if it touches several, to the ward of its midpoint.
4. A divided-road carriageway takes the union of its own wards and the wards of its
   partner carriageways (``carriageway_partners``), so both sides of a median
   always share their wards. The partner relation is made symmetric first.
   The same applies to a "two-way" edge whose reverse edge is drawn elsewhere:
   two separate one-way OSM ways that join the same two nodes on either side of a
   short median are labelled two-way by ``classify_street_edges`` (the reverse node
   pair exists), but they are two carriageways and may lie in different wards.
   Such a pair (geometries more than ``SAME_GEOMETRY_TOLERANCE_M`` apart) is
   treated as partners.
5. The two directions of a two-way stretch must end with the same wards; the
   build checks this and fails otherwise.

Street facts follow from the edge wards: the wards a street passes through, the
ward it lies entirely in, the ward pairs whose boundary it runs along, and its
centre-line length per ward (an edge in two wards counts in each). From layer v2
on, a street passes through a ward only if it has at least
``min_street_length_in_ward_m`` of centre line there (``street_ward_facts``).
"""

from __future__ import annotations

import json
from collections import defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import yaml
from pyproj import Transformer
from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon
from shapely.geometry.base import BaseGeometry
from shapely.ops import unary_union

from graph_llm.graph.carriageways import (
    EdgeDirection,
    carriageway_partners,
    centre_line_length_m,
    classify_all_streets,
    edge_polyline,
)
from graph_llm.graph.reference_graph import METADATA_FILE_NAME as GRAPH_METADATA_FILE_NAME
from graph_llm.graph.reference_graph import load_reference_graph
from graph_llm.graph.snapshot import compute_sha256
from graph_llm.graph.types import RoadGraph
from graph_llm.graph.wards import load_wards
from graph_llm.schemas.question import EdgeRef
from graph_llm.schemas.reference_graph import ReferenceGraphMetadata
from graph_llm.schemas.street import Street
from graph_llm.schemas.ward import (
    EdgeWardAssignment,
    EdgeWardClass,
    Position,
    StreetWardFacts,
    StreetWardLength,
    Ward,
    WardLayerConfig,
    WardLayerMetadata,
)

METRIC_CRS = "EPSG:32648"  # UTM zone 48N, which contains Ho Chi Minh City.
EDGE_WARDS_FILE_NAME = "edge_wards.json"
STREET_WARDS_FILE_NAME = "street_wards.json"
METADATA_FILE_NAME = "metadata.json"
# Pieces of an edge shorter than this inside a ward are numerical contact, not presence.
PART_EPSILON_M = 0.01
# Two directions of a two-way stretch are one drawing if their lines are this close.
SAME_GEOMETRY_TOLERANCE_M = 1.0

WardPair = tuple[int, int]
EdgeLabels = Mapping[str, Mapping[EdgeRef, EdgeDirection]]


def load_ward_layer_config(config_path: Path) -> WardLayerConfig:
    """Read and validate a ward layer config from a YAML file."""
    return WardLayerConfig.model_validate(yaml.safe_load(config_path.read_text(encoding="utf-8")))


class MetricProjection:
    """Projects (longitude, latitude) positions to metres."""

    def __init__(self) -> None:
        """Create the transformer from WGS 84 to the metric CRS."""
        self.transformer = Transformer.from_crs("EPSG:4326", METRIC_CRS, always_xy=True)

    def points(self, positions: Sequence[Position]) -> list[tuple[float, float]]:
        """Return the projected positions."""
        xs, ys = self.transformer.transform(
            [position[0] for position in positions], [position[1] for position in positions]
        )
        return [(float(x), float(y)) for x, y in zip(xs, ys, strict=True)]


def ward_polygon(ward: Ward, projection: MetricProjection) -> BaseGeometry:
    """Return a ward's area in metres: its outer rings minus its inner rings."""
    outer = unary_union([Polygon(projection.points(ring)) for ring in ward.outer_rings])
    if not ward.inner_rings:
        return outer
    inner = unary_union([Polygon(projection.points(ring)) for ring in ward.inner_rings])
    return outer.difference(inner)


@dataclass(frozen=True)
class WardGeometry:
    """Ward polygons and shared boundary zones in metres, indexed for fast lookup."""

    ward_ids: list[int]
    polygons: list[BaseGeometry]
    polygon_index: STRtree
    pairs: list[WardPair]
    zones: list[BaseGeometry]
    zone_index: STRtree

    @classmethod
    def build(
        cls, wards: Sequence[Ward], projection: MetricProjection, tolerance_m: float
    ) -> WardGeometry:
        """Project the wards and buffer every boundary line shared by two wards."""
        ordered = sorted(wards, key=lambda ward: ward.relation_id)
        ward_ids = [ward.relation_id for ward in ordered]
        polygons = [ward_polygon(ward, projection) for ward in ordered]
        pairs: list[WardPair] = []
        zones: list[BaseGeometry] = []
        for first_index, first in enumerate(polygons):
            for second_index in range(first_index + 1, len(polygons)):
                shared = first.boundary.intersection(polygons[second_index].boundary)
                if shared.length > 0:
                    pairs.append((ward_ids[first_index], ward_ids[second_index]))
                    zones.append(shared.buffer(tolerance_m))
        return cls(
            ward_ids=ward_ids,
            polygons=polygons,
            polygon_index=STRtree(polygons),
            pairs=pairs,
            zones=zones,
            zone_index=STRtree(zones),
        )

    def lengths_in_wards(self, line: LineString) -> dict[int, float]:
        """Return the length of a line inside each ward it enters (pieces above epsilon)."""
        lengths: dict[int, float] = {}
        for index in self.polygon_index.query(line):
            length_m = line.intersection(self.polygons[int(index)]).length
            if length_m > PART_EPSILON_M:
                lengths[self.ward_ids[int(index)]] = length_m
        return lengths

    def boundary_pairs_of(self, line: LineString, share: float) -> list[WardPair]:
        """Return the ward pairs whose shared boundary holds at least ``share`` of a line."""
        if line.length == 0:
            return []
        pairs = [
            self.pairs[int(index)]
            for index in self.zone_index.query(line)
            if line.intersection(self.zones[int(index)]).length >= share * line.length
        ]
        return sorted(pairs)

    def ward_at(self, point: Point) -> int | None:
        """Return the ward that contains a point, if any."""
        for index in self.polygon_index.query(point):
            if self.polygons[int(index)].covers(point):
                return self.ward_ids[int(index)]
        return None


@dataclass(frozen=True)
class OwnWards:
    """The wards of an edge from its own geometry, before divided-road widening."""

    ward_ids: frozenset[int]
    assignment_class: EdgeWardClass
    boundary_pairs: list[WardPair]


def own_wards_of_line(
    line: LineString, geometry: WardGeometry, config: WardLayerConfig
) -> OwnWards:
    """Apply rules 2 and 3 of the module docstring to one edge line in metres.

    Raises:
        ValueError: If the line lies outside every ward.
    """
    lengths = geometry.lengths_in_wards(line)
    pairs = geometry.boundary_pairs_of(line, config.boundary_share)
    long_enough = {
        ward for ward, length in lengths.items() if length >= config.min_length_in_ward_m
    }
    if pairs:
        wards = {ward for pair in pairs for ward in pair} | long_enough
        return OwnWards(frozenset(wards), EdgeWardClass.BOUNDARY, pairs)
    if len(long_enough) >= 2:
        return OwnWards(frozenset(long_enough), EdgeWardClass.SEVERAL_WARDS_BY_LENGTH, [])
    if len(long_enough) == 1:
        return OwnWards(frozenset(long_enough), EdgeWardClass.SINGLE_WARD, [])
    if len(lengths) == 1:
        return OwnWards(frozenset(lengths), EdgeWardClass.SINGLE_WARD, [])
    midpoint = line.interpolate(0.5, normalized=True)
    ward = geometry.ward_at(midpoint)
    if ward is None and lengths:
        ward = max(lengths, key=lambda candidate: lengths[candidate])
    if ward is None:
        raise ValueError("An edge lies outside every ward.")
    return OwnWards(frozenset({ward}), EdgeWardClass.MIDPOINT_FALLBACK, [])


def edge_line(graph: RoadGraph, edge: EdgeRef, projection: MetricProjection) -> LineString:
    """Return an edge's geometry in metres."""
    return LineString(projection.points(edge_polyline(graph, edge)))


def symmetric_partners(
    graph: RoadGraph, streets: Iterable[Street], labels: EdgeLabels, max_separation_m: float
) -> dict[EdgeRef, set[EdgeRef]]:
    """Return the partner carriageways of every divided edge, in both directions."""
    partners: dict[EdgeRef, set[EdgeRef]] = defaultdict(set)
    for street in streets:
        street_labels = labels[street.street_id]
        found = carriageway_partners(graph, street.edges, max_separation_m)
        for edge, others in found.items():
            if street_labels[edge] is not EdgeDirection.DIVIDED:
                continue
            for other in others:
                partners[edge].add(other)
                partners[other].add(edge)
    return dict(partners)


def reverse_edges_in_street(street: Street) -> dict[EdgeRef, list[EdgeRef]]:
    """Return, for every edge of a street, the street's edges in the opposite direction."""
    by_nodes: dict[tuple[int, int], list[EdgeRef]] = defaultdict(list)
    for edge in street.edges:
        by_nodes[(edge.source_node_id, edge.target_node_id)].append(edge)
    return {
        edge: by_nodes.get((edge.target_node_id, edge.source_node_id), []) for edge in street.edges
    }


def separately_drawn_reverse_pairs(
    streets: Iterable[Street], labels: EdgeLabels, lines: Mapping[EdgeRef, LineString]
) -> dict[EdgeRef, set[EdgeRef]]:
    """Return two-way edges whose reverse edge follows a different line (two carriageways)."""
    pairs: dict[EdgeRef, set[EdgeRef]] = defaultdict(set)
    for street in streets:
        street_labels = labels[street.street_id]
        for edge, reverses in reverse_edges_in_street(street).items():
            if street_labels[edge] is not EdgeDirection.TWO_WAY:
                continue
            for reverse in reverses:
                if lines[edge].hausdorff_distance(lines[reverse]) > SAME_GEOMETRY_TOLERANCE_M:
                    pairs[edge].add(reverse)
                    pairs[reverse].add(edge)
    return dict(pairs)


def check_two_way_stretches(
    streets: Iterable[Street], labels: EdgeLabels, assignments: Mapping[EdgeRef, EdgeWardAssignment]
) -> None:
    """Check that both directions of every two-way stretch have the same wards.

    Raises:
        ValueError: If some two-way edge and its reverse edge differ in wards.
    """
    problems = []
    for street in streets:
        reverse_edges = reverse_edges_in_street(street)
        for edge, label in labels[street.street_id].items():
            if label is not EdgeDirection.TWO_WAY:
                continue
            for reverse in reverse_edges[edge]:
                if assignments[edge].ward_ids != assignments[reverse].ward_ids:
                    problems.append(f"{street.street_id}: {edge} / {reverse}")
    if problems:
        raise ValueError("Two-way stretches with different wards: " + "; ".join(problems))


def assign_edges(
    graph: RoadGraph,
    streets: Sequence[Street],
    labels: EdgeLabels,
    wards: Sequence[Ward],
    config: WardLayerConfig,
    max_separation_m: float,
) -> dict[EdgeRef, EdgeWardAssignment]:
    """Assign every edge of the graph to wards (rules 1-5 of the module docstring)."""
    projection = MetricProjection()
    geometry = WardGeometry.build(wards, projection, config.boundary_tolerance_m)
    lines: dict[EdgeRef, LineString] = {}
    own: dict[EdgeRef, OwnWards] = {}
    for source, target, key in graph.edges(keys=True):
        edge = EdgeRef(source_node_id=source, target_node_id=target, key=key)
        lines[edge] = edge_line(graph, edge, projection)
        own[edge] = own_wards_of_line(lines[edge], geometry, config)
    partners = symmetric_partners(graph, streets, labels, max_separation_m)
    for edge, others in separately_drawn_reverse_pairs(streets, labels, lines).items():
        partners.setdefault(edge, set()).update(others)
    assignments: dict[EdgeRef, EdgeWardAssignment] = {}
    for edge, own_wards in own.items():
        widened = set(own_wards.ward_ids)
        for partner in partners.get(edge, set()):
            widened |= own[partner].ward_ids
        assignments[edge] = EdgeWardAssignment(
            edge=edge,
            ward_ids=sorted(widened),
            assignment_class=own_wards.assignment_class,
            boundary_pairs=own_wards.boundary_pairs,
            widened_by_partner=widened != own_wards.ward_ids,
        )
    check_two_way_stretches(streets, labels, assignments)
    return assignments


def street_lengths_per_ward(
    street: Street,
    street_labels: Mapping[EdgeRef, EdgeDirection],
    assignments: Mapping[EdgeRef, EdgeWardAssignment],
    edge_lengths_m: Mapping[EdgeRef, float],
) -> list[StreetWardLength]:
    """Return the street's centre-line length in every ward one of its edges belongs to."""
    ward_ids = sorted({ward for edge in street.edges for ward in assignments[edge].ward_ids})
    lengths = []
    for ward_id in ward_ids:
        in_ward = {
            edge: label
            for edge, label in street_labels.items()
            if ward_id in assignments[edge].ward_ids
        }
        shared = {
            edge: label for edge, label in in_ward.items() if len(assignments[edge].ward_ids) > 1
        }
        lengths.append(
            StreetWardLength(
                ward_id=ward_id,
                length_m=centre_line_length_m(in_ward, edge_lengths_m),
                shared_length_m=centre_line_length_m(shared, edge_lengths_m),
            )
        )
    return lengths


def street_ward_facts(
    street: Street,
    street_labels: Mapping[EdgeRef, EdgeDirection],
    assignments: Mapping[EdgeRef, EdgeWardAssignment],
    edge_lengths_m: Mapping[EdgeRef, float],
    min_street_length_in_ward_m: float | None = None,
) -> StreetWardFacts:
    """Derive the ward facts of one street from the wards of its edges.

    With ``min_street_length_in_ward_m``, a street passes through a ward only if its
    centre-line length there reaches that value; a street that reaches it nowhere
    keeps the one ward where it is longest. This drops the few metres by which a
    street ending on a boundary street reaches across it. "Entirely in" follows from
    the kept wards, and a boundary pair is kept only if both of its wards are kept.
    Without it (layer v1), every ward of an edge counts.
    """
    all_lengths = street_lengths_per_ward(street, street_labels, assignments, edge_lengths_m)
    kept = all_lengths
    if min_street_length_in_ward_m is not None and all_lengths:
        kept = [entry for entry in all_lengths if entry.length_m >= min_street_length_in_ward_m]
        if not kept:
            kept = [max(all_lengths, key=lambda entry: entry.length_m)]
    kept_ids = [entry.ward_id for entry in kept]
    pairs = sorted(
        {
            pair
            for edge in street.edges
            for pair in assignments[edge].boundary_pairs
            if pair[0] in kept_ids and pair[1] in kept_ids
        }
    )
    return StreetWardFacts(
        street_id=street.street_id,
        ward_ids=kept_ids,
        entirely_in_ward_id=kept_ids[0] if len(kept_ids) == 1 else None,
        boundary_pairs=pairs,
        lengths=kept,
        dropped_lengths=[entry for entry in all_lengths if entry not in kept],
    )


def assign_streets(
    graph: RoadGraph,
    streets: Sequence[Street],
    labels: EdgeLabels,
    assignments: Mapping[EdgeRef, EdgeWardAssignment],
    min_street_length_in_ward_m: float | None = None,
) -> dict[str, StreetWardFacts]:
    """Return the ward facts of every street."""
    lengths_m = {
        edge: float(graph.edges[edge.source_node_id, edge.target_node_id, edge.key]["length"])
        for edge in assignments
    }
    return {
        street.street_id: street_ward_facts(
            street, labels[street.street_id], assignments, lengths_m, min_street_length_in_ward_m
        )
        for street in streets
    }


def check_askable_wards(config: WardLayerConfig, wards: Sequence[Ward]) -> None:
    """Check that every askable ward exists in the snapshot under the configured name.

    Raises:
        ValueError: If an askable ward is missing or named differently.
    """
    names = {ward.relation_id: ward.name for ward in wards}
    for askable in config.askable_wards:
        if names.get(askable.relation_id) != askable.name:
            raise ValueError(
                f"Askable ward {askable.relation_id} {askable.name!r} is not in the snapshot "
                f"(found {names.get(askable.relation_id)!r})."
            )


def ward_layer_directory(processed_data_directory: Path, layer_id: str) -> Path:
    """Return the directory of a frozen ward layer."""
    return processed_data_directory / layer_id


def build_and_freeze_ward_layer(
    config: WardLayerConfig, processed_data_directory: Path, raw_data_directory: Path
) -> WardLayerMetadata:
    """Build the ward layer of a frozen reference graph and write it once.

    Raises:
        FileExistsError: If a layer with this id already exists.
    """
    target = ward_layer_directory(processed_data_directory, config.layer_id)
    if target.exists():
        raise FileExistsError(f"Ward layer already exists at {target}; it is immutable.")
    reference = load_reference_graph(
        processed_data_directory, raw_data_directory, config.graph_version
    )
    wards, ward_metadata = load_wards(raw_data_directory, config.ward_area_id)
    check_askable_wards(config, wards)
    max_separation_m = reference.metadata.config.junctions.carriageway_max_separation_m
    labels = classify_all_streets(reference.graph, reference.streets, max_separation_m)
    assignments = assign_edges(
        reference.graph, reference.streets, labels, wards, config, max_separation_m
    )
    facts = assign_streets(
        reference.graph,
        reference.streets,
        labels,
        assignments,
        config.min_street_length_in_ward_m,
    )
    target.mkdir(parents=True)
    edge_path = target / EDGE_WARDS_FILE_NAME
    street_path = target / STREET_WARDS_FILE_NAME
    edge_path.write_text(
        json.dumps(
            [assignment.model_dump(mode="json") for assignment in assignments.values()],
            ensure_ascii=False,
            indent=1,
        ),
        encoding="utf-8",
    )
    street_path.write_text(
        json.dumps(
            [facts[street_id].model_dump(mode="json") for street_id in sorted(facts)],
            ensure_ascii=False,
            indent=1,
        ),
        encoding="utf-8",
    )
    metadata = WardLayerMetadata(
        config=config,
        created_at=datetime.now(UTC),
        graph_graphml_sha256=reference.metadata.graphml_sha256,
        graph_streets_sha256=reference.metadata.streets_sha256,
        ward_snapshot=ward_metadata,
        edge_count=len(assignments),
        street_count=len(facts),
        edge_wards_sha256=compute_sha256(edge_path),
        street_wards_sha256=compute_sha256(street_path),
    )
    (target / METADATA_FILE_NAME).write_text(metadata.model_dump_json(indent=2), encoding="utf-8")
    return metadata


@dataclass(frozen=True)
class WardView:
    """Read-only ward facts of a reference graph, next to its GraphView."""

    wards: dict[int, Ward]
    askable_ward_ids: tuple[int, ...]
    edge_wards: dict[EdgeRef, EdgeWardAssignment]
    street_facts: dict[str, StreetWardFacts]
    metadata: WardLayerMetadata

    def ward_name(self, ward_id: int) -> str:
        """Return the name of a ward, for example 'Phường Bến Thành'."""
        return self.wards[ward_id].name

    def edge_ward_ids(self, edge: EdgeRef) -> set[int]:
        """Return the wards an edge belongs to."""
        return set(self.edge_wards[edge].ward_ids)

    def street_ward_ids(self, street_id: str) -> set[int]:
        """Return the wards a street passes through."""
        return set(self.street_facts[street_id].ward_ids)

    def lies_entirely_in(self, street_id: str, ward_id: int) -> bool:
        """Return True if the street passes through this ward and no other."""
        return self.street_facts[street_id].entirely_in_ward_id == ward_id

    def boundary_pairs(self, street_id: str) -> list[WardPair]:
        """Return the ward pairs whose shared boundary the street runs along."""
        return list(self.street_facts[street_id].boundary_pairs)

    def street_length_in_ward_m(self, street_id: str, ward_id: int) -> float:
        """Return the street's centre-line length in a ward (0 if it does not enter it)."""
        for entry in self.street_facts[street_id].lengths:
            if entry.ward_id == ward_id:
                return entry.length_m
        return 0.0

    def streets_passing_through(self, ward_id: int) -> set[str]:
        """Return the streets (any category) that pass through a ward."""
        return {
            street_id for street_id, facts in self.street_facts.items() if ward_id in facts.ward_ids
        }


def load_ward_view(
    processed_data_directory: Path, raw_data_directory: Path, layer_id: str
) -> WardView:
    """Load a frozen ward layer and its ward boundaries, verifying every checksum.

    The reference graph is not loaded; its recorded GraphML checksum is compared
    with the one the layer was built from.

    Raises:
        ValueError: If a file does not match its recorded checksum, or the graph or
            the ward snapshot differs from the ones the layer was built from.
    """
    target = ward_layer_directory(processed_data_directory, layer_id)
    metadata = WardLayerMetadata.model_validate_json(
        (target / METADATA_FILE_NAME).read_text(encoding="utf-8")
    )
    for path, expected in [
        (target / EDGE_WARDS_FILE_NAME, metadata.edge_wards_sha256),
        (target / STREET_WARDS_FILE_NAME, metadata.street_wards_sha256),
    ]:
        if compute_sha256(path) != expected:
            raise ValueError(f"{path} does not match its recorded checksum.")
    graph_metadata = ReferenceGraphMetadata.model_validate_json(
        (
            processed_data_directory / metadata.config.graph_version / GRAPH_METADATA_FILE_NAME
        ).read_text(encoding="utf-8")
    )
    if graph_metadata.graphml_sha256 != metadata.graph_graphml_sha256:
        raise ValueError("The reference graph differs from the one the layer was built from.")
    wards, ward_metadata = load_wards(raw_data_directory, metadata.config.ward_area_id)
    if ward_metadata != metadata.ward_snapshot:
        raise ValueError("The ward snapshot differs from the one the layer was built from.")
    edge_items = json.loads((target / EDGE_WARDS_FILE_NAME).read_text(encoding="utf-8"))
    street_items = json.loads((target / STREET_WARDS_FILE_NAME).read_text(encoding="utf-8"))
    edge_wards = [EdgeWardAssignment.model_validate(item) for item in edge_items]
    street_facts = [StreetWardFacts.model_validate(item) for item in street_items]
    return WardView(
        wards={ward.relation_id: ward for ward in wards},
        askable_ward_ids=tuple(ward.relation_id for ward in metadata.config.askable_wards),
        edge_wards={assignment.edge: assignment for assignment in edge_wards},
        street_facts={facts.street_id: facts for facts in street_facts},
        metadata=metadata,
    )
