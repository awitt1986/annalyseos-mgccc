"""The AnnalyseOS engine: one pipeline that combines every component.

message
  -> Privacy Guard (MAIN Lab 2)
  -> Smart Router (ML Module 13) when module = Auto
  -> Keystone retrieval (Module 14 RAG demo + MAIN LLM Wiki) / Sentinel classifier (PowerShell triage)
  -> local model through LangChain (MAIN Lab 1) or the offline demo backend
  -> SQLite memory for checkpoints, resume briefings and the wins log (IST 1513)
"""
from .guard import privacy_check
from .memory import Memory, normalize
from .modules import MODULES, system_prompt
from .profile import KNOWLEDGE
from .retrieval import Retriever
from .router import route, train_router
from .sentinel import Sentinel

AUTO = "Auto (smart routing)"
RESUME_PROMPT = ("We are resuming after a break. In 3 short bullets: recap where we left off, name one "
                 "thing already accomplished, and give the single next step.")


class AnnalyseOS:
    def __init__(self, llm, db_path="annalyseos.db"):
        self.llm = llm
        self.router = train_router()
        self.retriever = Retriever()
        self.sentinel = Sentinel()
        self.memory = Memory(db_path)

    def _system(self, module, message):
        system = system_prompt(module, KNOWLEDGE)
        if module == "Keystone":
            hits = self.retriever.search(message)
            facts = "\n".join(f"- {c}" for c, _ in hits) if hits else "(no matching facts)"
            system += f"\n\nRETRIEVED FACTS:\n{facts}"
        return system

    def chat(self, message, history=None, module=AUTO):
        history = normalize(history)
        blocked = privacy_check(message)
        if blocked:
            return blocked
        prefix = ""
        if module == AUTO or module not in MODULES:
            module, conf = route(self.router, message)
            prefix = f"*[Routed to {MODULES[module]['emoji']} {module} · confidence {conf:.0%}]*\n\n"
        if module == "Sentinel":
            verdict = self.sentinel.triage(message)
            prefix += (f"**Classifier verdict:** {verdict['label']} "
                       f"(suspicious score {verdict['score']:.2f})\n\n")
            message = f"Command line: {message}\nVerdict: {verdict}"
        return prefix + self.llm.complete(self._system(module, message), history, message)

    # ---- continuity ----
    def save(self, history, module, note=""):
        return self.memory.save_checkpoint(history, module, note)

    def resume(self):
        cp = self.memory.latest_checkpoint()
        if not cp:
            return None, None
        module = cp["module"] if cp["module"] in MODULES else "Continuum"
        briefing = self.llm.complete(self._system(module, RESUME_PROMPT), cp["history"], RESUME_PROMPT)
        return cp, briefing
