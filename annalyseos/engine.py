"""The AnnalyseOS engine: one pipeline that combines every component.

message
  -> Privacy Guard v2 input rail (MAIN Lab 2), built-in or as NVIDIA NeMo Guardrails
  -> Smart Router (ML Module 13) when module = Auto
  -> Keystone retrieval (Module 14 RAG demo + MAIN LLM Wiki) / Sentinel classifier (PowerShell triage)
  -> local model through LangChain (MAIN Lab 1) or the offline demo backend
  -> SQLite memory for checkpoints, resume briefings and the wins log (IST 1513)
  -> Privacy Guard v2 output rail: a reply that leaks sensitive data is withheld
  -> Supervisor audit log (IST 2911 governance), with the guard category for every block
"""
from .guard import OUTPUT_MESSAGE
from .memory import Memory, normalize
from .modules import MODULES, system_prompt
from .nemo_rails import make_guard
from .profile import KNOWLEDGE
from .retrieval import Retriever
from .router import route, train_router
from .sentinel import PERSONAS, Sentinel
from .supervisor import Supervisor

AUTO = "Auto (smart routing)"
RESUME_PROMPT = ("We are resuming after a break. In 3 short bullets: recap where we left off, name one "
                 "thing already accomplished, and give the single next step.")


class AnnalyseOS:
    def __init__(self, llm, db_path="annalyseos.db", guard_backend="builtin"):
        self.llm = llm
        self.guard = make_guard(guard_backend)
        self.router = train_router()
        self.retriever = Retriever()
        self.sentinel = Sentinel()
        self.memory = Memory(db_path)
        self.supervisor = Supervisor(self.memory.conn)

    def _system(self, module, message):
        system = system_prompt(module, KNOWLEDGE)
        if module == "Keystone":
            hits = self.retriever.search(message)
            facts = "\n".join(f"- {c}" for c, _ in hits) if hits else "(no matching facts)"
            system += f"\n\nRETRIEVED FACTS:\n{facts}"
        return system

    def chat(self, message, history=None, module=AUTO, persona="SOC Analyst (plain language)"):
        history = normalize(history)
        verdict = self.guard.check_input(message)
        if verdict.blocked:
            self.supervisor.record(module, blocked=True, chars=len(message), category=verdict.category)
            return verdict.message
        prefix, routed, conf = "", False, None
        if module == AUTO or module not in MODULES:
            module, conf = route(self.router, message)
            routed = True
            prefix = f"*[Routed to {MODULES[module]['emoji']} {module} · confidence {conf:.0%}]*\n\n"
        system = self._system(module, message)
        if module == "Sentinel":
            verdict = self.sentinel.triage(message)
            prefix += (f"**Classifier verdict:** {verdict['label']} "
                       f"(suspicious score {verdict['score']:.2f}) · persona: {persona}\n\n")
            system += "\n\nANALYST PERSONA: " + PERSONAS.get(persona, "")
            message = f"Command line: {message}\nVerdict: {verdict}"
        reply = self.llm.complete(system, history, message)
        leak = self.guard.check_output(reply)
        if leak.blocked:
            self.supervisor.record(module, routed=routed, confidence=conf, chars=len(message),
                                   blocked=True, category="output-" + leak.category)
            return prefix + OUTPUT_MESSAGE.format(what=leak.what)
        self.supervisor.record(module, routed=routed, confidence=conf, chars=len(message))
        return prefix + reply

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
