"""Tests of the demo helpers that need no data and no endpoint."""

from graph_llm.demo import DEMO_REPRESENTATIONS, answer_messages
from graph_llm.schemas.prompt import AnswerPromptConfig
from graph_llm.schemas.run import Representation

PROMPT = AnswerPromptConfig(
    prompt_version="test",
    system="system text",
    user="CONTEXT: {context}\nQUESTION: {question}\nFORMAT: {answer_format}",
    empty_context="(no context)",
    answer_formats={"boolean": "yes or no", "number": "a number"},
)


def test_answer_messages_fill_the_shared_prompt() -> None:
    messages = answer_messages(PROMPT, "Is A one-way?", "boolean", "A is one-way.")
    assert messages[0] == {"role": "system", "content": "system text"}
    assert messages[1]["content"] == (
        "CONTEXT: A is one-way.\nQUESTION: Is A one-way?\nFORMAT: yes or no"
    )


def test_answer_messages_mark_an_empty_context() -> None:
    messages = answer_messages(PROMPT, "How long is A?", "number", "  ")
    assert "CONTEXT: (no context)" in messages[1]["content"]


def test_demo_covers_m1_and_m3t() -> None:
    assert DEMO_REPRESENTATIONS == (
        Representation.M1_TEXT_RAG,
        Representation.M3_GRAPH_LINKED_TEXT,
    )
