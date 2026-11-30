"""Privacy Guard: blocks sensitive data before it reaches any model.

Inspired by IST 2911 MAIN Lab 2 (Guardrails) and the data-minimization ideas from
the Cybersecurity minor.
"""
import re

SENSITIVE_PATTERNS = {
    "a Social Security number": r"\b\d{3}[- ]?\d{2}[- ]?\d{4}\b",
    "a student ID number": r"\b[Mm]\d{8}\b",
    "a payment card number": r"\b(?:\d[ -]?){13,16}\b",
    "a password": r"(?i)\b(password|passcode|passwd|pwd|pw|pin)\b\s*(?:is|was|[:=])\s*\S+",
    "an API key or token": r"\b(sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16})\b",
}

GUARD_MESSAGE = ("🛡️ **Privacy Guard:** your message looks like it contains {what}. AnnalyseOS never "
                 "needs that, so it was not sent to the model. Please remove it and try again.")


def privacy_check(message: str):
    """Return a warning string if the message contains sensitive data, else None."""
    for what, pattern in SENSITIVE_PATTERNS.items():
        if re.search(pattern, message or ""):
            return GUARD_MESSAGE.format(what=what)
    return None
