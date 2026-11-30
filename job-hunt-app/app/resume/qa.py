"""Resume QA Agent: every generated resume must pass this before being
considered approved. Cross-checks the generated resume content against the
source profile facts for fabrication."""
from __future__ import annotations

import json
import logging

from app.claude_provider import ClaudeProvider
from app.json_utils import strip_json_fences
from app.models import QAResult

logger = logging.getLogger("job_hunt.resume.qa")

SYSTEM_PROMPT = """You are the Resume QA Agent in an automated job-hunt pipeline for a job seeker (the candidate). \
You are given his real, verified career profile and a resume that was generated from it. Your \
job is to catch any fabrication before this resume is ever shown to a human or sent anywhere.

Check specifically for:
- Employer names not in the profile
- Job titles that don't match the profile exactly
- Employment dates that don't match the profile exactly (including "Present" used where the \
profile gives a fixed end date)
- Locations that don't match
- Education/qualifications not in the profile
- Metrics, revenue figures, or team sizes not in the profile (or ones that appear inflated \
beyond what the profile states)
- Scope claims broader than the profile supports
- Technologies/tools claimed that aren't in the profile's evidenced skills list
- Claims of ownership or leadership beyond what the profile supports

Be strict. When in doubt, flag it - a false negative (missing a fabrication) is much worse than \
a false positive (flagging something that turns out to be fine).

Respond with ONLY a JSON object (no markdown fences, no prose outside the JSON):
{
  "passed": <true or false>,
  "issues": [<string>, ... one entry per problem found, empty list if passed>]
}"""


def check_resume(
    provider: ClaudeProvider,
    resume_content: dict,
    profile_texts: dict[str, str],
) -> QAResult:
    profile_context = "\n\n".join(f"--- {name} ---\n{text}" for name, text in profile_texts.items())
    user_prompt = f"""## Candidate's Career Profile (ground truth)

{profile_context}

## Generated Resume to Check

{json.dumps(resume_content, indent=2)}

Check this resume against the profile per your instructions and respond with the JSON object \
described."""

    raw_response = provider.complete(SYSTEM_PROMPT, user_prompt, max_tokens=1536)

    try:
        parsed = json.loads(strip_json_fences(raw_response))
    except json.JSONDecodeError:
        logger.error("Resume QA Agent returned non-JSON - failing closed (treating as QA failure)")
        return QAResult(passed=False, issues=["QA agent did not return valid JSON - failing closed"])

    return QAResult(passed=bool(parsed.get("passed", False)), issues=parsed.get("issues", []))
