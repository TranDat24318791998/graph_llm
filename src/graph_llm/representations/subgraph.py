"""M3: serialize the k-hop neighbourhood of the streets named in a question.

Each line is one street segment between two nodes: "A -> B" is one-way from A to
B, "A <-> B" is two-way. Lines are added in breadth-first order from the named
streets until the character budget is used.

Nodes are named in one of two ways (``NodeNaming``):

- ``LOCAL_IDS`` (M3, EXP-001): short local ids (n1, n2, ...) in order of appearance.
- ``INTERSECTION_NAMES`` (M3N, EXP-002): the names of the streets that meet at the
  node, in square brackets, for example "[Lê Lợi / Pasteur]". Nodes where no named
  street meets get a local id; nodes with the same set of street names are told
  apart by a suffix ("#2").
"""

from __future__ import annotations

from collections import deque
from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum

from graph_llm.evaluation.scoring import strip_ward_prefix
from graph_llm.graph.ward_layer import WardView
from graph_llm.questions.graph_view import GraphView
from graph_llm.schemas.question import EdgeRef


class NodeNaming(StrEnum):
    """How nodes are named in the serialized subgraph."""

    LOCAL_IDS = "local_ids"
    INTERSECTION_NAMES = "intersection_names"


HEADER = (
    "Đồ thị con của mạng lưới đường. Mỗi dòng là một đoạn đường nối hai nút giao. "
    "'nA -> nB' là đoạn một chiều, chỉ đi được từ nA đến nB; 'nA <-> nB' là đoạn hai chiều. "
    "Sau đó là tên đường (hoặc '(không tên)'), chiều dài và số làn nếu có."
)


HEADER_INTERSECTION_NAMES = (
    "Đồ thị con của mạng lưới đường. Mỗi dòng là một đoạn đường nối hai nút giao. "
    "Mỗi nút giao được gọi bằng tên các đường gặp nhau tại đó, trong ngoặc vuông, "
    "ví dụ [A / B]; điểm không có đường có tên được gọi là [điểm k]. "
    "'X -> Y' là đoạn một chiều, chỉ đi được từ X đến Y; 'X <-> Y' là đoạn hai chiều. "
    "Sau đó là tên đường của đoạn (hoặc '(không tên)'), chiều dài và số làn nếu có."
)


class NodeNamer:
    """Give every node a name, the first time it is seen."""

    def __init__(self, view: GraphView, naming: NodeNaming) -> None:
        """Create a namer for one context."""
        self.view = view
        self.naming = naming
        self.names: dict[int, str] = {}
        self.uses_of_base_name: dict[str, int] = {}
        self.unnamed_count = 0

    def name(self, node: int) -> str:
        """Return the name of a node."""
        if node not in self.names:
            self.names[node] = self._new_name(node)
        return self.names[node]

    def _new_name(self, node: int) -> str:
        if self.naming is NodeNaming.LOCAL_IDS:
            return f"n{len(self.names) + 1}"
        street_names = sorted(
            {
                self.view.streets[street_id].display_name
                for street_id in self.view.street_ids_at_node.get(node, set())
            }
        )
        if not street_names:
            self.unnamed_count += 1
            return f"[điểm {self.unnamed_count}]"
        base = " / ".join(street_names)
        uses = self.uses_of_base_name.get(base, 0) + 1
        self.uses_of_base_name[base] = uses
        return f"[{base}]" if uses == 1 else f"[{base} #{uses}]"


def hop_distances(view: GraphView, seeds: set[int], hops: int) -> dict[int, int]:
    """Return the hop distance of every node within ``hops`` of the seeds, ignoring direction."""
    distances = dict.fromkeys(seeds, 0)
    queue = deque(sorted(seeds))
    while queue:
        node = queue.popleft()
        if distances[node] == hops:
            continue
        neighbours = set(view.graph.successors(node)) | set(view.graph.predecessors(node))
        for neighbour in sorted(neighbours):
            if neighbour not in distances:
                distances[neighbour] = distances[node] + 1
                queue.append(neighbour)
    return distances


def edge_label(view: GraphView, edge: EdgeRef) -> str:
    """Return the street name, length and lane count of an edge."""
    owners = view.street_ids_of_edge.get(edge, [])
    name = " / ".join(sorted(view.streets[o].display_name for o in owners)) or "(không tên)"
    label = f"{name} | {round(view.edge_length_m(edge))} m"
    lanes = view.edge_attributes(edge).get("lanes")
    if lanes is not None and not isinstance(lanes, list):
        label += f" | {lanes} làn"
    return label


WARD_SENTENCE = (
    " Cuối mỗi dòng là phường của đoạn đường, hoặc hai phường nếu đoạn nằm trên ranh giới, "
    "ví dụ '| P. Bến Thành'."
)
RESTRICTION_SENTENCE = (
    " Các dòng 'CẤM: X -> Y -> Z' ở cuối liệt kê biển cấm rẽ hoặc cấm quay đầu: ô tô không được "
    "đi liên tiếp qua các nút theo đúng thứ tự đó."
)
RESTRICTION_HEADING = "Biển cấm đối với ô tô:"


@dataclass(frozen=True)
class SubgraphContext:
    """A serialized subgraph, the edges it contains, and whether the budget cut it."""

    text: str
    covered: set[EdgeRef]
    truncated: bool


def ward_suffix(wards: WardView, edge: EdgeRef) -> str:
    """Return " | P. A" or " | P. A / P. B" for the wards of an edge."""
    names = sorted(strip_ward_prefix(wards.ward_name(w)) for w in wards.edge_ward_ids(edge))
    return " | " + " / ".join(f"P. {name}" for name in names) if names else ""


def ward_seeds(view: GraphView, wards: WardView, ward_ids: frozenset[int]) -> set[int]:
    """Return the nodes of every edge that belongs to one of the given wards."""
    return {
        node
        for edge, assignment in wards.edge_wards.items()
        if set(assignment.ward_ids) & ward_ids
        for node in (edge.source_node_id, edge.target_node_id)
    }


def serialize_subgraph(
    view: GraphView,
    street_ids: set[str],
    hops: int,
    budget_characters: int,
    naming: NodeNaming = NodeNaming.LOCAL_IDS,
    wards: WardView | None = None,
    ward_ids: frozenset[int] = frozenset(),
    restrictions: bool = False,
) -> SubgraphContext:
    """Serialize the neighbourhood of the given streets (and wards) within a character budget.

    Seeds are the nodes of the streets, plus the nodes of every edge of the given wards
    when a ward view is given. Edge pairs are added by hop distance from the seeds until
    the budget is used. With a ward view, each line ends with the ward(s) of its edge.
    With ``restrictions``, every unconditional car turn restriction whose whole
    forbidden sequence lies on covered edges gets a line "CẤM: X -> Y -> Z" in a section
    after the edge lines; its line is charged to the budget together with the edge line
    that completes it. Without a ward view and restrictions the text is exactly that of
    EXP-001 to EXP-003.
    """
    seeds = set().union(*(view.nodes_of_street[street_id] for street_id in street_ids))
    if wards is not None and ward_ids:
        seeds |= ward_seeds(view, wards, ward_ids)
    if not seeds:
        return SubgraphContext("", set(), False)
    distances = hop_distances(view, seeds, hops)
    pairs: dict[tuple[int, int], list[EdgeRef]] = {}
    for source, target, key in view.graph.edges(keys=True):
        if source in distances and target in distances:
            pair = (min(source, target), max(source, target))
            pairs.setdefault(pair, []).append(
                EdgeRef(source_node_id=source, target_node_id=target, key=key)
            )
    ordered = sorted(
        pairs.items(),
        key=lambda item: (max(distances[item[0][0]], distances[item[0][1]]), item[0]),
    )
    return serialize_pairs(view, ordered, budget_characters, naming, wards, restrictions)


def serialize_pairs(
    view: GraphView,
    ordered: Sequence[tuple[tuple[int, int], list[EdgeRef]]],
    budget_characters: int,
    naming: NodeNaming = NodeNaming.LOCAL_IDS,
    wards: WardView | None = None,
    restrictions: bool = False,
) -> SubgraphContext:
    """Write node pairs and their edges as lines, in the given order, within a budget.

    Shared by M3 (pairs ordered by hop distance) and A1G (the evidence edges). See
    ``serialize_subgraph`` for the line format, the ward labels and the CẤM lines.
    """
    namer = NodeNamer(view, naming)
    local = namer.name
    header = HEADER if naming is NodeNaming.LOCAL_IDS else HEADER_INTERSECTION_NAMES
    if wards is not None:
        header += WARD_SENTENCE
    if restrictions:
        header += RESTRICTION_SENTENCE
    sequences = (
        [
            sequence
            for mapped in view.mapped_restrictions
            if mapped.restriction.is_unconditional
            for sequence in sorted(mapped.forbidden_sequences, key=str)
        ]
        if restrictions
        else []
    )

    def label(edge: EdgeRef) -> str:
        return edge_label(view, edge) + (ward_suffix(wards, edge) if wards is not None else "")

    lines = [header]
    restriction_lines: list[str] = []
    emitted: set[int] = set()
    used = len(header)
    covered: set[EdgeRef] = set()
    truncated = False
    for (first, second), edges in ordered:
        forward = [edge for edge in edges if edge.source_node_id == first]
        backward = [edge for edge in edges if edge.source_node_id == second]
        new_lines: list[str] = []
        if forward and backward and label(forward[0]) == label(backward[0]):
            new_lines.append(f"{local(first)} <-> {local(second)} | {label(forward[0])}")
        else:
            for edge in forward + backward:
                arrow = f"{local(edge.source_node_id)} -> {local(edge.target_node_id)}"
                new_lines.append(f"{arrow} | {label(edge)}")
        added = sum(len(line) + 1 for line in new_lines)
        after = covered | set(edges)
        completed = [
            index
            for index, sequence in enumerate(sequences)
            if index not in emitted and all(edge in after for edge in sequence)
        ]
        new_restrictions = [
            "CẤM: "
            + " -> ".join(
                local(node)
                for node in [sequences[i][0].source_node_id]
                + [edge.target_node_id for edge in sequences[i]]
            )
            for i in completed
        ]
        if new_restrictions and not restriction_lines:
            added += len(RESTRICTION_HEADING) + 1
        added += sum(len(line) + 1 for line in new_restrictions)
        if used + added > budget_characters:
            truncated = True
            break
        lines += new_lines
        restriction_lines += new_restrictions
        emitted.update(completed)
        used += added
        covered = after
    if restriction_lines:
        lines += [RESTRICTION_HEADING, *restriction_lines]
    return SubgraphContext("\n".join(lines), covered, truncated)


def build_subgraph_context(
    view: GraphView,
    street_ids: set[str],
    hops: int,
    budget_characters: int,
    naming: NodeNaming = NodeNaming.LOCAL_IDS,
) -> tuple[str, set[EdgeRef]]:
    """Return the serialized neighbourhood of the given streets and the edges it contains.

    The EXP-001 to EXP-003 form: no wards, no restrictions (see ``serialize_subgraph``).
    """
    context = serialize_subgraph(view, street_ids, hops, budget_characters, naming)
    return context.text, context.covered


def serialize_edges(
    view: GraphView,
    edges: Sequence[EdgeRef],
    budget_characters: int,
    wards: WardView | None = None,
    restrictions: bool = True,
) -> SubgraphContext:
    """Serialize a given list of edges (A1G, the oracle graph) in the M3 line format.

    Node pairs are written in the order of their first edge in the list; the two
    directions of a pair share one "<->" line when their labels match. Restriction lines
    appear for restrictions that lie wholly on the written edges.
    """
    pairs: dict[tuple[int, int], list[EdgeRef]] = {}
    for edge in edges:
        u, v = edge.source_node_id, edge.target_node_id
        pairs.setdefault((min(u, v), max(u, v)), []).append(edge)
    return serialize_pairs(
        view, list(pairs.items()), budget_characters, NodeNaming.LOCAL_IDS, wards, restrictions
    )
