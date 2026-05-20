"""
app.py
------
Main Streamlit application for the AI Interview Simulator.

Page flow
---------
1. Setup      — upload resume, configure role / type / difficulty
2. Interview  — live chat with the AI interviewer
3. Report     — final evaluation with scores and recommendations
"""

import streamlit as st
from pathlib import Path

from database import init_db, create_session, save_answer, save_report, get_report
from resume_parser import parse_resume
from ai_interviewer import AIInterviewer
from evaluation import build_report, format_full_report

# ---------------------------------------------------------------------------
# Page config (must be first Streamlit call)
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="AI Interview Simulator",
    page_icon="🎙️",
    layout="centered",
)

# Initialise the database once
init_db()

# ---------------------------------------------------------------------------
# Session state helpers
# ---------------------------------------------------------------------------

def _init_state() -> None:
    """Initialise all session_state keys on first load."""
    defaults = {
        "page":          "setup",     # "setup" | "interview" | "report"
        "interviewer":   None,        # AIInterviewer instance
        "session_id":    None,        # DB session ID
        "resume_data":   None,        # dict from parse_resume()
        "chat_history":  [],          # list of {"role": ..., "content": ...}
        "question_no":   0,
        "interview_done": False,
        "report":        None,        # enriched report dict
        "role":          "Backend Developer",
        "interview_type": "Technical",
        "difficulty":    "Junior",
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


_init_state()

# ---------------------------------------------------------------------------
# ── Page 1: Setup ──────────────────────────────────────────────────────────
# ---------------------------------------------------------------------------

def page_setup() -> None:
    st.title("🎙️ AI Interview Simulator")
    st.markdown(
        "Practice real job interviews powered by AI. "
        "Upload your resume, choose your target role, and start!"
    )
    st.divider()

    # --- Resume upload ---
    st.subheader("1. Upload Your Resume")
    uploaded = st.file_uploader("PDF only", type=["pdf"], label_visibility="collapsed")

    resume_ok = False
    if uploaded:
        with st.spinner("Parsing resume…"):
            resume_data = parse_resume(uploaded)
        st.session_state.resume_data = resume_data

        if resume_data["raw_text"]:
            st.success(f"✅ Resume parsed — {len(resume_data['skills'])} technologies detected.")
            if resume_data["skills"]:
                st.caption("Detected: " + ", ".join(resume_data["skills"]))
            resume_ok = True
        else:
            st.error("Could not extract text from the PDF. Please try another file.")

    # --- Interview configuration ---
    st.subheader("2. Configure Your Interview")

    col1, col2, col3 = st.columns(3)

    with col1:
        role = st.selectbox(
            "Target Role",
            [
                "Backend Developer",
                "Frontend Developer",
                "Full Stack Developer",
                "Data Analyst",
                "Data Scientist",
                "DevOps Engineer",
                "ML Engineer",
            ],
            index=0,
        )

    with col2:
        interview_type = st.selectbox(
            "Interview Type",
            ["Technical", "HR", "Behavioral"],
        )

    with col3:
        difficulty = st.selectbox(
            "Difficulty",
            ["Junior", "Mid-level", "Senior"],
        )

    # Save selections to state
    st.session_state.role          = role
    st.session_state.interview_type = interview_type
    st.session_state.difficulty    = difficulty

    st.divider()

    # --- Start button ---
    if not resume_ok:
        st.info("⬆️ Please upload your resume to continue.")
        st.button("Start Interview", disabled=True)
    else:
        if st.button("▶ Start Interview", type="primary", use_container_width=True):
            _start_interview()


def _start_interview() -> None:
    """Initialise the AIInterviewer, persist session, get opening message."""
    rd = st.session_state.resume_data

    with st.spinner("Initialising your AI interviewer…"):
        try:
            interviewer = AIInterviewer(
                role=st.session_state.role,
                interview_type=st.session_state.interview_type,
                difficulty=st.session_state.difficulty,
                resume_summary=rd.get("summary", ""),
            )
            opening = interviewer.start()
        except EnvironmentError as e:
            st.error(str(e))
            return
        except Exception as e:
            st.error(f"API Error: {type(e).__name__}: {e}")
            return

    # Persist session to DB
    session_id = create_session(
        role=st.session_state.role,
        interview_type=st.session_state.interview_type,
        difficulty=st.session_state.difficulty,
        resume_text=rd.get("raw_text", ""),
    )

    st.session_state.interviewer   = interviewer
    st.session_state.session_id    = session_id
    st.session_state.chat_history  = [{"role": "assistant", "content": opening}]
    st.session_state.question_no   = 0
    st.session_state.interview_done = False
    st.session_state.report        = None
    st.session_state.page          = "interview"
    st.rerun()


# ---------------------------------------------------------------------------
# ── Page 2: Interview Chat ─────────────────────────────────────────────────
# ---------------------------------------------------------------------------

def page_interview() -> None:
    interviewer: AIInterviewer = st.session_state.interviewer

    # Header
    col_title, col_meta = st.columns([3, 1])
    with col_title:
        st.title("🎙️ Interview in Progress")
    with col_meta:
        st.metric(
            "Questions",
            f"{interviewer.question_count} / 8",
        )

    st.caption(
        f"**Role:** {st.session_state.role}  ·  "
        f"**Type:** {st.session_state.interview_type}  ·  "
        f"**Level:** {st.session_state.difficulty}"
    )
    st.divider()

    # ---- Chat history ----
    for msg in st.session_state.chat_history:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # ---- Input / controls ----
    if st.session_state.interview_done:
        st.success("✅ Interview complete! Generating your report…")
        if st.button("📊 View Report", type="primary", use_container_width=True):
            _generate_report()
    else:
        user_input = st.chat_input("Your answer…")
        if user_input:
            _handle_answer(user_input)

        # Allow early exit
        with st.expander("⚙️ Options"):
            if st.button("End Interview Early & Get Report"):
                st.session_state.interview_done = True
                st.rerun()


def _handle_answer(user_answer: str) -> None:
    """Process the user's answer, update history, save to DB, get AI reply."""
    interviewer: AIInterviewer = st.session_state.interviewer

    # Append user message
    st.session_state.chat_history.append({"role": "user", "content": user_answer})
    st.session_state.question_no += 1

    with st.spinner("Thinking…"):
        reply, is_final = interviewer.send_answer(user_answer)

    # Save to DB
    qa_log = interviewer.get_qa_log()
    if qa_log:
        last_qa = qa_log[-1]
        save_answer(
            session_id=st.session_state.session_id,
            question_no=st.session_state.question_no,
            question=last_qa["question"],
            answer=last_qa["answer"],
        )

    # Append AI reply
    st.session_state.chat_history.append({"role": "assistant", "content": reply})

    if is_final:
        st.session_state.interview_done = True

    st.rerun()


def _generate_report() -> None:
    """Call the AI evaluator, persist the report, and navigate to report page."""
    interviewer: AIInterviewer = st.session_state.interviewer

    with st.spinner("Evaluating your performance…"):
        raw_report   = interviewer.generate_report()
        rich_report  = build_report(raw_report)

    save_report(
        session_id=st.session_state.session_id,
        report=rich_report,
    )

    st.session_state.report = rich_report
    st.session_state.page   = "report"
    st.rerun()


# ---------------------------------------------------------------------------
# ── Page 3: Final Report ───────────────────────────────────────────────────
# ---------------------------------------------------------------------------

def page_report() -> None:
    report = st.session_state.report

    if not report:
        st.warning("No report found. Please complete an interview first.")
        if st.button("← Back to Setup"):
            st.session_state.page = "setup"
            st.rerun()
        return

    st.title("📊 Your Interview Report")
    st.caption(
        f"**Role:** {st.session_state.role}  ·  "
        f"**Type:** {st.session_state.interview_type}  ·  "
        f"**Level:** {st.session_state.difficulty}"
    )
    st.divider()

    # ---- Overall score ----
    score      = report.get("overall_score", 0)
    grade      = report.get("grade", "N/A")
    grade_lbl  = report.get("grade_label", "")

    col_score, col_grade = st.columns(2)
    with col_score:
        st.metric("Overall Score", f"{score:.1f} / 10")
    with col_grade:
        st.metric("Grade", f"{grade} — {grade_lbl}")

    st.divider()

    # ---- Criterion breakdown ----
    st.subheader("Criterion Breakdown")
    for item in report.get("criterion_breakdown", []):
        bar_val = item["score"] / 10
        label   = item["label"]
        s       = item["score"]
        emoji   = "🟢" if s >= 8 else ("🟡" if s >= 6 else ("🟠" if s >= 4 else "🔴"))
        st.markdown(f"**{emoji} {label}** — {s:.1f}/10")
        st.progress(bar_val)
        if item.get("rationale"):
            st.caption(item["rationale"])

    st.divider()

    # ---- Summary ----
    if report.get("summary"):
        st.subheader("Overall Assessment")
        st.info(report["summary"])

    # ---- Strengths / Weaknesses ----
    col_s, col_w = st.columns(2)
    with col_s:
        st.subheader("✅ Strengths")
        for s in report.get("strengths", []):
            st.markdown(f"- {s}")

    with col_w:
        st.subheader("⚠️ Weaknesses")
        for w in report.get("weaknesses", []):
            st.markdown(f"- {w}")

    st.divider()

    # ---- Recommendations ----
    if report.get("improvements"):
        st.subheader("🎯 Actionable Recommendations")
        for i in report["improvements"]:
            st.markdown(f"- {i}")

    if report.get("study_topics"):
        st.subheader("📚 Recommended Study Topics")
        cols = st.columns(2)
        for idx, topic in enumerate(report["study_topics"]):
            cols[idx % 2].markdown(f"- {topic}")

    st.divider()

    # ---- Download report ----
    md_report = format_full_report(report)
    st.download_button(
        label="⬇️ Download Report as Markdown",
        data=md_report,
        file_name="interview_report.md",
        mime="text/markdown",
    )

    # ---- Navigation ----
    if st.button("🔄 Start a New Interview", type="primary", use_container_width=True):
        # Reset state
        for k in ["interviewer", "session_id", "resume_data", "chat_history",
                  "question_no", "interview_done", "report"]:
            st.session_state[k] = None if k not in ("chat_history",) else []
        st.session_state.page = "setup"
        st.rerun()


# ---------------------------------------------------------------------------
# Router
# ---------------------------------------------------------------------------

page = st.session_state.get("page", "setup")

if page == "setup":
    page_setup()
elif page == "interview":
    page_interview()
elif page == "report":
    page_report()
else:
    st.session_state.page = "setup"
    st.rerun()
