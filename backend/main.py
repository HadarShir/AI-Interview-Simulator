"""
main.py
-------
FastAPI backend for the AI Interview Simulator.

Endpoints
---------
POST /api/upload-resume        → parse resume, return summary & skills
POST /api/start-interview      → create session, return opening message
POST /api/submit-answer        → send answer, return AI reply + is_final flag
GET  /api/final-report/{id}    → return enriched evaluation report
GET  /api/sessions             → list past sessions
GET  /api/health               → health check
"""

from __future__ import annotations

import uuid
import json
from typing import Annotated

from fastapi import FastAPI, UploadFile, File, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from resume_parser import parse_resume
from ai_interviewer import AIInterviewer
from evaluation import build_report
from database import (
    init_db,
    create_session,
    save_answer,
    save_report,
    get_report,
    list_sessions,
    get_session,
    close_session,
)

# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------

app = FastAPI(
    title="AI Interview Simulator API",
    version="2.0.0",
    description="Backend API for the AI-powered interview simulator.",
)

# Allow the Next.js dev server (port 3000) to call us
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "https://*.vercel.app"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialise DB on startup
@app.on_event("startup")
def startup():
    init_db()


# ---------------------------------------------------------------------------
# In-memory store for live AIInterviewer instances
# keyed by session_id (int)
# ---------------------------------------------------------------------------

_active_interviewers: dict[int, AIInterviewer] = {}


# ---------------------------------------------------------------------------
# Pydantic models
# ---------------------------------------------------------------------------

class StartInterviewRequest(BaseModel):
    role: str
    interview_type: str
    difficulty: str
    resume_summary: str = ""
    resume_text: str = ""
    company: str = "a leading tech company"


class StartInterviewResponse(BaseModel):
    session_id: int
    opening_message: str
    role: str
    interview_type: str
    difficulty: str


class SubmitAnswerRequest(BaseModel):
    session_id: int
    answer: str


class SubmitAnswerResponse(BaseModel):
    reply: str
    is_final: bool
    question_count: int


class ReportResponse(BaseModel):
    session_id: int
    overall_score: float
    grade: str
    grade_label: str
    criterion_breakdown: list
    strengths: list
    weaknesses: list
    improvements: list
    study_topics: list
    summary: str


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.get("/api/health")
def health():
    return {"status": "ok", "version": "2.0.0"}


# ── 1. Upload & parse resume ────────────────────────────────────────────────

@app.post("/api/upload-resume")
async def upload_resume(file: UploadFile = File(...)):
    """
    Accept a PDF upload and return parsed resume data.
    """
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    contents = await file.read()

    try:
        resume_data = parse_resume(contents)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Resume parsing failed: {e}")

    if not resume_data["raw_text"]:
        raise HTTPException(
            status_code=422,
            detail="Could not extract text from the PDF. Please try another file.",
        )

    return {
        "skills": resume_data["skills"],
        "sections": resume_data["sections"],
        "summary": resume_data["summary"],
        "raw_text": resume_data["raw_text"],
    }


# ── 2. Start interview ──────────────────────────────────────────────────────

@app.post("/api/start-interview", response_model=StartInterviewResponse)
def start_interview(req: StartInterviewRequest):
    """
    Initialise a new interview session and return the AI's opening message.
    """
    try:
        interviewer = AIInterviewer(
            role=req.role,
            interview_type=req.interview_type,
            difficulty=req.difficulty,
            resume_summary=req.resume_summary,
            company=req.company,
        )
        opening = interviewer.start()
    except EnvironmentError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"AI API error: {e}")

    session_id = create_session(
        role=req.role,
        interview_type=req.interview_type,
        difficulty=req.difficulty,
        resume_text=req.resume_text,
    )

    _active_interviewers[session_id] = interviewer

    return StartInterviewResponse(
        session_id=session_id,
        opening_message=opening,
        role=req.role,
        interview_type=req.interview_type,
        difficulty=req.difficulty,
    )


# ── 3. Submit answer ────────────────────────────────────────────────────────

@app.post("/api/submit-answer", response_model=SubmitAnswerResponse)
def submit_answer(req: SubmitAnswerRequest):
    """
    Submit the candidate's answer and get the next question or closing message.
    """
    interviewer = _active_interviewers.get(req.session_id)
    if not interviewer:
        raise HTTPException(
            status_code=404,
            detail="Session not found or already closed. Please start a new interview.",
        )

    try:
        reply, is_final = interviewer.send_answer(req.answer)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"AI API error: {e}")

    # Persist Q&A to DB
    qa_log = interviewer.get_qa_log()
    if qa_log:
        last_qa = qa_log[-1]
        save_answer(
            session_id=req.session_id,
            question_no=interviewer.question_count,
            question=last_qa["question"],
            answer=last_qa["answer"],
        )

    if is_final:
        close_session(req.session_id)

    return SubmitAnswerResponse(
        reply=reply,
        is_final=is_final,
        question_count=interviewer.question_count,
    )


# ── 4. Generate & return final report ──────────────────────────────────────

@app.get("/api/final-report/{session_id}")
def final_report(session_id: int):
    """
    Generate the evaluation report for a completed session.
    If report already exists in DB, return it; otherwise generate now.
    """
    # Check if report is already saved
    existing = get_report(session_id)
    if existing:
        return existing

    # Generate on-demand (e.g. if user ended early)
    interviewer = _active_interviewers.get(session_id)
    if not interviewer:
        raise HTTPException(
            status_code=404,
            detail="Session not found. Cannot generate report.",
        )

    try:
        raw_report = interviewer.generate_report()
        rich_report = build_report(raw_report)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Report generation failed: {e}")

    save_report(session_id=session_id, report=rich_report)

    # Clean up memory
    _active_interviewers.pop(session_id, None)

    return rich_report


# ── 5. List past sessions ───────────────────────────────────────────────────

@app.get("/api/sessions")
def get_sessions(limit: int = 20):
    return list_sessions(limit=limit)


@app.get("/api/sessions/{session_id}")
def get_single_session(session_id: int):
    session = get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    return session
