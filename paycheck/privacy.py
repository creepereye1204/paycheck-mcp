"""Mask identifier-like digit sequences in user-supplied text."""
import re

# Account layouts vary by bank. Match a broad range of grouped and ungrouped
# numbers, including Unicode digits and common separator variants.
_IDENTIFIER = re.compile(
    r"(?<!\d)(?:[\d][\d\s\u200b\-‐‑–—·.]*[\d])(?!\d)"
)


def mask_text(value):
    def redact(match):
        token = match.group()
        digits = sum(char.isdecimal() for char in token)
        return "[민감정보 삭제]" if digits >= 8 else token

    return _IDENTIFIER.sub(redact, value)


def mask_input(value):
    if isinstance(value, str):
        return mask_text(value)
    if isinstance(value, list):
        return [mask_input(item) for item in value]
    if isinstance(value, dict):
        # Keys are validated against closed models and never echoed. Keep
        # structural date fields intact for the date validator.
        return {
            key: item if key in ("start_date", "end_date", "week_start", "start", "end", "claim_expires_on")
            and isinstance(item, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", item)
            else mask_input(item)
            for key, item in value.items()
        }
    return value
