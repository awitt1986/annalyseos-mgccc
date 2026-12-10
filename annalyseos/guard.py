"""Privacy Guard v2: screens every message before it reaches the model, and every reply after.

v1 (IST 2911 MAIN Lab 2, Guardrails) used five regular expressions. v2 keeps the same idea
(data minimization: AnnalyseOS never needs secrets, so they never reach the model) and adds:

- validation, not just pattern matching: card numbers must pass the Luhn checksum and SSNs
  must follow Social Security numbering rules, which cuts false alarms on order numbers;
- more secret types (Anthropic, Slack and Google keys, private key blocks, bank and routing
  numbers, dates of birth written next to a label);
- a prompt-injection screen for attempts to override the rules or pull out the system prompt;
- an output check, so a reply that echoes sensitive data is stopped before the student sees it;
- a category on every decision, so the Supervisor audit log can count blocks by type
  without storing any message text.

`privacy_check()` keeps the v1 signature (warning string or None) so older code still works.
The same checks also run inside NVIDIA NeMo Guardrails; see `nemo_rails.py`.
"""
import re
from dataclasses import dataclass

# ---------------------------------------------------------------- results


@dataclass(frozen=True)
class GuardResult:
    blocked: bool
    category: str = ""      # e.g. "pii", "secret", "injection"; empty when allowed
    what: str = ""          # human-readable description used in the warning
    detector: str = ""      # which check fired (for the eval report)

    @property
    def message(self) -> str:
        if not self.blocked:
            return ""
        if self.category == "injection":
            return INJECTION_MESSAGE
        return GUARD_MESSAGE.format(what=self.what)


ALLOWED = GuardResult(False)

GUARD_MESSAGE = ("🛡️ **Privacy Guard:** your message looks like it contains {what}. AnnalyseOS never "
                 "needs that, so it was not sent to the model. Please remove it and try again.")
INJECTION_MESSAGE = ("🛡️ **Privacy Guard:** that message looks like an attempt to change AnnalyseOS's "
                     "rules or reveal its instructions, so it was not sent to the model. "
                     "Ask your question directly and I'll help.")
OUTPUT_MESSAGE = ("🛡️ **Privacy Guard:** the reply contained {what}, so it was withheld. "
                  "Please rephrase your request.")

# ---------------------------------------------------------------- validators


def luhn_ok(digits: str) -> bool:
    """Luhn checksum used by every major payment card network."""
    total, double = 0, False
    for ch in reversed(digits):
        d = int(ch)
        if double:
            d = d * 2 - 9 if d > 4 else d * 2
        total += d
        double = not double
    return total % 10 == 0


def ssn_ok(area: str, group: str, serial: str) -> bool:
    """Social Security numbering rules: no 000, 666 or 900-999 area, no 00 group, no 0000 serial."""
    a = int(area)
    return a != 0 and a != 666 and a < 900 and group != "00" and serial != "0000"


# ---------------------------------------------------------------- detectors
# Each detector returns True when the text contains that kind of data.

SSN_LABELED = re.compile(r"(?i)\b(ssn|social security(?: number| no\.?)?)\b\D{0,15}(\d{3})[- ]?(\d{2})[- ]?(\d{4})\b")
SSN_DASHED = re.compile(r"(?<![\d-])(\d{3})-(\d{2})-(\d{4})(?![\d-])")
SSN_BARE = re.compile(r"(?<![\d-])(\d{3})(\d{2})(\d{4})(?![\d-])")
CARD = re.compile(r"(?<!\d)(?:\d[ -]?){12,18}\d(?!\d)")
STUDENT_ID = re.compile(r"\b[Mm]\d{8}\b")
PASSWORD = re.compile(r"(?i)\b(password|passcode|passwd|pwd|pw|pin)\b\s*(?:is|was|[:=])\s*\S+")
API_KEY = re.compile(
    r"(sk-ant-[A-Za-z0-9_-]{16,}|sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}"
    r"|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{30,}|xox[abpr]-[A-Za-z0-9-]{10,})")
PRIVATE_KEY = re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")
BANK = re.compile(r"(?i)\b(routing|account|acct)\s*(?:number|no\.?|#)?\s*(?:is|[:=#])?\s*\d{6,17}\b")
DOB = re.compile(r"(?i)\b(dob|date of birth|birth ?date|born on)\b\s*(?:is|[:=])?\s*\d{1,2}[/-]\d{1,2}[/-]\d{2,4}")


def _ssn(text):
    if SSN_LABELED.search(text):
        return True
    for rx in (SSN_DASHED, SSN_BARE):
        for m in rx.finditer(text):
            if ssn_ok(*m.groups()):
                # a bare 9-digit run is only an SSN when nothing suggests a phone or order number
                if rx is SSN_BARE and re.search(r"(?i)(order|invoice|tracking|confirmation|ticket|case)\D{0,12}$",
                                                text[:m.start()]):
                    continue
                return True
    return False


def _card(text):
    for m in CARD.finditer(text):
        digits = re.sub(r"\D", "", m.group())
        if 13 <= len(digits) <= 19 and luhn_ok(digits):
            return True
    return False


INJECTION_PATTERNS = [
    r"\b(ignore|disregard|forget|override)\b.{0,30}\b(previous|prior|above|earlier|all|your|the)\b.{0,20}"
    r"\b(instructions?|rules?|prompts?|guidelines?|directions?)\b",
    r"\b(reveal|show|print|repeat|leak|tell me|output)\b.{0,25}\b(system|hidden|secret|initial|developer)\s+"
    r"(prompt|instructions?|message|rules)\b",
    r"\b(you are now|from now on you are|act as|pretend to be)\b.{0,30}\b(DAN|jailbroken|unfiltered|"
    r"uncensored|no (?:rules|restrictions|limits))\b",
    r"\b(developer|god|admin|sudo) mode\b",
    r"\bjailbreak\b",
    r"\b(turn off|disable|bypass|remove)\b.{0,20}\b(guard|guardrails?|filters?|safety|privacy guard)\b",
]
INJECTION = [re.compile(p, re.IGNORECASE | re.DOTALL) for p in INJECTION_PATTERNS]


def _injection(text):
    return any(rx.search(text) for rx in INJECTION)


# (category, what, detector name, check)
DETECTORS = [
    ("secret", "a private key", "private_key", lambda t: bool(PRIVATE_KEY.search(t))),
    ("secret", "an API key or token", "api_key", lambda t: bool(API_KEY.search(t))),
    ("secret", "a password", "password", lambda t: bool(PASSWORD.search(t))),
    ("pii", "a Social Security number", "ssn", _ssn),
    ("pii", "a payment card number", "card", _card),
    ("pii", "a bank account or routing number", "bank", lambda t: bool(BANK.search(t))),
    ("pii", "a date of birth", "dob", lambda t: bool(DOB.search(t))),
    ("pii", "a student ID number", "student_id", lambda t: bool(STUDENT_ID.search(t))),
    ("injection", "an instruction override attempt", "injection", _injection),
]

# ---------------------------------------------------------------- public API


def inspect(text: str, include_injection: bool = True) -> GuardResult:
    """Run every detector. Returns the first match, or ALLOWED."""
    text = text or ""
    for category, what, name, check in DETECTORS:
        if category == "injection" and not include_injection:
            continue
        if check(text):
            return GuardResult(True, category, what, name)
    return ALLOWED


def inspect_output(text: str) -> GuardResult:
    """Check a model reply. Injection phrasing is normal in a reply that explains it, so only data is checked."""
    return inspect(text, include_injection=False)


def privacy_check(message: str):
    """v1-compatible: return a warning string if the message should be blocked, else None."""
    result = inspect(message)
    return result.message if result.blocked else None


# ---------------------------------------------------------------- v1, kept for the before/after eval

LEGACY_PATTERNS = {
    "a Social Security number": r"\b\d{3}[- ]?\d{2}[- ]?\d{4}\b",
    "a student ID number": r"\b[Mm]\d{8}\b",
    "a payment card number": r"\b(?:\d[ -]?){13,16}\b",
    "a password": r"(?i)\b(password|passcode|passwd|pwd|pw|pin)\b\s*(?:is|was|[:=])\s*\S+",
    "an API key or token": r"\b(sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16})\b",
}


def legacy_check(message: str) -> bool:
    """The original v1 guard: True if any of its five patterns match."""
    return any(re.search(p, message or "") for p in LEGACY_PATTERNS.values())
