"""Model backends.

- OllamaLLM: a local open model through LangChain (the IST 2911 MAIN Lab 1 stack).
- OfflineLLM: a small rule-based stand-in so the app, tests and demos run without a GPU.
  Its replies are clearly labeled as offline demo output.
"""
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage


def to_langchain(system: str, history, message: str):
    msgs = [SystemMessage(content=system)]
    for turn in history[-12:]:
        cls = HumanMessage if turn["role"] == "user" else AIMessage
        msgs.append(cls(content=turn["content"]))
    msgs.append(HumanMessage(content=message))
    return msgs


class OllamaLLM:
    name = "ollama"

    def __init__(self, model="llama3.2:3b", temperature=0.6):
        from langchain_ollama import ChatOllama
        self.model = model
        self.client = ChatOllama(model=model, temperature=temperature)

    def complete(self, system, history, message):
        return self.client.invoke(to_langchain(system, history, message)).content


class OfflineLLM:
    """Deterministic demo replies built from the module and retrieved facts."""
    name = "offline"

    def complete(self, system, history, message):
        tag = "_(offline demo mode: run with Ollama for full AI replies)_\n\n"
        if "CONTINUUM" in system:
            return tag + ("First, you already came back, and that counts. Let's sort your work into "
                          "**do now**, **ask instructor**, and **closed, learn anyway**. List what's "
                          "overdue and what's coming up, and I'll make a day-by-day plan.")
        if "WAYPOINT" in system:
            return tag + ("Map it as course → skill → career: SQL and SAS build data skills, ML builds AI "
                          "skills, and the Cybersecurity minor plus certifications open security roles. "
                          "Confirm requirements with your MGCCC advisor and the catalog.")
        if "KEYSTONE" in system:
            facts = [ln[2:] for ln in system.split("RETRIEVED FACTS:\n")[-1].splitlines() if ln.startswith("- ")]
            if "RETRIEVED FACTS" in system and facts:
                return tag + "Here's what I found:\n" + "\n".join(f"- {f}" for f in facts)
            return tag + "I don't have that information in my knowledge base."
        if "RELAY" in system:
            return tag + (f"Hello,\n\nHere's an update: {message.strip()}\n\nCould you let me know the "
                          "best next step? Thank you for your help.\n\nBest regards")
        if "THREADLINE" in system:
            return tag + ("I disagree. Your position overlooks the strongest counterexample: what happens "
                          "to the people it doesn't work for? Give me evidence, not just a preference.")
        if "SENTINEL" in system:
            return tag + ("The classifier's verdict is above. An analyst should check the parent process, "
                          "the user account and whether the command matches known admin activity.")
        return tag + "Tell me more about what you need."
