"""DocAudit: submission checker before you turn work in.

Adapted from Annalyse's office-notebook-toolkit (`nb-check` and file naming) so AnnalyseOS can
answer the question every catch-up week comes down to: "Is this ready to submit?"

- Notebooks (.ipynb): cells not run, errors, self-checks passed, TODO blanks, written answers left.
- Word files (.docx): author, file name pattern, placeholder text, word count.
"""
import json
import re
import zipfile
from pathlib import Path

PLACEHOLDER = re.compile(r"write your|your answer here|\[your|lorem ipsum|firstname lastname", re.I)
BLANK = re.compile(r"=\s*None\b|^\s*pass\s*$|=\s*\.\.\.\s*$|^\s*\.\.\.\s*$")


def _src(cell):
    s = cell.get("source", "")
    return "".join(s) if isinstance(s, list) else s


def check_notebook(nb: dict) -> dict:
    code = [(i, c) for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code" and _src(c).strip()]
    not_run = [i for i, c in code if c.get("execution_count") is None]
    errors, passed = [], []
    for i, c in code:
        for o in c.get("outputs", []):
            if o.get("output_type") == "error":
                errors.append(f"cell {i}: {o.get('ename')}: {o.get('evalue')}")
            if o.get("output_type") == "stream":
                text = "".join(o.get("text", ""))
                passed += [ln.strip() for ln in text.splitlines() if re.search(r"checks? passed", ln, re.I)]
    todos = [i for i, c in code if "TODO" in _src(c) and any(BLANK.search(ln) for ln in _src(c).splitlines())]
    written = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "markdown" and PLACEHOLDER.search(_src(c))]
    ready = not (errors or not_run or todos or written)
    return {"kind": "notebook", "code_cells": len(code), "not_run": not_run, "errors": errors,
            "checks_passed": passed, "todos_left": todos, "written_left": written, "ready": ready}


def check_docx(path) -> dict:
    with zipfile.ZipFile(path) as z:
        body = z.read("word/document.xml").decode("utf8", "ignore")
        core = z.read("docProps/core.xml").decode("utf8", "ignore") if "docProps/core.xml" in z.namelist() else ""
    text = re.sub(r"<[^>]+>", " ", body)
    author = (re.search(r"<dc:creator>(.*?)</dc:creator>", core) or [None, ""])[1]
    name = Path(path).name
    issues = []
    if "crane" not in author.lower():
        issues.append(f"Author property is '{author or 'blank'}' (should be Annalyse Crane)")
    if not name.lower().startswith(("crane", "annalyse")):
        issues.append(f"File name '{name}' doesn't start with Crane_Annalyse_ (MyLab naming)")
    if PLACEHOLDER.search(text):
        issues.append("Placeholder text still in the document")
    return {"kind": "docx", "words": len(text.split()), "author": author, "issues": issues, "ready": not issues}


def audit(path) -> dict:
    path = str(path)
    if path.endswith(".ipynb"):
        return check_notebook(json.load(open(path, encoding="utf8")))
    if path.endswith(".docx"):
        return check_docx(path)
    return {"kind": "unknown", "ready": False, "issues": ["Upload a .ipynb or .docx file"]}


def format_report(r: dict) -> str:
    head = "✅ **READY TO SUBMIT**" if r["ready"] else "⚠️ **NOT READY**: fix the items below"
    if r["kind"] == "notebook":
        lines = [f"- Code cells: {r['code_cells']}",
                 f"- Not run: {r['not_run'] or 'none'}",
                 f"- Errors: {r['errors'] or 'none'}",
                 f"- Self-checks passed: {len(r['checks_passed'])}",
                 f"- Cells with unfilled TODO blanks: {r['todos_left'] or 'none'}",
                 f"- Written answers still to write (cells): {r['written_left'] or 'none'}"]
    elif r["kind"] == "docx":
        lines = [f"- Words: {r['words']}", f"- Author: {r['author'] or 'blank'}"] + [f"- {i}" for i in r["issues"]]
    else:
        lines = [f"- {i}" for i in r["issues"]]
    return head + "\n\n" + "\n".join(lines)
