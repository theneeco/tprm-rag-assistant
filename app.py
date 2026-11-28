"""Streamlit web UI.  Run with:  streamlit run app.py"""
from __future__ import annotations

import os
import tempfile
import threading
from pathlib import Path

import sys

import pandas as pd
import streamlit as st
from streamlit.runtime.scriptrunner import add_script_run_ctx, get_script_run_ctx

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Make src/ importable when the package isn't pip-installed (e.g. Streamlit Community Cloud).
sys.path.insert(0, str(Path(__file__).parent / "src"))

from tprm_rag.config import load_settings  # noqa: E402
from tprm_rag.ingest import load_policies
from tprm_rag.llm import LLMError
from tprm_rag.pipeline import TPRMAssistant

st.set_page_config(page_title="ACME Bank | TPRM Questionnaire Assistant", page_icon="🛡️", layout="wide")


# ------------------------------------------------------------------ sidebar
# On Streamlit Community Cloud, keys are stored as app secrets rather than in .env.
for key in ("GROQ_API_KEY", "GEMINI_API_KEY", "TPRM_LLM_PROVIDER", "TPRM_RETRIEVAL_MODE"):
    try:
        if key in st.secrets and not os.environ.get(key):
            os.environ[key] = str(st.secrets[key])
    except Exception:  # no secrets file configured
        pass

settings = load_settings()
ENGINES = {
    "ollama": "Local model (Ollama): free, fully private",
    "groq": "Groq free tier (hosted)",
    "gemini": "Gemini free tier (hosted)",
    "retrieval_only": "Retrieval only (no LLM)",
}
with st.sidebar:
    st.header("Settings")
    options = list(ENGINES)
    provider = st.radio("Answer engine", options,
                        index=options.index(settings.llm.provider) if settings.llm.provider in options else 0,
                        format_func=ENGINES.get)
    if provider == "ollama":
        settings.llm.ollama_model = st.text_input("Ollama model", settings.llm.ollama_model)
        settings.llm.ollama_url = st.text_input("Ollama URL", settings.llm.ollama_url)
        st.caption("Nothing leaves this machine.")
    elif provider in ("groq", "gemini"):
        field = f"{provider}_model"
        setattr(settings.llm, field, st.text_input("Model", getattr(settings.llm, field)))
        key = f"{provider.upper()}_API_KEY"
        if not os.environ.get(key):
            st.warning(f"{key} is not set. Free keys: see README.")
        st.caption("Free tier, rate-limited. Only the question and matching policy excerpts "
                   "are sent. Use with non-sensitive data only.")
    settings.llm.provider = provider
    settings.retrieval.top_k = st.slider("Policy sections per question", 3, 10, settings.retrieval.top_k)
    settings.answering.review_threshold = st.slider(
        "Review threshold (confidence)", 0.0, 1.0, settings.answering.review_threshold, 0.05)


@st.cache_resource(show_spinner="Loading policy index...")
def get_assistant(provider, model, url, top_k, threshold) -> TPRMAssistant:
    return TPRMAssistant(settings)


try:
    model = {"ollama": settings.llm.ollama_model, "groq": settings.llm.groq_model,
             "gemini": settings.llm.gemini_model}.get(provider, "")
    assistant = get_assistant(provider, model, settings.llm.ollama_url,
                              settings.retrieval.top_k, settings.answering.review_threshold)
except LLMError as exc:
    st.error(str(exc))
    st.stop()

st.sidebar.divider()
info = assistant.run_info
st.sidebar.caption(f"Index: {info['chunks']} policy sections · retrieval: {info['retrieval_mode']}")

# ------------------------------------------------------------------ header
st.title("🛡️ TPRM Questionnaire Assistant")
st.caption("Drafts answers to third-party risk questionnaires from the ACME Bank policy suite, "
           "with policy citations and human-review flags. ACME Bank is fictional.")

tab_q, tab_one, tab_pol = st.tabs(["📄 Answer a questionnaire", "💬 Ask one question", "📚 Policy library"])


def render_answer(ans) -> None:
    colour = "orange" if ans.needs_review else "green"
    st.markdown(f"**Answer:** :{colour}[{ans.answer or 'n/a'}] · confidence {ans.confidence:.2f} · "
                f"*{ans.status}*")
    if ans.explanation:
        st.write(ans.explanation)
    st.markdown("**Policy references**")
    for label in ans.citation_labels(assistant.retriever):
        st.markdown(f"- {label}")
    if ans.review_reasons:
        st.warning("Review flags: " + "; ".join(ans.review_reasons))
    if ans.reviewer_note:
        st.info(f"Reviewer note: {ans.reviewer_note}")
    with st.expander("Retrieved policy sections"):
        for h in ans.retrieved:
            st.markdown(f"**{h.chunk.citation}** · score {h.score:.4f}")
            st.markdown(h.chunk.text)
            st.divider()


# ------------------------------------------------------------------ questionnaire tab
with tab_q:
    st.write("Upload an Excel questionnaire. The question column is detected automatically.")
    sample = Path(__file__).parent / "samples" / "sample_vendor_questionnaire.xlsx"
    up = st.file_uploader("Questionnaire (.xlsx)", type=["xlsx"])
    use_sample = st.checkbox("Use the bundled sample questionnaire", value=up is None and sample.exists())
    workers = st.number_input("Parallel requests", 1, 8, 4, help="Capped automatically: 1 for local models, 2 for free tiers.")

    if st.button("Draft answers", type="primary", disabled=not (up or use_sample)):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / (up.name if up else sample.name)
            src.write_bytes(up.getvalue() if up else sample.read_bytes())
            dst = Path(tmp) / f"{src.stem}_answered.xlsx"
            bar = st.progress(0.0, text="Starting...")
            ctx = get_script_run_ctx()

            def on_progress(done, total, qid):
                # answers are drafted in worker threads; attach them to this session
                add_script_run_ctx(threading.current_thread(), ctx)
                bar.progress(done / total, text=f"{done}/{total} answered")

            try:
                out, answers = assistant.answer_questionnaire(
                    src, dst, workers=int(workers), progress=on_progress)
            except (LLMError, ValueError) as exc:
                st.error(str(exc))
                st.stop()
            st.session_state["result_bytes"] = out.read_bytes()
            st.session_state["result_name"] = out.name
            st.session_state["answers"] = answers

    if "answers" in st.session_state:
        answers = st.session_state["answers"]
        review = sum(a.needs_review for a in answers)
        c1, c2, c3 = st.columns(3)
        c1.metric("Questions", len(answers))
        c2.metric("Auto-drafted", len(answers) - review)
        c3.metric("Needs review", review)
        df = pd.DataFrame([{
            "Question": a.question, "Answer": a.answer, "Confidence": a.confidence,
            "Status": a.status, "Explanation": a.explanation,
            "Policy reference": "; ".join(a.citation_labels(assistant.retriever)),
            "Review flags": "; ".join(a.review_reasons),
        } for a in answers])
        only_review = st.toggle("Show only answers that need review")
        st.dataframe(df[df["Status"] == "Needs review"] if only_review else df,
                     width="stretch", hide_index=True)
        st.download_button("⬇️ Download answered questionnaire", st.session_state["result_bytes"],
                           file_name=st.session_state["result_name"],
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

# ------------------------------------------------------------------ single question tab
with tab_one:
    q = st.text_input("Question", placeholder="Do you enforce MFA for all remote access?")
    if st.button("Answer", disabled=not q):
        with st.spinner("Searching policies and drafting..."):
            try:
                render_answer(assistant.ask(q))
            except LLMError as exc:
                st.error(str(exc))

# ------------------------------------------------------------------ policy library tab
with tab_pol:
    chunks = load_policies(settings.policies_dir)
    by_policy: dict[str, list] = {}
    for c in chunks:
        by_policy.setdefault(f"{c.policy_id} · {c.policy_title}", []).append(c)
    choice = st.selectbox("Policy", list(by_policy))
    for c in by_policy[choice]:
        with st.expander(c.section):
            st.markdown(c.text)
