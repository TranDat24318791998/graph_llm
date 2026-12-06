"""Hand-built cases for the ward assignment rule; no network, no real data.

Three rectangular wards near the study area (0.001 degree is about 109 m east-west
and 111 m north-south here):

    lat 0.005 +-------------------------------+
              |            ward 3             |
    lat 0.003 +---------------+---------------+
              |    ward 1     |    ward 2     |
    lat 0.000 +---------------+---------------+
          lon 0.000       lon 0.002       lon 0.004
"""

import networkx as nx
import pytest
from shapely.geometry import LineString

from conftest import CONFIG
from graph_llm.graph.carriageways import classify_all_streets
from graph_llm.graph.streets import build_street_layer
from graph_llm.graph.types import RoadGraph
from graph_llm.graph.ward_layer import assign_edges, assign_streets, check_two_way_stretches
from graph_llm.schemas.question import EdgeRef
from graph_llm.schemas.street import Street
from graph_llm.schemas.ward import (
    EdgeWardAssignment,
    EdgeWardClass,
    Position,
    StreetWardFacts,
    Ward,
    WardLayerConfig,
)

LON = 106.7
LAT = 10.77
LAYER_CONFIG = WardLayerConfig(
    layer_id="test_wards",
    graph_version="test_p2",
    ward_area_id="test_area",
    boundary_tolerance_m=3.0,
    boundary_share=0.8,
    min_length_in_ward_m=20.0,
    askable_wards=[],
    askable_reason="test",
)


def rectangle_ward(relation_id: int, west: float, south: float, east: float, north: float) -> Ward:
    ring: list[Position] = [
        (LON + west, LAT + south),
        (LON + east, LAT + south),
        (LON + east, LAT + north),
        (LON + west, LAT + north),
        (LON + west, LAT + south),
    ]
    return Ward(
        relation_id=relation_id,
        name=f"Phường {relation_id}",
        admin_level=6,
        tags={},
        outer_rings=[ring],
        inner_rings=[],
    )


WARDS = [
    rectangle_ward(1, 0.0, 0.0, 0.002, 0.003),
    rectangle_ward(2, 0.002, 0.0, 0.004, 0.003),
    rectangle_ward(3, 0.0, 0.003, 0.004, 0.005),
]


class RoadBuilder:
    """Builds a small road graph from node positions given as degree offsets."""

    def __init__(self) -> None:
        self.graph: RoadGraph = nx.MultiDiGraph()
        self.graph.graph["crs"] = "epsg:4326"

    def node(self, node: int, lon: float, lat: float) -> None:
        self.graph.add_node(node, x=LON + lon, y=LAT + lat)

    def one_way(self, source: int, target: int, name: str, **tags: object) -> None:
        attributes: dict[str, object] = {
            "name": name,
            "highway": "secondary",
            "oneway": True,
            "length": 100.0,
        }
        attributes.update(tags)
        self.graph.add_edge(source, target, **attributes)

    def connector(self, source: int, target: int, length: float) -> None:
        self.graph.add_edge(source, target, highway="secondary_link", oneway=True, length=length)

    def two_way(self, first: int, second: int, name: str) -> None:
        self.one_way(first, second, name, oneway=False)
        self.one_way(second, first, name, oneway=False)

    def assign(
        self, min_street_length_in_ward_m: float | None = None
    ) -> tuple[dict[str, Street], dict[EdgeRef, EdgeWardAssignment], dict[str, StreetWardFacts]]:
        streets = build_street_layer(self.graph, CONFIG).streets
        labels = classify_all_streets(self.graph, streets)
        edges = assign_edges(self.graph, streets, labels, WARDS, LAYER_CONFIG, 40.0)
        facts = assign_streets(self.graph, streets, labels, edges, min_street_length_in_ward_m)
        return {street.display_name: street for street in streets}, edges, facts


def edge(source: int, target: int) -> EdgeRef:
    return EdgeRef(source_node_id=source, target_node_id=target, key=0)


def test_edge_inside_one_ward() -> None:
    roads = RoadBuilder()
    roads.node(1, 0.0005, 0.001)
    roads.node(2, 0.0015, 0.001)
    roads.two_way(1, 2, "Pasteur")
    streets, edges, facts = roads.assign()
    assert edges[edge(1, 2)].ward_ids == [1]
    assert edges[edge(1, 2)].assignment_class is EdgeWardClass.SINGLE_WARD
    street_facts = facts[streets["Pasteur"].street_id]
    assert street_facts.entirely_in_ward_id == 1
    assert street_facts.boundary_pairs == []
    # Two-way: both directions count once along the centre line.
    assert street_facts.lengths[0].length_m == pytest.approx(100.0)
    assert street_facts.lengths[0].shared_length_m == 0.0


def test_edge_crossing_a_boundary_with_enough_length_on_both_sides() -> None:
    roads = RoadBuilder()
    roads.node(1, 0.001, 0.001)
    roads.node(2, 0.003, 0.001)
    roads.two_way(1, 2, "Lê Lợi")
    streets, edges, facts = roads.assign()
    assert edges[edge(1, 2)].ward_ids == [1, 2]
    assert edges[edge(1, 2)].assignment_class is EdgeWardClass.SEVERAL_WARDS_BY_LENGTH
    street_facts = facts[streets["Lê Lợi"].street_id]
    assert street_facts.ward_ids == [1, 2]
    assert street_facts.entirely_in_ward_id is None
    # The edge belongs to both wards, so its full length counts in each and is marked shared.
    for entry in street_facts.lengths:
        assert entry.length_m == pytest.approx(100.0)
        assert entry.shared_length_m == pytest.approx(100.0)


def test_sliver_under_the_minimum_length_does_not_count() -> None:
    roads = RoadBuilder()
    roads.node(1, 0.001, 0.001)
    roads.node(2, 0.00215, 0.001)  # about 16 m past the boundary
    roads.two_way(1, 2, "Pasteur")
    streets, edges, facts = roads.assign()
    assert edges[edge(1, 2)].ward_ids == [1]
    assert edges[edge(1, 2)].assignment_class is EdgeWardClass.SINGLE_WARD
    assert facts[streets["Pasteur"].street_id].entirely_in_ward_id == 1


def test_two_way_street_on_the_boundary_belongs_to_both_wards() -> None:
    roads = RoadBuilder()
    roads.node(1, 0.002, 0.0005)
    roads.node(2, 0.002, 0.0025)
    roads.two_way(1, 2, "Trần Hưng Đạo")
    streets, edges, facts = roads.assign()
    for directed in (edge(1, 2), edge(2, 1)):
        assert edges[directed].ward_ids == [1, 2]
        assert edges[directed].assignment_class is EdgeWardClass.BOUNDARY
        assert edges[directed].boundary_pairs == [(1, 2)]
    street_facts = facts[streets["Trần Hưng Đạo"].street_id]
    assert street_facts.boundary_pairs == [(1, 2)]
    assert street_facts.entirely_in_ward_id is None


def test_divided_road_with_the_boundary_in_the_median() -> None:
    roads = RoadBuilder()
    # Northbound carriageway about 11 m west of the boundary, southbound 11 m east.
    roads.node(1, 0.0019, 0.0005)
    roads.node(2, 0.0019, 0.0025)
    roads.node(3, 0.0021, 0.0025)
    roads.node(4, 0.0021, 0.0005)
    roads.one_way(1, 2, "Nguyễn Văn Cừ")
    roads.one_way(3, 4, "Nguyễn Văn Cừ")
    # Unnamed turning links at both ends join the carriageways into one street.
    roads.connector(2, 3, 22.0)
    roads.connector(4, 1, 22.0)
    streets, edges, facts = roads.assign()
    for carriageway in (edge(1, 2), edge(3, 4)):
        assert edges[carriageway].ward_ids == [1, 2]
        assert edges[carriageway].assignment_class is EdgeWardClass.SINGLE_WARD
        assert edges[carriageway].widened_by_partner
    street_facts = facts[streets["Nguyễn Văn Cừ"].street_id]
    assert street_facts.ward_ids == [1, 2]
    assert street_facts.entirely_in_ward_id is None


def test_short_bridge_across_the_boundary_goes_to_the_ward_of_its_midpoint() -> None:
    roads = RoadBuilder()
    roads.node(1, 0.0008, 0.001)
    roads.node(2, 0.00187, 0.001)  # bridge start, about 14 m west of the boundary
    roads.node(3, 0.00215, 0.001)  # bridge end, about 16 m east of it
    roads.node(4, 0.0032, 0.001)
    roads.two_way(1, 2, "Cầu Kiệu")
    roads.two_way(2, 3, "Cầu Kiệu")
    roads.two_way(3, 4, "Cầu Kiệu")
    streets, edges, facts = roads.assign()
    assert edges[edge(2, 3)].ward_ids == [2]
    assert edges[edge(2, 3)].assignment_class is EdgeWardClass.MIDPOINT_FALLBACK
    assert edges[edge(1, 2)].ward_ids == [1]
    assert facts[streets["Cầu Kiệu"].street_id].ward_ids == [1, 2]


def test_street_through_three_wards() -> None:
    roads = RoadBuilder()
    roads.node(1, 0.001, 0.001)
    roads.node(2, 0.001, 0.004)
    roads.node(3, 0.003, 0.004)
    roads.node(4, 0.003, 0.001)
    roads.one_way(1, 2, "Nguyễn Thị Minh Khai", length=330.0)
    roads.one_way(2, 3, "Nguyễn Thị Minh Khai", length=220.0)
    roads.one_way(3, 4, "Nguyễn Thị Minh Khai", length=330.0)
    streets, edges, facts = roads.assign()
    assert edges[edge(1, 2)].ward_ids == [1, 3]
    assert edges[edge(2, 3)].ward_ids == [3]
    assert edges[edge(3, 4)].ward_ids == [2, 3]
    street_facts = facts[streets["Nguyễn Thị Minh Khai"].street_id]
    assert street_facts.ward_ids == [1, 2, 3]
    lengths = {entry.ward_id: entry for entry in street_facts.lengths}
    assert lengths[1].length_m == pytest.approx(330.0)
    assert lengths[3].length_m == pytest.approx(880.0)
    assert lengths[3].shared_length_m == pytest.approx(660.0)


def test_reverse_edge_drawn_as_a_separate_way_shares_the_wards() -> None:
    roads = RoadBuilder()
    roads.node(1, 0.001, 0.001)
    roads.node(2, 0.0018, 0.001)
    roads.one_way(1, 2, "Hai Bà Trưng", oneway=False)
    # The reverse edge is a separate way that bulges about 50 m into ward 2.
    bulge = LineString(
        [(LON + 0.0018, LAT + 0.001), (LON + 0.0025, LAT + 0.0012), (LON + 0.001, LAT + 0.001)]
    )
    roads.one_way(2, 1, "Hai Bà Trưng", oneway=False, geometry=bulge)
    _, edges, _ = roads.assign()
    assert edges[edge(1, 2)].ward_ids == [1, 2]
    assert edges[edge(1, 2)].widened_by_partner
    assert edges[edge(2, 1)].ward_ids == [1, 2]
    assert not edges[edge(2, 1)].widened_by_partner


def test_two_way_directions_with_different_wards_fail_the_check() -> None:
    roads = RoadBuilder()
    roads.node(1, 0.001, 0.001)
    roads.node(2, 0.0018, 0.001)
    roads.two_way(1, 2, "Pasteur")
    streets = build_street_layer(roads.graph, CONFIG).streets
    labels = classify_all_streets(roads.graph, streets)

    def assignment(directed: EdgeRef, ward_ids: list[int]) -> EdgeWardAssignment:
        return EdgeWardAssignment(
            edge=directed,
            ward_ids=ward_ids,
            assignment_class=EdgeWardClass.SINGLE_WARD,
            boundary_pairs=[],
            widened_by_partner=False,
        )

    inconsistent = {
        edge(1, 2): assignment(edge(1, 2), [1]),
        edge(2, 1): assignment(edge(2, 1), [2]),
    }
    with pytest.raises(ValueError, match="Two-way stretches with different wards"):
        check_two_way_stretches(streets, labels, inconsistent)


def test_street_reaching_across_a_boundary_by_a_short_end_edge_drops_that_ward() -> None:
    roads = RoadBuilder()
    roads.node(1, 0.0005, 0.001)
    roads.node(2, 0.00193, 0.001)
    roads.node(3, 0.00209, 0.001)  # the end edge has its midpoint just inside ward 2
    roads.one_way(1, 2, "Lương Hữu Khánh", length=155.0)
    roads.one_way(2, 3, "Lương Hữu Khánh", length=17.0)
    streets, edges, v1_facts = roads.assign()
    street_id = streets["Lương Hữu Khánh"].street_id
    assert edges[edge(2, 3)].ward_ids == [2]
    assert v1_facts[street_id].ward_ids == [1, 2]
    _, _, facts = roads.assign(min_street_length_in_ward_m=20.0)
    street_facts = facts[street_id]
    assert street_facts.ward_ids == [1]
    assert street_facts.entirely_in_ward_id == 1
    assert [entry.ward_id for entry in street_facts.lengths] == [1]
    assert [entry.ward_id for entry in street_facts.dropped_lengths] == [2]
    assert street_facts.dropped_lengths[0].length_m == pytest.approx(17.0)


def test_short_street_under_the_threshold_keeps_its_longest_ward() -> None:
    roads = RoadBuilder()
    roads.node(1, 0.0019, 0.001)
    roads.node(2, 0.002, 0.001)
    roads.node(3, 0.0021, 0.001)
    roads.one_way(1, 2, "Đường số 19", length=10.0)
    roads.one_way(2, 3, "Đường số 19", length=12.0)
    streets, _, facts = roads.assign(min_street_length_in_ward_m=20.0)
    street_facts = facts[streets["Đường số 19"].street_id]
    assert street_facts.ward_ids == [2]
    assert street_facts.entirely_in_ward_id == 2
    assert [entry.ward_id for entry in street_facts.dropped_lengths] == [1]


def test_boundary_street_keeps_both_wards_under_the_threshold() -> None:
    roads = RoadBuilder()
    roads.node(1, 0.002, 0.0005)
    roads.node(2, 0.002, 0.0025)
    roads.two_way(1, 2, "Trần Hưng Đạo")
    streets, _, facts = roads.assign(min_street_length_in_ward_m=20.0)
    street_facts = facts[streets["Trần Hưng Đạo"].street_id]
    assert street_facts.ward_ids == [1, 2]
    assert street_facts.boundary_pairs == [(1, 2)]
    assert street_facts.entirely_in_ward_id is None
    assert street_facts.dropped_lengths == []
