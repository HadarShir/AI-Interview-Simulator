"""
ai_interviewer.py
-----------------
Handles all communication with the AI API (OpenAI or Gemini).

Supports two providers via the .env file:
  PROVIDER=openai  -> uses OpenAI (default)
  PROVIDER=gemini  -> uses Google Gemini via its OpenAI-compatible endpoint

Responsibilities
----------------
- Initialise the client from environment variables.
- Maintain a conversation history (list of {role, content} dicts).
- Send messages and return the assistant's reply.
- Expose a thin interface so app.py never touches the SDK directly.
"""

from __future__ import annotations

import os
import json
import logging

from openai import OpenAI
from dotenv import load_dotenv

from prompts import (
    build_system_prompt,
    build_evaluation_prompt,
    build_wrap_up_message,
    SINGLE_QUESTION_REMINDER,
)

load_dotenv()
logger = logging.getLogger(__name__)

PROVIDER = os.getenv("PROVIDER", "openai").lower()

_DEFAULT_MODELS = {
    "openai": "gpt-4o-mini",
    "gemini": "gemini-2.0-flash",
}
DEFAULT_MODEL = os.getenv("AI_MODEL", _DEFAULT_MODELS.get(PROVIDER, "gpt-4o-mini"))

_GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"

MAX_HISTORY_TURNS = 30
MAX_QUESTIONS = 8


class AIInterviewer:
    def __init__(
        self,
        role: str,
        interview_type: str,
        difficulty: str,
        resume_summary: str = "",
        company: str = "a leading tech company",
        model: str = DEFAULT_MODEL,
    ) -> None:
        provider = PROVIDER

        if provider == "gemini":
            api_key = os.getenv("GEMINI_API_KEY")
            if not api_key:
                raise EnvironmentError(
                    "GEMINI_API_KEY is not set. "
                    "Add GEMINI_API_KEY=your-key to your .env file."
                )
            self.client = OpenAI(
                api_key=api_key,
                base_url=_GEMINI_BASE_URL,
            )
        else:
            api_key = os.getenv("OPENAI_API_KEY")
            if not api_key:
                raise EnvironmentError(
                    "OPENAI_API_KEY is not set. "
                    "Create a .env file with OPENAI_API_KEY=sk-..."
                )
            self.client = OpenAI(api_key=api_key)

        self.model = model
        self.role = role
        self.interview_type = interview_type
        self.difficulty = difficulty
        self.resume_summary = resume_summary

        self._system_prompt = build_system_prompt(
            role=role,
            interview_type=interview_type,
            difficulty=difficulty,
            company=company,
            resume_summary=resume_summary,
        )
        self._history: list[dict[str, str]] = []
        self._qa_log: list[dict[str, str]] = []
        self._question_count: int = 0
        self._last_question: str = ""
        self._interview_ended: bool = False

    def start(self) -> str:
        reply = self._chat(user_content="Please begin the interview now.")
        self._last_question = reply
        return reply

    def send_answer(self, user_answer: str) -> tuple[str, bool]:
        if self._interview_ended:
            return ("The interview has already ended.", True)

        if self._last_question:
            self._qa_log.append({
                "question": self._last_question,
                "answer": user_answer,
            })

        self._question_count += 1
        is_final = self._question_count >= MAX_QUESTIONS

        content = user_answer
        if is_final:
            content = f"{user_answer}\n\n[System: {build_wrap_up_message()}]"

        reply = self._chat(user_content=content)
        self._last_question = reply if not is_final else ""

        if is_final:
            self._interview_ended = True

        return reply, is_final

    def generate_report(self) -> dict:
        if not self._qa_log:
            return _empty_report()

        eval_prompt = build_evaluation_prompt(
            role=self.role,
            difficulty=self.difficulty,
            interview_type=self.interview_type,
            qa_transcript=self._qa_log,
        )

        extra = {"response_format": {"type": "json_object"}} if PROVIDER == "openai" else {}
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": eval_prompt}],
            temperature=0.3,
            **extra,
        )

        raw = response.choices[0].message.content or "{}"
        try:
            report = json.loads(raw)
        except json.JSONDecodeError:
            logger.warning("Could not parse evaluation JSON; using fallback.")
            report = _empty_report()
            report["raw_response"] = raw

        return report

    def get_qa_log(self) -> list[dict[str, str]]:
        return list(self._qa_log)

    @property
    def question_count(self) -> int:
        return self._question_count

    @property
    def interview_ended(self) -> bool:
        return self._interview_ended

    def _chat(self, user_content: str | None) -> str:
        if user_content is not None:
            self._history.append({"role": "user", "content": user_content})

        trimmed = self._history[-MAX_HISTORY_TURNS:]

        messages = [
            {"role": "system", "content": self._system_prompt},
            *trimmed,
        ]

        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=0.7,
            max_tokens=512,
        )

        reply = response.choices[0].message.content or ""

        question_marks = reply.count("?")
        if question_marks > 1:
            logger.debug("Multi-question response detected; applying reminder.")
            self._history.append({"role": "assistant", "content": reply})
            self._history.append({
                "role": "user",
                "content": SINGLE_QUESTION_REMINDER,
            })
            response2 = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": self._system_prompt},
                    *self._history[-MAX_HISTORY_TURNS:],
                ],
                temperature=0.7,
                max_tokens=512,
            )
            reply = response2.choices[0].message.content or reply
            self._history.pop()
            self._history.pop()

        self._history.append({"role": "assistant", "content": reply})
        return reply.strip()


def _empty_report() -> dict:
    return {
        "scores": {
            "technical_accuracy": 0,
            "clarity": 0,
            "problem_solving": 0,
            "communication": 0,
            "confidence": 0,
        },
        "rationale": {},
        "overall_score": 0.0,
        "strengths": [],
        "weaknesses": ["Could not evaluate — no answers recorded."],
        "improvements": [],
        "study_topics": [],
        "summary": "Evaluation could not be completed.",
    }
