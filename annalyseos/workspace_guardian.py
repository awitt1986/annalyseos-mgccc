"""Workspace Guardian: fail-closed integrity checks on candidate files."""
import zipfile
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from typing import List, Optional, Union

PathLike = Union[str, Path]
CHUNK = 1024 * 1024
DEFAULT_MAX_BYTES = 100 * 1024 * 1024

# Office Open XML formats are zip packages with a known main part.
OOXML_MAIN_PART = {
    ".docx": "word/document.xml",
    ".xlsx": "xl/workbook.xml",
    ".pptx": "ppt/presentation.xml",
}


@dataclass(frozen=True)
class ArtifactFingerprint:
    path: str
    sha256: str
    size: int


def fingerprint(path: PathLike, max_bytes: int = DEFAULT_MAX_BYTES) -> ArtifactFingerprint:
    """Hash in chunks so large files never load fully into memory."""
    p = Path(path)
    if not p.is_file():
        raise FileNotFoundError(p)
    size = p.stat().st_size
    if size > max_bytes:
        raise ValueError(f"file_too_large: {size} > {max_bytes}")
    h = sha256()
    with p.open("rb") as f:
        for block in iter(lambda: f.read(CHUNK), b""):
            h.update(block)
    return ArtifactFingerprint(str(p), h.hexdigest(), size)


def unchanged_from_source(source: PathLike, candidate: PathLike) -> bool:
    return fingerprint(source).sha256 == fingerprint(candidate).sha256


def is_valid_ooxml(path: PathLike) -> bool:
    """Structural check only: valid zip with [Content_Types].xml and the main part."""
    p = Path(path)
    main = OOXML_MAIN_PART.get(p.suffix.lower())
    if main is None:
        return True  # not an Office format; nothing to check here
    try:
        with zipfile.ZipFile(p) as z:
            names = set(z.namelist())
            return "[Content_Types].xml" in names and main in names and z.testzip() is None
    except (zipfile.BadZipFile, OSError):
        return False


def validate_candidate(
    source: PathLike,
    candidate: PathLike,
    expected_suffix: Optional[str] = None,
    max_bytes: int = DEFAULT_MAX_BYTES,
) -> List[str]:
    """Return error codes. An empty list means only: not blocked by these basic checks.

    It does NOT mean the work is correct or complete.
    """
    errors: List[str] = []
    s, c = Path(source), Path(candidate)
    if not s.is_file():
        errors.append("source_missing")
    if not c.is_file():
        return errors + ["candidate_missing"]
    if c.is_symlink():
        return errors + ["symlink_not_allowed"]
    if c.stat().st_size > max_bytes:
        return errors + ["file_too_large"]
    if expected_suffix and c.suffix.lower() != expected_suffix.lower():
        errors.append("wrong_file_type")
    if not is_valid_ooxml(c):
        errors.append("corrupt_package")
    if s.is_file() and s.stat().st_size <= max_bytes and unchanged_from_source(s, c):
        errors.append("unchanged_from_source")
    return errors
