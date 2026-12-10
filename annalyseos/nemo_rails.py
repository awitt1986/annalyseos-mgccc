"""Guard backends: the built-in Privacy Guard, or the same checks run as NVIDIA NeMo Guardrails rails.

Why both? NeMo Guardrails is NVIDIA's open-source framework for programmable rails around LLM apps.
Running AnnalyseOS's checks as NeMo input and output rails means the app follows the industry-standard
rail pattern, and more rails (topic control, fact checking, jailbreak models) can be added later in
config, without touching the engine. The built-in backend stays as the default and as the fallback,
so the app, the tests and offline mode work even when `nemoguardrails` is not installed.

    guard = make_guard("auto")      # NeMo if installed, otherwise built-in
    guard.check_input("my ssn is 123-45-6789")  -> GuardResult(blocked=True, category="pii", ...)
"""
from pathlib import Path

from .guard import ALLOWED, GuardResult, inspect, inspect_output

RAILS_DIR = Path(__file__).parent / "rails"


def nemo_available() -> bool:
    try:
        import nemoguardrails  # noqa: F401
        return True
    except ImportError:
        return False


class BuiltinGuard:
    name = "builtin"

    def check_input(self, text: str) -> GuardResult:
        return inspect(text)

    def check_output(self, text: str) -> GuardResult:
        return inspect_output(text)


class NemoGuard:
    """Runs the AnnalyseOS checks as NeMo Guardrails input/output rails (no LLM call needed)."""
    name = "nemo"

    def __init__(self, rails_dir: Path = RAILS_DIR):
        import logging
        from nemoguardrails import RailsConfig
        try:  # NeMo Guardrails 0.25+
            from nemoguardrails import Guardrails as Rails
        except ImportError:  # older releases
            from nemoguardrails import LLMRails as Rails
        logging.getLogger("nemoguardrails").setLevel(logging.ERROR)
        self._last = {}
        self.rails = Rails(RailsConfig.from_path(str(rails_dir)))
        self.rails.register_action(self._input_action, "annalyseos_guard_input")
        self.rails.register_action(self._output_action, "annalyseos_guard_output")

    # actions return the category (truthy) to block, or "" to allow
    def _input_action(self, text=None):
        self._last["input"] = inspect(text or "")
        return self._last["input"].category

    def _output_action(self, text=None):
        self._last["output"] = inspect_output(text or "")
        return self._last["output"].category

    def _run(self, role, text, key):
        from nemoguardrails.rails.llm.options import RailStatus
        self._last.pop(key, None)
        result = self.rails.check([{"role": role, "content": text or ""}])
        if result.status == RailStatus.BLOCKED:
            return self._last.get(key) or GuardResult(True, "rail", "content blocked by a rail", result.rail or "nemo")
        return ALLOWED

    def check_input(self, text: str) -> GuardResult:
        return self._run("user", text, "input")

    def check_output(self, text: str) -> GuardResult:
        return self._run("assistant", text, "output")


def make_guard(backend: str = "auto"):
    """'builtin', 'nemo', or 'auto' (NeMo when installed, otherwise built-in)."""
    if backend == "builtin":
        return BuiltinGuard()
    if backend == "nemo":
        return NemoGuard()
    if backend == "auto":
        if nemo_available():
            try:
                return NemoGuard()
            except Exception:  # a broken NeMo install must never take the guard down
                return BuiltinGuard()
        return BuiltinGuard()
    raise ValueError(f"unknown guard backend: {backend!r}")
