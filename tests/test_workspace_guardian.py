import zipfile
import pytest
from annalyseos.workspace_guardian import fingerprint, validate_candidate


def make_ooxml(path, main="xl/workbook.xml", extra=b""):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("[Content_Types].xml", "<Types/>")
        z.writestr(main, "<x/>" + extra.decode())


def test_unchanged_starter_is_blocked(tmp_path):
    s = tmp_path / "starter.xlsx"; make_ooxml(s)
    c = tmp_path / "c.xlsx"; c.write_bytes(s.read_bytes())
    assert "unchanged_from_source" in validate_candidate(s, c, ".xlsx")


def test_changed_valid_candidate_not_blocked(tmp_path):
    s = tmp_path / "starter.xlsx"; make_ooxml(s)
    c = tmp_path / "c.xlsx"; make_ooxml(c, extra=b"changed")
    assert validate_candidate(s, c, ".xlsx") == []


def test_wrong_type_is_blocked(tmp_path):
    s = tmp_path / "starter.xlsx"; make_ooxml(s)
    c = tmp_path / "c.txt"; c.write_bytes(b"changed")
    assert "wrong_file_type" in validate_candidate(s, c, ".xlsx")


def test_missing_candidate(tmp_path):
    s = tmp_path / "starter.xlsx"; make_ooxml(s)
    assert validate_candidate(s, tmp_path / "nope.xlsx", ".xlsx") == ["candidate_missing"]


def test_missing_source_reported(tmp_path):
    c = tmp_path / "c.xlsx"; make_ooxml(c)
    assert "source_missing" in validate_candidate(tmp_path / "nope.xlsx", c, ".xlsx")


def test_renamed_text_file_is_corrupt_package(tmp_path):
    s = tmp_path / "starter.xlsx"; make_ooxml(s)
    c = tmp_path / "c.xlsx"; c.write_text("just text renamed")
    assert "corrupt_package" in validate_candidate(s, c, ".xlsx")


def test_zip_missing_main_part_is_corrupt(tmp_path):
    s = tmp_path / "starter.docx"; make_ooxml(s, main="word/document.xml")
    c = tmp_path / "c.docx"; make_ooxml(c, main="word/wrong.xml")
    assert "corrupt_package" in validate_candidate(s, c, ".docx")


def test_non_office_suffix_skips_package_check(tmp_path):
    s = tmp_path / "a.py"; s.write_text("x=1")
    c = tmp_path / "b.py"; c.write_text("x=2")
    assert validate_candidate(s, c, ".py") == []


def test_symlink_candidate_blocked(tmp_path):
    s = tmp_path / "starter.py"; s.write_text("a")
    real = tmp_path / "real.py"; real.write_text("b")
    link = tmp_path / "link.py"
    try:
        link.symlink_to(real)
    except (OSError, NotImplementedError):
        pytest.skip("symlinks unsupported here")
    assert "symlink_not_allowed" in validate_candidate(s, link, ".py")


def test_oversize_candidate_blocked(tmp_path):
    s = tmp_path / "s.bin"; s.write_bytes(b"a")
    c = tmp_path / "c.bin"; c.write_bytes(b"b" * 50)
    assert "file_too_large" in validate_candidate(s, c, ".bin", max_bytes=10)


def test_fingerprint_changes_with_content(tmp_path):
    p = tmp_path / "w.txt"; p.write_text("one")
    a = fingerprint(p); p.write_text("two"); b = fingerprint(p)
    assert a.sha256 != b.sha256


def test_chunked_hash_matches_hashlib_on_multichunk_file(tmp_path):
    import hashlib
    p = tmp_path / "big.bin"; data = b"x" * (2 * 1024 * 1024 + 123); p.write_bytes(data)
    assert fingerprint(p).sha256 == hashlib.sha256(data).hexdigest()


def test_fingerprint_refuses_oversize(tmp_path):
    p = tmp_path / "big.bin"; p.write_bytes(b"x" * 50)
    with pytest.raises(ValueError, match="file_too_large"):
        fingerprint(p, max_bytes=10)
