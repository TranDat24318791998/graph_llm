"""M3T: corpus text selected by the street graph instead of by embedding similarity.

The streets named in the question are found with ``StreetLinker`` (as in M3).
Their street documents are put into the context first, then the documents of the
streets that meet them, then of the streets that meet those, and so on up to
``hops`` street-level hops. Within one hop, regular streets come before alleys
and internal roads, and streets are ordered by name. Whole chunks are added in
that order while they fit the character budget.

The text is the same template-generated corpus that M1 retrieves from, so M1 and
M3T differ only in how the text is selected.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Sequence

from graph_llm.graph.ward_layer import WardView
from graph_llm.questions.graph_view import GraphView
from graph_llm.representations.corpus_store import Corpus
from graph_llm.representations.subgraph import SubgraphContext
from graph_llm.schemas.corpus import TextChunk
from graph_llm.schemas.question import EdgeRef
from graph_llm.schemas.street import StreetCategory

CHUNK_SEPARATOR = "\n\n"


def meeting_street_ids(view: GraphView, street_id: str) -> set[str]:
    """Return every street, of any category, that shares a node with a street."""
    return {
        other_id
        for node in view.nodes_of_street[street_id]
        for other_id in view.street_ids_at_node.get(node, set())
        if other_id != street_id
    }


def streets_in_hop_order(
    view: GraphView, seed_ids: set[str], hops: int, ward_street_ids: Sequence[str] = ()
) -> list[str]:
    """Return the seed streets and their street-level neighbourhood in reading order.

    Order: the linked streets (regular first, then by name); then the streets of the
    linked wards, in the order given (``ward_streets``), unless already listed; then the
    street-hop neighbours of all of these, layer by layer. Without ward streets this
    is the order of EXP-002 and EXP-003.
    """
    ordered: list[str] = []
    seen: set[str] = set()
    frontier = set(seed_ids)
    for hop in range(hops + 1):
        layer = sorted(
            frontier - seen,
            key=lambda s: (
                view.streets[s].category is not StreetCategory.REGULAR,
                view.streets[s].display_name,
                s,
            ),
        )
        ordered += layer
        seen |= set(layer)
        if hop == 0 and ward_street_ids:
            ward_layer = [s for s in dict.fromkeys(ward_street_ids) if s not in seen]
            ordered += ward_layer
            seen |= set(ward_layer)
            layer = layer + ward_layer
        frontier = set().union(*(meeting_street_ids(view, s) for s in layer)) if layer else set()
    return ordered


def graph_linked_chunks(
    view: GraphView,
    corpus: Corpus,
    street_ids: set[str],
    hops: int,
    budget_characters: int,
) -> tuple[str, set[EdgeRef]]:
    """Return the chunks of the linked streets and their neighbours, joined, and their edges."""
    chunks_of_street: dict[str, list[TextChunk]] = defaultdict(list)
    street_of_document = {document.document_id: document.street_id for document in corpus.documents}
    for chunk in corpus.chunks:
        chunks_of_street[street_of_document[chunk.document_id]].append(chunk)
    texts: list[str] = []
    used = 0
    covered: set[EdgeRef] = set()
    for street_id in streets_in_hop_order(view, street_ids, hops):
        for chunk in chunks_of_street.get(street_id, []):
            cost = len(chunk.text) + len(CHUNK_SEPARATOR)
            if used + cost > budget_characters:
                continue
            texts.append(chunk.text)
            used += cost
            covered.update(chunk.edges)
    return CHUNK_SEPARATOR.join(texts), covered


def ward_streets(view: GraphView, wards: WardView, ward_ids: Iterable[int]) -> list[str]:
    """Return the regular streets passing through the given wards, in reading order.

    Per ward (in id order): the streets lying entirely in the ward first, then the
    others passing through it, each group by name.
    """
    ordered: list[str] = []
    for ward_id in sorted(ward_ids):
        passing = [
            s
            for s in view.streets
            if view.is_regular_street(s) and ward_id in wards.street_ward_ids(s)
        ]
        ordered += sorted(
            passing,
            key=lambda s: (
                not wards.lies_entirely_in(s, ward_id),
                view.streets[s].display_name,
                s,
            ),
        )
    return ordered


def graph_linked_context(
    view: GraphView,
    corpus: Corpus,
    street_ids: set[str],
    hops: int,
    budget_characters: int,
    wards: WardView | None = None,
    ward_ids: Iterable[int] = (),
) -> SubgraphContext:
    """Return the M3T context, its edges, and whether a seed or ward street lost a chunk.

    As ``graph_linked_chunks``, with the streets of the linked wards read right after
    the linked streets. Whole chunks are added while they fit; a chunk that does not
    fit is skipped. ``truncated`` is True when a chunk of a linked street or of a ward
    street was skipped. Without linked wards the text and edges equal those of
    ``graph_linked_chunks``.
    """
    linked_ward_streets = ward_streets(view, wards, ward_ids) if wards is not None else []
    chunks_of_street: dict[str, list[TextChunk]] = defaultdict(list)
    street_of_document = {document.document_id: document.street_id for document in corpus.documents}
    for chunk in corpus.chunks:
        chunks_of_street[street_of_document[chunk.document_id]].append(chunk)
    important = set(street_ids) | set(linked_ward_streets)
    texts: list[str] = []
    used = 0
    covered: set[EdgeRef] = set()
    truncated = False
    for street_id in streets_in_hop_order(view, street_ids, hops, linked_ward_streets):
        for chunk in chunks_of_street.get(street_id, []):
            cost = len(chunk.text) + len(CHUNK_SEPARATOR)
            if used + cost > budget_characters:
                truncated = truncated or street_id in important
                continue
            texts.append(chunk.text)
            used += cost
            covered.update(chunk.edges)
    return SubgraphContext(CHUNK_SEPARATOR.join(texts), covered, truncated)
