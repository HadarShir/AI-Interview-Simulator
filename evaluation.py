"""
evaluation.py
-------------
Post-interview scoring, feedback formatting, and report utilities.

This module is intentionally decoupled from the AI layer —
it works on plain dicts so it's easy to unit-test and reuse in Stage 2.
"""

from __future__ import annotations

from typing import Any

# ---------------------------------------------------------------------------
# Criterion weights (must sum to 1.0)
# ---------------------------------------------------------------------------

CRITERION_WEIGHTS: dict[str, float] = {
    "technical_accuracy": 0.30,
    "clarity":            0.20,
    "problem_solving":    0.25,
    "communication":      0.15,
    "confidence":         0.10,
}

CRITERION_LABELS: dict[str, str] = {
    "technical_accuracy": "Technical Accuracy",
    "clarity":            "Clarity",
    "problem_solving":    "Problem Solving",
    "communication":      "Communication",
    "confidence":         "Confidence",
}

# Score → grade thresholds
GRADE_THRESHOLDS: list[tuple[float, str, str]] = [
    (9.0, "A+", "Outstanding"),
    (8.0, "A",  "Excellent"),
    (7.0, "B+", "Very Good"),
    (6.0, "B",  "Good"),
    (5.0, "C",  "Average"),
    (4.0, "D",  "Below Average"),
    (0.0, "F",  "Poor"),
]


# ---------------------------------------------------------------------------
# Core calculation
# ---------------------------------------------------------------------------

def compute_weighted_score(scores: dict[str, float]) -> float:
    """
    Calculate the weighted overall score from individual criterion scores.

    Parameters
    ----------
    scores : dict mapping criterion name → raw score (0-10)

    Returns
    -------
    float : weighted average, rounded to 2 decimal places
    """
    total = 0.0
    weight_sum = 0.0
    for criterion, weight in CRITERION_WEIGHTS.items():
        val = scores.get(criterion, 0)
        total += val * weight
        weight_sum += weight
    if weight_sum == 0:
        return 0.0
    return round(total / weight_sum, 2)


def get_grade(score: float) -> tuple[str, str]:
    """Return (letter_grade, label) for a given 0-10 score."""
    for threshold, grade, label in GRADE_THRESHOLDS:
        if score >= threshold:
            return grade, label
    return "F", "Poor"


# ---------------------------------------------------------------------------
# Report building
# ---------------------------------------------------------------------------

def build_report(ai_report: dict[str, Any]) -> dict[str, Any]:
    """
    Enrich the raw AI evaluation dict with computed fields.

    Parameters
    ----------
    ai_report : dict returned by AIInterviewer.generate_report()

    Returns
    -------
    dict with all original fields plus:
        weighted_score, grade, grade_label, criterion_breakdown
    """
    scores: dict[str, float] = ai_report.get("scores", {})

    # Recompute locally to guard against AI arithmetic errors
    weighted = compute_weighted_score(scores)
    grade, grade_label = get_grade(weighted)

    # Per-criterion breakdown with labels, scores, weights, rationale
    criterion_breakdown = []
    for key, label in CRITERION_LABELS.items():
        raw_score = scores.get(key, 0)
        criterion_breakdown.append({
            "key":       key,
            "label":     label,
            "score":     raw_score,
            "weight":    CRITERION_WEIGHTS[key],
            "rationale": ai_report.get("rationale", {}).get(key, ""),
        })

    return {
        **ai_report,
        "weighted_score": weighted,
        "overall_score":  weighted,       # overwrite AI's arithmetic
        "grade":          grade,
        "grade_label":    grade_label,
        "criterion_breakdown": criterion_breakdown,
    }


# ---------------------------------------------------------------------------
# Formatting helpers (used by app.py for display)
# ---------------------------------------------------------------------------

def score_to_emoji(score: float) -> str:
    """Map a 0-10 score to a colour-coded emoji indicator."""
    if score >= 8:
        return "🟢"
    if score >= 6:
        return "🟡"
    if score >= 4:
        return "🟠"
    return "🔴"


def format_criterion_row(item: dict) -> str:
    """Return a one-line string summary of a single criterion result."""
    emoji = score_to_emoji(item["score"])
    pct   = int(item["weight"] * 100)
    return (
        f"{emoji} **{item['label']}** — "
        f"{item['score']:.1f}/10 (weight {pct}%)"
    )


def format_full_report(report: dict) -> str:
    """
    Render the enriched report as a Markdown string.
    Suitable for st.markdown() or saving as .md.
    """
    lines: list[str] = []
    grade       = report.get("grade", "N/A")
    grade_label = report.get("grade_label", "")
    score       = report.get("overall_score", 0)

    lines.append("# 📊 Interview Evaluation Report\n")
    lines.append(
        f"## Overall Score: **{score:.1f} / 10** — {grade} ({grade_label})\n"
    )

    # Criterion breakdown
    lines.append("### Criterion Breakdown\n")
    for item in report.get("criterion_breakdown", []):
        lines.append(format_criterion_row(item))
        if item.get("rationale"):
            lines.append(f"  > {item['rationale']}")
        lines.append("")

    # Summary
    if report.get("summary"):
        lines.append("### Summary\n")
        lines.append(report["summary"])
        lines.append("")

    # Strengths
    if report.get("strengths"):
        lines.append("### ✅ Strengths\n")
        for s in report["strengths"]:
            lines.append(f"- {s}")
        lines.append("")

    # Weaknesses
    if report.get("weaknesses"):
        lines.append("### ⚠️ Areas for Improvement\n")
        for w in report["weaknesses"]:
            lines.append(f"- {w}")
        lines.append("")

    # Actionable improvements
    if report.get("improvements"):
        lines.append("### 🎯 Actionable Recommendations\n")
        for i in report["improvements"]:
            lines.append(f"- {i}")
        lines.append("")

    # Study topics
    if report.get("study_topics"):
        lines.append("### 📚 Recommended Study Topics\n")
        for t in report["study_topics"]:
            lines.append(f"- {t}")
        lines.append("")

    return "\n".join(lines)
