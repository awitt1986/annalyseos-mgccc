"""Command line: python -m annalyseos [--offline] [--model llama3.2:3b] [--guard builtin|nemo|auto] [--share] [--cli]"""
import argparse

from .engine import AUTO, AnnalyseOS
from .llm import OfflineLLM


def main():
    p = argparse.ArgumentParser(prog="annalyseos")
    p.add_argument("--offline", action="store_true", help="run without Ollama (demo replies)")
    p.add_argument("--model", default="llama3.2:3b")
    p.add_argument("--db", default="annalyseos.db")
    p.add_argument("--share", action="store_true", help="public Gradio link")
    p.add_argument("--cli", action="store_true", help="terminal chat instead of web app")
    p.add_argument("--guard", default="builtin", choices=["builtin", "nemo", "auto"],
                   help="privacy guard backend: built-in checks, or the same checks as NVIDIA NeMo Guardrails rails")
    a = p.parse_args()

    if a.offline:
        llm = OfflineLLM()
    else:
        from .llm import OllamaLLM
        llm = OllamaLLM(a.model)
    os_ = AnnalyseOS(llm, a.db, guard_backend=a.guard)

    if a.cli:
        history = []
        print("AnnalyseOS (type 'quit' to exit, 'save' to checkpoint, 'resume' to continue)")
        while (msg := input("\nyou> ").strip()).lower() != "quit":
            if msg == "save":
                print("saved checkpoint", os_.save(history, AUTO)); continue
            if msg == "resume":
                cp, brief = os_.resume(); print(brief or "no checkpoint"); history = cp["history"] if cp else []; continue
            reply = os_.chat(msg, history)
            history += [{"role": "user", "content": msg}, {"role": "assistant", "content": reply}]
            print("\naos>", reply)
    else:
        from .app import build_app
        build_app(os_).launch(share=a.share)


if __name__ == "__main__":
    main()
