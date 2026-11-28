import pytest

from annalyseos import AUTO, AnnalyseOS, OfflineLLM
from annalyseos.excuse_machine import ExcuseMachine, build_counts
from annalyseos._excuses_data import EXCUSES
from annalyseos.guard import privacy_check
from annalyseos.retrieval import Retriever
from annalyseos.router import cross_validate, route, train_router
from annalyseos.sentinel import Sentinel


@pytest.fixture
def aos(tmp_path):
    return AnnalyseOS(OfflineLLM(), str(tmp_path / "t.db"))


@pytest.mark.parametrize("msg,expected", [
    ("I missed two weeks and I'm behind on everything", "Continuum"),
    ("which certifications should I get for cybersecurity", "Waypoint"),
    ("what projects has Annalyse built", "Keystone"),
    ("write an email to my instructor about a late lab", "Relay"),
    ("debate me, prove me wrong", "ThreadLine"),
])
def test_router_routes_demos(msg, expected):
    assert route(train_router(), msg)[0] == expected


def test_router_cv_above_chance():
    assert cross_validate() > 0.5   # 5 classes -> chance is 0.20


@pytest.mark.parametrize("msg", ["my ssn is 123-45-6789", "card 4111 1111 1111 1111", "password: hunter2"])
def test_guard_blocks(msg, aos):
    assert privacy_check(msg)
    assert "Privacy Guard" in aos.chat(msg)


def test_guard_allows_normal():
    assert privacy_check("help me study SQL joins") is None


def test_retrieval_grounded_and_refuses():
    r = Retriever()
    assert any("AZ-900" in c for c, _ in r.search("what Azure certification does she have"))
    assert r.search("who won the football game last night") == []


def test_keystone_answers_from_facts(aos):
    assert "AZ-900" in aos.chat("what Azure certifications does she hold", module="Keystone")


def test_excuse_machine_matches_module14_checks():
    c1 = build_counts(EXCUSES, 1)
    assert sum(sum(t.values()) for t in c1.values()) == 859
    assert len(c1) == 194 and c1[("my",)]["homework"] == 13
    assert len(build_counts(EXCUSES, 2)) == 392
    em = ExcuseMachine(seed=2)
    texts = [em.generate() for _ in range(60)]
    assert len(set(texts)) > 30 and all("<end>" not in t for t in texts)


def test_sentinel_scores():
    s = Sentinel()
    assert s.triage("Get-Service -Name Spooler")["label"] == "likely benign"
    assert s.triage("PLACEHOLDER_SUSPICIOUS_42 ZZZZZZZZZZZZ")["label"] == "suspicious"


def test_auto_route_prefix(aos):
    assert "Routed to" in aos.chat("I fell behind after being sick", module=AUTO)


def test_checkpoint_resume_and_wins(aos):
    hist = [{"role": "user", "content": "I'm behind in SQL"}, {"role": "assistant", "content": "Let's plan."}]
    cid = aos.save(hist, "Continuum")
    cp, brief = aos.resume()
    assert cp["id"] == cid and cp["history"] == hist and brief
    aos.memory.log_win("IST 1513", "Lab 3-1"); aos.memory.log_win("IST 1513", "Lab 3-2"); aos.memory.log_win("CSC 1123", "Excel 3B")
    assert aos.memory.wins_by_course()[0] == ("IST 1513", 2)


def test_app_builds(aos):
    from annalyseos.app import build_app
    assert build_app(aos) is not None


def test_catchup_planner_sorts():
    from annalyseos.catchup import format_plan, parse
    items = parse("SQL | Lab 3-1 | submitted\nSQL | Test 2 | closed, ask to reopen\nSAS | Practice 3 | zero\n"
                  "CodePath | Unit 9 | locked, no late")
    assert [i["bucket"] for i in items] == ["Done", "Ask instructor", "Do now", "Closed, learn anyway"]
    assert "1 of 2" in format_plan("SQL | Lab 3-1 | submitted\nSAS | Practice 3 | zero")


def test_docaudit_notebook(tmp_path):
    import json
    from annalyseos.docaudit import audit
    nb = {"cells": [{"cell_type": "code", "source": "x = None  # TODO", "execution_count": None, "outputs": []},
                    {"cell_type": "markdown", "source": "**My answer:** write your answer here"}]}
    p = tmp_path / "n.ipynb"; p.write_text(json.dumps(nb))
    r = audit(p)
    assert not r["ready"] and r["todos_left"] == [0] and r["written_left"] == [1]
    nb = {"cells": [{"cell_type": "code", "source": "print(1)", "execution_count": 1,
                     "outputs": [{"output_type": "stream", "text": "Step 1 checks passed"}]}]}
    p.write_text(json.dumps(nb))
    assert audit(p)["ready"]


def test_supervisor_audit_log(aos):
    aos.chat("I fell behind after being sick")
    aos.chat("my password: hunter2")
    rows = aos.supervisor.recent()
    assert len(rows) == 2 and rows[0][4] == 1   # newest is the blocked one
    assert "blocked by Privacy Guard: **1**" in aos.supervisor.weekly_report()


def test_sentinel_persona(aos):
    assert "Threat Hunter" in aos.chat("Get-Process", [], "Sentinel", "Threat Hunter")
