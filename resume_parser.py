"""
resume_parser.py
----------------
Extracts and structures text from PDF resumes.

Primary library  : pdfplumber  (better table / whitespace handling)
Fallback library : PyPDF2      (used if pdfplumber fails)
"""

import re
import io
from pathlib import Path

try:
    import pdfplumber
    _PDFPLUMBER_AVAILABLE = True
except ImportError:
    _PDFPLUMBER_AVAILABLE = False

try:
    from PyPDF2 import PdfReader
    _PYPDF2_AVAILABLE = True
except ImportError:
    _PYPDF2_AVAILABLE = False


# ---------------------------------------------------------------------------
# Common technology / skill keywords for quick extraction
# ---------------------------------------------------------------------------

TECH_KEYWORDS = {
    # Languages
    "python", "java", "javascript", "typescript", "c++", "c#", "go", "rust",
    "kotlin", "swift", "scala", "r", "matlab", "sql", "bash", "shell",
    # Frontend
    "react", "next.js", "vue", "angular", "html", "css", "tailwind",
    "redux", "svelte", "webpack",
    # Backend / frameworks
    "fastapi", "django", "flask", "express", "spring", "node.js", "graphql",
    "rest", "grpc", "kafka", "rabbitmq", "celery",
    # Data / AI / ML
    "pytorch", "tensorflow", "scikit-learn", "pandas", "numpy", "spark",
    "airflow", "dbt", "huggingface", "langchain", "openai", "llm",
    # Databases
    "postgresql", "mysql", "mongodb", "redis", "elasticsearch", "sqlite",
    "dynamodb", "cassandra", "neo4j",
    # Cloud / DevOps
    "aws", "gcp", "azure", "docker", "kubernetes", "terraform", "ansible",
    "ci/cd", "github actions", "jenkins", "linux",
    # Testing
    "pytest", "jest", "selenium", "cypress", "unit test",
}

SECTION_HEADERS = {
    "experience", "work experience", "education", "projects", "skills",
    "technical skills", "certifications", "awards", "summary", "objective",
    "languages", "publications", "volunteer",
}


# ---------------------------------------------------------------------------
# Text extraction
# ---------------------------------------------------------------------------

def extract_text_from_pdf(file_source) -> str:
    """
    Extract raw text from a PDF.

    Parameters
    ----------
    file_source : str | Path | bytes | file-like object
        Accepts a file path, raw bytes, or a file-like object (e.g. from
        Streamlit's st.file_uploader).

    Returns
    -------
    str
        Concatenated text of all pages, or empty string on failure.
    """
    # Normalise to bytes so both libraries can consume it
    if isinstance(file_source, (str, Path)):
        with open(file_source, "rb") as f:
            raw = f.read()
    elif hasattr(file_source, "read"):
        raw = file_source.read()
    else:
        raw = file_source  # assume bytes

    text = ""

    # --- Try pdfplumber first ---
    if _PDFPLUMBER_AVAILABLE:
        try:
            with pdfplumber.open(io.BytesIO(raw)) as pdf:
                pages = [page.extract_text() or "" for page in pdf.pages]
                text = "\n".join(pages).strip()
        except Exception:
            text = ""

    # --- Fallback to PyPDF2 ---
    if not text and _PYPDF2_AVAILABLE:
        try:
            reader = PdfReader(io.BytesIO(raw))
            pages = [page.extract_text() or "" for page in reader.pages]
            text = "\n".join(pages).strip()
        except Exception:
            text = ""

    return text


# ---------------------------------------------------------------------------
# Structured parsing
# ---------------------------------------------------------------------------

def extract_skills(text: str) -> list[str]:
    """Return a sorted list of detected technology keywords found in the text."""
    lower = text.lower()
    found = set()
    for kw in TECH_KEYWORDS:
        # Match as whole word / phrase
        pattern = r"\b" + re.escape(kw) + r"\b"
        if re.search(pattern, lower):
            found.add(kw)
    return sorted(found)


def extract_sections(text: str) -> dict[str, str]:
    """
    Split resume text into named sections based on common header keywords.

    Returns a dict like:
        {"experience": "...", "education": "...", "projects": "..."}
    """
    lines = text.splitlines()
    sections: dict[str, list[str]] = {}
    current_section = "header"
    sections[current_section] = []

    for line in lines:
        stripped = line.strip()
        lower = stripped.lower().rstrip(":")
        if lower in SECTION_HEADERS:
            current_section = lower
            sections[current_section] = []
        else:
            sections[current_section].append(stripped)

    # Join each section's lines and drop empty sections
    return {
        k: "\n".join(v).strip()
        for k, v in sections.items()
        if "\n".join(v).strip()
    }


def parse_resume(file_source) -> dict:
    """
    Full pipeline: extract text → detect skills → split sections.

    Returns
    -------
    dict with keys:
        raw_text  : str
        skills    : list[str]
        sections  : dict[str, str]
        summary   : str   (short blurb for AI context)
    """
    raw_text = extract_text_from_pdf(file_source)

    if not raw_text:
        return {
            "raw_text": "",
            "skills": [],
            "sections": {},
            "summary": "No readable text could be extracted from the resume.",
        }

    skills = extract_skills(raw_text)
    sections = extract_sections(raw_text)

    # Build a concise summary for the AI prompt
    skill_str = ", ".join(skills) if skills else "not detected"
    summary_lines = [
        f"Detected technologies/skills: {skill_str}.",
    ]
    for key in ("experience", "work experience", "projects", "education"):
        if key in sections:
            snippet = sections[key][:400].replace("\n", " ")
            summary_lines.append(f"{key.title()}: {snippet}")

    summary = " | ".join(summary_lines)

    return {
        "raw_text": raw_text,
        "skills": skills,
        "sections": sections,
        "summary": summary,
    }
