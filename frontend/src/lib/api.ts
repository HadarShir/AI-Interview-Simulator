/**
 * api.ts
 * ------
 * Typed API client for the FastAPI backend.
 * All requests go through Next.js rewrites → http://localhost:8000
 */

const BASE = "/api";

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------

export interface ResumeData {
  skills: string[];
  sections: Record<string, string>;
  summary: string;
  raw_text: string;
}

export interface StartInterviewResponse {
  session_id: number;
  opening_message: string;
  role: string;
  interview_type: string;
  difficulty: string;
}

export interface SubmitAnswerResponse {
  reply: string;
  is_final: boolean;
  question_count: number;
}

export interface CriterionItem {
  key: string;
  label: string;
  score: number;
  weight: number;
  rationale: string;
}

export interface Report {
  session_id: number;
  overall_score: number;
  grade: string;
  grade_label: string;
  criterion_breakdown: CriterionItem[];
  strengths: string[];
  weaknesses: string[];
  improvements: string[];
  study_topics: string[];
  summary: string;
}

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

async function handleResponse<T>(res: Response): Promise<T> {
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || `HTTP ${res.status}`);
  }
  return res.json();
}

// ---------------------------------------------------------------------------
// API calls
// ---------------------------------------------------------------------------

export async function uploadResume(file: File): Promise<ResumeData> {
  const form = new FormData();
  form.append("file", file);

  const res = await fetch(`${BASE}/upload-resume`, {
    method: "POST",
    body: form,
  });
  return handleResponse<ResumeData>(res);
}

export async function startInterview(params: {
  role: string;
  interview_type: string;
  difficulty: string;
  resume_summary: string;
  resume_text: string;
}): Promise<StartInterviewResponse> {
  const res = await fetch(`${BASE}/start-interview`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(params),
  });
  return handleResponse<StartInterviewResponse>(res);
}

export async function submitAnswer(
  session_id: number,
  answer: string
): Promise<SubmitAnswerResponse> {
  const res = await fetch(`${BASE}/submit-answer`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ session_id, answer }),
  });
  return handleResponse<SubmitAnswerResponse>(res);
}

export async function fetchReport(session_id: number): Promise<Report> {
  const res = await fetch(`${BASE}/final-report/${session_id}`);
  return handleResponse<Report>(res);
}

export async function fetchSessions(limit = 10) {
  const res = await fetch(`${BASE}/sessions?limit=${limit}`);
  return handleResponse<any[]>(res);
}
