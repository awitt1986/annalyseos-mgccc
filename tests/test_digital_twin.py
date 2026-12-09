import pytest
from annalyseos.digital_twin import AssignmentTwin, Requirement, RequirementState


def make():
    return AssignmentTwin("a1", "c1", "Synthetic Assignment", "simulator")


def test_not_ready_without_requirements():
    assert make().ready_for_submission_review is False


def test_ready_only_when_all_verified():
    twin = make()
    twin.add_requirement(Requirement("R1", "Output", "src:R1", RequirementState.VERIFIED))
    twin.add_requirement(Requirement("R2", "Format", "src:R2"))
    assert twin.ready_for_submission_review is False
    twin.requirements[1].state = RequirementState.VERIFIED
    assert twin.ready_for_submission_review is True


def test_duplicate_requirement_fails():
    twin = make()
    twin.add_requirement(Requirement("R1", "One", "src:R1"))
    with pytest.raises(ValueError):
        twin.add_requirement(Requirement("R1", "Dup", "src:R1b"))


@pytest.mark.parametrize("bad", ["", "   ", "\t\n"])
def test_blank_provenance_rejected(bad):
    with pytest.raises(ValueError, match="source_ref_required"):
        Requirement("R1", "x", bad)


def test_blank_id_and_description_rejected():
    with pytest.raises(ValueError, match="requirement_id_required"):
        Requirement(" ", "x", "src")
    with pytest.raises(ValueError, match="description_required"):
        Requirement("R1", "", "src")


def test_invalid_state_rejected():
    with pytest.raises(ValueError):
        Requirement("R1", "x", "src", "banana")


@pytest.mark.parametrize("state", [
    RequirementState.UNRESOLVED, RequirementState.MANUAL_REVIEW,
    RequirementState.UNKNOWN, RequirementState.PENDING])
def test_any_non_verified_state_blocks_readiness(state):
    twin = make()
    twin.add_requirement(Requirement("R1", "x", "src", RequirementState.VERIFIED))
    twin.add_requirement(Requirement("R2", "y", "src", state))
    assert twin.ready_for_submission_review is False
    assert [r.requirement_id for r in twin.unresolved()] == ["R2"]


def test_submission_state_defaults_to_unknown():
    assert make().submission_state == "unknown"


def test_is_ready_requires_hash_binding():
    twin = make()
    twin.add_requirement(Requirement("R1", "x", "src", RequirementState.VERIFIED))
    assert twin.is_ready("abc") is False          # never bound
    twin.bind_validation("abc")
    assert twin.is_ready("abc") is True


def test_editing_file_after_validation_invalidates_readiness():
    twin = make()
    twin.add_requirement(Requirement("R1", "x", "src", RequirementState.VERIFIED))
    twin.bind_validation("hash-v1")
    assert twin.is_ready("hash-v2") is False


def test_bind_validation_rejects_blank_hash():
    with pytest.raises(ValueError):
        make().bind_validation("  ")
