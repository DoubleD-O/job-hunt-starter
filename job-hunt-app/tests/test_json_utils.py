from app.json_utils import strip_json_fences


def test_plain_json_passes_through_unchanged():
    assert strip_json_fences('{"a": 1}') == '{"a": 1}'


def test_strips_json_language_fence():
    # Observed for real from CLAUDE_PROVIDER=claude_code (2026-09-15) despite
    # the system prompt explicitly asking for no markdown fences.
    text = '```json\n{"a": 1}\n```'
    assert strip_json_fences(text) == '{"a": 1}'


def test_strips_bare_fence():
    text = '```\n{"a": 1}\n```'
    assert strip_json_fences(text) == '{"a": 1}'


def test_strips_surrounding_whitespace_before_checking_fence():
    text = '  \n```json\n{"a": 1}\n```\n  '
    assert strip_json_fences(text) == '{"a": 1}'


def test_multiline_json_inside_fence():
    text = '```json\n{\n  "a": 1,\n  "b": [1, 2]\n}\n```'
    assert strip_json_fences(text) == '{\n  "a": 1,\n  "b": [1, 2]\n}'


def test_strips_leading_prose_before_fence():
    # Observed for real from CLAUDE_PROVIDER=claude_code (2026-09-16): a
    # response with commentary before the fenced JSON block, which broke
    # the old anchored (^...$) match entirely.
    text = 'Here is the analysis:\n```json\n{"a": 1}\n```'
    assert strip_json_fences(text) == '{"a": 1}'


def test_strips_trailing_prose_after_fence():
    text = '```json\n{"a": 1}\n```\nLet me know if you need anything else.'
    assert strip_json_fences(text) == '{"a": 1}'


def test_handles_unclosed_fence():
    # Observed for real (2026-09-16): a response whose fence opened but was
    # never closed - strip the opening marker rather than leaving the
    # backticks in place for json.loads to choke on.
    text = '```json\n{"a": 1, "b": ['
    assert strip_json_fences(text) == '{"a": 1, "b": ['
