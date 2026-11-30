import json

from app.claude_provider import ClaudeProvider
from app.matching.claude_matcher import evaluate_job
from app.resume.qa import check_resume
from tests.fixtures import EXCELLENT_MATCH, POOR_MATCH

THRESHOLDS = {"priority": 90, "apply": 80, "consider": 70, "stretch": 60}


class FakeProvider(ClaudeProvider):
    """Deterministic stand-in for the Claude API in tests - no network
    calls, no API key required."""

    def __init__(self, response: str):
        self.response = response
        self.last_system_prompt = None
        self.last_user_prompt = None

    def complete(self, system_prompt: str, user_prompt: str, max_tokens: int = 4096) -> str:
        self.last_system_prompt = system_prompt
        self.last_user_prompt = user_prompt
        return self.response


def test_evaluate_job_parses_valid_json():
    response = json.dumps({
        "score": 92,
        "confidence": "HIGH",
        "strengths": ["direct APAC finance director experience"],
        "gaps": [],
        "risks": [],
        "interview_story": "The candidate can speak to their APAC FP&A leadership...",
        "resume_emphasis": ["APAC scope", "post-acquisition integration"],
        "recommendation": "Strong match, apply.",
    })
    provider = FakeProvider(response)
    analysis = evaluate_job(provider, EXCELLENT_MATCH, {"profile": "..."}, THRESHOLDS)

    assert analysis.score == 92
    assert analysis.classification == "PRIORITY"
    assert analysis.confidence == "HIGH"
    assert "APAC scope" in analysis.resume_emphasis


def test_evaluate_job_fails_closed_on_bad_json():
    provider = FakeProvider("this is not json")
    analysis = evaluate_job(provider, POOR_MATCH, {"profile": "..."}, THRESHOLDS)

    assert analysis.score == 0
    assert analysis.classification == "IGNORE"
    assert "failed" in analysis.gaps[0].lower()


def test_check_resume_passes_when_agent_says_pass():
    provider = FakeProvider(json.dumps({"passed": True, "issues": []}))
    result = check_resume(provider, {"summary": "fine"}, {"profile": "..."})
    assert result.passed is True
    assert result.issues == []


def test_check_resume_fails_when_agent_flags_fabrication():
    provider = FakeProvider(json.dumps({
        "passed": False,
        "issues": ["Claims 'Head of Global Finance' but profile says 'Finance Director'"],
    }))
    result = check_resume(provider, {"summary": "fabricated"}, {"profile": "..."})
    assert result.passed is False
    assert len(result.issues) == 1


def test_check_resume_fails_closed_on_bad_json():
    provider = FakeProvider("not valid json at all")
    result = check_resume(provider, {"summary": "x"}, {"profile": "..."})
    # Per spec: a resume must pass QA to be approved - if the QA agent
    # itself breaks, that must not silently default to "approved".
    assert result.passed is False
    assert result.issues
