## AI Interview Simulator

**Stack:** Python · Streamlit · FastAPI · React/Next.js · SQLite · OpenAI/Gemini API

---

### What it does

An AI-powered mock interview platform. The user uploads their resume, selects a target role and difficulty, and has a live conversation with an AI interviewer that adapts its questions based on their background. At the end of the session, the system generates a scored evaluation report with strengths, weaknesses, and study recommendations.

---

### Project Structure

```
AI-Interview-Simulator/
├── app.py                  # Stage 1 — Streamlit MVP
├── ai_interviewer.py       # AI conversation engine (Gemini/OpenAI)
├── prompts.py              # All AI prompt templates
├── resume_parser.py        # PDF resume extraction & skill detection
├── evaluation.py           # Scoring logic & report formatting
├── database.py             # SQLite persistence layer
├── requirements.txt
├── .env                    # API keys (not committed)
│
├── backend/                # Stage 2 — FastAPI
│   ├── main.py             # REST API endpoints
│   └── [same logic files]
│
└── frontend/               # Stage 2 — Next.js + Tailwind
    └── src/
        ├── app/page.tsx           # Setup page
        ├── app/interview/page.tsx # Live chat
        └── app/report/page.tsx    # Evaluation report
```

---

### Setup

**1. Clone & configure**
```bash
cp .env.example .env
# Fill in your API key
```

**Stage 1 — Streamlit MVP**
```bash
pip install -r requirements.txt
streamlit run app.py
```

**Stage 2 — FastAPI + Next.js**
```bash
# Terminal 1
cd backend && pip install -r requirements.txt
uvicorn main:app --reload --port 8000

# Terminal 2
cd frontend && npm install && npm run dev
```

Open `http://localhost:3000`

---

### Environment Variables

| Variable | Description |
|---|---|
| `PROVIDER` | `gemini` or `openai` |
| `GEMINI_API_KEY` | From [aistudio.google.com](https://aistudio.google.com) |
| `OPENAI_API_KEY` | From [platform.openai.com](https://platform.openai.com) |
| `AI_MODEL` | e.g. `gemini-1.5-flash` or `gpt-4o-mini` |

---

### Supported Roles
Backend Developer · Frontend Developer · Full Stack Developer · Data Analyst · Data Scientist · DevOps Engineer · ML Engineer

### Interview Types
Technical · HR · Behavioral

### Difficulty Levels
Junior · Mid-level · Senior

---

### Evaluation Criteria

| Criterion | Weight |
|---|---|
| Technical Accuracy | 30% |
| Problem Solving | 25% |
| Clarity | 20% |
| Communication | 15% |
| Confidence | 10% |
