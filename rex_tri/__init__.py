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
from .router import RoutePlan, StepTrace, TriModelRouter, TriResult, plan_route

__all__ = [
    "Backend",
    "BackendError",
    "Endpoint",
    "HuggingFaceBackend",
    "LANGUAGE_DIRECTIVES",
    "LANGUAGE_LABELS",
    "OpenAICompatBackend",
    "ROLES",
    "RoleConfig",
    "RoutePlan",
    "SUPPORTED_LANGUAGES",
    "StepTrace",
    "TriModelRouter",
    "TriResult",
    "detect_language",
    "image_reference_to_data_url",
    "plan_route",
    "resolve_language",
]
