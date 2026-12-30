from __future__ import annotations

import base64
import json
import sys
import tempfile
import threading
import types
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from rex_tri.backends import (
    MAX_IMAGE_BYTES,
    BackendError,
    Endpoint,
    HuggingFaceBackend,
    OpenAICompatBackend,
    _extract_completion_text,
    image_reference_to_data_url,
)

PNG_1X1 = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk"
    "+A8AAQUBAScY42YAAAAASUVORK5CYII="
)


class _FakeOpenAIHandler(BaseHTTPRequestHandler):
    requests: list[dict] = []
    status = 200
    response_body: dict = {"choices": [{"message": {"content": "  namaste  "}}]}

    def do_POST(self):  # noqa: N802 - stdlib naming
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length)
        type(self).requests.append(
            {
                "path": self.path,
                "body": json.loads(raw.decode("utf-8")),
                "authorization": self.headers.get("Authorization"),
                "content_type": self.headers.get("Content-Type"),
            }
        )
        payload = json.dumps(type(self).response_body).encode("utf-8")
        self.send_response(type(self).status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, fmt, *args):  # keep test output quiet
        return


class OpenAICompatBackendTests(unittest.TestCase):
    def setUp(self):
        _FakeOpenAIHandler.requests = []
        _FakeOpenAIHandler.status = 200
        _FakeOpenAIHandler.response_body = {
            "choices": [{"message": {"content": "  namaste  "}}]
        }
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), _FakeOpenAIHandler)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)

    def _backend(self, api_key="test-key"):
        return OpenAICompatBackend(
            {
                "coder": Endpoint(
                    base_url=f"http://127.0.0.1:{self.port}/v1",
                    model="rex-coder-hi",
                    api_key=api_key,
                    timeout=10,
                )
            }
        )

    def test_complete_sends_payload_and_parses_content(self):
        backend = self._backend()
        messages = [{"role": "user", "content": "नमस्ते"}]
        text = backend.complete(
            "coder", messages, max_tokens=123, temperature=0.1
        )
        self.assertEqual(text, "namaste")
        self.assertEqual(backend.model_for("coder"), "rex-coder-hi")
        self.assertEqual(len(_FakeOpenAIHandler.requests), 1)
        request = _FakeOpenAIHandler.requests[0]
        self.assertEqual(request["path"], "/v1/chat/completions")
        self.assertEqual(request["authorization"], "Bearer test-key")
        self.assertEqual(request["content_type"], "application/json")
        self.assertEqual(request["body"]["model"], "rex-coder-hi")
        self.assertEqual(request["body"]["messages"], messages)
        self.assertEqual(request["body"]["max_tokens"], 123)
        self.assertAlmostEqual(request["body"]["temperature"], 0.1)
        self.assertIs(request["body"]["stream"], False)

    def test_complete_without_api_key_omits_authorization(self):
        backend = self._backend(api_key="")
        backend.complete("coder", [{"role": "user", "content": "hi"}])
        self.assertIsNone(_FakeOpenAIHandler.requests[0]["authorization"])

    def test_http_error_is_wrapped_without_leaking_key(self):
        _FakeOpenAIHandler.status = 500
        _FakeOpenAIHandler.response_body = {"error": "upstream exploded"}
        backend = self._backend(api_key="super-secret-key")
        with self.assertRaises(BackendError) as ctx:
            backend.complete("coder", [{"role": "user", "content": "hi"}])
        message = str(ctx.exception)
        self.assertIn("HTTP 500", message)
        self.assertIn("upstream exploded", message)
        self.assertNotIn("super-secret-key", message)

    def test_unreachable_endpoint_is_wrapped(self):
        backend = OpenAICompatBackend(
            {
                "coder": Endpoint(
                    base_url="http://127.0.0.1:1/v1", model="m", timeout=2
                )
            }
        )
        with self.assertRaises(BackendError):
            backend.complete("coder", [{"role": "user", "content": "hi"}])

    def test_missing_role_raises(self):
        backend = self._backend()
        with self.assertRaises(BackendError):
            backend.complete("reasoner", [{"role": "user", "content": "hi"}])

    def test_from_env_precedence_and_defaults(self):
        backend = OpenAICompatBackend.from_env(
            {
                "REX_TRI_BASE_URL": "http://127.0.0.1:9000/v1",
                "REX_TRI_API_KEY": "shared-key",
                "REX_TRI_CODER_URL": "http://127.0.0.1:9001/v1",
                "REX_TRI_CODER_MODEL": "custom-coder",
                "REX_TRI_CODER_API_KEY": "coder-key",
            }
        )
        coder = backend.endpoints["coder"]
        self.assertEqual(coder.base_url, "http://127.0.0.1:9001/v1")
        self.assertEqual(coder.model, "custom-coder")
        self.assertEqual(coder.api_key, "coder-key")
        reasoner = backend.endpoints["reasoner"]
        self.assertEqual(reasoner.base_url, "http://127.0.0.1:9000/v1")
        self.assertEqual(reasoner.model, "rex-reasoner-hi")
        self.assertEqual(reasoner.api_key, "shared-key")
        output = backend.endpoints["output"]
        self.assertEqual(output.base_url, "http://127.0.0.1:9000/v1")
        self.assertEqual(output.model, "rex-output-hi")

        defaults = OpenAICompatBackend.from_env({})
        self.assertEqual(defaults.endpoints["coder"].base_url, "http://127.0.0.1:8081/v1")
        self.assertEqual(defaults.endpoints["reasoner"].base_url, "http://127.0.0.1:8082/v1")
        self.assertEqual(defaults.endpoints["output"].base_url, "http://127.0.0.1:8083/v1")
        self.assertEqual(defaults.endpoints["coder"].api_key, "")


class CompletionExtractionTests(unittest.TestCase):
    def test_extracts_content_list_parts(self):
        parsed = {
            "choices": [
                {
                    "message": {
                        "content": [
                            {"type": "text", "text": "Hello "},
                            {"type": "image_url", "image_url": {"url": "x"}},
                            {"type": "output_text", "text": "world"},
                        ]
                    }
                }
            ]
        }
        self.assertEqual(_extract_completion_text(parsed, "output", "test"), "Hello world")

    def test_extracts_legacy_text_field(self):
        parsed = {"choices": [{"text": " legacy reply "}]}
        self.assertEqual(_extract_completion_text(parsed, "output", "test"), "legacy reply")

    def test_rejects_empty_or_malformed_responses(self):
        for parsed in (
            [],
            {},
            {"choices": []},
            {"choices": [{"message": {"content": "   "}}]},
        ):
            with self.assertRaises(BackendError):
                _extract_completion_text(parsed, "output", "test")


class ImageReferenceTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_passthrough_urls(self):
        self.assertEqual(
            image_reference_to_data_url("https://example.com/chart.png"),
            "https://example.com/chart.png",
        )
        self.assertEqual(
            image_reference_to_data_url("data:image/png;base64,AAAA"),
            "data:image/png;base64,AAAA",
        )

    def test_local_image_becomes_data_url(self):
        path = self.tmp_path / "tiny.png"
        path.write_bytes(PNG_1X1)
        url = image_reference_to_data_url(str(path))
        self.assertTrue(url.startswith("data:image/png;base64,"))
        self.assertEqual(base64.b64decode(url.split(",", 1)[1]), PNG_1X1)

    def test_rejects_empty_missing_and_non_image_files(self):
        with self.assertRaises(ValueError):
            image_reference_to_data_url("  ")
        with self.assertRaises(ValueError):
            image_reference_to_data_url(str(self.tmp_path / "missing.png"))
        text_file = self.tmp_path / "notes.txt"
        text_file.write_text("hello", encoding="utf-8")
        with self.assertRaises(ValueError):
            image_reference_to_data_url(str(text_file))

    def test_rejects_oversized_image(self):
        big = self.tmp_path / "big.png"
        with big.open("wb") as handle:
            handle.truncate(MAX_IMAGE_BYTES + 1)
        with self.assertRaises(ValueError) as ctx:
            image_reference_to_data_url(str(big))
        self.assertIn("too large", str(ctx.exception))


class _FakeInferenceClient:
    init_kwargs: dict = {}
    last_call: dict = {}
    reply: object = None

    def __init__(self, **kwargs):
        type(self).init_kwargs = kwargs

    def chat_completion(self, **kwargs):
        type(self).last_call = kwargs
        if isinstance(type(self).reply, Exception):
            raise type(self).reply
        return type(self).reply


class HuggingFaceBackendTests(unittest.TestCase):
    def setUp(self):
        _FakeInferenceClient.init_kwargs = {}
        _FakeInferenceClient.last_call = {}
        _FakeInferenceClient.reply = SimpleNamespace(
            choices=[
                SimpleNamespace(message=SimpleNamespace(content="  final answer  "))
            ]
        )
        fake_module = types.SimpleNamespace(InferenceClient=_FakeInferenceClient)
        self._patch = mock.patch.dict(sys.modules, {"huggingface_hub": fake_module})
        self._patch.start()

    def tearDown(self):
        self._patch.stop()

    def test_complete_uses_inference_client_and_returns_text(self):
        backend = HuggingFaceBackend(
            {"output": "my-org/llama-output-3b-hindi"},
            token="hf_test",
            provider="auto",
            timeout=45,
        )
        messages = [{"role": "user", "content": "नमस्ते"}]
        text = backend.complete("output", messages, max_tokens=64, temperature=0.15)
        self.assertEqual(text, "final answer")
        self.assertEqual(_FakeInferenceClient.init_kwargs["token"], "hf_test")
        self.assertEqual(_FakeInferenceClient.init_kwargs["provider"], "auto")
        self.assertEqual(_FakeInferenceClient.init_kwargs["timeout"], 45)
        call = _FakeInferenceClient.last_call
        self.assertEqual(call["model"], "my-org/llama-output-3b-hindi")
        self.assertEqual(call["messages"], messages)
        self.assertEqual(call["max_tokens"], 64)
        self.assertAlmostEqual(call["temperature"], 0.15)
        self.assertEqual(backend.model_for("output"), "my-org/llama-output-3b-hindi")

    def test_content_list_parts_are_joined(self):
        _FakeInferenceClient.reply = SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(
                        content=[{"type": "text", "text": "भाग "}, {"type": "text", "text": "दो"}]
                    )
                )
            ]
        )
        backend = HuggingFaceBackend({"output": "m"})
        self.assertEqual(
            backend.complete("output", [{"role": "user", "content": "hi"}]),
            "भाग दो",
        )

    def test_provider_omitted_when_not_given(self):
        HuggingFaceBackend({"output": "m"}, token="t")
        self.assertNotIn("provider", _FakeInferenceClient.init_kwargs)

    def test_missing_role_and_empty_reply_raise(self):
        backend = HuggingFaceBackend({"output": "m"})
        with self.assertRaises(BackendError):
            backend.complete("coder", [{"role": "user", "content": "hi"}])
        _FakeInferenceClient.reply = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="   "))]
        )
        with self.assertRaises(BackendError):
            backend.complete("output", [{"role": "user", "content": "hi"}])

    def test_client_exception_is_wrapped(self):
        _FakeInferenceClient.reply = RuntimeError("provider down")
        backend = HuggingFaceBackend({"output": "m"}, token="hf_secret")
        with self.assertRaises(BackendError) as ctx:
            backend.complete("output", [{"role": "user", "content": "hi"}])
        self.assertIn("provider down", str(ctx.exception))
        self.assertNotIn("hf_secret", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
