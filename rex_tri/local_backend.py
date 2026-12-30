"""In-process Transformers backend for the REX tri-model team.

This backend loads the three role models on one CUDA GPU (for example a
Hugging Face ZeroGPU Space) and generates locally with ``transformers``. It is
the fallback when the custom fine-tuned repos are not served by an external
OpenAI-compatible endpoint or by Hugging Face Inference Providers.

Heavy ML imports (``torch``, ``transformers``, ``PIL``) are lazy so the rest of
the package and its unit tests still work without ML dependencies installed.
"""
from __future__ import annotations

import base64
import binascii
import io
import os
import urllib.request
from pathlib import Path
from typing import Any, Callable, Mapping, Protocol

from .backends import MAX_IMAGE_BYTES, BackendError
from .config import ROLES

LOCAL_BACKEND_MODES = frozenset({"local-models", "transformers", "zerogpu"})

# Models published from this workspace's actual Kaggle run. Override per role
# with REX_TRI_<ROLE>_MODEL (or edit the Space variables) if you publish under
# a different Hugging Face account.
DEFAULT_LOCAL_REPOS: dict[str, str] = {
    "coder": "Atinl99/qwen-coder-3b-hindi",
    "reasoner": "Atinl99/qwen25-vl-3b-hindi",
    "output": "Atinl99/qwen-output-15b-hindi",
}


class _Runner(Protocol):
    def generate(
        self,
        messages: list[dict[str, Any]],
        images: list[Any],
        *,
        max_tokens: int,
        temperature: float,
    ) -> str: ...


def _text_from_content(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict):
                item_type = item.get("type")
                if item_type in {"text", "input_text", "output_text"}:
                    value = item.get("text")
                    if isinstance(value, str):
                        parts.append(value)
        return "\n".join(part for part in parts if part)
    return ""


def load_image_reference(reference: str) -> Any:
    """Load a data URL, http(s) URL or local path into an RGB PIL image."""
    try:
        from PIL import Image
    except ImportError as exc:  # pragma: no cover - exercised only without pillow
        raise BackendError("Pillow is required to decode images for local vision.") from exc

    value = (reference or "").strip()
    if not value:
        raise ValueError("Image reference is empty.")
    if value.startswith("data:"):
        header, _, payload = value.partition(",")
        if ";base64" not in header.lower() or not payload:
            raise ValueError("Only base64 data URLs are supported for local images.")
        compact = "".join(payload.split())
        max_encoded = ((MAX_IMAGE_BYTES + 2) // 3) * 4 + 4
        if len(compact) > max_encoded:
            raise ValueError(
                f"Image is too large (>{MAX_IMAGE_BYTES} bytes). Keep it at or "
                f"below {MAX_IMAGE_BYTES} bytes."
            )
        try:
            raw = base64.b64decode(compact, validate=False)
        except (binascii.Error, ValueError) as exc:
            raise ValueError("Invalid base64 image data URL.") from exc
        if len(raw) > MAX_IMAGE_BYTES:
            raise ValueError(
                f"Image is too large ({len(raw)} bytes). Keep it at or below "
                f"{MAX_IMAGE_BYTES} bytes."
            )
        source: Any = io.BytesIO(raw)
    elif value.startswith(("http://", "https://")):
        try:
            with urllib.request.urlopen(value, timeout=20) as response:  # noqa: S310
                content_type = response.headers.get("Content-Type", "")
                if content_type and not content_type.lower().startswith("image/"):
                    raise ValueError("Image URL did not return an image content type.")
                raw = response.read(MAX_IMAGE_BYTES + 1)
        except ValueError:
            raise
        except Exception as exc:
            raise ValueError(f"Could not download image: {exc}") from exc
        if len(raw) > MAX_IMAGE_BYTES:
            raise ValueError(
                f"Image is too large (> {MAX_IMAGE_BYTES} bytes) for local vision."
            )
        source = io.BytesIO(raw)
    else:
        path = Path(value)
        if not path.is_file():
            raise ValueError(f"Image file not found: {value}")
        if path.stat().st_size > MAX_IMAGE_BYTES:
            raise ValueError(
                f"Image is too large ({path.stat().st_size} bytes). Keep it at or "
                f"below {MAX_IMAGE_BYTES} bytes."
            )
        source = path
    try:
        with Image.open(source) as image:
            return image.convert("RGB")
    except Exception as exc:
        raise ValueError(f"Could not decode image: {exc}") from exc


def convert_messages(
    messages: list[dict[str, Any]],
    *,
    image_loader: Callable[[str], Any] | None = None,
) -> tuple[list[dict[str, Any]], list[Any]]:
    """Convert OpenAI-style chat messages into Transformers chat-template form.

    Image blocks (``image_url`` data URLs or HTTP URLs) become Qwen2.5-VL style
    ``{"type": "image", "image": <PIL>}`` blocks and a flat image list for the
    processor. Text-only messages keep plain string content.
    """
    loader = image_loader or load_image_reference
    converted: list[dict[str, Any]] = []
    images: list[Any] = []
    for raw in messages:
        role = str(raw.get("role") or "user")
        content = raw.get("content")
        if isinstance(content, str) or content is None:
            converted.append({"role": role, "content": content or ""})
            continue
        if not isinstance(content, list):
            converted.append({"role": role, "content": _text_from_content(content)})
            continue
        texts: list[str] = []
        message_images: list[Any] = []
        for item in content:
            if isinstance(item, str):
                texts.append(item)
                continue
            if not isinstance(item, dict):
                continue
            item_type = item.get("type")
            if item_type in {"text", "input_text", "output_text"}:
                text = item.get("text")
                if isinstance(text, str):
                    texts.append(text)
            elif item_type in {"image_url", "input_image"}:
                reference = item.get("image_url", item.get("image"))
                if isinstance(reference, dict):
                    reference = reference.get("url") or reference.get("path")
                if isinstance(reference, str) and reference.strip():
                    image = loader(reference.strip())
                    message_images.append(image)
                    images.append(image)
        text = "\n".join(part for part in texts if part)
        if message_images:
            blocks: list[dict[str, Any]] = [
                {"type": "image", "image": image} for image in message_images
            ]
            if text:
                blocks.append({"type": "text", "text": text})
            converted.append({"role": role, "content": blocks})
        else:
            converted.append({"role": role, "content": text})
    return converted, images


def _generation_kwargs(
    *,
    max_new_tokens: int,
    temperature: float,
    pad_token_id: int | None,
) -> dict[str, Any]:
    kwargs: dict[str, Any] = {"max_new_tokens": int(max_new_tokens)}
    if pad_token_id is not None:
        kwargs["pad_token_id"] = int(pad_token_id)
    if temperature and float(temperature) > 0:
        kwargs.update(
            do_sample=True,
            temperature=float(temperature),
            top_p=0.9,
        )
    else:
        kwargs["do_sample"] = False
    return kwargs


class _CausalRunner:
    def __init__(self, model: Any, tokenizer: Any, *, max_new_tokens: int):
        self.model = model
        self.tokenizer = tokenizer
        self.max_new_tokens = max_new_tokens

    def generate(
        self,
        messages: list[dict[str, Any]],
        images: list[Any],
        *,
        max_tokens: int,
        temperature: float,
    ) -> str:
        import torch

        text_messages = [
            {"role": item["role"], "content": _text_from_content(item.get("content"))}
            for item in messages
        ]
        prompt = self.tokenizer.apply_chat_template(
            text_messages,
            tokenize=False,
            add_generation_prompt=True,
        )
        inputs = self.tokenizer(prompt, return_tensors="pt", add_special_tokens=False)
        inputs = inputs.to(self.model.device)
        prompt_length = int(inputs["input_ids"].shape[-1])
        kwargs = _generation_kwargs(
            max_new_tokens=min(int(max_tokens), self.max_new_tokens),
            temperature=temperature,
            pad_token_id=self.tokenizer.pad_token_id or self.tokenizer.eos_token_id,
        )
        with torch.inference_mode():
            output = self.model.generate(**inputs, **kwargs)
        new_tokens = output[0][prompt_length:]
        return self.tokenizer.decode(new_tokens, skip_special_tokens=True).strip()


class _VisionRunner:
    def __init__(self, model: Any, processor: Any, *, max_new_tokens: int):
        self.model = model
        self.processor = processor
        self.tokenizer = processor.tokenizer
        self.max_new_tokens = max_new_tokens

    def generate(
        self,
        messages: list[dict[str, Any]],
        images: list[Any],
        *,
        max_tokens: int,
        temperature: float,
    ) -> str:
        import torch

        prompt = self.processor.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True,
        )
        if images:
            inputs = self.processor(
                text=prompt,
                images=images,
                return_tensors="pt",
            ).to(self.model.device)
        else:
            # Text-only Qwen2.5-VL path avoids the transformers 4.x processor
            # tokenize=True bug on plain-string message content.
            inputs = self.tokenizer(
                prompt,
                return_tensors="pt",
                add_special_tokens=False,
            ).to(self.model.device)
        prompt_length = int(inputs["input_ids"].shape[-1])
        kwargs = _generation_kwargs(
            max_new_tokens=min(int(max_tokens), self.max_new_tokens),
            temperature=temperature,
            pad_token_id=self.tokenizer.pad_token_id or self.tokenizer.eos_token_id,
        )
        with torch.inference_mode():
            output = self.model.generate(**inputs, **kwargs)
        new_tokens = output[0][prompt_length:]
        return self.tokenizer.decode(new_tokens, skip_special_tokens=True).strip()


class LocalTransformersBackend:
    """Run all three role models in-process on one CUDA device."""

    def __init__(
        self,
        models: Mapping[str, str],
        *,
        max_new_tokens: int = 384,
        device: str | None = None,
        runners: Mapping[str, _Runner] | None = None,
    ):
        self.models: dict[str, str] = {role: str(models.get(role, "")) for role in ROLES}
        if max_new_tokens <= 0:
            raise ValueError("max_new_tokens must be positive.")
        self.max_new_tokens = int(max_new_tokens)
        if runners is not None:
            self._runners: dict[str, _Runner] = dict(runners)
        else:
            self._runners = self._load_runners(device=device)

    @classmethod
    def from_env(
        cls,
        env: Mapping[str, str] | None = None,
        *,
        runners: Mapping[str, _Runner] | None = None,
    ) -> "LocalTransformersBackend":
        values = os.environ if env is None else env
        models: dict[str, str] = {}
        for role in ROLES:
            override = (values.get(f"REX_TRI_{role.upper()}_MODEL") or "").strip()
            models[role] = override or DEFAULT_LOCAL_REPOS[role]
        raw_max = (values.get("REX_TRI_LOCAL_MAX_NEW_TOKENS") or "384").strip()
        try:
            max_new_tokens = int(raw_max)
        except ValueError as exc:
            raise ValueError(
                "REX_TRI_LOCAL_MAX_NEW_TOKENS must be an integer."
            ) from exc
        device = (values.get("REX_TRI_LOCAL_DEVICE") or "").strip() or None
        return cls(
            models,
            max_new_tokens=max_new_tokens,
            device=device,
            runners=runners,
        )

    def _load_runners(self, *, device: str | None) -> dict[str, _Runner]:
        try:
            import torch
            from transformers import (
                AutoModelForCausalLM,
                AutoModelForImageTextToText,
                AutoProcessor,
                AutoTokenizer,
            )
        except ImportError as exc:  # pragma: no cover - depends on Space env
            raise BackendError(
                "The local Transformers backend requires torch and transformers. "
                "Install them on the GPU host or Space."
            ) from exc

        target_device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        dtype = torch.float16 if target_device.startswith("cuda") else torch.float32
        runners: dict[str, _Runner] = {}
        for role in ("coder", "reasoner", "output"):
            model_id = self.models.get(role)
            if not model_id:
                raise BackendError(f"No local model configured for role '{role}'.")
            if role == "reasoner":
                processor = AutoProcessor.from_pretrained(model_id)
                model = AutoModelForImageTextToText.from_pretrained(
                    model_id,
                    torch_dtype=dtype,
                    low_cpu_mem_usage=True,
                ).to(target_device).eval()
                runners[role] = _VisionRunner(
                    model, processor, max_new_tokens=self.max_new_tokens
                )
            else:
                tokenizer = AutoTokenizer.from_pretrained(model_id)
                model = AutoModelForCausalLM.from_pretrained(
                    model_id,
                    torch_dtype=dtype,
                    low_cpu_mem_usage=True,
                ).to(target_device).eval()
                runners[role] = _CausalRunner(
                    model, tokenizer, max_new_tokens=self.max_new_tokens
                )
        return runners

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
        runner = self._runners.get(role)
        if runner is None:
            raise BackendError(f"No local model runner configured for role '{role}'.")
        try:
            converted, images = convert_messages(messages)
        except Exception as exc:
            raise BackendError(f"Could not prepare input for {role}: {exc}") from exc
        try:
            text = runner.generate(
                converted,
                images,
                max_tokens=min(int(max_tokens), self.max_new_tokens),
                temperature=temperature,
            )
        except BackendError:
            raise
        except Exception as exc:
            model_id = self.models.get(role, "")
            raise BackendError(
                f"Local inference failed for {role} ({model_id}): {exc}"
            ) from exc
        if not isinstance(text, str) or not text.strip():
            raise BackendError(
                f"Local inference for {role} ({self.models.get(role, '')}) "
                "returned an empty completion."
            )
        return text.strip()
