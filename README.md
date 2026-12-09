# 🎓 AnnalyseOS

**Continuity for MGCCC students: pick up where you left off.**

AnnalyseOS is a local, private AI assistant that helps a community-college student catch up after time away, plan a pathway, write clear handoffs, practice arguments, and triage security alerts. It **combines components from my own coursework and builds** into one working system.

> Built by **Annalyse Crane** (AI & Data Technology AAS, Cybersecurity minor, Mississippi Gulf Coast Community College) with **Claude (Anthropic)** as AI build partner. The vision, requirements, course projects and testing direction are mine; Claude helped write and debug the code.

---

Mr. Francis encouraged our class to use all of our course notebooks and experiment with them to expand our knowledge. AnnalyseOS is my answer: each feature comes from a notebook, lab or project I built.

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
| 🛡️ **Sentinel** | PowerShell command-line triage with a trained classifier, explained by an analyst persona (Threat Hunter, Incident Responder, SOC Analyst) |
| 🤖 **Auto** | Smart Router picks the module for you and shows its confidence |

Plus five tools around the chat:

| Tab | Job |
|---|---|
| 🔁 **Catch-up planner** | Paste `Course \| Item \| Status` lines; sorts into Done / Do now / Ask instructor / Closed, learn anyway, and schedules the open work |
| ✅ **DocAudit** | Upload a notebook or Word file: unrun cells, errors, TODO blanks, unwritten answers, author and file name → READY TO SUBMIT or a fix list |
| 🏆 **Wins** | Logs finished work in SQL and charts it by course |
| 🧑‍💼 **Supervisor** | Audit log of every request (without message text), weekly report for a supervisor, controls map |
| 🧪 **Excuse Machine lab** | My n-gram language model, used as a comparison bot for limit tests |

## Combined from prior projects

| Component in AnnalyseOS | Came from | File |
|---|---|---|
| Local LLM through LangChain + Gradio UI | IST 2911 MAIN Lab 1: LangChain Chat (Ollama) | `llm.py`, `app.py` |
| Privacy Guard | IST 2911 MAIN Lab 2: Guardrails | `guard.py` |
| Grounded retrieval with "I don't know" threshold | IST 2563 Module 14 Demo 5 (TF-IDF RAG) + MAIN LLM Wiki / RAG labs | `retrieval.py` |
| Smart Router (TF-IDF + logistic regression, cross-validated) | IST 2563 Module 13: NLP text classification | `router.py` |
| Excuse Machine n-gram language model | IST 2563 Module 14: my Part B build | `excuse_machine.py` |
| Sentinel classifier (char 2–5-gram TF-IDF + balanced LR) | My llm-powershell-triage research project | `sentinel.py` |
| Sentinel analyst personas | My security-persona-toolkit (Threat Hunter, Incident Responder) | `sentinel.py` |
| DocAudit submission checker | My office-notebook-toolkit (`nb-check`, MyLab naming) | `docaudit.py` |
| Supervisor audit log + controls map | IST 2911 Supervised Work Experience: NVIDIA NemoClaw governance evaluation | `supervisor.py` |
| Catch-up planner | The recovery workflow I used this semester (zeros → do now / ask / closed) | `catchup.py` |
| Checkpoints + wins log in SQL tables | IST 1513 SQL Programming | `memory.py` |
| Wins-by-course chart | IST 2734 Data Visualization | `insights.py` |
| Landing page (HTML/CSS/JS, dark mode, reduced motion) | CodePath WEB101 Event Website | `docs/index.html` |
| Security-first design, defensive-only Sentinel | Cybersecurity minor, AI Cyber Defense Ops, Google Cybersecurity cert (in progress) | throughout |

## Submission safety components

Two independent, fully tested components from my AnnalyseOS build kit. They answer a question I kept running into this semester: *is the file I'm about to submit really the one I finished and checked?*

| Component | What it does | File |
|---|---|---|
| **Assignment Digital Twin** | Tracks each assignment requirement with a required source reference and an explicit state. Readiness is tied to the SHA-256 fingerprint of the exact file that was validated, so editing the file afterward resets it. | `annalyseos/digital_twin.py` |
| **Workspace Guardian** | Pre-submission checks that block an unchanged starter file, a missing file, the wrong file type, a corrupt Word/Excel/PowerPoint package, symlinks and oversize files. | `annalyseos/workspace_guardian.py` |

What they don't claim: an empty error list only means "not blocked by these checks." They check structure, not whether the answers are right.

The lab notebooks behind them are in `notebooks/build_kit/` (00 setup check through 07 public-repo release check). All eight run top to bottom; notebooks 01 and 02 import the real package, 03 to 06 are prototypes. Test plan and known gaps: `docs/TEST_PLAN.md`, `docs/GAP_CHECKLIST.md`.

## Architecture

```
message ─► Privacy Guard ──blocked──► warning (never reaches the model)
              │ ok
              ▼
        module = Auto? ──yes──► Smart Router (TF-IDF + LR) ─► module + confidence
              │
              ├─ Keystone ─► Retriever (TF-IDF cosine, threshold) ─► retrieved facts
              ├─ Sentinel ─► char n-gram classifier + analyst persona ─► verdict + score
              ▼
     system prompt (ground rules + module + facts) ─► Ollama llama3.2:3b via LangChain
              │                                         (or offline demo backend)
              ▼
     reply ─► Gradio UI ─► Save / Resume ─► SQLite (checkpoints, wins) ─► chart

 every request (allowed or blocked) ─► Supervisor audit log (no message text) ─► weekly report
```

## Measured results

| Check | Result |
|---|---|
| Smart Router, 5-fold cross-validation, 60 examples, 5 classes (chance = 20%) | **71.7%** |
| Router on the five demo prompts | 5 / 5 correct |
| Excuse Machine copy rate, 300 samples at T = 1 | 1-word context: **0%** · 2-word context: **12%** (more context → more copying) |
| Retrieval refusal | "Who won the football game last night?" → no facts → "I don't have that information" |
| Privacy Guard | "my password: hunter2" → blocked and logged, never sent to the model |
| Limit test: letter count | "How many r's are in 'strawberry raspberry'?" → Llama 3.2 answered **4** (correct: **6**). Models read tokens, not letters, so exact tasks belong in code |
| Limit test: fake book | Asked to summarize a novel that doesn't exist → Llama 3.2 said it wasn't aware of it and that it may not exist (no invented summary) |
| Test suite | 55 tests passing (`pytest`), including 2 regression tests for bugs I found and fixed |

The Sentinel training file in `data/` uses **placeholder** rows for the suspicious class, same as the original research repo. Swap in a published research corpus for real detection results.

## Governance: my supervised-work research applied to my own tool

In IST 2911 I mapped an AI agent's controls to governance concepts. AnnalyseOS applies the same map to itself:

| Control | Governance concept | How AnnalyseOS applies it |
|---|---|---|
| Local model (Ollama) | Data-flow / third-party risk | Prompts stay on the machine running the notebook |
| Privacy Guard | Data minimization | Sensitive data is blocked before the model |
| No tools that act | Least privilege | It can only write text; it can't send email, submit work or run commands |
| A person sends every message | Human-in-the-loop | Relay drafts; the user reviews and sends |
| Audit log without message text | Accountability + privacy | Records what happened and when, not what was said |
| Router confidence shown | Explainability | Every auto-routed answer shows its module and confidence |

## Run it

**Colab (GPU, full AI):** open the [self-contained notebook](https://colab.research.google.com/drive/1pDwS252EdNvnSjHQNidqawn9wNeUpUgN), choose *Runtime → Change runtime type → T4 GPU*, then *Run all*, and open the gradio.live link it prints. All code is inside the notebook, so no GitHub access is needed. `notebooks/AnnalyseOS_Colab.ipynb` in this repo is a lighter launcher that clones the repo (works when the repo is public).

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
- Waypoint isn't grounded yet: in testing it listed a certification name that doesn't exist. Next step: ground Waypoint in an approved certification list, the same way Keystone answers only from retrieved facts.
- The router has only 60 examples. More labeled examples would improve it; low-confidence messages fall back to Continuum.
- The privacy guard uses patterns, not a full PII detector.
- Roadmap: Canvas/Outlook connectors for automatic catch-up lists, voice input, and a full MGCCC catalog RAG index.

## Skills this project demonstrates

| Area | Evidence in this repo |
|---|---|
| Applied generative AI | Local LLM (Llama 3.2 3B via Ollama), LangChain prompt pipelines, six system-prompt modules, Gradio app |
| Machine learning | TF-IDF + logistic regression router with 5-fold cross-validation; n-gram language model; character n-gram classifier |
| Retrieval and grounding | TF-IDF retrieval with an "I don't know" threshold (RAG principles from the MAIN labs) |
| AI safety and governance | Privacy Guard, least-privilege design, human-in-the-loop, audit log without message text, controls map |
| Security | Defensive PowerShell triage with analyst personas; sensitive-data blocking |
| Data | SQLite tables for checkpoints, wins and audit (SQL), wins-by-course chart (data visualization) |
| Engineering habits | 55 automated tests in CI, offline mode, measured results instead of claims, documented limitations |
| Communication | Plain-language docs, honest status reporting, AI-assistance disclosure |

**Credentials behind it:** Microsoft AZ-900 and AI-900, AWS Academy ML Foundations, IBM Machine Learning with Python (Coursera), SAS 9.4 Programming Fundamentals (A00-215), AI Cyber Defense Ops (Just Hacking Training). In progress: Google Cybersecurity Professional Certificate (WiCyS cohort), Cisco CCNA pathway, Microsoft AI engineer learning path.

## Growth plan: what I want to learn next

Each limitation above is my next lesson, and these are the areas where mentoring and training would help me grow the most:

1. **Production RAG:** move from TF-IDF to embeddings and a vector store, then build the MGCCC catalog index the right way, with evaluation.
2. **Evaluating LLMs:** build a repeatable test set for hallucination, refusals and routing, and track the scores over time instead of spot checks.
3. **Guardrails at scale:** replace pattern matching with a real PII detector and policy-based guardrails (building on MAIN Lab 2 and NeMo Guardrails).
4. **Grounded guidance:** ground Waypoint in approved course and certification data so it can't invent names.
5. **Deployment and cloud:** deploy securely on Azure or AWS with managed AI services, building on AZ-900, AI-900 and AWS ML Foundations.
6. **Security ML on real data:** retrain Sentinel on a published, licensed PowerShell dataset and report honest detection metrics.

I'm looking for mentorship, training and project work in **generative AI, AI governance and AI security**, especially building and testing local assistants, guardrails and evaluation for real users. If you'd like to collaborate or give feedback, I'd welcome it.

## Ethics

Defensive use only. Sentinel reads command lines and never runs them. No personal records, grades or private data are stored in this repo.

---

**Annalyse Crane** · MGCCC AI & Data Technology (Cybersecurity minor) · [GitHub @awitt1986](https://github.com/awitt1986)
