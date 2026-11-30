"""Job Fit Agent: evaluates a job against the candidate's profile via Claude.

Does not make final career decisions — just produces a structured fit
analysis (JSON) for the pipeline to act on per config/scoring.yaml
thresholds.
"""
from __future__ import annotations

import json
import logging

from app.claude_provider import ClaudeProvider
from app.json_utils import strip_json_fences
from app.models import FitAnalysis, Job

logger = logging.getLogger("job_hunt.matching")

SYSTEM_PROMPT = """You are the Job Fit Agent in an automated job-hunt pipeline for a job seeker (the candidate). \
You evaluate a single job posting against his real, verified career profile and produce a \
structured JSON fit analysis. You do not make the final career decision - a downstream \
process applies score thresholds.

Rules:
- Evaluate transferable experience, not just keyword overlap. Do not reject a role merely \
because an exact title or keyword is absent from his history.
- Consider whether the candidate could realistically obtain an interview for this specific role, \
given his actual background.
- Identify both strengths AND gaps honestly. Never paper over a real gap - if the profile's \
gaps.md section lists something as missing, treat it as missing.
- Be conservative when evidence is weak - prefer a lower score with a clear reason over an \
optimistic guess.
- Never invent, assume, or infer facts about the candidate's career beyond what's in the profile \
text you're given. If the profile doesn't say it, he doesn't have it.

Respond with ONLY a JSON object (no markdown fences, no prose outside the JSON) with these \
exact keys:
{
  "score": <integer 0-100>,
  "confidence": "HIGH" | "MEDIUM" | "LOW",
  "strengths": [<string>, ...],
  "gaps": [<string>, ...],
  "risks": [<string>, ...],
  "interview_story": <string, one paragraph: the narrative the candidate could tell in an interview \
for this role, grounded in real facts>,
  "resume_emphasis": [<string>, ... which real achievements/angles to emphasize for this job>],
  "recommendation": <string, one or two sentences>
}"""


def build_profile_context(profile_texts: dict[str, str]) -> str:
    parts = []
    for name, text in profile_texts.items():
        parts.append(f"--- {name} ---\n{text}")
    return "\n\n".join(parts)


def evaluate_job(
    provider: ClaudeProvider,
    job: Job,
    profile_texts: dict[str, str],
    thresholds: dict[str, int],
) -> FitAnalysis:
    profile_context = build_profile_context(profile_texts)
    user_prompt = f"""## Candidate's Career Profile

{profile_context}

## Job Posting to Evaluate

Title: {job.title}
Company: {job.company}
Location: {job.location or "not specified"}
Employment type: {job.employment_type or "not specified"}
Source: {job.source} ({job.source_url})

Description:
{job.description[:8000]}

Evaluate this job against the profile above and respond with the JSON object described in \
your instructions."""

    raw_response = provider.complete(SYSTEM_PROMPT, user_prompt, max_tokens=2048)

    try:
        parsed = json.loads(strip_json_fences(raw_response))
    except json.JSONDecodeError:
        logger.error("Job Fit Agent returned non-JSON for job %s: %s", job.dedup_key, raw_response[:500])
        parsed = {
            "score": 0,
            "confidence": "LOW",
            "strengths": [],
            "gaps": ["Fit analysis failed: model did not return valid JSON"],
            "risks": ["automated evaluation failed for this job"],
            "interview_story": "",
            "resume_emphasis": [],
            "recommendation": "Manual review required - automated fit analysis failed.",
        }

    score = int(parsed.get("score", 0))
    classification = FitAnalysis.classify(score, thresholds)

    return FitAnalysis(
        job_dedup_key=job.dedup_key,
        score=score,
        confidence=parsed.get("confidence", "LOW"),
        classification=classification,
        strengths=parsed.get("strengths", []),
        gaps=parsed.get("gaps", []),
        risks=parsed.get("risks", []),
        interview_story=parsed.get("interview_story", ""),
        resume_emphasis=parsed.get("resume_emphasis", []),
        recommendation=parsed.get("recommendation", ""),
    )
