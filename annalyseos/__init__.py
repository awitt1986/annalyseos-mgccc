"""AnnalyseOS: a continuity assistant for MGCCC students, combining Annalyse Crane's coursework builds."""
from .engine import AUTO, AnnalyseOS
from .llm import OfflineLLM

__version__ = "1.0.0"
__all__ = ["AnnalyseOS", "AUTO", "OfflineLLM"]
