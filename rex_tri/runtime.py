"""Backend selection shared by the Gradio app and tests.

The router itself is backend-agnostic. This module chooses which backend the
app should build from environment variables:

* ``openai`` / ``local`` — self-hosted OpenAI-compatible endpoints (Mode A).
* ``hf`` — Hugging Face Inference Providers (Mode B, remote).
* ``local-models`` / ``transformers`` / ``zerogpu`` — in-process Transformers
  models loaded on a CUDA GPU (Mode C, e.g. a ZeroGPU Space).

When ``REX_TRI_BACKEND`` is unset, the app keeps its historical precedence:
OpenAI-compatible URLs win; otherwise a ZeroGPU runtime selects the local
models; otherwise Hugging Face Inference Providers is the fallback.
"""
from __future__ import annotations

import os
from typing import Any, Mapping

from .backends import HuggingFaceBackend, OpenAICompatBackend
from .config import ROLES
from .local_backend import LOCAL_BACKEND_MODES, LocalTransformersBackend

OPENAI_BACKEND_MODES = frozenset({"openai", "local"})
HF_BACKEND_MODES = frozenset({"hf", "huggingface", "inference-providers"})
KNOWN_BACKEND_MODES = (
    OPENAI_BACKEND_MODES | HF_BACKEND_MODES | LOCAL_BACKEND_MODES
)

_URL_ENV_NAMES = (
    "REX_TRI_BASE_URL",
    "REX_TRI_CODER_URL",
    "REX_TRI_REASONER_URL",
    "REX_TRI_OUTPUT_URL",
)

_TRUE_VALUES = frozenset({"1", "true", "yes", "on"})
_DEFAULT_GPU_DURATION_SECONDS = 60


def _values(env: Mapping[str, str] | None) -> Mapping[str, str]:
    return os.environ if env is None else env


def _clean(values: Mapping[str, str], name: str) -> str:
    return (values.get(name) or "").strip()


def is_zerogpu_runtime(env: Mapping[str, str] | None = None) -> bool:
    """Return True when running on a Hugging Face ZeroGPU Space."""
    values = _values(env)
    return _clean(values, "SPACES_ZERO_GPU").lower() in _TRUE_VALUES


def has_openai_endpoints(env: Mapping[str, str] | None = None) -> bool:
    """Return True when any OpenAI-compatible endpoint variable is set."""
    values = _values(env)
    return any(_clean(values, name) for name in _URL_ENV_NAMES)


def select_backend_kind(env: Mapping[str, str] | None = None) -> str:
    """Return ``"openai"``, ``"hf"`` or ``"local-models"`` for ``env``."""
    values = _values(env)
    mode = _clean(values, "REX_TRI_BACKEND").lower()
    if mode:
        if mode in OPENAI_BACKEND_MODES:
            return "openai"
        if mode in HF_BACKEND_MODES:
            return "hf"
        if mode in LOCAL_BACKEND_MODES:
            return "local-models"
        raise ValueError(
            f"Unsupported REX_TRI_BACKEND={mode!r}. Use one of: "
            "openai, local, hf, local-models, transformers, zerogpu."
        )
    if has_openai_endpoints(values):
        return "openai"
    if is_zerogpu_runtime(values):
        return "local-models"
    return "hf"


def local_gpu_duration(env: Mapping[str, str] | None = None) -> int:
    """Return the ``@spaces.GPU`` duration in seconds (default 60)."""
    values = _values(env)
    raw = _clean(values, "REX_TRI_GPU_DURATION")
    if not raw:
        return _DEFAULT_GPU_DURATION_SECONDS
    try:
        duration = int(raw)
    except ValueError as exc:
        raise ValueError("REX_TRI_GPU_DURATION must be a positive integer.") from exc
    if duration <= 0:
        raise ValueError("REX_TRI_GPU_DURATION must be a positive integer.")
    return duration


def build_backend(
    env: Mapping[str, str] | None = None,
    *,
    local_runners: Mapping[str, Any] | None = None,
) -> Any:
    """Build the configured inference backend from environment variables."""
    values = _values(env)
    kind = select_backend_kind(values)
    if kind == "openai":
        return OpenAICompatBackend.from_env(values)
    if kind == "local-models":
        return LocalTransformersBackend.from_env(values, runners=local_runners)
    token = _clean(values, "HF_TOKEN") or None
    provider = _clean(values, "REX_TRI_HF_PROVIDER") or None
    models = {
        role: _clean(values, f"REX_TRI_{role.upper()}_MODEL") or cfg.hf_repo
        for role, cfg in ROLES.items()
    }
    return HuggingFaceBackend(models, token=token, provider=provider)
