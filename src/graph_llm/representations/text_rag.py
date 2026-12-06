"""M1: dense retrieval of corpus chunks by cosine similarity of bge-m3 embeddings."""

from __future__ import annotations

import numpy as np

from graph_llm.llm.client import LLMClient
from graph_llm.representations.corpus_store import Corpus, embed_texts
from graph_llm.representations.subgraph import SubgraphContext
from graph_llm.schemas.question import EdgeRef

CHUNK_SEPARATOR = "\n\n"


def retrieve_chunk_context(
    client: LLMClient,
    embedding_model: str,
    corpus: Corpus,
    question_text: str,
    top_k: int,
    budget_characters: int,
) -> SubgraphContext:
    """Return the best chunks that fit the budget, their edges, and whether one was left out.

    The question is embedded by ``client`` under ``embedding_model``, which must be the
    model the corpus was embedded with. ``truncated`` is True when one of the top-k
    chunks did not fit the budget.
    """
    query = embed_texts(client, embedding_model, [question_text])[0]
    similarities = corpus.embeddings @ query
    ranking = np.argsort(-similarities, kind="stable")[:top_k]
    texts: list[str] = []
    used = 0
    covered: set[EdgeRef] = set()
    truncated = False
    for index in ranking:
        chunk = corpus.chunks[int(index)]
        cost = len(chunk.text) + len(CHUNK_SEPARATOR)
        if used + cost > budget_characters:
            truncated = True
            continue
        texts.append(chunk.text)
        used += cost
        covered.update(chunk.edges)
    return SubgraphContext(CHUNK_SEPARATOR.join(texts), covered, truncated)


def retrieve_chunks(
    client: LLMClient,
    corpus: Corpus,
    question_text: str,
    top_k: int,
    budget_characters: int,
) -> tuple[str, set[EdgeRef]]:
    """Return the best chunks that fit the budget, joined, and the edges they describe.

    The EXP-001 to EXP-003 form: the question is embedded by the answering client under
    the corpus's embedding model name.
    """
    context = retrieve_chunk_context(
        client, corpus.manifest.embedding_model, corpus, question_text, top_k, budget_characters
    )
    return context.text, context.covered
