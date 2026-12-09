"""Regression: a text file renamed to .xlsx once returned [] (no errors)."""
from annalyseos.workspace_guardian import validate_candidate


def test_renamed_text_not_accepted(tmp_path):
    s = tmp_path / "s.xlsx"; s.write_bytes(b"starter")
    c = tmp_path / "c.xlsx"; c.write_text("not a workbook")
    assert validate_candidate(s, c, ".xlsx") != []
