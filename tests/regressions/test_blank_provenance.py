"""Regression: Requirement("R1", "x", "") was once accepted."""
import pytest
from annalyseos.digital_twin import Requirement


def test_blank_source_ref_rejected():
    with pytest.raises(ValueError):
        Requirement("R1", "x", "")
