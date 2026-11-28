"""Gradio web app: chat, catch-up planner, DocAudit, wins, Sentinel, Supervisor, Excuse Machine lab."""
import gradio as gr

from .engine import AUTO, AnnalyseOS
from .catchup import format_plan
from .docaudit import audit, format_report
from .excuse_machine import ExcuseMachine
from .sentinel import PERSONAS
from .supervisor import controls_markdown
from .insights import wins_chart
from .modules import DEBATE_STARTER, MODULES
from .profile import APP_NAME, CREDIT, TAGLINE


def build_app(os_: AnnalyseOS):
    em = ExcuseMachine()
    choices = [AUTO] + [m for m in MODULES if m != "Sentinel"]

    with gr.Blocks(title=APP_NAME) as demo:
        gr.Markdown(f"# 🎓 {APP_NAME}\n**{TAGLINE}**\n\n_{CREDIT}_ · backend: `{os_.llm.name}`")

        with gr.Tab("💬 Chat"):
            module = gr.Dropdown(choices, value=AUTO, label="Module")
            try:
                chat = gr.Chatbot(type="messages", height=420)
            except TypeError:
                chat = gr.Chatbot(height=420)
            box = gr.Textbox(placeholder="Ask anything… try 'I missed two weeks, help me catch up'", label="Message")
            with gr.Row():
                save_btn = gr.Button("💾 Save checkpoint")
                resume_btn = gr.Button("⏯️ Resume last session")
                clear_btn = gr.Button("🧹 Clear")
            status = gr.Markdown()
            gr.Examples([["I was in the hospital and fell behind, where do I start?"],
                         ["What certifications fit an AI & Data degree with a cyber minor?"],
                         ["What projects has Annalyse built?"],
                         ["Turn this into an email: finished labs 3-1 and 3-2, need test reopened"],
                         [DEBATE_STARTER.replace("[YOUR TOPIC]", "community college is the smartest path into tech")]],
                        inputs=box)

            def respond(msg, history, mod):
                history = history or []
                reply = os_.chat(msg, history, mod)
                return "", history + [{"role": "user", "content": msg}, {"role": "assistant", "content": reply}]

            def do_save(history, mod):
                if not history:
                    return "Nothing to save yet."
                cid = os_.save(history, mod)
                return f"✅ Checkpoint #{cid} saved. Come back any time and press **Resume**."

            def do_resume():
                cp, briefing = os_.resume()
                if not cp:
                    return [], "No checkpoint yet."
                hist = cp["history"] + [{"role": "assistant", "content": f"**Welcome back.**\n\n{briefing}"}]
                return hist, f"⏯️ Resumed checkpoint #{cp['id']} from {cp['saved_at']}."

            box.submit(respond, [box, chat, module], [box, chat])
            save_btn.click(do_save, [chat, module], status)
            resume_btn.click(do_resume, None, [chat, status])
            clear_btn.click(lambda: ([], ""), None, [chat, status])

        with gr.Tab("🔁 Catch-up planner"):
            gr.Markdown("One item per line: `Course | Item | Status note`. Sorts into **Done / Do now / "
                        "Ask instructor / Closed, learn anyway** and spreads the open work over the days left.")
            items = gr.Textbox(lines=8, label="Your list", value=(
                "IST 1513 SQL | Lab 3-1 queries | submitted for manual grading\n"
                "IST 1513 SQL | Proctored Test 2 | closed, ask to reopen\n"
                "IST 1744 SAS | Lesson 3 Practice | zero, still open\n"
                "IST 2734 Data Viz | Tableau Part 2 | missing\n"
                "CSC 1123 | Access 1B | due, not started\n"
                "IST 2563 ML | Module 2 notebook | regraded to 100\n"
                "CodePath | Unit 9 Activity | locked, no late"))
            days = gr.Slider(1, 14, value=5, step=1, label="Days to plan")
            plan_out = gr.Markdown()
            gr.Button("Build my plan").click(format_plan, [items, days], plan_out)

        with gr.Tab("✅ DocAudit"):
            gr.Markdown("Upload a notebook (.ipynb) or Word file (.docx) before you submit it. From my "
                        "office-notebook-toolkit: checks unrun cells, errors, TODO blanks, unwritten answers, "
                        "author and file name.")
            f = gr.File(label="File to check", file_types=[".ipynb", ".docx"])
            audit_out = gr.Markdown()
            f.change(lambda x: format_report(audit(x if isinstance(x, str) else x.name)) if x else "", f, audit_out)

        with gr.Tab("🏆 Wins"):
            gr.Markdown("Recognition over punishment: log every finished item, even late ones.")
            with gr.Row():
                course = gr.Textbox(label="Course", placeholder="IST 1513 SQL")
                item = gr.Textbox(label="What you finished", placeholder="Lab 3-1 queries")
            add = gr.Button("➕ Log win")
            plot = gr.Plot(value=wins_chart(os_.memory.wins_by_course()))
            table = gr.Dataframe(headers=["When", "Course", "Item"], value=os_.memory.wins())

            def log(c, i):
                if i.strip():
                    os_.memory.log_win(c, i)
                return wins_chart(os_.memory.wins_by_course()), os_.memory.wins(), ""

            add.click(log, [course, item], [plot, table, item])

        with gr.Tab("🛡️ Sentinel"):
            gr.Markdown("Paste a PowerShell command line. It is **only read, never run**. "
                        "Classifier: char 2–5-gram TF-IDF + logistic regression (from llm-powershell-triage).")
            cmd = gr.Textbox(label="Command line", value="Get-Service -Name Spooler")
            persona = gr.Radio(list(PERSONAS), value="SOC Analyst (plain language)",
                               label="Analyst persona (from my security-persona-toolkit)")
            out = gr.Markdown()
            gr.Button("Triage").click(lambda c, p: os_.chat(c, [], "Sentinel", p), [cmd, persona], out)

        with gr.Tab("🧑‍💼 Supervisor"):
            gr.Markdown("Governance from my IST 2911 NemoClaw evaluation, applied to AnnalyseOS itself. "
                        "Every request is logged **without the message text**.\n\n" + controls_markdown())
            report = gr.Markdown()
            audit_table = gr.Dataframe(headers=["When", "Module", "Auto-routed", "Confidence", "Blocked"])
            gr.Button("Generate weekly log").click(
                lambda: (os_.supervisor.weekly_report(os_.memory.wins()), os_.supervisor.recent()),
                None, [report, audit_table])

        with gr.Tab("🧪 Excuse Machine lab"):
            gr.Markdown("Annalyse's n-gram language model from IST 2563 Module 14. Compare it with the real "
                        "model: it writes fluent-sounding text but cannot answer questions or count.")
            temp = gr.Slider(0.2, 3.0, value=1.0, step=0.1, label="Temperature")
            gen = gr.Textbox(label="Generated excuses", lines=5)
            gr.Button("Generate 5").click(lambda t: "\n".join(em.generate(t) for _ in range(5)), temp, gen)

    return demo
