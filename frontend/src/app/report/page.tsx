"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Report, CriterionItem } from "@/lib/api";
import { RotateCcw, Download, TrendingUp, AlertTriangle, BookOpen, CheckCircle } from "lucide-react";
import clsx from "clsx";

function ScoreCircle({ score }: { score: number }) {
  const pct = (score / 10) * 100;
  const color =
    score >= 8 ? "#22c55e" : score >= 6 ? "#eab308" : score >= 4 ? "#f97316" : "#ef4444";

  return (
    <div className="relative w-32 h-32">
      <svg className="w-32 h-32 -rotate-90" viewBox="0 0 120 120">
        <circle cx="60" cy="60" r="50" fill="none" stroke="#e2e8f0" strokeWidth="10" />
        <circle
          cx="60" cy="60" r="50" fill="none"
          stroke={color} strokeWidth="10"
          strokeDasharray={`${(pct / 100) * 314} 314`}
          strokeLinecap="round"
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="text-2xl font-bold text-slate-900">{score.toFixed(1)}</span>
        <span className="text-xs text-slate-500">/ 10</span>
      </div>
    </div>
  );
}

function CriterionBar({ item }: { item: CriterionItem }) {
  const pct = (item.score / 10) * 100;
  const color =
    item.score >= 8
      ? "bg-green-500"
      : item.score >= 6
      ? "bg-yellow-400"
      : item.score >= 4
      ? "bg-orange-400"
      : "bg-red-500";

  return (
    <div className="space-y-1">
      <div className="flex justify-between text-sm">
        <span className="font-medium text-slate-700">{item.label}</span>
        <span className="text-slate-500">{item.score.toFixed(1)}/10</span>
      </div>
      <div className="w-full bg-slate-100 rounded-full h-2">
        <div
          className={clsx("h-2 rounded-full transition-all", color)}
          style={{ width: `${pct}%` }}
        />
      </div>
      {item.rationale && (
        <p className="text-xs text-slate-400">{item.rationale}</p>
      )}
    </div>
  );
}

export default function ReportPage() {
  const router = useRouter();
  const [report, setReport] = useState<Report | null>(null);
  const [meta, setMeta] = useState<any>(null);

  useEffect(() => {
    const r = sessionStorage.getItem("report");
    const m = sessionStorage.getItem("session_meta");
    if (!r) { router.replace("/"); return; }
    setReport(JSON.parse(r));
    if (m) setMeta(JSON.parse(m));
  }, []);

  function handleDownload() {
    if (!report) return;
    const lines = [
      `# AI Interview Report`,
      `**Score:** ${report.overall_score.toFixed(1)}/10 — ${report.grade} (${report.grade_label})`,
      ``,
      `## Summary`,
      report.summary,
      ``,
      `## Criterion Breakdown`,
      ...report.criterion_breakdown.map(
        (c) => `- **${c.label}**: ${c.score}/10 — ${c.rationale}`
      ),
      ``,
      `## Strengths`,
      ...report.strengths.map((s) => `- ${s}`),
      ``,
      `## Weaknesses`,
      ...report.weaknesses.map((w) => `- ${w}`),
      ``,
      `## Recommendations`,
      ...report.improvements.map((i) => `- ${i}`),
      ``,
      `## Study Topics`,
      ...report.study_topics.map((t) => `- ${t}`),
    ];
    const blob = new Blob([lines.join("\n")], { type: "text/markdown" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "interview_report.md";
    a.click();
    URL.revokeObjectURL(url);
  }

  function handleRestart() {
    sessionStorage.clear();
    router.push("/");
  }

  if (!report) return null;

  return (
    <main className="min-h-screen max-w-3xl mx-auto px-4 py-10 space-y-8">
      {/* Header */}
      <div className="text-center space-y-1">
        <h1 className="text-3xl font-bold text-slate-900">Your Interview Report</h1>
        {meta && (
          <p className="text-slate-500 text-sm">
            {meta.role} · {meta.interview_type} · {meta.difficulty}
          </p>
        )}
      </div>

      {/* Overall score */}
      <div className="bg-white rounded-2xl shadow-sm border border-slate-100 p-8 flex flex-col sm:flex-row items-center gap-8">
        <ScoreCircle score={report.overall_score} />
        <div className="flex-1 space-y-2 text-center sm:text-left">
          <div className="text-4xl font-bold text-slate-900">
            {report.grade}
            <span className="text-xl font-normal text-slate-500 ml-2">
              {report.grade_label}
            </span>
          </div>
          {report.summary && (
            <p className="text-slate-600 leading-relaxed">{report.summary}</p>
          )}
        </div>
      </div>

      {/* Criterion breakdown */}
      <div className="bg-white rounded-2xl shadow-sm border border-slate-100 p-6 space-y-5">
        <h2 className="font-semibold text-slate-800 text-lg">Criterion Breakdown</h2>
        {report.criterion_breakdown.map((item) => (
          <CriterionBar key={item.key} item={item} />
        ))}
      </div>

      {/* Strengths & Weaknesses */}
      <div className="grid sm:grid-cols-2 gap-4">
        <div className="bg-green-50 border border-green-100 rounded-2xl p-5">
          <div className="flex items-center gap-2 mb-3">
            <CheckCircle className="w-5 h-5 text-green-600" />
            <h3 className="font-semibold text-green-800">Strengths</h3>
          </div>
          <ul className="space-y-2">
            {report.strengths.map((s, i) => (
              <li key={i} className="text-sm text-green-700 flex gap-2">
                <span>•</span> {s}
              </li>
            ))}
          </ul>
        </div>

        <div className="bg-amber-50 border border-amber-100 rounded-2xl p-5">
          <div className="flex items-center gap-2 mb-3">
            <AlertTriangle className="w-5 h-5 text-amber-600" />
            <h3 className="font-semibold text-amber-800">Areas to Improve</h3>
          </div>
          <ul className="space-y-2">
            {report.weaknesses.map((w, i) => (
              <li key={i} className="text-sm text-amber-700 flex gap-2">
                <span>•</span> {w}
              </li>
            ))}
          </ul>
        </div>
      </div>

      {/* Recommendations */}
      {report.improvements.length > 0 && (
        <div className="bg-white rounded-2xl shadow-sm border border-slate-100 p-6">
          <div className="flex items-center gap-2 mb-4">
            <TrendingUp className="w-5 h-5 text-indigo-600" />
            <h2 className="font-semibold text-slate-800 text-lg">Recommendations</h2>
          </div>
          <ul className="space-y-2">
            {report.improvements.map((imp, i) => (
              <li key={i} className="text-sm text-slate-700 flex gap-2">
                <span className="text-indigo-400 font-bold">{i + 1}.</span> {imp}
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Study topics */}
      {report.study_topics.length > 0 && (
        <div className="bg-white rounded-2xl shadow-sm border border-slate-100 p-6">
          <div className="flex items-center gap-2 mb-4">
            <BookOpen className="w-5 h-5 text-indigo-600" />
            <h2 className="font-semibold text-slate-800 text-lg">Study Topics</h2>
          </div>
          <div className="flex flex-wrap gap-2">
            {report.study_topics.map((t, i) => (
              <span
                key={i}
                className="bg-indigo-50 text-indigo-700 border border-indigo-100 rounded-full px-3 py-1 text-sm"
              >
                {t}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Actions */}
      <div className="flex gap-4">
        <button
          onClick={handleRestart}
          className="flex-1 flex items-center justify-center gap-2 py-3 bg-indigo-600 hover:bg-indigo-700 text-white font-semibold rounded-xl transition"
        >
          <RotateCcw className="w-4 h-4" />
          New Interview
        </button>
        <button
          onClick={handleDownload}
          className="flex items-center justify-center gap-2 px-6 py-3 border border-slate-200 text-slate-700 hover:bg-slate-50 font-medium rounded-xl transition"
        >
          <Download className="w-4 h-4" />
          Download
        </button>
      </div>
    </main>
  );
}
