"""Shared helper for parsing JSON out of a Claude completion.

Every agent prompt in this system asks for "ONLY a JSON object, no markdown
fences" - but that's not 100% reliable in practice (observed directly:
CLAUDE_PROVIDER=claude_code wrapped a real response in ```json ... ```
despite the instruction). Strip common wrapping defensively rather than
trusting the model's compliance.

Two further real failures (from live runs) showed the
original anchored full-string match was too strict:
- Stray prose outside the fence (e.g. a leading "Here's the analysis:" or
  a trailing sign-off) made the `^...$` anchors fail to match at all, so
  the whole string - backticks included - fell through to json.loads()
  unstripped.
- A response that never got a closing ``` (fence opened, no matching
  close) also failed the anchored match the same way.
Use a search for the fenced block (not an anchored match) so surrounding
prose doesn't break extraction, and fall back to stripping just the
opening marker when there's no closing fence.
"""
from __future__ import annotations

import re

_FENCE_BLOCK_PATTERN = re.compile(r"```(?:json)?\s*\n?(.*?)\n?```", re.DOTALL)
_OPEN_FENCE_PATTERN = re.compile(r"```(?:json)?\s*\n?", re.DOTALL)


def strip_json_fences(text: str) -> str:
    text = text.strip()
    block_match = _FENCE_BLOCK_PATTERN.search(text)
    if block_match:
        return block_match.group(1).strip()
    open_match = _OPEN_FENCE_PATTERN.match(text)
    if open_match:
        return text[open_match.end():].strip()
    return text
