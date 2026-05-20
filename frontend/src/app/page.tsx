"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { uploadResume, startInterview, ResumeData } from "@/lib/api";
import { Mic, Upload, ChevronRight, Loader2 } from "lucide-react";
import clsx from "clsx";

const ROLES = [
  "Backend Developer",
  "Frontend Developer",
  "Full Stack Developer",
  "Data Analyst",
  "Data Scientist",
  "DevOps Engineer",
  "ML Engineer",
];

const INTERVIEW_TYPES = ["Technical", "HR", "Behavioral"];
const DIFFICULTIES = ["Junior", "Mid-level", "Senior"];

export default function SetupPage() {
  const router = useRouter();

  const [resumeData, setResumeData] = useState<ResumeData | null>(null);
  const [role, setRole] = useState("Backend Developer");
  const [interviewType, setInterviewType] = useState("Technical");
  const [difficulty, setDifficulty] = useState("Junior");
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");

  // ── Resume upload ──────────────────────────────────────────────────────

  async function handleFileChange(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;

    setUploading(true);
    setError("");
    try {
      const data = await uploadResume(file);
      setResumeData(data);
    } catch (err: any) {
      setError(err.message || "Failed to parse resume.");
    } finally {
      setUploading(false);
    }
  }

  // ── Start interview ────────────────────────────────────────────────────

  async function handleStart() {
    if (!resumeData) return;
    setLoading(true);
    setError("");
    try {
      const session = await startInterview({
        role,
        interview_type: interviewType,
        difficulty,
        resume_summary: resumeData.summary,
        resume_text: resumeData.raw_text,
      });

      // Store session in sessionStorage for the interview page
      sessionStorage.setItem("session", JSON.stringify(session));
      sessionStorage.setItem(
        "opening_message",
        session.opening_message
      );

      router.push("/interview");
    } catch (err: any) {
      setError(err.message || "Failed to start interview.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="min-h-screen flex flex-col items-center justify-center px-4 py-12">
      {/* Hero */}
      <div className="text-center mb-10">
        <div className="flex items-center justify-center gap-3 mb-4">
          <div className="bg-indigo-600 rounded-full p-3">
            <Mic className="text-white w-7 h-7" />
          </div>
          <h1 className="text-4xl font-bold text-slate-900">
            AI Interview Simulator
          </h1>
        </div>
        <p className="text-slate-500 text-lg max-w-xl mx-auto">
          Practice real job interviews with an AI interviewer. Upload your
          resume, choose your role, and get personalised feedback.
        </p>
      </div>

      <div className="w-full max-w-2xl bg-white rounded-2xl shadow-lg p-8 space-y-8">
        {/* Resume upload */}
        <section>
          <h2 className="text-lg font-semibold text-slate-800 mb-3">
            1. Upload Your Resume
          </h2>
          <label
            className={clsx(
              "flex flex-col items-center justify-center border-2 border-dashed rounded-xl p-8 cursor-pointer transition",
              resumeData
                ? "border-indigo-400 bg-indigo-50"
                : "border-slate-300 hover:border-indigo-400 hover:bg-slate-50"
            )}
          >
            <input
              type="file"
              accept=".pdf"
              className="hidden"
              onChange={handleFileChange}
            />
            {uploading ? (
              <Loader2 className="w-8 h-8 text-indigo-500 animate-spin" />
            ) : resumeData ? (
              <>
                <Upload className="w-8 h-8 text-indigo-500 mb-2" />
                <p className="font-medium text-indigo-700">Resume uploaded ✓</p>
                <p className="text-sm text-slate-500 mt-1">
                  {resumeData.skills.length} technologies detected:{" "}
                  {resumeData.skills.slice(0, 6).join(", ")}
                  {resumeData.skills.length > 6 ? "…" : ""}
                </p>
              </>
            ) : (
              <>
                <Upload className="w-8 h-8 text-slate-400 mb-2" />
                <p className="text-slate-600 font-medium">
                  Click to upload PDF
                </p>
                <p className="text-sm text-slate-400">PDF files only</p>
              </>
            )}
          </label>
        </section>

        {/* Interview config */}
        <section>
          <h2 className="text-lg font-semibold text-slate-800 mb-3">
            2. Configure Your Interview
          </h2>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label className="block text-sm text-slate-600 mb-1">
                Target Role
              </label>
              <select
                value={role}
                onChange={(e) => setRole(e.target.value)}
                className="w-full border border-slate-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-400"
              >
                {ROLES.map((r) => (
                  <option key={r}>{r}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm text-slate-600 mb-1">
                Interview Type
              </label>
              <select
                value={interviewType}
                onChange={(e) => setInterviewType(e.target.value)}
                className="w-full border border-slate-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-400"
              >
                {INTERVIEW_TYPES.map((t) => (
                  <option key={t}>{t}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm text-slate-600 mb-1">
                Difficulty
              </label>
              <select
                value={difficulty}
                onChange={(e) => setDifficulty(e.target.value)}
                className="w-full border border-slate-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-400"
              >
                {DIFFICULTIES.map((d) => (
                  <option key={d}>{d}</option>
                ))}
              </select>
            </div>
          </div>
        </section>

        {/* Error */}
        {error && (
          <div className="bg-red-50 border border-red-200 rounded-lg px-4 py-3 text-red-700 text-sm">
            {error}
          </div>
        )}

        {/* Start button */}
        <button
          onClick={handleStart}
          disabled={!resumeData || loading}
          className={clsx(
            "w-full flex items-center justify-center gap-2 py-3 rounded-xl font-semibold text-white transition",
            resumeData && !loading
              ? "bg-indigo-600 hover:bg-indigo-700"
              : "bg-slate-300 cursor-not-allowed"
          )}
        >
          {loading ? (
            <Loader2 className="w-5 h-5 animate-spin" />
          ) : (
            <>
              Start Interview
              <ChevronRight className="w-5 h-5" />
            </>
          )}
        </button>
      </div>
    </main>
  );
}
