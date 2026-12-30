from __future__ import annotations

import base64
import sys
import tempfile
import types
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest import mock

from rex_tri.backends import MAX_IMAGE_BYTES, BackendError
from rex_tri.local_backend import (
    DEFAULT_LOCAL_REPOS,
    LocalTransformersBackend,
    _CausalRunner,
    _VisionRunner,
    _generation_kwargs,
    convert_messages,
    load_image_reference,
)

try:
    import PIL  # noqa: F401
except ImportError:  # pragma: no cover - Pillow is optional for unit tests
    HAS_PIL = False
else:
    HAS_PIL = True

PNG_1X1 = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk"
    "+A8AAQUBAScY42YAAAAASUVORK5CYII="
)


class _FakeIds:
    def __init__(self, ids: list[int]):
        self.ids = list(ids)
        self.moved_to: str | None = None

    @property
    def shape(self) -> tuple[int, int]:
        return (1, len(self.ids))


class _FakeInputs(dict):
    def __init__(self, ids: list[int]):
        self._ids = _FakeIds(ids)
        super().__init__(input_ids=self._ids)
        self.moved_to: str | None = None

    def to(self, device: str):
        self.moved_to = device
        self._ids.moved_to = device
        return self


class _FakeModel:
    device = "cuda:0"

    def __init__(self, new_tokens: list[int]):
        self.new_tokens = list(new_tokens)
        self.last_kwargs: dict | None = None

    def generate(self, **kwargs):
        self.last_kwargs = kwargs
        prompt_ids = list(kwargs["input_ids"].ids)
        return [prompt_ids + self.new_tokens]


class _FakeCausalTokenizer:
    pad_token_id = 0
    eos_token_id = 2

    def __init__(self):
        self.template_calls: list[dict] = []
        self.tokenize_calls: list[dict] = []
        self.decoded: tuple[list[int], bool] | None = None

    def apply_chat_template(
        self, messages, *, tokenize=False, add_generation_prompt=False
    ):
        assert tokenize is False
        self.template_calls.append(
            {
                "messages": messages,
                "add_generation_prompt": add_generation_prompt,
            }
        )
        rendered = "|".join(f"{m['role']}:{m['content']}" for m in messages)
        return rendered + ("|assistant" if add_generation_prompt else "")

    def __call__(self, prompt, *, return_tensors=None, add_special_tokens=True):
        self.tokenize_calls.append(
            {
                "prompt": prompt,
                "return_tensors": return_tensors,
                "add_special_tokens": add_special_tokens,
            }
        )
        return _FakeInputs([ord(ch) % 100 + 1 for ch in prompt])

    def decode(self, tokens, *, skip_special_tokens=True):
        self.decoded = (list(tokens), skip_special_tokens)
        return "  नमस्ते दुनिया  "


class _FakeVisionTokenizer:
    pad_token_id = 0
    eos_token_id = 2

    def __init__(self):
        self.calls: list[dict] = []
        self.decoded: tuple[list[int], bool] | None = None

    def __call__(self, prompt, *, return_tensors=None, add_special_tokens=True):
        self.calls.append(
            {
                "prompt": prompt,
                "return_tensors": return_tensors,
                "add_special_tokens": add_special_tokens,
            }
        )
        return _FakeInputs([ord(ch) % 100 + 1 for ch in prompt])

    def decode(self, tokens, *, skip_special_tokens=True):
        self.decoded = (list(tokens), skip_special_tokens)
        return " vision answer "


class _FakeVisionProcessor:
    def __init__(self):
        self.tokenizer = _FakeVisionTokenizer()
        self.template_calls: list[dict] = []
        self.call_args: list[dict] = []

    def apply_chat_template(
        self, messages, *, tokenize=False, add_generation_prompt=False
    ):
        assert tokenize is False
        self.template_calls.append(
            {
                "messages": messages,
                "add_generation_prompt": add_generation_prompt,
            }
        )
        chunks: list[str] = []
        has_image = False
        for message in messages:
            content = message.get("content")
            if isinstance(content, str):
                chunks.append(content)
            elif isinstance(content, list):
                for block in content:
                    if not isinstance(block, dict):
                        continue
                    if block.get("type") == "image":
                        has_image = True
                    elif block.get("type") == "text":
                        chunks.append(str(block.get("text", "")))
        image_part = "<|vision_start|><|image_pad|><|vision_end|>" if has_image else ""
        return (
            f"<|im_start|>user\n{image_part}{' '.join(chunks)}<|im_end|>\n"
            "<|im_start|>assistant\n"
        )

    def __call__(self, *, text=None, images=None, return_tensors=None):
        self.call_args.append(
            {"text": text, "images": images, "return_tensors": return_tensors}
        )
        return _FakeInputs([ord(ch) % 100 + 1 for ch in text])


def _fake_torch(*, cuda_available=True):
    @contextmanager
    def inference_mode():
        yield

    return types.SimpleNamespace(
        inference_mode=inference_mode,
        float16="float16",
        float32="float32",
        cuda=types.SimpleNamespace(is_available=lambda: cuda_available),
    )


class ConvertMessagesTests(unittest.TestCase):
    def test_string_and_text_list_content(self):
        converted, images = convert_messages(
            [
                {"role": "system", "content": "You are REX."},
                {"role": "user", "content": "नमस्ते"},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": "line1"},
                        {"type": "input_text", "text": "line2"},
                        "plain",
                    ],
                },
                {"role": "assistant", "content": None},
            ]
        )
        self.assertEqual(images, [])
        self.assertEqual(
            converted,
            [
                {"role": "system", "content": "You are REX."},
                {"role": "user", "content": "नमस्ते"},
                {"role": "user", "content": "line1\nline2\nplain"},
                {"role": "assistant", "content": ""},
            ],
        )

    def test_image_blocks_are_decoded_before_text(self):
        loaded: list[str] = []

        def loader(ref: str):
            loaded.append(ref)
            return f"IMG:{ref}"

        converted, images = convert_messages(
            [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": "what is in these?"},
                        {
                            "type": "image_url",
                            "image_url": {"url": "data:image/png;base64,AAAA"},
                        },
                        {"type": "input_image", "image": "https://example.com/a.png"},
                    ],
                }
            ],
            image_loader=loader,
        )
        self.assertEqual(
            loaded,
            ["data:image/png;base64,AAAA", "https://example.com/a.png"],
        )
        self.assertEqual(images, ["IMG:data:image/png;base64,AAAA", "IMG:https://example.com/a.png"])
        self.assertEqual(
            converted,
            [
                {
                    "role": "user",
                    "content": [
                        {"type": "image", "image": "IMG:data:image/png;base64,AAAA"},
                        {"type": "image", "image": "IMG:https://example.com/a.png"},
                        {"type": "text", "text": "what is in these?"},
                    ],
                }
            ],
        )

    def test_image_only_message_has_no_text_block(self):
        converted, images = convert_messages(
            [
                {
                    "role": "user",
                    "content": [
                        {"type": "image_url", "image_url": "data:image/png;base64,AAAA"}
                    ],
                }
            ],
            image_loader=lambda ref: "IMG",
        )
        self.assertEqual(images, ["IMG"])
        self.assertEqual(
            converted,
            [{"role": "user", "content": [{"type": "image", "image": "IMG"}]}],
        )


@unittest.skipUnless(HAS_PIL, "Pillow is not installed")
class LoadImageReferenceTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_data_url_and_local_file_load_as_rgb(self):
        payload = base64.b64encode(PNG_1X1).decode("ascii")
        data_image = load_image_reference(f"data:image/png;base64,{payload}")
        self.assertEqual(data_image.mode, "RGB")
        self.assertEqual(data_image.size, (1, 1))

        path = self.tmp_path / "tiny.png"
        path.write_bytes(PNG_1X1)
        file_image = load_image_reference(str(path))
        self.assertEqual(file_image.mode, "RGB")
        self.assertEqual(file_image.size, (1, 1))

    def test_rejects_empty_missing_non_image_and_bad_data(self):
        with self.assertRaises(ValueError):
            load_image_reference("  ")
        with self.assertRaises(ValueError):
            load_image_reference(str(self.tmp_path / "missing.png"))

        notes = self.tmp_path / "notes.txt"
        notes.write_text("not an image", encoding="utf-8")
        with self.assertRaises(ValueError):
            load_image_reference(str(notes))

        with self.assertRaises(ValueError):
            load_image_reference("data:image/png;base64,")
        with self.assertRaises(ValueError):
            load_image_reference("data:image/png;plain,abc")
        with self.assertRaises(ValueError):
            load_image_reference("data:image/png;base64,AAAA")

    def test_rejects_oversized_data_url_before_decoding(self):
        oversized = "A" * (((MAX_IMAGE_BYTES + 2) // 3) * 4 + 5)
        with self.assertRaises(ValueError) as ctx:
            load_image_reference(f"data:image/png;base64,{oversized}")
        self.assertIn("too large", str(ctx.exception))

    def test_remote_url_checks_content_type_and_size(self):
        class FakeResponse:
            def __init__(self, body: bytes, content_type: str):
                self._body = body
                self.headers = {"Content-Type": content_type}

            def read(self, amount: int = -1) -> bytes:
                return self._body[:amount] if amount >= 0 else self._body

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        with mock.patch(
            "rex_tri.local_backend.urllib.request.urlopen",
            return_value=FakeResponse(PNG_1X1, "image/png"),
        ):
            image = load_image_reference("https://example.com/chart.png")
            self.assertEqual(image.size, (1, 1))

        with mock.patch(
            "rex_tri.local_backend.urllib.request.urlopen",
            return_value=FakeResponse(b"<html></html>", "text/html"),
        ):
            with self.assertRaises(ValueError) as ctx:
                load_image_reference("https://example.com/not-image")
            self.assertIn("image content type", str(ctx.exception))

        with mock.patch(
            "rex_tri.local_backend.urllib.request.urlopen",
            return_value=FakeResponse(b"x" * (MAX_IMAGE_BYTES + 1), "image/png"),
        ):
            with self.assertRaises(ValueError) as ctx:
                load_image_reference("https://example.com/huge.png")
            self.assertIn("too large", str(ctx.exception))


class RunnerTests(unittest.TestCase):
    def test_generation_kwargs_greedy_and_sampling(self):
        greedy = _generation_kwargs(
            max_new_tokens=12, temperature=0.0, pad_token_id=0
        )
        self.assertEqual(
            greedy, {"max_new_tokens": 12, "pad_token_id": 0, "do_sample": False}
        )
        sampled = _generation_kwargs(
            max_new_tokens=8, temperature=0.3, pad_token_id=2
        )
        self.assertEqual(sampled["max_new_tokens"], 8)
        self.assertEqual(sampled["pad_token_id"], 2)
        self.assertIs(sampled["do_sample"], True)
        self.assertAlmostEqual(sampled["temperature"], 0.3)
        self.assertAlmostEqual(sampled["top_p"], 0.9)

    def test_causal_runner_flattens_content_and_caps_tokens(self):
        tokenizer = _FakeCausalTokenizer()
        model = _FakeModel([11, 12, 13])
        runner = _CausalRunner(model, tokenizer, max_new_tokens=20)
        messages = [
            {"role": "system", "content": "sys"},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": "hello"},
                    {"type": "text", "text": "world"},
                ],
            },
        ]
        with mock.patch.dict(sys.modules, {"torch": _fake_torch()}):
            text = runner.generate(
                messages, ["ignored"], max_tokens=999, temperature=0.2
            )
        self.assertEqual(text, "नमस्ते दुनिया")
        self.assertEqual(
            tokenizer.template_calls[0]["messages"],
            [
                {"role": "system", "content": "sys"},
                {"role": "user", "content": "hello\nworld"},
            ],
        )
        self.assertIs(tokenizer.template_calls[0]["add_generation_prompt"], True)
        self.assertFalse(tokenizer.tokenize_calls[0]["add_special_tokens"])
        self.assertEqual(tokenizer.tokenize_calls[0]["return_tensors"], "pt")
        self.assertEqual(tokenizer.decoded, ([11, 12, 13], True))
        kwargs = model.last_kwargs
        self.assertEqual(kwargs["max_new_tokens"], 20)
        self.assertIs(kwargs["do_sample"], True)
        self.assertAlmostEqual(kwargs["temperature"], 0.2)
        self.assertEqual(kwargs["input_ids"].moved_to, "cuda:0")

    def test_causal_runner_greedy_when_temperature_zero(self):
        tokenizer = _FakeCausalTokenizer()
        model = _FakeModel([7])
        runner = _CausalRunner(model, tokenizer, max_new_tokens=20)
        with mock.patch.dict(sys.modules, {"torch": _fake_torch()}):
            runner.generate(
                [{"role": "user", "content": "hi"}],
                [],
                max_tokens=5,
                temperature=0.0,
            )
        self.assertEqual(model.last_kwargs["max_new_tokens"], 5)
        self.assertIs(model.last_kwargs["do_sample"], False)

    def test_vision_runner_with_images_uses_processor(self):
        processor = _FakeVisionProcessor()
        model = _FakeModel([22, 23])
        runner = _VisionRunner(model, processor, max_new_tokens=30)
        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "image", "image": "PIL"},
                    {"type": "text", "text": "describe"},
                ],
            }
        ]
        with mock.patch.dict(sys.modules, {"torch": _fake_torch()}):
            text = runner.generate(
                messages, ["PIL"], max_tokens=100, temperature=0.0
            )
        self.assertEqual(text, "vision answer")
        self.assertIs(processor.template_calls[0]["add_generation_prompt"], True)
        call = processor.call_args[0]
        self.assertIn("<|image_pad|>", call["text"])
        self.assertEqual(call["images"], ["PIL"])
        self.assertEqual(call["return_tensors"], "pt")
        self.assertEqual(processor.tokenizer.calls, [])
        self.assertEqual(processor.tokenizer.decoded, ([22, 23], True))
        self.assertEqual(model.last_kwargs["max_new_tokens"], 30)
        self.assertEqual(model.last_kwargs["input_ids"].moved_to, "cuda:0")

    def test_vision_runner_text_only_uses_tokenizer_not_tokenize_true(self):
        processor = _FakeVisionProcessor()
        model = _FakeModel([31])
        runner = _VisionRunner(model, processor, max_new_tokens=30)
        messages = [{"role": "user", "content": "सिर्फ टेक्स्ट"}]
        with mock.patch.dict(sys.modules, {"torch": _fake_torch()}):
            text = runner.generate(
                messages, [], max_tokens=12, temperature=0.4
            )
        self.assertEqual(text, "vision answer")
        self.assertEqual(processor.call_args, [])
        self.assertEqual(len(processor.tokenizer.calls), 1)
        self.assertFalse(processor.tokenizer.calls[0]["add_special_tokens"])
        self.assertEqual(processor.tokenizer.calls[0]["return_tensors"], "pt")
        self.assertIn("सिर्फ टेक्स्ट", processor.tokenizer.calls[0]["prompt"])
        self.assertEqual(model.last_kwargs["max_new_tokens"], 12)
        self.assertIs(model.last_kwargs["do_sample"], True)


class _FakeRunner:
    def __init__(self, reply):
        self.reply = reply
        self.calls: list[dict] = []

    def generate(self, messages, images, *, max_tokens, temperature):
        self.calls.append(
            {
                "messages": messages,
                "images": images,
                "max_tokens": max_tokens,
                "temperature": temperature,
            }
        )
        if isinstance(self.reply, Exception):
            raise self.reply
        return self.reply


class LocalTransformersBackendTests(unittest.TestCase):
    def test_complete_converts_messages_and_returns_runner_text(self):
        runner = _FakeRunner("  local reply  ")
        backend = LocalTransformersBackend(
            DEFAULT_LOCAL_REPOS,
            max_new_tokens=64,
            runners={"coder": runner, "reasoner": _FakeRunner("r"), "output": _FakeRunner("o")},
        )
        text = backend.complete(
            "coder",
            [{"role": "user", "content": "नमस्ते"}],
            max_tokens=12,
            temperature=0.1,
        )
        self.assertEqual(text, "local reply")
        self.assertEqual(backend.model_for("coder"), DEFAULT_LOCAL_REPOS["coder"])
        self.assertEqual(
            runner.calls,
            [
                {
                    "messages": [{"role": "user", "content": "नमस्ते"}],
                    "images": [],
                    "max_tokens": 12,
                    "temperature": 0.1,
                }
            ],
        )

    def test_invalid_runner_output_and_missing_runner_raise_backend_error(self):
        backend = LocalTransformersBackend(
            DEFAULT_LOCAL_REPOS,
            runners={"coder": _FakeRunner("   ")},
        )
        with self.assertRaises(BackendError) as ctx:
            backend.complete("coder", [{"role": "user", "content": "hi"}])
        self.assertIn("empty completion", str(ctx.exception))
        with self.assertRaises(BackendError) as ctx:
            backend.complete("reasoner", [{"role": "user", "content": "hi"}])
        self.assertIn("No local model runner", str(ctx.exception))

    def test_runner_exception_is_wrapped_with_role_and_repo(self):
        backend = LocalTransformersBackend(
            {"coder": "owner/repo-coder"},
            runners={"coder": _FakeRunner(RuntimeError("boom"))},
        )
        with self.assertRaises(BackendError) as ctx:
            backend.complete("coder", [{"role": "user", "content": "hi"}])
        message = str(ctx.exception)
        self.assertIn("coder", message)
        self.assertIn("owner/repo-coder", message)
        self.assertIn("boom", message)

    def test_constructor_validates_max_new_tokens(self):
        with self.assertRaises(ValueError):
            LocalTransformersBackend(
                DEFAULT_LOCAL_REPOS, max_new_tokens=0, runners={}
            )

    def test_from_env_defaults_overrides_and_validation(self):
        backend = LocalTransformersBackend.from_env(
            {
                "REX_TRI_CODER_MODEL": "me/coder",
                "REX_TRI_OUTPUT_MODEL": "me/output",
                "REX_TRI_LOCAL_MAX_NEW_TOKENS": "123",
            },
            runners={},
        )
        self.assertEqual(backend.model_for("coder"), "me/coder")
        self.assertEqual(
            backend.model_for("reasoner"), DEFAULT_LOCAL_REPOS["reasoner"]
        )
        self.assertEqual(backend.model_for("output"), "me/output")
        self.assertEqual(backend.max_new_tokens, 123)

        defaults = LocalTransformersBackend.from_env({}, runners={})
        for role, repo in DEFAULT_LOCAL_REPOS.items():
            self.assertEqual(defaults.model_for(role), repo)

        with self.assertRaises(ValueError):
            LocalTransformersBackend.from_env(
                {"REX_TRI_LOCAL_MAX_NEW_TOKENS": "not-a-number"}, runners={}
            )
        with self.assertRaises(ValueError):
            LocalTransformersBackend.from_env(
                {"REX_TRI_LOCAL_MAX_NEW_TOKENS": "-5"}, runners={}
            )

    def test_load_runners_uses_vision_class_for_reasoner_and_causal_for_others(self):
        class FakeLoadedModel:
            instances: list["FakeLoadedModel"] = []
            loaded_ids: list[str] = []

            def __init__(self, model_id: str, **kwargs):
                self.model_id = model_id
                self.kwargs = kwargs
                self.device = "cpu"
                self.moved_to: str | None = None
                self.evaluated = False

            @classmethod
            def from_pretrained(cls, model_id: str, **kwargs):
                cls.loaded_ids.append(model_id)
                obj = cls(model_id, **kwargs)
                cls.instances.append(obj)
                return obj

            def to(self, device: str):
                self.moved_to = device
                self.device = device
                return self

            def eval(self):
                self.evaluated = True
                return self

        class FakeCausalModel(FakeLoadedModel):
            instances: list = []
            loaded_ids: list[str] = []

        class FakeVisionModel(FakeLoadedModel):
            instances: list = []
            loaded_ids: list[str] = []

        class FakeAutoTokenizer:
            loaded_ids: list[str] = []

            @classmethod
            def from_pretrained(cls, model_id: str, **kwargs):
                cls.loaded_ids.append(model_id)
                return _FakeCausalTokenizer()

        class FakeAutoProcessor:
            loaded_ids: list[str] = []

            @classmethod
            def from_pretrained(cls, model_id: str, **kwargs):
                cls.loaded_ids.append(model_id)
                return _FakeVisionProcessor()

        fake_transformers = types.SimpleNamespace(
            AutoModelForCausalLM=FakeCausalModel,
            AutoModelForImageTextToText=FakeVisionModel,
            AutoProcessor=FakeAutoProcessor,
            AutoTokenizer=FakeAutoTokenizer,
        )
        with mock.patch.dict(
            sys.modules,
            {"torch": _fake_torch(cuda_available=True), "transformers": fake_transformers},
        ):
            backend = LocalTransformersBackend(
                {
                    "coder": "org/coder",
                    "reasoner": "org/reasoner",
                    "output": "org/output",
                },
                max_new_tokens=77,
            )
        self.assertEqual(set(backend._runners), {"coder", "reasoner", "output"})
        self.assertEqual(FakeCausalModel.loaded_ids, ["org/coder", "org/output"])
        self.assertEqual(FakeVisionModel.loaded_ids, ["org/reasoner"])
        self.assertEqual(FakeAutoProcessor.loaded_ids, ["org/reasoner"])
        self.assertEqual(FakeAutoTokenizer.loaded_ids, ["org/coder", "org/output"])
        for model in FakeCausalModel.instances + FakeVisionModel.instances:
            self.assertEqual(model.kwargs["torch_dtype"], "float16")
            self.assertIs(model.kwargs["low_cpu_mem_usage"], True)
            self.assertEqual(model.moved_to, "cuda")
            self.assertIs(model.evaluated, True)
        self.assertEqual(backend._runners["coder"].max_new_tokens, 77)
        self.assertEqual(backend._runners["reasoner"].max_new_tokens, 77)

    def test_load_runners_falls_back_to_cpu_float32(self):
        class FakeModel:
            loaded_kwargs: list[dict] = []

            @classmethod
            def from_pretrained(cls, model_id: str, **kwargs):
                cls.loaded_kwargs.append(kwargs)
                obj = cls()
                obj.device = "cpu"
                return obj

            def to(self, device: str):
                self.device = device
                return self

            def eval(self):
                return self

        class FakeTokenizer:
            @classmethod
            def from_pretrained(cls, model_id: str, **kwargs):
                return _FakeCausalTokenizer()

        class FakeProcessor:
            @classmethod
            def from_pretrained(cls, model_id: str, **kwargs):
                return _FakeVisionProcessor()

        fake_transformers = types.SimpleNamespace(
            AutoModelForCausalLM=FakeModel,
            AutoModelForImageTextToText=FakeModel,
            AutoProcessor=FakeProcessor,
            AutoTokenizer=FakeTokenizer,
        )
        with mock.patch.dict(
            sys.modules,
            {"torch": _fake_torch(cuda_available=False), "transformers": fake_transformers},
        ):
            LocalTransformersBackend(
                {"coder": "c", "reasoner": "r", "output": "o"}, max_new_tokens=10
            )
        self.assertTrue(all(k["torch_dtype"] == "float32" for k in FakeModel.loaded_kwargs))

    def test_load_runners_missing_ml_dependencies_is_backend_error(self):
        with mock.patch.dict(sys.modules, {"torch": None}):
            with self.assertRaises(BackendError) as ctx:
                LocalTransformersBackend(DEFAULT_LOCAL_REPOS, max_new_tokens=10)
        self.assertIn("requires torch and transformers", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
