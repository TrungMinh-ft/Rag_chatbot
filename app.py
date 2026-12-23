"""Streamlit UI (bilingual labels). Run: streamlit run app.py
Giao diện Streamlit (nhãn song ngữ). Chạy: streamlit run app.py
"""
from __future__ import annotations

import streamlit as st
from google.genai import errors

from config import Settings
from loader import load_document
from rag import RAGPipeline

st.set_page_config(page_title="RAG Chatbot (Gemini)", page_icon="💬")


@st.cache_resource
def get_pipeline() -> RAGPipeline:
    """Create the pipeline once per server process."""
    return RAGPipeline.load(Settings.from_env())


def main() -> None:
    try:
        pipeline = get_pipeline()
    except ValueError as exc:
        st.error(str(exc))
        st.stop()

    st.title("💬 RAG Chatbot")
    st.caption("Ask in English or Vietnamese · Hỏi bằng tiếng Việt hoặc tiếng Anh")

    with st.sidebar:
        st.header("Tài liệu / Documents")
        files = st.file_uploader(
            "Tải lên / Upload PDF, TXT, MD", type=["pdf", "txt", "md"], accept_multiple_files=True
        )
        if st.button("Nạp vào index / Add to index", disabled=not files):
            with st.spinner("Đang embedding / Embedding (free tier có thể chậm / may be slow)..."):
                total = 0
                for f in files:
                    try:
                        total += pipeline.ingest(load_document(f.name, f.getvalue()))
                    except ValueError as exc:
                        st.warning(f"{f.name}: {exc}")
                    except errors.APIError as exc:
                        st.error(f"{f.name}: API error {exc.code}. Thử lại sau / Try again later.")
                        break
                pipeline.save()
            st.success(f"Đã thêm / Added {total} chunk.")
        st.caption(f"Tổng số chunk / Total chunks: {pipeline.num_chunks}")

    if "history" not in st.session_state:
        st.session_state.history = []

    for msg in st.session_state.history:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if question := st.chat_input("Đặt câu hỏi về tài liệu... / Ask about your documents..."):
        st.session_state.history.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)
        with st.chat_message("assistant"):
            try:
                with st.spinner("Đang suy nghĩ / Thinking..."):
                    answer = pipeline.ask(question)
                st.markdown(answer.text)
                with st.expander("Nguồn / Sources"):
                    for n, (chunk, score) in enumerate(answer.sources, start=1):
                        page = f", p.{chunk.page}" if chunk.page else ""
                        st.markdown(f"**[{n}]** `{chunk.source}{page}` (score={score:.2f})\n\n{chunk.text[:400]}...")
                st.session_state.history.append({"role": "assistant", "content": answer.text})
            except errors.APIError as exc:
                st.error(f"Lỗi API / API error ({exc.code}): {exc.message}")


main()
