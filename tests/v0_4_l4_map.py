"""Hand-built map for the L4 tests of benchmark v0.4: shortest legal routes.

One ward (401) covers everything. Lengths are set on the edges (metres):

    lat 0.004   4 -436-> 5 -436-> 6 -436-> 8       Nguyễn Du: ONE-WAY east 4->5->6->8
                |        |        |        |
              1000      444      444      444      Pasteur 1-4, Đồng Khởi 2-5,
                |        |        |        |       Hai Bà Trưng 3-6, Tôn Đức Thắng 7-8
    lat 0       1 --600- 2 --600- 3 --600- 7       Lê Lợi: two-way 1-2-3-7
            lon 0        0.004    0.008    0.012

Every node is the clean intersection of two streets. Turn restriction (relation 1,
no_left_turn): from Lê Lợi way 601 (edge 1-2) via node 2 to Đồng Khởi way 602 (edge 2-5):
a car coming east from node 1 may not turn left into Đồng Khởi at node 2. Lê Lợi east of
node 2 is way 603.

Hand-checked routes (start -> end):
- 1 -> 5: without turn rules the shortest is Lê Lợi, Đồng Khởi (1-2-5, 1,044 m); that turn
  is forbidden, so the legal route is Pasteur, Nguyễn Du (1-4-5, 1,436 m). The turn
  restriction changes the answer; directions do not (the undirected path is 1,044 m).
  Avoiding Pasteur, the legal alternative is Lê Lợi, Đồng Khởi with a U-turn at node 3
  (1-2-3-2-5, 2,244 m), a gap of 56%.
- 6 -> 4: Nguyễn Du runs east only, so the legal route is Hai Bà Trưng, Lê Lợi, Pasteur
  (6-3-2-1-4, 2,644 m) instead of 6-5-4 (872 m). The one-way street changes the answer;
  turn rules do not. Lê Lợi is the only route street that is not an endpoint street.
- 7 -> 4: Lê Lợi, Pasteur (7-3-2-1-4, 2,800 m); undirected it would be Tôn Đức Thắng,
  Nguyễn Du (1,752 m), which no legal route can follow: an "is it legal" no case. The way
  back, 4 -> 7, is Nguyễn Du, Tôn Đức Thắng (1,752 m): ratio 0.63, a "return longer" no.
- 4 -> 7: Nguyễn Du, Tôn Đức Thắng (1,752 m); back 2,800 m, ratio 1.60: a "return
  longer" yes.
"""

import networkx as nx

from conftest import CONFIG
from graph_llm.graph.streets import build_street_layer
from graph_llm.graph.types import RoadGraph
from graph_llm.graph.ward_layer import WardView
from graph_llm.questions.graph_view import GraphView
from graph_llm.schemas.restriction import TurnRestriction
from v0_4_map import LAT, LON, make_ward_view, rectangle_ward

WARD = rectangle_ward(401, "Phường Bến Nghé", -0.001, 0.013, -0.001, 0.005)
FORBIDDEN_LEFT = TurnRestriction(
    relation_id=1,
    kind="no_left_turn",
    condition=None,
    exempt_vehicles=[],
    vehicle_specific=None,
    from_way_ids=[601],
    via_node_ids=[2],
    via_way_ids=[],
    to_way_ids=[602],
)


def build_l4_map() -> tuple[GraphView, WardView]:
    graph: RoadGraph = nx.MultiDiGraph()
    nodes = {
        1: (0.0, 0.0),
        2: (0.004, 0.0),
        3: (0.008, 0.0),
        7: (0.012, 0.0),
        4: (0.0, 0.004),
        5: (0.004, 0.004),
        6: (0.008, 0.004),
        8: (0.012, 0.004),
    }
    for node, (lon, lat) in nodes.items():
        graph.add_node(node, x=LON + lon, y=LAT + lat)

    def two_way(first: int, second: int, name: str, length: float, way: int | None = None) -> None:
        for source, target in ((first, second), (second, first)):
            graph.add_edge(source, target, name=name, length=length, oneway=False, osmid=way)

    def one_way(source: int, target: int, name: str, length: float) -> None:
        graph.add_edge(source, target, name=name, length=length, oneway=True)

    two_way(1, 2, "Lê Lợi", 600.0, way=601)
    two_way(2, 3, "Lê Lợi", 600.0, way=603)
    two_way(3, 7, "Lê Lợi", 600.0, way=603)
    one_way(4, 5, "Nguyễn Du", 436.0)
    one_way(5, 6, "Nguyễn Du", 436.0)
    one_way(6, 8, "Nguyễn Du", 436.0)
    two_way(1, 4, "Pasteur", 1000.0)
    two_way(2, 5, "Đồng Khởi", 444.0, way=602)
    two_way(3, 6, "Hai Bà Trưng", 444.0)
    two_way(7, 8, "Tôn Đức Thắng", 444.0)
    streets = build_street_layer(graph, CONFIG).streets
    view = GraphView.build(graph, streets, restrictions=[FORBIDDEN_LEFT])
    return view, make_ward_view(graph, streets, [WARD])
