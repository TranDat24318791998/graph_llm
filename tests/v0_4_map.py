"""Hand-built map for the benchmark v0.4 tests (L1, L2): two wards, eleven named ways.

Two wards split at lon 0.002 (0.001 degree is about 109 m east-west):

    lat 0.003   5 ----- 6 -- 10 ----- 7 ----- 8        Lê Lợi: two-way 5-6-10-7-8
                |       ^     |               |
                |       |     v               |        Nguyễn Huệ: divided road,
                |       |     |               |          north 2->6, south 10->9
    lat 0.001   1 ----> 2 --> 9 ----> 3 ----> 4        Pasteur: one-way 1->2->9->3->4
                                              |        Công trường Thử: place, 4-13
    lat 0.0007                                13 ---- 15   Lý Tự Trọng: two-way 13-15
                                              |        Tôn Đức Thắng: two-way 13-14
    lat 0.0001                        16 ---- 14       Cầu Kiệu: bridge, two-way 14-16
            lon 0.0005  0.0015 0.0017  0.0025  0.0035  (15 at lon 0.0039; 16 at 0.003)
                Đường Số 7: two-way 1-5          Hai Bà Trưng: two-way 4-8
    Trần Hưng Đạo: two-way 11-12 on the ward boundary (lon 0.002, lat 0.0034-0.0039).

    Ward 101 "Phường Bến Thành": lon 0-0.002; ward 102 "Phường Sài Gòn": lon 0.002-0.004
    (both lat 0-0.004). Ward 103 "Phường Tân Định": lon 0-0.004, lat 0.004-0.006, with
    Võ Thị Sáu, one-way 17->18 (lat 0.005, lon 0.0005 -> 0.0015, 109 m), and Bà Huyện
    Thanh Quan, two-way 18-19 (lon 0.0015 -> 0.0025, 150 m); they meet only each other.

Hand-checked facts:
- Pasteur and Lê Lợi cross the boundary (both wards); Nguyễn Huệ and Đường Số 7 lie in
  101; Hai Bà Trưng, Tôn Đức Thắng, Lý Tự Trọng and Cầu Kiệu in 102; Trần Hưng Đạo lies
  on the boundary.
- Centre-line lengths: Pasteur 327 m, Lê Lợi 327 m, Nguyễn Huệ 221 m (mean of its two
  carriageways), Hai Bà Trưng 221 m, Đường Số 7 221 m, Tôn Đức Thắng 66 m, Trần Hưng
  Đạo 55 m, Cầu Kiệu 55 m, Lý Tự Trọng 44 m.
- The place edge 4-13 makes one junction of nodes 4 and 13, where Pasteur, Hai Bà
  Trưng, Tôn Đức Thắng and Lý Tự Trọng meet.
- Streets that meet: Pasteur - Đường Số 7, Nguyễn Huệ, Hai Bà Trưng, Tôn Đức Thắng, Lý
  Tự Trọng; Lê Lợi - Đường Số 7, Nguyễn Huệ, Hai Bà Trưng; Hai Bà Trưng - Pasteur, Tôn
  Đức Thắng, Lý Tự Trọng, Lê Lợi; Tôn Đức Thắng - Pasteur, Hai Bà Trưng, Lý Tự Trọng,
  Cầu Kiệu. Trần Hưng Đạo meets nothing.
- Cầu Kiệu is a bridge: regular, but not nameable.
- Streets lying entirely in a ward: Bến Thành - Nguyễn Huệ, Đường Số 7 (442 m); Sài Gòn -
  Hai Bà Trưng, Tôn Đức Thắng, Lý Tự Trọng, Cầu Kiệu (386 m); Tân Định - Võ Thị Sáu, Bà
  Huyện Thanh Quan (259 m). Streets passing through Bến Thành: Pasteur, Lê Lợi, Nguyễn
  Huệ, Đường Số 7, Trần Hưng Đạo; through Sài Gòn: Pasteur, Lê Lợi, Hai Bà Trưng, Tôn Đức
  Thắng, Lý Tự Trọng, Cầu Kiệu, Trần Hưng Đạo; through Tân Định: Võ Thị Sáu, Bà Huyện
  Thanh Quan.
"""

from datetime import UTC, datetime
from pathlib import Path

import networkx as nx

from conftest import CONFIG
from graph_llm.graph.carriageways import classify_all_streets
from graph_llm.graph.streets import build_street_layer
from graph_llm.graph.types import RoadGraph
from graph_llm.graph.ward_layer import WardView, assign_edges, assign_streets
from graph_llm.questions.graph_view import GraphView
from graph_llm.schemas.street import Street
from graph_llm.schemas.ward import (
    Position,
    Ward,
    WardLayerConfig,
    WardLayerMetadata,
    WardSnapshotMetadata,
)

ROOT = Path(__file__).resolve().parents[1]
LON, LAT = 106.7, 10.77
BEN_THANH, SAI_GON, TAN_DINH = 101, 102, 103


def rectangle_ward(
    relation_id: int, name: str, west: float, east: float, south: float = 0.0, north: float = 0.004
) -> Ward:
    ring: list[Position] = [
        (LON + west, LAT + south),
        (LON + east, LAT + south),
        (LON + east, LAT + north),
        (LON + west, LAT + north),
        (LON + west, LAT + south),
    ]
    return Ward(
        relation_id=relation_id,
        name=name,
        admin_level=6,
        tags={},
        outer_rings=[ring],
        inner_rings=[],
    )


WARDS = [
    rectangle_ward(BEN_THANH, "Phường Bến Thành", 0.0, 0.002),
    rectangle_ward(SAI_GON, "Phường Sài Gòn", 0.002, 0.004),
    rectangle_ward(TAN_DINH, "Phường Tân Định", 0.0, 0.004, 0.004, 0.006),
]
LAYER_CONFIG = WardLayerConfig(
    layer_id="test_wards",
    graph_version="test",
    ward_area_id="test",
    boundary_tolerance_m=3.0,
    boundary_share=0.8,
    min_length_in_ward_m=20.0,
    min_street_length_in_ward_m=20.0,
    askable_wards=[],
    askable_reason="test",
)


def make_ward_view(graph: RoadGraph, streets: list[Street], ward_list: list[Ward]) -> WardView:
    """Assign a hand-built graph to wards (all of them askable) and wrap it in a WardView."""
    labels = classify_all_streets(graph, streets)
    edge_wards = assign_edges(graph, streets, labels, ward_list, LAYER_CONFIG, 40.0)
    facts = assign_streets(graph, streets, labels, edge_wards, 20.0)
    snapshot = WardSnapshotMetadata(
        area_id="test",
        admin_level=6,
        query="",
        query_date=datetime(2026, 1, 1, tzinfo=UTC),
        downloaded_at=datetime(2026, 1, 1, tzinfo=UTC),
        endpoint="",
        osm_base_timestamp="",
        ward_count=len(ward_list),
        raw_response_sha256="",
        wards_sha256="",
    )
    metadata = WardLayerMetadata(
        config=LAYER_CONFIG,
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
        graph_graphml_sha256="",
        graph_streets_sha256="",
        ward_snapshot=snapshot,
        edge_count=len(edge_wards),
        street_count=len(facts),
        edge_wards_sha256="",
        street_wards_sha256="",
    )
    wards = WardView(
        wards={ward.relation_id: ward for ward in ward_list},
        askable_ward_ids=tuple(ward.relation_id for ward in ward_list),
        edge_wards=edge_wards,
        street_facts=facts,
        metadata=metadata,
    )
    return wards


def build_map() -> tuple[GraphView, WardView]:
    graph: RoadGraph = nx.MultiDiGraph()
    nodes = {
        1: (0.0005, 0.001),
        2: (0.0015, 0.001),
        9: (0.0017, 0.001),
        3: (0.0025, 0.001),
        4: (0.0035, 0.001),
        5: (0.0005, 0.003),
        6: (0.0015, 0.003),
        10: (0.0017, 0.003),
        7: (0.0025, 0.003),
        8: (0.0035, 0.003),
        11: (0.002, 0.0034),
        12: (0.002, 0.0039),
        13: (0.0035, 0.0007),
        14: (0.0035, 0.0001),
        15: (0.0039, 0.0007),
        16: (0.003, 0.0001),
        17: (0.0005, 0.005),
        18: (0.0015, 0.005),
        19: (0.0025, 0.005),
    }
    for node, (lon, lat) in nodes.items():
        graph.add_node(node, x=LON + lon, y=LAT + lat)

    def one_way(source: int, target: int, name: str, length: float) -> None:
        graph.add_edge(source, target, name=name, length=length, oneway=True)

    def two_way(first: int, second: int, name: str, length: float) -> None:
        graph.add_edge(first, second, name=name, length=length, oneway=False)
        graph.add_edge(second, first, name=name, length=length, oneway=False)

    for source, target, length in ((1, 2, 109.0), (2, 9, 22.0), (9, 3, 87.0), (3, 4, 109.0)):
        one_way(source, target, "Pasteur", length)
    for first, second, length in ((5, 6, 109.0), (6, 10, 22.0), (10, 7, 87.0), (7, 8, 109.0)):
        two_way(first, second, "Lê Lợi", length)
    one_way(2, 6, "Nguyễn Huệ", 221.0)
    one_way(10, 9, "Nguyễn Huệ", 221.0)
    two_way(4, 8, "Hai Bà Trưng", 221.0)
    two_way(1, 5, "Đường Số 7", 221.0)
    two_way(11, 12, "Trần Hưng Đạo", 55.0)
    two_way(4, 13, "Công trường Thử", 33.0)
    two_way(13, 14, "Tôn Đức Thắng", 66.0)
    two_way(13, 15, "Lý Tự Trọng", 44.0)
    two_way(14, 16, "Cầu Kiệu", 55.0)
    one_way(17, 18, "Võ Thị Sáu", 109.0)
    two_way(18, 19, "Bà Huyện Thanh Quan", 150.0)
    streets = build_street_layer(graph, CONFIG).streets
    view = GraphView.from_graph_and_streets(graph, streets)
    return view, make_ward_view(graph, streets, WARDS)


NAMEABLE = {
    "Pasteur",
    "Lê Lợi",
    "Nguyễn Huệ",
    "Hai Bà Trưng",
    "Đường Số 7",
    "Trần Hưng Đạo",
    "Tôn Đức Thắng",
    "Lý Tự Trọng",
    "Võ Thị Sáu",
    "Bà Huyện Thanh Quan",
}
