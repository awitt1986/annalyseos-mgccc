# AnnalyseOS build kit notebooks

Synthetic data only. Run in order:

| Notebook | Purpose |
|---|---|
| 00 Setup and system check | Confirms Python and packages |
| 01 Assignment Digital Twin | Uses `annalyseos.digital_twin` |
| 02 Workspace Guardian | Uses `annalyseos.workspace_guardian` |
| 03 Validators and failure injection | Prototype: deliberately breaks files to prove checks catch them |
| 04 Tutor concept graph | Prototype: concepts and prerequisites |
| 05 Continuity next action | Prototype: picks the next step after time away |
| 06 Environment doctor | Prototype: diagnoses setup problems |
| 07 Public repo release check | Scans for private keys and tokens before publishing |

Local: `pip install -r requirements.txt jupyterlab` then `jupyter lab`. Colab: see `COLAB_NOTES.md`.
