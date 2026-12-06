"""A2 alignment (corpus text v3) on the hand-built ward map and a small synthetic LightRAG graph."""

import networkx as nx

from graph_llm.analysis.lightrag_alignment_v3 import (
    AlignmentV3Report,
    align_v3,
    graph_from_networkx,
    render_markdown,
)
from v0_4_map import build_map

SEGMENT_ENTITY = "Đoạn Pasteur từ giao lộ Đường Số 7 đến giao lộ Nguyễn Huệ"


def synthetic_graph() -> "nx.Graph[str]":
    graph: nx.Graph[str] = nx.Graph()
    nodes = {
        "Đường Pasteur": "Đường Pasteur đi qua phường Bến Thành.",
        "Pasteur": "Một tuyến đường.",
        "Nguyễn Huệ": "Một tuyến đường.",
        "Lê Lợi": "Một tuyến đường.",
        "Võ Thị Sáu": (
            "Xe đi từ giao lộ Bà Huyện Thanh Quan về điểm không có đường có tên giao cắt."
        ),
        "Phường Bến Thành": "Một phường.",
        SEGMENT_ENTITY: "Đoạn này dài 109 m, một chiều.",
        "Giao lộ Pasteur": "Một giao lộ.",
    }
    for name, description in nodes.items():
        graph.add_node(name, entity_type="location", description=description)
    graph.add_edge("Đường Pasteur", "Nguyễn Huệ", description="Hai đường giao nhau.")
    graph.add_edge(
        "Nguyễn Huệ",
        "Lê Lợi",
        description="Xe chỉ được đi từ giao lộ Lê Lợi về giao lộ Pasteur.",
    )
    graph.add_edge("Pasteur", "Võ Thị Sáu", description="Giao nhau.")
    graph.add_edge("Đường Pasteur", "Phường Bến Thành", description="Thuộc phường.")
    graph.add_edge("Võ Thị Sáu", "Phường Bến Thành", description="Thuộc phường.")
    return graph


def report() -> AlignmentV3Report:
    view, wards = build_map()
    return align_v3(
        "test", view, wards, sorted(view.streets), graph_from_networkx(synthetic_graph())
    )


def counts(result: AlignmentV3Report) -> dict[str, tuple[int, int | None]]:
    return {m.measure_id: (m.numerator, m.denominator) for m in result.measures}


def test_entity_measures() -> None:
    result = report()
    measured = counts(result)
    assert measured["entities_regular_streets_matched"] == (4, 12)
    assert measured["entities_places_matched"] == (0, 1)
    assert measured["entities_streets_with_several_entities"] == (1, 4)
    assert measured["entities_matching_no_street"] == (3, 8)
    assert result.unmatched_kinds == {"ward": 1, "segment": 1, "junction": 1}
    assert result.most_connected_unmatched[0].name == "Phường Bến Thành"
    assert result.most_connected_unmatched[0].relation_count == 2


def test_meets_measures() -> None:
    view, _ = build_map()
    true_pairs = {
        tuple(sorted((a, b)))
        for a in view.streets
        if view.is_regular_street(a)
        for b in view.regular_neighbours(a)
    }
    measured = counts(report())
    assert measured["meets_recall_regular_pairs"] == (2, len(true_pairs))
    assert measured["meets_precision_street_relations"] == (2, 3)
    assert measured["meets_precision_regular_relations"] == (2, 3)


def test_direction_measures() -> None:
    measured = counts(report())
    assert measured["direction_one_way_segments"] == (5, None)
    assert measured["direction_phrase_stated"] == (1, 5)
    assert measured["direction_named_segment_one_way"] == (1, 5)
    assert measured["direction_recoverable"] == (2, 5)
    assert measured["direction_not_recoverable"] == (3, 5)
    # Nguyễn Huệ's reverse phrase occurs, but it is the other true carriageway; only the
    # Võ Thị Sáu segment is stated backwards.
    assert measured["direction_reversed_only"] == (1, 5)
    assert measured["direction_relations_directed"] == (0, None)


def test_ward_and_restriction_measures() -> None:
    measured = counts(report())
    assert measured["wards_facts_by_relation"] == (1, 15)
    assert measured["wards_facts_by_description"] == (1, 15)
    assert measured["wards_facts_by_either"] == (1, 15)
    assert measured["wards_relations_not_in_layer"] == (1, 2)
    assert measured["restrictions_sentence_verbatim"] == (0, 0)


def test_markdown_has_every_section() -> None:
    text = render_markdown(report())
    for heading in ("## Entities", "## Meets", "## Direction", "## Wards", "## Restrictions"):
        assert heading in text
