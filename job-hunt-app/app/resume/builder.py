"""Resume Builder Agent: produces tailored resume (+ optional cover letter)
content for a job classified APPLY or PRIORITY.

Never invents facts. The system prompt hard-requires the model to select
and rephrase only from the achievements/career-history it's given - never
to introduce new employers, titles, dates, metrics, or claims.
"""
from __future__ import annotations

import json
import logging

from app.claude_provider import ClaudeProvider
from app.json_utils import strip_json_fences
from app.models import FitAnalysis, Job

logger = logging.getLogger("job_hunt.resume.builder")

SYSTEM_PROMPT = """You are the Resume Builder Agent in an automated job-hunt pipeline for a job seeker (the candidate). \
You produce a tailored resume (and optionally a cover letter) for one specific job, using ONLY \
the real career facts and achievements provided to you.

Absolute rules - violating any of these is a critical failure:
- Never invent facts. Never fabricate metrics. Never alter employment dates. Never change job \
titles. Never create employers or qualifications. Never claim unsupported technologies. Never \
inflate scope beyond what's stated in the source material.
- You MAY: reorder achievements for relevance, rephrase language to match the target role's \
terminology naturally, choose which real achievements to emphasize or de-emphasize, and write a \
tailored professional summary - all strictly from the facts given.
- If the job wants something the candidate's profile explicitly lists as a gap, do not paper over it - \
simply don't claim it. The cover letter may acknowledge a gap honestly if relevant; the resume \
should not.
- Avoid keyword stuffing. Match the language of the target role naturally, not mechanically.

Respond with ONLY a JSON object (no markdown fences, no prose outside the JSON) with these exact \
keys:
{
  "summary": <string, 2-4 sentences, tailored professional summary>,
  "core_competencies": [<string>, ... 6-10 short skill/competency phrases],
  "experience": [
    {
      "title": <string, exact title from career history - do not alter>,
      "company": <string, exact company from career history - do not alter>,
      "dates": <string, exact dates from career history - do not alter, never write "Present" \
if an end date is given>,
      "location": <string>,
      "bullets": [<string>, ... 2-5 bullets, drawn from real achievements, emphasized/reordered \
for this job but not fabricated>
    }, ...
  ],
  "education": [<string>, ...],
  "cover_letter": <string or null - a short, honest cover letter if warranted, or null to skip>,
  "tailoring_notes": <string - brief note on what was emphasized and why, for QA/audit>
}"""


def build_resume(
    provider: ClaudeProvider,
    job: Job,
    fit_analysis: FitAnalysis,
    profile_texts: dict[str, str],
) -> dict:
    profile_context = "\n\n".join(f"--- {name} ---\n{text}" for name, text in profile_texts.items())

    user_prompt = f"""## Candidate's Career Profile (the ONLY source of facts you may use)

{profile_context}

## Target Job

Title: {job.title}
Company: {job.company}
Location: {job.location or "not specified"}
Description:
{job.description[:8000]}

## Fit Analysis (for context on what to emphasize)

Score: {fit_analysis.score} ({fit_analysis.classification})
Strengths to emphasize: {fit_analysis.strengths}
Known gaps (do not paper over): {fit_analysis.gaps}
Suggested resume emphasis: {fit_analysis.resume_emphasis}

Produce the tailored resume JSON described in your instructions."""

    raw_response = provider.complete(SYSTEM_PROMPT, user_prompt, max_tokens=4096)

    try:
        return json.loads(strip_json_fences(raw_response))
    except json.JSONDecodeError:
        logger.error("Resume Builder Agent returned non-JSON for job %s", job.dedup_key)
        raise
