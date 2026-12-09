"""Assignment Digital Twin: source-backed requirements and hash-bound readiness."""
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional


class RequirementState(str, Enum):
    PENDING = "pending"
    VERIFIED = "verified"
    UNRESOLVED = "unresolved"
    MANUAL_REVIEW = "manual_review"
    UNKNOWN = "unknown"


@dataclass
class Requirement:
    requirement_id: str
    description: str
    source_ref: str
    state: RequirementState = RequirementState.PENDING

    def __post_init__(self) -> None:
        for name in ("requirement_id", "description", "source_ref"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name}_required")
        # Accept "verified" etc. but reject anything that is not a real state.
        self.state = RequirementState(self.state)


@dataclass
class AssignmentTwin:
    assignment_id: str
    course_id: str
    title: str
    source_system: str
    requirements: List[Requirement] = field(default_factory=list)
    submission_state: str = "unknown"
    # Hash of the candidate file that validation evidence was produced against.
    validated_sha256: Optional[str] = None

    def add_requirement(self, requirement: Requirement) -> None:
        if any(r.requirement_id == requirement.requirement_id for r in self.requirements):
            raise ValueError(f"duplicate requirement: {requirement.requirement_id}")
        self.requirements.append(requirement)

    def unresolved(self) -> List[Requirement]:
        return [r for r in self.requirements if r.state != RequirementState.VERIFIED]

    def bind_validation(self, candidate_sha256: str) -> None:
        """Record which exact file contents the verified states apply to."""
        if not candidate_sha256 or not candidate_sha256.strip():
            raise ValueError("candidate_sha256_required")
        self.validated_sha256 = candidate_sha256

    def is_ready(self, current_candidate_sha256: str) -> bool:
        """Ready only if every requirement is verified AND the file is the one validated."""
        return (
            self.ready_for_submission_review
            and self.validated_sha256 is not None
            and self.validated_sha256 == current_candidate_sha256
        )

    @property
    def ready_for_submission_review(self) -> bool:
        """Requirement-state check only. Use is_ready() to also confirm the file."""
        return bool(self.requirements) and not self.unresolved()
