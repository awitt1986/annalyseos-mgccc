# 🎓 AnnalyseOS

**Continuity for MGCCC students: pick up where you left off.**

AnnalyseOS is a local, private AI assistant that helps a community-college student catch up after time away, plan a pathway, write clear handoffs, practice arguments, and triage security alerts. It **combines components from my own coursework and builds** into one working system.

> Built by **Annalyse Crane** (AI & Data Technology AAS, Cybersecurity minor, Mississippi Gulf Coast Community College) with **Claude (Anthropic)** as AI build partner. The vision, requirements, course projects and testing direction are mine; Claude helped write and debug the code.

---

## Why

Students who miss time to illness, work or family usually aren't short on ability. They lose **context**: where they left off, what still counts, who to ask. AnnalyseOS is built around four principles:

1. **Continuity:** save a checkpoint, come back days later, get a "welcome back" briefing.
2. **Recognition over punishment:** a wins log and chart celebrate finished work, even late work.
3. **Honesty:** grounded answers, an "I don't know" threshold, never invented policies.
4. **Privacy:** a guard blocks sensitive data before it reaches any model, and the model runs locally.

## What it does

| Module | Job |
|---|---|
| 🔁 **Continuum** | Catch-up coach: sorts work into *do now / ask instructor / closed, learn anyway* and builds a day-by-day plan |
| 🧭 **Waypoint** | Pathway guide: courses → skills → careers, certifications, transfer |
| 🧱 **Keystone** | Portfolio Q&A, **grounded in retrieved facts** (refuses when nothing matches) |
| 📨 **Relay** | Turns rough notes into a respectful email or status update |
| ⚔️ **ThreadLine** | Debate partner that argues the other side |
| 🛡️ **Sentinel** | PowerShell command-line triage with a trained classifier + plain-language explanation |
| 🤖 **Auto** | Smart Router picks the module for you and shows its confidence |

Plus the **🏆 Wins dashboard** (SQLite + chart) and the **🧪 Excuse Machine lab** (my n-gram language model, used as a comparison bot).

## Combined from prior projects

| Component in AnnalyseOS | Came from | File |
|---|---|---|
| Local LLM through LangChain + Gradio UI | IST 2911 MAIN Lab 1: LangChain Chat (Ollama) | `llm.py`, `app.py` |
| Privacy Guard | IST 2911 MAIN Lab 2: Guardrails | `guard.py` |
| Grounded retrieval with "I don't know" threshold | IST 2563 Module 14 Demo 5 (TF-IDF RAG) + MAIN LLM Wiki / RAG labs | `retrieval.py` |
| Smart Router (TF-IDF + logistic regression, cross-validated) | IST 2563 Module 13: NLP text classification | `router.py` |
| Excuse Machine n-gram language model | IST 2563 Module 14: my Part B build | `excuse_machine.py` |
| Sentinel classifier (char 2–5-gram TF-IDF + balanced LR) | My [llm-powershell-triage](https://github.com/awitt1986/llm-powershell-triage) research project | `sentinel.py` |
| Checkpoints + wins log in SQL tables | IST 1513 SQL Programming | `memory.py` |
| Wins-by-course chart | IST 2734 Data Visualization | `insights.py` |
| Landing page (HTML/CSS/JS, dark mode, reduced motion) | CodePath WEB101 Event Website | `docs/index.html` |
| Security-first design, defensive-only Sentinel | Cybersecurity minor, AI Cyber Defense Ops, Google Cybersecurity cert (in progress) | throughout |

## Architecture

```
message ─► Privacy Guard ──blocked──► warning (never reaches the model)
              │ ok
              ▼
        module = Auto? ──yes──► Smart Router (TF-IDF + LR) ─► module + confidence
              │
              ├─ Keystone ─► Retriever (TF-IDF cosine, threshold) ─► retrieved facts
              ├─ Sentinel ─► char n-gram classifier ─► verdict + score
              ▼
     system prompt (ground rules + module + facts) ─► Ollama llama3.2:3b via LangChain
              │                                         (or offline demo backend)
              ▼
     reply ─► Gradio UI ─► Save / Resume ─► SQLite (checkpoints, wins) ─► chart
```

## Measured results

| Check | Result |
|---|---|
| Smart Router, 5-fold cross-validation, 60 examples, 5 classes (chance = 20%) | **71.7%** |
| Router on the five demo prompts | 5 / 5 correct |
| Excuse Machine copy rate, 300 samples at T = 1 | 1-word context: **0%** · 2-word context: **12%** (more context → more copying) |
| Retrieval refusal | "Who won the football game last night?" → no facts → "I don't have that information" |
| Test suite | 17 tests passing (`pytest`) |

The Sentinel training file in `data/` uses **placeholder** rows for the suspicious class, same as the original research repo. Swap in a published research corpus for real detection results.

## Run it

**Colab (GPU, full AI):** open `notebooks/AnnalyseOS_Colab.ipynb`, choose *Runtime → Change runtime type → T4 GPU*, then *Run all*. Open the public link it prints.

**Locally:**

```bash
pip install -r requirements.txt
python -m pytest -q                       # runs without a GPU or model
python -m annalyseos --offline            # web app with demo replies
ollama pull llama3.2:3b && python -m annalyseos   # full local AI
python -m annalyseos --cli                # terminal chat
```

## Limitations and next steps

- A 3B local model is fast and private but can still make mistakes. Keystone and the guard reduce this; they don't remove it.
- The router has only 60 examples. More labeled examples would improve it.
- The privacy guard uses patterns, not a full PII detector.
- Roadmap: Canvas/Outlook connectors for automatic catch-up lists, voice input, and a full MGCCC catalog RAG index.

## Ethics

Defensive use only. Sentinel reads command lines and never runs them. No personal records, grades or private data are stored in this repo.

---

**Annalyse Crane** · MGCCC AI & Data Technology (Cybersecurity minor) · [GitHub @awitt1986](https://github.com/awitt1986)
