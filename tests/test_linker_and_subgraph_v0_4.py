"""Question linking with wards, and the M3 subgraph with wards and turn restrictions."""

from conftest import build_hand_checked_view
from graph_llm.representations.linker import QuestionLinker, StreetLinker, WardLinker
from graph_llm.representations.subgraph import (
    RESTRICTION_HEADING,
    NodeNaming,
    build_subgraph_context,
    serialize_subgraph,
)
from v0_4_l3_map import build_l3_map
from v0_4_map import BEN_THANH, SAI_GON, TAN_DINH, build_map

# EXP-001 to EXP-003 output on the hand-checked fixture, produced by the code at HEAD
# before the ward and restriction additions; it must stay byte-identical.
GOLDEN_PASTEUR = """Đồ thị con của mạng lưới đường. Mỗi dòng là một đoạn đường nối hai nút giao. \
'nA -> nB' là đoạn một chiều, chỉ đi được từ nA đến nB; 'nA <-> nB' là đoạn hai chiều. Sau đó là \
tên đường (hoặc '(không tên)'), chiều dài và số làn nếu có.
n1 -> n2 | Pasteur | 100 m
n2 -> n3 | Pasteur | 100 m
n1 <-> n4 | Nguyễn Huệ | 100 m
n2 <-> n5 | Lê Lợi | 100 m | 2 làn
n2 <-> n6 | Lê Lợi | 100 m | 2 làn
n3 <-> n7 | Hai Bà Trưng | 100 m
n3 <-> n8 | Hai Bà Trưng | 100 m
n6 <-> n9 | Lê Lợi | 100 m | 2 làn
n8 <-> n10 | Hai Bà Trưng | 100 m
n10 -> n9 | Đường 10A | 100 m"""


def test_old_subgraph_output_is_unchanged() -> None:
    view = build_hand_checked_view()
    text, covered = build_subgraph_context(view, {"pasteur"}, 2, 10000)
    assert text == GOLDEN_PASTEUR
    assert len(covered) == 17  # Pasteur 1->2->3 (2), 7 two-way pairs (14), Đường 10A (1)
    context = serialize_subgraph(view, {"pasteur"}, 2, 10000)
    assert (context.text, context.truncated) == (GOLDEN_PASTEUR, False)
    assert serialize_subgraph(view, {"pasteur"}, 2, 400).truncated


def question_linker() -> QuestionLinker:
    view, wards = build_map()
    names = {w: wards.ward_name(w).removeprefix("Phường ") for w in wards.wards}
    return QuestionLinker(StreetLinker.from_view(view), WardLinker.from_names(names))


def test_ward_linking_and_lists() -> None:
    linker = question_linker()
    links = linker.link("Đường Pasteur có đi qua phường Sài Gòn không?")
    assert links.ward_ids == {SAI_GON}
    assert links.street_ids == {"pasteur"}
    trio = linker.link(
        "Trong ba phường Bến Thành, Sài Gòn và Tân Định, phường nào nhiều đường nhất?"
    )
    assert trio.ward_ids == {BEN_THANH, SAI_GON, TAN_DINH}
    assert linker.link("Đường Lê Lợi dài bao nhiêu?").ward_ids == set()


def test_a_ward_mention_does_not_link_a_street_of_the_same_name() -> None:
    view, _ = build_map()
    names = {1: "Lê Lợi", 2: "Sài Gòn"}  # a ward named like a street
    linker = QuestionLinker(StreetLinker.from_view(view), WardLinker.from_names(names))
    in_ward = linker.link("Có bao nhiêu đường đi qua phường Lê Lợi?")
    assert (in_ward.ward_ids, in_ward.street_ids) == ({1}, set())
    as_street = linker.link("Đường Lê Lợi có đi qua phường Sài Gòn không?")
    assert (as_street.ward_ids, as_street.street_ids) == ({2}, {"le-loi"})


def test_ward_seeds_and_ward_labels() -> None:
    view, wards = build_map()
    context = serialize_subgraph(view, set(), 1, 10000, wards=wards, ward_ids=frozenset({TAN_DINH}))
    assert "Võ Thị Sáu" in context.text and "Bà Huyện Thanh Quan" in context.text
    assert "| P. Tân Định" in context.text
    assert "Cuối mỗi dòng là phường" in context.text.splitlines()[0]
    boundary = serialize_subgraph(
        view, {"tran-hung-dao"}, 0, 10000, wards=wards, ward_ids=frozenset()
    )
    assert "<-> n2 | Trần Hưng Đạo | 55 m | P. Bến Thành / P. Sài Gòn" in boundary.text


def test_restriction_lines_use_the_edge_node_names() -> None:
    view, wards = build_l3_map()
    ids = {view.streets[s].display_name: s for s in view.streets}
    for naming in NodeNaming:
        context = serialize_subgraph(
            view, {ids["Lê Lợi"]}, 2, 20000, naming, wards, restrictions=True
        )
        lines = context.text.splitlines()
        assert RESTRICTION_HEADING in lines
        (line,) = [line for line in lines if line.startswith("CẤM: ")]
        assert line.count("->") == 2
        assert "CẤM:" in lines[0]  # the header explains the section


def test_edges_never_crowd_a_restriction_out() -> None:
    view, wards = build_l3_map()
    ids = {view.streets[s].display_name: s for s in view.streets}
    restricted = {(32, 33), (33, 43)}
    for budget in range(500, 4000, 25):  # above the header length (478 characters)
        context = serialize_subgraph(
            view, {ids["Lê Lợi"]}, 2, budget, wards=wards, restrictions=True
        )
        pairs = {(e.source_node_id, e.target_node_id) for e in context.covered}
        has_line = any(line.startswith("CẤM: ") for line in context.text.splitlines())
        assert has_line == (restricted <= pairs), budget
        assert len(context.text) <= budget
