"""REX tri-model orchestration package (Coder / Reasoner+Vision / Output)."""

from .backends import (
    Backend,
    BackendError,
    Endpoint,
    HuggingFaceBackend,
    OpenAICompatBackend,
    image_reference_to_data_url,
)
from .config import ROLES, RoleConfig
from .language import (
    LANGUAGE_DIRECTIVES,
    LANGUAGE_LABELS,
    SUPPORTED_LANGUAGES,
    detect_language,
    resolve_language,
)
from .output_guard import OutputScan, scan_generated_output
from .router import RoutePlan, StepTrace, TriModelRouter, TriResult, plan_route
from .safety import guard_prompt, refusal_for

__all__ = [
    "Backend",
    "BackendError",
    "Endpoint",
    "HuggingFaceBackend",
    "LANGUAGE_DIRECTIVES",
    "LANGUAGE_LABELS",
    "OpenAICompatBackend",
    "OutputScan",
    "ROLES",
    "RoleConfig",
    "RoutePlan",
    "SUPPORTED_LANGUAGES",
    "StepTrace",
    "TriModelRouter",
    "TriResult",
    "detect_language",
    "guard_prompt",
    "image_reference_to_data_url",
    "plan_route",
    "refusal_for",
    "resolve_language",
    "scan_generated_output",
]
