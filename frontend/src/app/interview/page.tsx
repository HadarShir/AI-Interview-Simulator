"use client";

import { useState, useEffect, useRef } from "react";
import { useRouter } from "next/navigation";
import { submitAnswer, fetchReport } from "@/lib/api";
import { Send, Loader2, Mic, StopCircle } from "lucide-react";
import clsx from "clsx";

interface Message {
  role: "assistant" | "user";
  content: string;
}

export default function InterviewPage() {
  const router = useRouter();

  const [session, setSession] = useState<any>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [isDone, setIsDone] = useState(false);
  const [loadingReport, setLoadingReport] = useState(false);
  const [questionCount, setQuestionCount] = useState(0);
  const [error, setError] = useState("");

  const bottomRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  // ── Load session from sessionStorage ────────────────────────────────────

  useEffect(() => {
    const raw = sessionStorage.getItem("session");
    const opening = sessionStorage.getItem("opening_message");
    if (!raw || !opening) {
      router.replace("/");
      return;
    }
    setSession(JSON.parse(raw));
    setMessages([{ role: "assistant", content: opening }]);
  }, []);

  // Auto-scroll to latest message
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  // ── Send answer ──────────────────────────────────────────────────────────

  async function handleSend() {
    if (!input.trim() || sending || isDone || !session) return;

    const userMsg = input.trim();
    setInput("");
    setMessages((prev) => [...prev, { role: "user", content: userMsg }]);
    setSending(true);
    setError("");

    try {
      const res = await submitAnswer(session.session_id, userMsg);
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: res.reply },
      ]);
      setQuestionCount(res.question_count);
      if (res.is_final) setIsDone(true);
    } catch (err: any) {
      setError(err.message || "Something went wrong.");
    } finally {
      setSending(false);
    }
  }

  function handleKeyDown(e: React.KeyboardEvent) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  }

  // ── Go to report ─────────────────────────────────────────────────────────

  async function handleViewReport() {
    if (!session) return;
    setLoadingReport(true);
    try {
      const report = await fetchReport(session.session_id);
      sessionStorage.setItem("report", JSON.stringify(report));
      sessionStorage.setItem("session_meta", JSON.stringify(session));
      router.push("/report");
    } catch (err: any) {
      setError(err.message || "Failed to generate report.");
      setLoadingReport(false);
    }
  }

  // ── End interview early ───────────────────────────────────────────────────

  function handleEndEarly() {
    setIsDone(true);
  }

  if (!session) return null;

  return (
    <main className="min-h-screen flex flex-col max-w-3xl mx-auto px-4 py-6">
      {/* Header */}
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <div className="bg-indigo-600 rounded-full p-2">
            <Mic className="text-white w-5 h-5" />
          </div>
          <div>
            <h1 className="font-bold text-slate-900 leading-tight">
              Interview in Progress
            </h1>
            <p className="text-xs text-slate-500">
              {session.role} · {session.interview_type} · {session.difficulty}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <span className="text-sm text-slate-500">
            Q {questionCount} / 8
          </span>
          {!isDone && (
            <button
              onClick={handleEndEarly}
              className="flex items-center gap-1 text-xs text-red-500 hover:text-red-700 transition"
            >
              <StopCircle className="w-4 h-4" />
              End Early
            </button>
          )}
        </div>
      </div>

      {/* Progress bar */}
      <div className="w-full bg-slate-200 rounded-full h-1.5 mb-4">
        <div
          className="bg-indigo-500 h-1.5 rounded-full transition-all"
          style={{ width: `${(questionCount / 8) * 100}%` }}
        />
      </div>

      {/* Chat messages */}
      <div className="flex-1 overflow-y-auto space-y-4 mb-4 scrollbar-hide">
        {messages.map((msg, i) => (
          <div
            key={i}
            className={clsx(
              "flex",
              msg.role === "user" ? "justify-end" : "justify-start"
            )}
          >
            <div
              className={clsx(
                "max-w-[80%] rounded-2xl px-4 py-3 text-sm leading-relaxed",
                msg.role === "user"
                  ? "bg-indigo-600 text-white rounded-br-sm"
                  : "bg-white text-slate-800 shadow-sm border border-slate-100 rounded-bl-sm"
              )}
            >
              {msg.content}
            </div>
          </div>
        ))}

        {sending && (
          <div className="flex justify-start">
            <div className="bg-white border border-slate-100 shadow-sm rounded-2xl rounded-bl-sm px-4 py-3">
              <Loader2 className="w-4 h-4 text-indigo-500 animate-spin" />
            </div>
          </div>
        )}

        <div ref={bottomRef} />
      </div>

      {/* Error */}
      {error && (
        <div className="bg-red-50 border border-red-200 rounded-lg px-4 py-2 text-red-700 text-sm mb-3">
          {error}
        </div>
      )}

      {/* Input area or end state */}
      {isDone ? (
        <div className="bg-indigo-50 border border-indigo-200 rounded-2xl p-6 text-center space-y-4">
          <p className="text-indigo-800 font-semibold text-lg">
            🎉 Interview Complete!
          </p>
          <p className="text-slate-600 text-sm">
            Your answers have been recorded. Ready to see your evaluation?
          </p>
          <button
            onClick={handleViewReport}
            disabled={loadingReport}
            className="w-full flex items-center justify-center gap-2 py-3 bg-indigo-600 hover:bg-indigo-700 text-white font-semibold rounded-xl transition"
          >
            {loadingReport ? (
              <Loader2 className="w-5 h-5 animate-spin" />
            ) : (
              "View My Report →"
            )}
          </button>
        </div>
      ) : (
        <div className="flex gap-2 items-end bg-white border border-slate-200 rounded-2xl px-4 py-3 shadow-sm">
          <textarea
            ref={textareaRef}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Type your answer… (Enter to send, Shift+Enter for new line)"
            rows={2}
            className="flex-1 resize-none text-sm text-slate-800 placeholder-slate-400 focus:outline-none"
          />
          <button
            onClick={handleSend}
            disabled={!input.trim() || sending}
            className={clsx(
              "p-2 rounded-xl transition",
              input.trim() && !sending
                ? "bg-indigo-600 hover:bg-indigo-700 text-white"
                : "bg-slate-100 text-slate-400 cursor-not-allowed"
            )}
          >
            <Send className="w-4 h-4" />
          </button>
        </div>
      )}
    </main>
  );
}
