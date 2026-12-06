"""Hand-built map for the L3 tests of benchmark v0.4: order along streets and turns.

One ward (301) covers everything. 0.001 degree is about 109 m east-west, 111 m north.

    lat 0.003                       43
                                    |
    lat 0.002   31 ------ 32 ------ 33 ------ 34          Lê Lợi: two-way 31-32-33-34
                |         |         |         |
    lat 0.001   11        12        13        14   15   16
                |         |         |         |    |    |
    lat 0       1 ------> 2 ------> 3 ------> 4 -> 5 -> 6   Lý Tự Trọng: one-way 1->...->6
                                              |
    lat -0.001                                24
            lon 0         0.001     0.002     0.003 0.004 0.005

Two-way cross streets: Nam Kỳ Khởi Nghĩa 1-11-31, Pasteur 2-12-32, Đồng Khởi 3-13-33-43,
Hai Bà Trưng 4-14-34, Mạc Thị Bưởi 4-24, Thái Văn Lung 5-15, Tôn Đức Thắng 6-16.

Hand-checked facts:
- Stops of Lý Tự Trọng in driving order: Nam Kỳ Khởi Nghĩa (node 1), Pasteur (2), Đồng
  Khởi (3), Hai Bà Trưng and Mạc Thị Bưởi together (4), Thái Văn Lung (5), Tôn Đức
  Thắng (6, the end of the street). Stop positions 0, 109, 218, 327, 436, 545 m.
- Stops of Lê Lợi from west to east: Nam Kỳ Khởi Nghĩa (31), Pasteur (32), Đồng Khởi (33),
  Hai Bà Trưng (34).
- Turn restriction (relation 1, no_left_turn): from Lê Lợi way 501 (edges 31-32-33)
  via node 33 to Đồng Khởi way 502 (edges 33-43). A car coming east on Lê Lợi from the
  junction with Pasteur may not turn left (north) into Đồng Khởi at node 33; it may turn
  right (south). The part of Lê Lợi east of 33 is way 503, so a car coming west from Hai
  Bà Trưng may turn in both directions.
"""

import networkx as nx

from conftest import CONFIG
from graph_llm.graph.streets import build_street_layer
from graph_llm.graph.types import RoadGraph
from graph_llm.graph.ward_layer import WardView
from graph_llm.questions.graph_view import GraphView
from graph_llm.schemas.restriction import TurnRestriction
from v0_4_map import LAT, LON, make_ward_view, rectangle_ward

WARD = rectangle_ward(301, "Phường Bến Nghé", -0.0005, 0.0055, -0.0015, 0.0035)
FORBIDDEN_LEFT = TurnRestriction(
    relation_id=1,
    kind="no_left_turn",
    condition=None,
    exempt_vehicles=[],
    vehicle_specific=None,
    from_way_ids=[501],
    via_node_ids=[33],
    via_way_ids=[],
    to_way_ids=[502],
)


def build_l3_map() -> tuple[GraphView, WardView]:
    graph: RoadGraph = nx.MultiDiGraph()
    nodes = {
        1: (0.0, 0.0),
        2: (0.001, 0.0),
        3: (0.002, 0.0),
        4: (0.003, 0.0),
        5: (0.004, 0.0),
        6: (0.005, 0.0),
        11: (0.0, 0.001),
        12: (0.001, 0.001),
        13: (0.002, 0.001),
        14: (0.003, 0.001),
        15: (0.004, 0.001),
        16: (0.005, 0.001),
        24: (0.003, -0.001),
        31: (0.0, 0.002),
        32: (0.001, 0.002),
        33: (0.002, 0.002),
        34: (0.003, 0.002),
        43: (0.002, 0.003),
    }
    for node, (lon, lat) in nodes.items():
        graph.add_node(node, x=LON + lon, y=LAT + lat)

    def one_way(source: int, target: int, name: str, way: int = 0) -> None:
        graph.add_edge(source, target, name=name, length=109.0, oneway=True, osmid=way or None)

    def two_way(first: int, second: int, name: str, way: int = 0) -> None:
        for source, target in ((first, second), (second, first)):
            graph.add_edge(source, target, name=name, length=110.0, oneway=False, osmid=way or None)

    for source in range(1, 6):
        one_way(source, source + 1, "Lý Tự Trọng")
    for path, name in (
        ((1, 11, 31), "Nam Kỳ Khởi Nghĩa"),
        ((2, 12, 32), "Pasteur"),
        ((3, 13, 33), "Đồng Khởi"),
        ((4, 14, 34), "Hai Bà Trưng"),
        ((4, 24), "Mạc Thị Bưởi"),
        ((5, 15), "Thái Văn Lung"),
        ((6, 16), "Tôn Đức Thắng"),
    ):
        for first, second in zip(path, path[1:], strict=False):
            two_way(first, second, name)
    two_way(33, 43, "Đồng Khởi", way=502)
    two_way(31, 32, "Lê Lợi", way=501)
    two_way(32, 33, "Lê Lợi", way=501)
    two_way(33, 34, "Lê Lợi", way=503)
    streets = build_street_layer(graph, CONFIG).streets
    view = GraphView.build(graph, streets, restrictions=[FORBIDDEN_LEFT])
    return view, make_ward_view(graph, streets, [WARD])
