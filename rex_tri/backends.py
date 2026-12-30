"""Inference backends for the REX tri-model router.

The router speaks one small role-based interface (``complete(role, messages)``).
Two backends are provided:

* ``OpenAICompatBackend`` calls OpenAI-compatible ``/chat/completions`` servers
  such as LocalAI, llama.cpp server or vLLM. This is the local/self-hosted path.
* ``HuggingFaceBackend`` calls Hugging Face Inference Providers through
  ``huggingface_hub.InferenceClient``. This is the lightweight community Space
  path (no dedicated GPU needed inside the Space).

Only the standard library is imported at module import time so the router and
its tests run without ML dependencies installed.
"""
from __future__ import annotations

import base64
import json
import mimetypes
import os
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Protocol

MAX_IMAGE_BYTES = 8 * 1024 * 1024

DEFAULT_LOCAL_PORTS: dict[str, int] = {
    "coder": 8081,
    "reasoner": 8082,
    "output": 8083,
}

DEFAULT_LOCAL_MODELS: dict[str, str] = {
    "coder": "rex-coder-hi",
    "reasoner": "rex-reasoner-hi",
    "output": "rex-output-hi",
}


class BackendError(RuntimeError):
    """Raised when a role backend is unreachable or returns an unusable reply."""


class Backend(Protocol):
    def complete(
        self,
        role: str,
        messages: list[dict[str, Any]],
        *,
        max_tokens: int = 768,
        temperature: float = 0.2,
    ) -> str:
        """Return the assistant text for ``role`` given chat ``messages``."""


@dataclass(frozen=True)
class Endpoint:
    base_url: str
    model: str
    api_key: str = ""
    timeout: float = 180.0


def image_reference_to_data_url(image: str) -> str:
    """Return a URL/data-URI for a local image path, http(s) URL or data URI."""
    value = (image or "").strip()
    if not value:
        raise ValueError("Image path is empty.")
    if value.startswith(("http://", "https://", "data:image/")):
        return value
    path = Path(value)
    if not path.is_file():
        raise ValueError(f"Image file not found: {value}")
    mime = mimetypes.guess_type(path.name)[0] or "image/png"
    if not mime.startswith("image/"):
        raise ValueError(f"Unsupported image type for file: {value}")
    size = path.stat().st_size
    if size > MAX_IMAGE_BYTES:
        raise ValueError(
            f"Image is too large ({size} bytes). Keep it at or below "
            f"{MAX_IMAGE_BYTES} bytes."
        )
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def _extract_completion_text(parsed: Any, role: str, where: str) -> str:
    if not isinstance(parsed, dict):
        raise BackendError(f"{role} endpoint {where} returned a non-object JSON response.")
    choices = parsed.get("choices")
    if not isinstance(choices, list) or not choices:
        raise BackendError(f"{role} endpoint {where} returned no choices.")
    first = choices[0] if isinstance(choices[0], dict) else {}
    message = first.get("message") if isinstance(first.get("message"), dict) else {}
    content = message.get("content")
    if isinstance(content, list):
        parts: list[str] = []
        for part in content:
            if isinstance(part, dict) and part.get("type") in {"text", "output_text"}:
                text = part.get("text")
                if isinstance(text, str):
                    parts.append(text)
        content = "".join(parts)
    if not isinstance(content, str) or not content.strip():
        legacy_text = first.get("text")
        content = legacy_text if isinstance(legacy_text, str) else ""
    if not content.strip():
        raise BackendError(f"{role} endpoint {where} returned an empty completion.")
    return content.strip()


class OpenAICompatBackend:
    """Role-aware client for OpenAI-compatible chat completion servers."""

    def __init__(self, endpoints: Mapping[str, Endpoint]):
        self.endpoints: dict[str, Endpoint] = dict(endpoints)
        if not self.endpoints:
            raise ValueError("At least one endpoint is required.")

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> "OpenAICompatBackend":
        """Build endpoints from ``REX_TRI_*`` variables.

        Precedence per role:
          1. ``REX_TRI_<ROLE>_URL`` / ``_MODEL`` / ``_API_KEY``
          2. shared ``REX_TRI_BASE_URL`` + role default model name
          3. local defaults ``http://127.0.0.1:<8081|8082|8083>/v1``

        ``REX_TRI_API_KEY`` is used as the shared fallback API key. Values are
        never logged.
        """
        values = os.environ if env is None else env
        base_url = (values.get("REX_TRI_BASE_URL") or "").strip()
        shared_key = values.get("REX_TRI_API_KEY") or ""
        endpoints: dict[str, Endpoint] = {}
        for role in ("coder", "reasoner", "output"):
            upper = role.upper()
            url = (values.get(f"REX_TRI_{upper}_URL") or "").strip()
            if not url:
                url = base_url or f"http://127.0.0.1:{DEFAULT_LOCAL_PORTS[role]}/v1"
            model = (values.get(f"REX_TRI_{upper}_MODEL") or "").strip()
            if not model:
                model = DEFAULT_LOCAL_MODELS[role]
            key = values.get(f"REX_TRI_{upper}_API_KEY")
            if key is None:
                key = shared_key
            endpoints[role] = Endpoint(base_url=url, model=model, api_key=key)
        return cls(endpoints)

    def model_for(self, role: str) -> str:
        endpoint = self.endpoints.get(role)
        return endpoint.model if endpoint else ""

    def complete(
        self,
        role: str,
        messages: list[dict[str, Any]],
        *,
        max_tokens: int = 768,
        temperature: float = 0.2,
    ) -> str:
        endpoint = self.endpoints.get(role)
        if endpoint is None:
            raise BackendError(f"No endpoint configured for role '{role}'.")
        url = endpoint.base_url.rstrip("/") + "/chat/completions"
        payload = {
            "model": endpoint.model,
            "messages": messages,
            "max_tokens": int(max_tokens),
            "temperature": float(temperature),
            "stream": False,
        }
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        if endpoint.api_key:
            headers["Authorization"] = f"Bearer {endpoint.api_key}"
        request = urllib.request.Request(url, data=data, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(request, timeout=endpoint.timeout) as response:
                body = response.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:600]
            raise BackendError(
                f"{role} endpoint {url} returned HTTP {exc.code}: {detail}"
            ) from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise BackendError(
                f"{role} endpoint {url} is unreachable: {exc}"
            ) from exc
        try:
            parsed = json.loads(body)
        except json.JSONDecodeError as exc:
            raise BackendError(
                f"{role} endpoint {url} returned invalid JSON: {body[:200]}"
            ) from exc
        return _extract_completion_text(parsed, role, url)


class HuggingFaceBackend:
    """Inference Providers backend using ``huggingface_hub.InferenceClient``.

    ``huggingface_hub`` is imported lazily so the rest of the package works
    without it.
    """

    def __init__(
        self,
        models: Mapping[str, str],
        *,
        token: str | None = None,
        provider: str | None = None,
        timeout: float = 180.0,
    ):
        try:
            from huggingface_hub import InferenceClient
        except ImportError as exc:  # pragma: no cover - exercised only without hf
            raise BackendError(
                "huggingface_hub is required for the Hugging Face backend."
            ) from exc
        self.models: dict[str, str] = dict(models)
        kwargs: dict[str, Any] = {"token": token, "timeout": timeout}
        if provider:
            kwargs["provider"] = provider
        self._client = InferenceClient(**kwargs)

    def model_for(self, role: str) -> str:
        return self.models.get(role, "")

    def complete(
        self,
        role: str,
        messages: list[dict[str, Any]],
        *,
        max_tokens: int = 768,
        temperature: float = 0.2,
    ) -> str:
        model = self.models.get(role)
        if not model:
            raise BackendError(f"No Hugging Face model configured for role '{role}'.")
        try:
            output = self._client.chat_completion(
                model=model,
                messages=messages,
                max_tokens=int(max_tokens),
                temperature=float(temperature),
            )
        except Exception as exc:  # network/providers raise varied exception types
            raise BackendError(
                f"Hugging Face inference failed for {role} ({model}): {exc}"
            ) from exc
        text = ""
        try:
            content = output.choices[0].message.content
        except (AttributeError, IndexError, TypeError):
            content = None
        if isinstance(content, str):
            text = content
        elif isinstance(content, list):
            pieces: list[str] = []
            for part in content:
                if isinstance(part, dict):
                    value = part.get("text")
                else:
                    value = getattr(part, "text", None)
                if isinstance(value, str):
                    pieces.append(value)
            text = "".join(pieces)
        if not text.strip():
            raise BackendError(
                f"Hugging Face inference for {role} ({model}) returned an empty completion."
            )
        return text.strip()
