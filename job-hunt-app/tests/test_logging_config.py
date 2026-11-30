import logging

from app.logging_config import RedactSecretsFilter


def _filtered_message(msg: str) -> str:
    record = logging.LogRecord("test", logging.INFO, __file__, 0, msg, (), None)
    RedactSecretsFilter().filter(record)
    return record.getMessage()


def test_plain_mention_of_secret_name_is_not_redacted():
    # A diagnostic message naming a missing variable must stay readable -
    # this is exactly the bug that broke the CLI once (see runner.py's
    # "ANTHROPIC_API_KEY is not set" message).
    msg = "ANTHROPIC_API_KEY is not set (required for job matching)"
    assert _filtered_message(msg) == msg


def test_name_equals_value_is_redacted():
    assert _filtered_message("ANTHROPIC_API_KEY=sk-ant-abc123def456") == \
        "[redacted: message appeared to contain a secret value]"


def test_name_colon_value_is_redacted():
    assert _filtered_message("GITHUB_SSH_KEY: -----BEGIN OPENSSH PRIVATE KEY-----") == \
        "[redacted: message appeared to contain a secret value]"


def test_short_trailing_word_is_not_redacted():
    # Guards against being so aggressive it flags "TOKEN is" type sentences.
    msg = "the TOKEN is missing"
    assert _filtered_message(msg) == msg
