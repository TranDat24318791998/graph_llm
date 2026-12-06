"""Versions of the text corpus generator and dispatch to the right one.

The text of a corpus depends on the generator version, which is part of the corpus id
(``<graph_version>_text_<version>``):

- v2: ``text_corpus.py``, unchanged; it reproduces the frozen corpus
  ``hcmc_district1_v3_p2_text_v2`` exactly. Corpus ids ending in ``_text_v1`` (built on
  graph v1) are read with the same sentence generator, as the runner always did.
- v3: ``text_corpus_v3.py``; it needs the ward layer.
"""

from __future__ import annotations

import re
from enum import StrEnum

from graph_llm.graph.ward_layer import WardView
from graph_llm.questions.graph_view import GraphView
from graph_llm.representations.text_corpus import build_corpus, segment_sentences, street_header
from graph_llm.representations.text_corpus_v3 import build_corpus_v3, corpus_statements_v3
from graph_llm.schemas.corpus import TextChunk, TextDocument
from graph_llm.schemas.question import EdgeRef

CORPUS_ID_VERSION = re.compile(r"_text_(v\d+)$")


class TextVersion(StrEnum):
    """A version of the corpus sentence generator."""

    V2 = "v2"
    V3 = "v3"


def text_version_of(corpus_id: str) -> TextVersion:
    """Return the generator version of a corpus id (``..._text_v1`` and ``_v2`` use v2).

    Raises:
        ValueError: If the id has no text version or an unknown one.
    """
    match = CORPUS_ID_VERSION.search(corpus_id)
    if match is None:
        raise ValueError(f"Corpus id {corpus_id!r} has no _text_<version> suffix.")
    version = match.group(1)
    if version in ("v1", "v2"):
        return TextVersion.V2
    return TextVersion(version)


def require_wards(version: TextVersion, wards: WardView | None) -> WardView:
    """Return the ward view that a version needs.

    Raises:
        ValueError: If the version needs the ward layer and none was given.
    """
    if wards is None:
        raise ValueError(f"Corpus text {version} needs the ward layer.")
    return wards


def build_corpus_version(
    view: GraphView, version: TextVersion, wards: WardView | None = None
) -> tuple[list[TextDocument], list[TextChunk]]:
    """Return the documents and chunks of a corpus version."""
    if version is TextVersion.V2:
        return build_corpus(view)
    return build_corpus_v3(view, require_wards(version, wards))


def corpus_statements(
    view: GraphView, version: TextVersion, wards: WardView | None = None
) -> list[tuple[str, list[EdgeRef]]]:
    """Return every sentence group of a corpus version with the edges it describes.

    Used to measure evidence recall of M2, whose context quotes source text that
    LightRAG has re-chunked: an edge counts as present when a statement that describes
    it appears verbatim in the context.
    """
    if version is TextVersion.V2:
        statements: list[tuple[str, list[EdgeRef]]] = []
        for street_id in sorted(view.streets):
            statements.append((street_header(view, street_id), list(view.streets[street_id].edges)))
            statements += segment_sentences(view, street_id)
        return statements
    return corpus_statements_v3(view, require_wards(version, wards))
