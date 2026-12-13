"""Streamlit demo of M1 and M3T: context, answer and score for one question.

Run from the repository root (Streamlit is not a project dependency, so it is added for
this command only; the answering and embedding endpoints of the config must be up):

    uv run --with streamlit streamlit run scripts/demo_streamlit.py -- \
        configs/experiments/exp004.yaml

This is a demonstration, not an experiment: nothing is written to runs/. The interface
text is Vietnamese because the demo is shown to Vietnamese readers.
"""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

from graph_llm.demo import (
    DEMO_REPRESENTATIONS,
    DemoResources,
    answer_kinds,
    ask,
    build_context,
    evaluate,
    load_demo_resources,
    sample_questions,
)
from graph_llm.schemas.question import Question
from graph_llm.schemas.run import ErrorStage, Representation

DEFAULT_CONFIG_PATH = "configs/experiments/exp004.yaml"

METHOD_NAMES = {
    Representation.M1_TEXT_RAG: "M1: văn bản, chọn theo độ tương tự",
    Representation.M3_GRAPH_LINKED_TEXT: "M3T: văn bản, chọn theo đồ thị",
}
ANSWER_KIND_NAMES = {
    "boolean": "Có hoặc không",
    "number": "Số",
    "street_name": "Tên một con đường",
    "street_set": "Tập tên đường",
    "ward_name": "Tên phường",
    "choice": "Chọn một phương án",
    "route": "Lộ trình",
}
ERROR_STAGE_NAMES = {
    ErrorStage.NONE: "Không có lỗi",
    ErrorStage.OUTPUT_FORMAT: "Lỗi định dạng: không đọc được câu trả lời",
    ErrorStage.NO_CONTEXT: "Không có ngữ cảnh",
    ErrorStage.ENTITY_LINKING: "Lỗi nhận diện tên đường hoặc phường trong câu hỏi",
    ErrorStage.RETRIEVAL: "Lỗi tìm thông tin: ngữ cảnh thiếu bằng chứng",
    ErrorStage.USAGE: "Lỗi dùng thông tin: đủ bằng chứng mà vẫn sai",
}
BOTH_METHODS = "Cả hai, đặt cạnh nhau"
SOURCE_SAMPLE = "Câu hỏi mẫu trong bộ câu hỏi"
SOURCE_FREE = "Tự nhập câu hỏi"


@st.cache_resource(show_spinner="Đang nạp đồ thị, lớp phường và bộ văn bản...")
def cached_resources(config_path: str) -> DemoResources:
    """Load the demo resources once per config path."""
    return load_demo_resources(Path(config_path))


def choose_methods() -> list[Representation]:
    """Return the representations the user picked in the sidebar."""
    options = [METHOD_NAMES[representation] for representation in DEMO_REPRESENTATIONS]
    choice = st.sidebar.radio("Phương pháp", [*options, BOTH_METHODS], index=2)
    if choice == BOTH_METHODS:
        return list(DEMO_REPRESENTATIONS)
    return [r for r in DEMO_REPRESENTATIONS if METHOD_NAMES[r] == choice]


def choose_sample(resources: DemoResources) -> Question:
    """Return the benchmark question the user picked."""
    samples = sample_questions(resources)
    types = sorted({question.question_type.value for question in samples})
    question_type = st.selectbox("Dạng câu hỏi", types)
    of_type = [q for q in samples if q.question_type.value == question_type]
    return st.selectbox("Câu hỏi", of_type, format_func=lambda question: question.text)


def show_reference(question: Question) -> None:
    """Show the reference answer of a benchmark question."""
    with st.expander("Đáp án chuẩn (tính từ đồ thị)"):
        st.json(question.answer.model_dump(mode="json"))
        st.caption(
            f"Mã câu hỏi {question.question_id}; bằng chứng gồm "
            f"{len(question.evidence.edges)} cạnh."
        )


def show_method(
    resources: DemoResources,
    representation: Representation,
    question: Question | None,
    question_text: str,
    answer_kind: str,
) -> None:
    """Run one representation on the question and show context, answer and score."""
    st.subheader(METHOD_NAMES[representation])

    context = build_context(resources, representation, question_text)
    budget = resources.config.context_budget_characters
    st.markdown("**1. Ngữ cảnh đưa cho LLM**")
    left, right = st.columns(2)
    left.metric("Độ dài ngữ cảnh (ký tự)", f"{len(context.text):,}".replace(",", "."))
    right.metric("Ngân sách (ký tự)", f"{budget:,}".replace(",", "."))
    if representation is Representation.M3_GRAPH_LINKED_TEXT:
        streets = ", ".join(context.linked_street_names) or "không có"
        wards = ", ".join(context.linked_ward_names) or "không có"
        st.caption(f"Tên nhận ra trong câu hỏi. Đường: {streets}. Phường: {wards}.")
    else:
        st.caption("Câu hỏi được nhúng bằng bge-m3; lấy các đoạn văn gần nhất.")
    if context.truncated:
        st.caption("Có đoạn văn bị bỏ vì vượt ngân sách.")
    st.text_area(
        "Ngữ cảnh",
        context.text or "(rỗng)",
        height=320,
        key=f"context_{representation.value}",
        label_visibility="collapsed",
    )

    answer = ask(resources, question, question_text, answer_kind, context.text)
    st.markdown("**2. Câu trả lời của LLM**")
    st.code(answer.raw_response, language="json")
    cache_note = " (lấy từ bộ nhớ đệm)" if answer.cached else ""
    st.caption(
        f"{answer.prompt_tokens} token vào, {answer.completion_tokens} token ra, "
        f"{answer.latency_s:.1f} giây{cache_note}; tìm ngữ cảnh {context.seconds:.1f} giây."
    )

    st.markdown("**3. Đánh giá**")
    if question is None:
        st.info("Câu hỏi tự nhập không có đáp án chuẩn nên không chấm được.")
        return
    evaluation = evaluate(resources, question, context, answer)
    if evaluation.is_correct:
        st.success("Đúng")
    else:
        st.error(f"Sai. {ERROR_STAGE_NAMES[evaluation.error_stage]}.")
    left, right = st.columns(2)
    left.metric("Điểm", f"{evaluation.score:.2f}")
    recall = evaluation.evidence_recall
    right.metric("Độ phủ bằng chứng", "không có" if recall is None else f"{recall:.2f}")
    if evaluation.sub_scores:
        st.json(evaluation.sub_scores)


def main() -> None:
    """Draw the page."""
    config_path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_CONFIG_PATH
    st.set_page_config(page_title="Demo M1 và M3T", layout="wide")
    st.title("Demo: M1 và M3T trả lời câu hỏi về mạng đường")
    resources = cached_resources(config_path)
    config = resources.config
    st.sidebar.caption(
        f"Cấu hình: {config.experiment_id}. Mô hình trả lời: {config.answer_llm.model}. "
        f"Bộ văn bản: {config.corpus_id}."
    )
    methods = choose_methods()

    source = st.radio("Nguồn câu hỏi", [SOURCE_SAMPLE, SOURCE_FREE], horizontal=True)
    question: Question | None = None
    if source == SOURCE_SAMPLE:
        question = choose_sample(resources)
        question_text = question.text
        answer_kind = question.answer.kind
        show_reference(question)
    else:
        question_text = st.text_area("Câu hỏi", height=80).strip()
        answer_kind = st.selectbox(
            "Kiểu đáp án mong muốn",
            answer_kinds(resources),
            format_func=lambda kind: ANSWER_KIND_NAMES.get(kind, kind),
        )

    if not st.button("Chạy", type="primary"):
        return
    if not question_text:
        st.warning("Hãy nhập câu hỏi.")
        return
    for column, representation in zip(st.columns(len(methods)), methods, strict=True):
        with column:
            show_method(resources, representation, question, question_text, answer_kind)


main()
