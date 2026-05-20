"""
prompts.py
----------
All AI prompt templates used by the interview simulator.

Design principles
-----------------
- Every prompt is a plain function that returns a string (or list of dicts).
- No OpenAI SDK types are imported here — this module is framework-agnostic.
- Prompts are parameterised; defaults are sensible so callers can omit args.
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# Role descriptions (used to flavour the interviewer persona)
# ---------------------------------------------------------------------------

ROLE_DESCRIPTIONS: dict[str, str] = {
    "Backend Developer": (
        "backend systems, APIs, databases, scalability, distributed systems, "
        "data structures, and algorithms"
    ),
    "Frontend Developer": (
        "UI/UX principles, React/Next.js, browser APIs, performance optimisation, "
        "accessibility, and CSS architecture"
    ),
    "Full Stack Developer": (
        "end-to-end web development spanning frontend (React), backend (Node/Python), "
        "databases, and deployment"
    ),
    "Data Analyst": (
        "SQL, data wrangling, statistical analysis, visualisation (Tableau/Power BI), "
        "and business intelligence"
    ),
    "Data Scientist": (
        "machine learning, statistical modelling, Python (pandas, scikit-learn, PyTorch), "
        "experimentation, and data storytelling"
    ),
    "DevOps Engineer": (
        "CI/CD pipelines, infrastructure as code (Terraform), containerisation (Docker/K8s), "
        "monitoring, and cloud platforms (AWS/GCP/Azure)"
    ),
    "ML Engineer": (
        "model training, deployment, MLOps, feature engineering, distributed training, "
        "and production AI systems"
    ),
}

DIFFICULTY_NOTES: dict[str, str] = {
    "Junior": (
        "Questions should be foundational. Assess core concepts and basic problem-solving. "
        "Be encouraging and patient."
    ),
    "Mid-level": (
        "Questions should test solid practical experience. Explore trade-offs, "
        "system thinking, and ownership of past work."
    ),
    "Senior": (
        "Questions should be challenging: system design, architectural decisions, "
        "leadership, and handling ambiguity at scale."
    ),
}

INTERVIEW_TYPE_NOTES: dict[str, str] = {
    "Technical": (
        "Focus on technical depth: coding concepts, system design, debugging, "
        "and technology-specific knowledge."
    ),
    "HR": (
        "Focus on culture fit, motivation, career goals, work style, "
        "and behavioural questions (STAR format)."
    ),
    "Behavioral": (
        "Use the STAR framework (Situation, Task, Action, Result). "
        "Explore teamwork, conflict resolution, leadership, and past challenges."
    ),
}


# ---------------------------------------------------------------------------
# System prompt — the interviewer persona
# ---------------------------------------------------------------------------

def build_system_prompt(
    role: str,
    interview_type: str,
    difficulty: str,
    company: str = "a leading tech company",
    resume_summary: str = "",
) -> str:
    """
    Build the system prompt that defines the AI interviewer's persona and rules.
    """
    role_desc = ROLE_DESCRIPTIONS.get(role, f"the {role} domain")
    diff_note = DIFFICULTY_NOTES.get(difficulty, "")
    type_note = INTERVIEW_TYPE_NOTES.get(interview_type, "")

    resume_section = ""
    if resume_summary:
        resume_section = f"""
CANDIDATE RESUME SUMMARY
------------------------
{resume_summary}

Use the resume to personalise your questions. Reference specific technologies,
projects, or experiences the candidate has mentioned when relevant.
"""

    return f"""You are a senior {role} interviewer at {company}.
You are conducting a {difficulty}-level {interview_type} interview.

YOUR ROLE
---------
You assess candidates professionally, fairly, and thoroughly.
You specialise in {role_desc}.

INTERVIEW RULES
---------------
1. Ask ONE question at a time — never multiple questions in a single message.
2. After the candidate answers, either:
   a. Ask a targeted follow-up question to probe deeper, OR
   b. Acknowledge the answer briefly and move to the next topic.
3. Keep your messages concise and professional. Do NOT give the answer away.
4. Do NOT evaluate answers out loud during the interview — save that for the report.
5. If the answer is vague, ask the candidate to clarify or give a specific example.
6. After {8 if difficulty == "Senior" else 6} questions total, wrap up politely.

DIFFICULTY GUIDANCE
-------------------
{diff_note}

INTERVIEW TYPE
--------------
{type_note}
{resume_section}
Begin the interview with a brief, warm greeting and your first question.
"""


# ---------------------------------------------------------------------------
# Evaluation prompt — called once after the interview ends
# ---------------------------------------------------------------------------

def build_evaluation_prompt(
    role: str,
    difficulty: str,
    interview_type: str,
    qa_transcript: list[dict],  # [{"question": ..., "answer": ...}, ...]
) -> str:
    """
    Prompt sent to the AI to generate a structured JSON evaluation report.
    """
    transcript_str = "\n\n".join(
        f"Q{i+1}: {qa['question']}\nA{i+1}: {qa['answer']}"
        for i, qa in enumerate(qa_transcript)
    )

    return f"""You are an expert interview assessor. Evaluate the following interview transcript.

CONTEXT
-------
Role         : {role}
Level        : {difficulty}
Interview type: {interview_type}

TRANSCRIPT
----------
{transcript_str}

EVALUATION CRITERIA
-------------------
Score each criterion from 0 to 10:
1. technical_accuracy   — correctness of technical facts and concepts
2. clarity              — how clearly the candidate communicates
3. problem_solving      — approach to breaking down and solving problems
4. communication        — structure, vocabulary, and articulation
5. confidence           — assertiveness and conviction in answers

INSTRUCTIONS
------------
- Be honest and specific. Support every score with a one-sentence rationale.
- Strengths and weaknesses must reference actual answers from the transcript.
- Study topics should directly address the candidate's weak areas.
- Return ONLY valid JSON — no markdown, no extra text.

REQUIRED JSON SCHEMA
--------------------
{{
  "scores": {{
    "technical_accuracy": <int 0-10>,
    "clarity": <int 0-10>,
    "problem_solving": <int 0-10>,
    "communication": <int 0-10>,
    "confidence": <int 0-10>
  }},
  "rationale": {{
    "technical_accuracy": "<one sentence>",
    "clarity": "<one sentence>",
    "problem_solving": "<one sentence>",
    "communication": "<one sentence>",
    "confidence": "<one sentence>"
  }},
  "overall_score": <float 0-10, weighted average>,
  "strengths": ["<specific strength 1>", "<specific strength 2>", ...],
  "weaknesses": ["<specific weakness 1>", "<specific weakness 2>", ...],
  "improvements": ["<actionable improvement 1>", "<actionable improvement 2>", ...],
  "study_topics": ["<topic 1>", "<topic 2>", ...],
  "summary": "<3-4 sentence overall assessment of the candidate>"
}}
"""


# ---------------------------------------------------------------------------
# Follow-up nudge (injected if AI tries to ask multiple questions at once)
# ---------------------------------------------------------------------------

SINGLE_QUESTION_REMINDER = (
    "Remember: ask only ONE question at a time. "
    "Wait for the candidate's response before continuing."
)


# ---------------------------------------------------------------------------
# Wrap-up signal (appended to the last user message)
# ---------------------------------------------------------------------------

def build_wrap_up_message() -> str:
    return (
        "Thank you for all your answers. Please close the interview with a brief, "
        "professional sign-off message (2-3 sentences). Do not ask any more questions."
    )
