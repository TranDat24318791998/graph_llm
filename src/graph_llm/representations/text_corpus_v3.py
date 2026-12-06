"""Text corpus v3: the street descriptions of v2 plus the facts benchmark v0.4 asks about.

Version v2 (``text_corpus.py``) stays unchanged and reproducible. v3
(docs/question_set_v0_4_design.md, Section 6) differs as follows:

1. Name prefix: a name that already starts with "Đường", "Hẻm", "Cầu" or "Dẫn Cầu" is
   written as it is, never "Đường Đường ...", "Đường Hẻm ..." or "đường Cầu ...".
2. One sentence with the total centre-line length in whole metres, inside the map area.
3. Ward sentences from the ward layer: "nằm trọn trong phường P" or "đi qua các phường:
   P, Q", the phrases of the questions, and one sentence per boundary pair. Every ward
   of the layer is used, not only the askable ones.
4. Segment sentences in order along the street (``node_positions``). A street that is
   one simple path is ordered by distance along it: from the start in driving order for
   a one-way street, from the western end otherwise. Any other street (divided
   carriageways, several pieces, branches) is ordered by the projection of its nodes on
   the street's principal axis, west to east (south to north for a north-south
   street); the two carriageways of a divided road are separate one-way segments and
   interleave by position.
5. One sentence per unconditional car turn restriction the graph enforces, in the
   document of the street the car comes from (``restriction_sentence``).
6. Place documents keep the v2 form plus the ward sentence.

Every sentence keeps its edge list for evidence recall: header, length and ward
sentences cover every edge of the street; a boundary sentence covers the edges on that
boundary; a restriction sentence covers its forbidden edge sequence.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

import networkx as nx

from graph_llm.evaluation.scoring import strip_ward_prefix
from graph_llm.graph.carriageways import EdgeDirection, to_metres
from graph_llm.graph.restrictions import MappedRestriction
from graph_llm.graph.ward_layer import WardView
from graph_llm.questions.graph_view import GraphView
from graph_llm.questions.v0_4.l3 import junction_key, oriented_edges, stops_on_path, walk_from
from graph_llm.representations.text_corpus import (
    CATEGORY_PHRASES,
    CHUNK_CHARACTER_LIMIT,
    DIRECTION_PHRASES,
    PLACE_PHRASE,
    directed_segments,
    node_label,
    streets_meeting_at,
    within_one_junction,
)
from graph_llm.schemas.corpus import TextChunk, TextDocument
from graph_llm.schemas.question import EdgeRef

# Names that already say what they are keep their own first word: no "đường" is added
# before a street that starts with "Đường", an alley ("Hẻm"), a bridge ("Cầu") or a
# bridge approach ("Dẫn Cầu").
NAME_PREFIXES = ("Đường ", "Hẻm ", "Cầu ", "Dẫn Cầu ")
MANOEUVRES = {
    "no_left_turn": "rẽ trái vào",
    "no_right_turn": "rẽ phải vào",
    "no_straight_on": "đi thẳng vào",
    "no_u_turn": "quay đầu",
}

Statement = tuple[str, list[EdgeRef]]


def subject(name: str) -> str:
    """Return how a street is named at the start of a sentence ("Đường X", or the name)."""
    return name if name.startswith(NAME_PREFIXES) else f"Đường {name}"


def reference(name: str) -> str:
    """Return how a street is named inside a sentence ("đường X", or the name)."""
    return name if name.startswith(NAME_PREFIXES) else f"đường {name}"


def ward_list(wards: WardView, ward_ids: Sequence[int]) -> str:
    """Return ward names without "Phường", joined by commas."""
    return ", ".join(strip_ward_prefix(wards.ward_name(ward_id)) for ward_id in ward_ids)


def ward_statements(view: GraphView, wards: WardView, street_id: str) -> list[Statement]:
    """Return the ward sentence and the boundary sentences of a street."""
    facts = wards.street_facts.get(street_id)
    if facts is None or not facts.ward_ids:
        return []
    name = view.streets[street_id].display_name
    # A place (square, roundabout) is named as it is; a street gets the word "Đường".
    head, inner = (name, name) if view.is_place(street_id) else (subject(name), reference(name))
    edges = list(view.streets[street_id].edges)
    if len(facts.ward_ids) == 1:
        text = f"{head} nằm trọn trong phường {ward_list(wards, facts.ward_ids)}."
    else:
        text = f"{head} đi qua các phường: {ward_list(wards, facts.ward_ids)}."
    statements: list[Statement] = [(text, edges)]
    for first, second in facts.boundary_pairs:
        pair = (first, second)
        on_boundary = [
            edge
            for edge in edges
            if pair in {tuple(p) for p in wards.edge_wards[edge].boundary_pairs}
        ]
        statements.append(
            (
                f"Một đoạn của {inner} chạy dọc theo ranh giới giữa phường "
                f"{ward_list(wards, [first])} và phường {ward_list(wards, [second])}.",
                on_boundary,
            )
        )
    return statements


def header_statements(view: GraphView, wards: WardView, street_id: str) -> list[Statement]:
    """Return the summary sentences of a street or place, each with the edges it covers."""
    street = view.streets[street_id]
    name = street.display_name
    edges = list(street.edges)
    statements: list[Statement] = []
    if view.is_place(street_id):
        statements.append((f"{name} {PLACE_PHRASE}.", edges))
    else:
        statements.append((f"{subject(name)} {CATEGORY_PHRASES[street.category]}.", edges))
    if street.aliases:
        statements.append((f"Tên gọi khác: {', '.join(street.aliases)}.", edges))
    meeting = sorted(
        {
            view.streets[other_id].display_name
            for node in view.nodes_of_street[street_id]
            for other_id in streets_meeting_at(view, node, street_id)
        }
    )
    if view.is_place(street_id):
        if meeting:
            statements.append(("Các đường gặp nhau tại đây: " + ", ".join(meeting) + ".", edges))
        return statements + ward_statements(view, wards, street_id)
    statements.append((DIRECTION_PHRASES[view.direction(street_id)], edges))
    lanes = view.lane_count(street_id)
    if lanes is not None:
        statements.append((f"Đường có {lanes} làn xe.", edges))
    length_m = round(view.street_length_m(street_id))
    statements.append(
        (
            f"Tổng chiều dài của {reference(name)} trong khu vực bản đồ là {length_m} m, "
            "tính theo tim đường.",
            edges,
        )
    )
    statements += ward_statements(view, wards, street_id)
    if meeting:
        statements.append(
            (
                f"{subject(name)} giao nhau hoặc nối trực tiếp với: " + ", ".join(meeting) + ".",
                edges,
            )
        )
    return statements


def west_key(view: GraphView, node: int) -> tuple[float, float, int]:
    """Return a sort key that puts western (then southern) nodes first."""
    data = view.graph.nodes[node]
    return float(data["x"]), float(data["y"]), node


def simple_path_start(view: GraphView, street_id: str) -> int | None:
    """Return the start node if the street is one simple path, else None.

    A one-way street whose edges form one directed path starts at its source; another
    simple path (two-way, one piece, no branch) starts at its western end.
    """
    undirected: nx.Graph[int] = nx.Graph()
    directed: nx.DiGraph[int] = nx.DiGraph()
    for edge in view.streets[street_id].edges:
        undirected.add_edge(edge.source_node_id, edge.target_node_id)
        directed.add_edge(edge.source_node_id, edge.target_node_id)
    if not nx.is_connected(undirected) or max(d for _, d in undirected.degree) > 2:
        return None
    ends = [node for node, degree in undirected.degree if degree == 1]
    if len(ends) != 2:
        return None
    sources = [node for node in directed if directed.in_degree(node) == 0]
    if len(sources) == 1 and all(directed.out_degree(node) <= 1 for node in directed):
        return sources[0]
    return min(ends, key=lambda node: west_key(view, node))


def node_positions(view: GraphView, street_id: str) -> dict[int, float]:
    """Return the position of every node of a street along the street (see module docstring).

    One simple path: the distance along the path from its start. Any other street
    (divided carriageways, several pieces, branches): the projection of the node on
    the principal axis of the street's nodes, in metres, increasing from west to east
    (from south to north for a north-south street), so that carriageways and pieces
    interleave by position.
    """
    start = simple_path_start(view, street_id)
    if start is not None:
        undirected: nx.Graph[int] = nx.Graph()
        for edge in view.streets[street_id].edges:
            undirected.add_edge(
                edge.source_node_id, edge.target_node_id, length=view.edge_length_m(edge)
            )
        distances: dict[int, float] = nx.single_source_dijkstra_path_length(
            undirected, start, weight="length"
        )
        return {node: float(distance) for node, distance in distances.items()}
    nodes = sorted(view.nodes_of_street[street_id])
    origin = (float(view.graph.nodes[nodes[0]]["x"]), float(view.graph.nodes[nodes[0]]["y"]))
    points = {
        node: to_metres(
            (float(view.graph.nodes[node]["x"]), float(view.graph.nodes[node]["y"])), origin
        )
        for node in nodes
    }
    mean_x = sum(x for x, _ in points.values()) / len(points)
    mean_y = sum(y for _, y in points.values()) / len(points)
    sxx = sum((x - mean_x) ** 2 for x, _ in points.values())
    syy = sum((y - mean_y) ** 2 for _, y in points.values())
    sxy = sum((x - mean_x) * (y - mean_y) for x, y in points.values())
    angle = 0.5 * math.atan2(2 * sxy, sxx - syy)
    axis_x, axis_y = math.cos(angle), math.sin(angle)
    if axis_x < -1e-9 or (abs(axis_x) <= 1e-9 and axis_y < 0):
        axis_x, axis_y = -axis_x, -axis_y
    return {node: (x - mean_x) * axis_x + (y - mean_y) * axis_y for node, (x, y) in points.items()}


@dataclass(frozen=True)
class OrderedSentence:
    """A segment sentence with its position along the street."""

    key: tuple[float, float]
    text: str
    edges: list[EdgeRef]


def segment_statements(view: GraphView, street_id: str) -> list[Statement]:
    """Return one sentence per segment, in order along the street (see ``node_positions``).

    The sentence forms are those of v2; a two-way segment is described from its end
    nearer the start of the street, and segments are sorted by the position of their
    nearer end, then of their farther end.
    """
    name = view.streets[street_id].display_name
    labels = view.edge_labels[street_id]
    positions = node_positions(view, street_id)
    segments = directed_segments(view, street_id)
    by_ends = {(segment.start, segment.end): segment for segment in segments}
    described: set[tuple[int, int]] = set()
    ordered: list[OrderedSentence] = []
    for segment in segments:
        if (segment.start, segment.end) in described or within_one_junction(view, segment):
            continue
        described.add((segment.start, segment.end))
        reverse = by_ends.get((segment.end, segment.start))
        length_m = round(sum(view.edge_length_m(edge) for edge in segment.edges))
        if reverse is not None:
            described.add((segment.end, segment.start))
            first, last = segment.start, segment.end
            if positions[last] < positions[first]:
                first, last = last, first
            text = (
                f"Đoạn {name} giữa {node_label(view, first, street_id)} và "
                f"{node_label(view, last, street_id)}: {length_m} m, hai chiều."
            )
            edges = segment.edges + reverse.edges
        else:
            divided = all(labels[edge] is EdgeDirection.DIVIDED for edge in segment.edges)
            kind = "một bên của đường đôi, một chiều" if divided else "một chiều"
            start_label = node_label(view, segment.start, street_id)
            end_label = node_label(view, segment.end, street_id)
            text = (
                f"Đoạn {name} từ {start_label} đến {end_label}: {length_m} m, "
                f"{kind} (xe chỉ được đi từ {start_label} về {end_label})."
            )
            edges = segment.edges
        near, far = sorted((positions[segment.start], positions[segment.end]))
        ordered.append(OrderedSentence((near, far), text, edges))
    ordered.sort(key=lambda sentence: (sentence.key, sentence.text))
    return [(sentence.text, sentence.edges) for sentence in ordered]


def regular_owner(view: GraphView, edge: EdgeRef) -> str | None:
    """Return the single regular street (not a place) an edge belongs to, if there is one."""
    owners = [s for s in view.street_ids_of_edge.get(edge, []) if view.is_regular_street(s)]
    return owners[0] if len(owners) == 1 else None


def junction_streets(view: GraphView, node: int, excluded: set[str]) -> list[str]:
    """Return the display names of the regular streets at a node's junction, minus some."""
    return sorted(
        {view.streets[s].display_name for s in view.regular_street_ids_at(node) - excluded}
    )


@dataclass(frozen=True)
class RestrictionText:
    """A turn restriction written as a sentence, or the reason it cannot be written."""

    restriction: MappedRestriction
    from_street_id: str | None
    sentence: str | None
    edges: list[EdgeRef]
    reason: str


def approach_clause(view: GraphView, from_id: str, in_edge: EdgeRef) -> str:
    """Return "khi đi theo hướng từ giao lộ với đường A, " for an in-edge, or "".

    A is the street (or streets) at the previous stop of X before the junction the
    in-edge enters, found by walking back along X's edges from the in-edge (through
    the rest of that junction, if it has several nodes). The clause is left out when
    the in-edge is one-way on X (its direction is already fixed by the street) or when
    no previous stop with another regular street exists.
    """
    if view.edge_labels[from_id][in_edge] is EdgeDirection.ONE_WAY:
        return ""
    target = in_edge.target_node_id
    edges = oriented_edges(view, from_id, reverse=True)
    first = next(step for step in edges if step[3] == in_edge)
    # Walk back from the in-edge itself, so that an in-edge inside a junction of
    # several nodes still leads out of the junction; stops of that junction are skipped.
    path = walk_from(view, from_id, edges, {target}, first)
    start_key = junction_key(view, target)
    stops = [stop for stop in stops_on_path(view, from_id, path) if stop.junction_key != start_key]
    if not stops:
        return ""
    names = sorted({view.streets[s].display_name for s in stops[0].street_ids})
    return f"khi đi theo hướng từ giao lộ với {' / '.join(reference(n) for n in names)}, "


def restriction_sentence(view: GraphView, mapped: MappedRestriction) -> RestrictionText:
    """Write one unconditional car restriction as a sentence of its from-street.

    "Trên đường X, khi đi theo hướng từ giao lộ với đường A, tại giao lộ với đường Y,
    ô tô không được rẽ trái vào đường Y."
    The approach clause (``approach_clause``) names the previous stop of X; it is left
    out when the from-edge is one-way or the previous stop has no name. The junction
    is named by the street the car may not enter. For a U-turn, or a
    turn back onto the street it comes from, the junction is named by the other
    regular streets at the via node: "Trên đường X, tại giao lộ với đường Z, ô tô
    không được quay đầu." A restriction cannot be written when its from-edge or
    to-edge does not belong to exactly one regular street, or when a junction on the
    same street has no other regular street to name it.
    """
    restriction = mapped.restriction
    (sequence,) = mapped.forbidden_sequences
    edges = list(sequence)
    manoeuvre = MANOEUVRES.get(restriction.kind)
    from_id = regular_owner(view, sequence[0])
    to_id = regular_owner(view, sequence[-1])
    if manoeuvre is None:
        return RestrictionText(mapped, from_id, None, edges, f"kind {restriction.kind}")
    if from_id is None:
        return RestrictionText(mapped, None, None, edges, "from-edge is not one regular street")
    if to_id is None:
        return RestrictionText(mapped, from_id, None, edges, "to-edge is not one regular street")
    from_name = view.streets[from_id].display_name
    to_name = view.streets[to_id].display_name
    if to_id != from_id:
        junction = reference(to_name)
        action = (
            "quay đầu" if restriction.kind == "no_u_turn" else f"{manoeuvre} {reference(to_name)}"
        )
    else:
        others = junction_streets(view, sequence[0].target_node_id, {from_id})
        if not others:
            return RestrictionText(
                mapped, from_id, None, edges, "same street and no other street at the junction"
            )
        junction = " / ".join(reference(other) for other in others)
        action = (
            "quay đầu" if restriction.kind == "no_u_turn" else f"{manoeuvre} {reference(to_name)}"
        )
    approach = approach_clause(view, from_id, sequence[0])
    sentence = (
        f"Trên {reference(from_name)}, {approach}tại giao lộ với {junction}, "
        f"ô tô không được {action}."
    )
    return RestrictionText(mapped, from_id, sentence, edges, "written")


def restriction_texts(view: GraphView) -> list[RestrictionText]:
    """Return every unconditional car restriction of the graph as a sentence or a reason."""
    return [
        restriction_sentence(view, mapped)
        for mapped in view.mapped_restrictions
        if mapped.restriction.is_unconditional
    ]


def street_statements(
    view: GraphView, wards: WardView, street_id: str, restrictions: Sequence[RestrictionText]
) -> tuple[list[Statement], list[Statement]]:
    """Return a street's header statements and its body statements (segments, restrictions)."""
    body = [] if view.is_place(street_id) else segment_statements(view, street_id)
    body += [
        (text.sentence, text.edges)
        for text in restrictions
        if text.sentence is not None and text.from_street_id == street_id
    ]
    return header_statements(view, wards, street_id), body


def build_street_document_v3(
    view: GraphView, wards: WardView, street_id: str, restrictions: Sequence[RestrictionText]
) -> tuple[TextDocument, list[TextChunk]]:
    """Return the v3 document of one street and its chunks (chunking as in v2)."""
    street = view.streets[street_id]
    header, body = street_statements(view, wards, street_id, restrictions)
    chunk_texts = [" ".join(text for text, _ in header)]
    chunk_edges: list[list[EdgeRef]] = [list(street.edges)]
    continuation = f"{subject(street.display_name)} (tiếp theo)."
    for sentence, edges in body:
        if len(chunk_texts[-1]) + len(sentence) + 1 > CHUNK_CHARACTER_LIMIT:
            chunk_texts.append(continuation)
            chunk_edges.append([])
        chunk_texts[-1] += " " + sentence
        chunk_edges[-1] += edges
    document_id = f"street-{street_id}"
    document = TextDocument(
        document_id=document_id, street_id=street_id, text="\n".join(chunk_texts)
    )
    chunks = [
        TextChunk(
            chunk_id=f"{document_id}-{index}",
            document_id=document_id,
            text=text,
            edges=sorted(set(edges), key=lambda e: (e.source_node_id, e.target_node_id, e.key)),
        )
        for index, (text, edges) in enumerate(zip(chunk_texts, chunk_edges, strict=True))
    ]
    return document, chunks


def build_corpus_v3(view: GraphView, wards: WardView) -> tuple[list[TextDocument], list[TextChunk]]:
    """Return the v3 documents and chunks of every named street, in a stable order."""
    restrictions = restriction_texts(view)
    documents: list[TextDocument] = []
    chunks: list[TextChunk] = []
    for street_id in sorted(view.streets):
        document, street_chunks = build_street_document_v3(view, wards, street_id, restrictions)
        documents.append(document)
        chunks += street_chunks
    return documents, chunks


def corpus_statements_v3(view: GraphView, wards: WardView) -> list[Statement]:
    """Return every v3 sentence with the edges it describes (for evidence recall)."""
    restrictions = restriction_texts(view)
    statements: list[Statement] = []
    for street_id in sorted(view.streets):
        header, body = street_statements(view, wards, street_id, restrictions)
        statements += header + body
    return statements


def covered_edges(statements: Sequence[Statement]) -> set[EdgeRef]:
    """Return every edge that at least one statement describes."""
    covered: set[EdgeRef] = set()
    for _, edges in statements:
        covered |= set(edges)
    return covered
