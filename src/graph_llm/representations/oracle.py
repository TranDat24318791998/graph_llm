"""A1: oracle contexts built from a question's required evidence (ablation A1, RQ2).

Two forms of the same information, so that usage errors can be told apart from
retrieval errors in both the text and the graph representations:

- A1T, oracle text (``oracle_text``): the sentences of corpus text v3 whose edges
  intersect the evidence edges. First the street-level sentences (category, direction,
  lanes, length, wards, boundary, meeting streets) of every street that owns an
  evidence edge, street by street in name order, each block starting with the street's
  name as in the corpus; then the segment and turn-restriction sentences that touch
  the evidence, in corpus order. Sentences are added while they fit the budget.
- A1G, oracle graph (``oracle_graph``): the evidence edges in the M3 line format, with
  ward labels and the turn restrictions that lie wholly on evidence edges.

Covered edges are the edges of what was kept, so evidence recall shows the effect of
the budget.
"""

from __future__ import annotations

from collections.abc import Sequence

from graph_llm.graph.ward_layer import WardView
from graph_llm.questions.graph_view import GraphView
from graph_llm.representations.subgraph import SubgraphContext, serialize_edges
from graph_llm.representations.text_corpus_v3 import (
    Statement,
    restriction_texts,
    street_statements,
)
from graph_llm.schemas.question import EdgeRef

BLOCK_SEPARATOR = "\n"


_STATEMENT_CACHE: dict[
    tuple[int, int], tuple[GraphView, WardView, dict[str, tuple[list[Statement], list[Statement]]]]
] = {}


def statements_per_street(
    view: GraphView, wards: WardView
) -> dict[str, tuple[list[Statement], list[Statement]]]:
    """Return every street's (header, body) v3 statements, computed once per view pair."""
    key = (id(view), id(wards))
    cached = _STATEMENT_CACHE.get(key)
    if cached is not None and cached[0] is view and cached[1] is wards:
        return cached[2]
    restrictions = restriction_texts(view)
    statements = {
        street_id: street_statements(view, wards, street_id, restrictions)
        for street_id in sorted(view.streets)
    }
    _STATEMENT_CACHE[key] = (view, wards, statements)
    return statements


def oracle_text(
    view: GraphView, wards: WardView, evidence: Sequence[EdgeRef], budget_characters: int
) -> SubgraphContext:
    """Return the A1T context: corpus text v3 sentences that touch the evidence edges."""
    wanted = set(evidence)
    statements = statements_per_street(view, wards)
    owners = sorted(
        {street_id for edge in wanted for street_id in view.street_ids_of_edge.get(edge, [])},
        key=lambda s: (view.streets[s].display_name, s),
    )
    blocks: list[tuple[str, list[EdgeRef]]] = []
    for street_id in owners:
        header, _ = statements[street_id]
        touching = [(text, edges) for text, edges in header if wanted & set(edges)]
        if touching:
            blocks.append(
                (
                    " ".join(text for text, _ in touching),
                    [e for _, edges in touching for e in edges],
                )
            )
    body: list[Statement] = []
    for street_id in sorted(view.streets):
        _, street_body = statements[street_id]
        body += [(text, edges) for text, edges in street_body if wanted & set(edges)]
    texts: list[str] = []
    used = 0
    covered: set[EdgeRef] = set()
    for text, edges in blocks + body:
        cost = len(text) + len(BLOCK_SEPARATOR)
        if used + cost > budget_characters:
            return SubgraphContext(BLOCK_SEPARATOR.join(texts), covered, True)
        texts.append(text)
        used += cost
        covered.update(edges)
    return SubgraphContext(BLOCK_SEPARATOR.join(texts), covered, False)


def oracle_graph(
    view: GraphView, wards: WardView, evidence: Sequence[EdgeRef], budget_characters: int
) -> SubgraphContext:
    """Return the A1G context: the evidence edges in the M3 line format, in evidence order."""
    return serialize_edges(view, list(evidence), budget_characters, wards, restrictions=True)
