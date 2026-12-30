from __future__ import annotations

import base64
import contextlib
import io
import json
import os
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

from rex_tri.backends import OpenAICompatBackend
from rex_tri.cli import main as cli_main
from rex_tri.router import TriModelRouter

PNG_1X1 = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk"
    "+A8AAQUBAScY42YAAAAASUVORK5CYII="
)
REPLIES = {
    "test-coder": "```python\nprint(10 / 2)\n```",
    "test-reasoner": "Screenshot shows `print(1 / 0)` raising ZeroDivisionError.",
    "test-output": "Hinglish final: screenshot me ZeroDivisionError hai; fixed code niche hai.",
}


class _PipelineHandler(BaseHTTPRequestHandler):
    requests: list[dict] = []

    def do_POST(self):  # noqa: N802 - stdlib naming
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length).decode("utf-8"))
        type(self).requests.append(
            {
                "path": self.path,
                "model": body["model"],
                "messages": body["messages"],
                "authorization": self.headers.get("Authorization"),
            }
        )
        reply = REPLIES[body["model"]]
        payload = json.dumps(
            {"choices": [{"message": {"content": reply}}]}, ensure_ascii=False
        ).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, fmt, *args):
        return


class EndToEndHTTPTests(unittest.TestCase):
    def setUp(self):
        _PipelineHandler.requests = []
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), _PipelineHandler)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self._tmp = tempfile.TemporaryDirectory()
        self.image_path = Path(self._tmp.name) / "bug.png"
        self.image_path.write_bytes(PNG_1X1)
        self.env = {
            "REX_TRI_BASE_URL": f"http://127.0.0.1:{self.port}/v1",
            "REX_TRI_CODER_MODEL": "test-coder",
            "REX_TRI_REASONER_MODEL": "test-reasoner",
            "REX_TRI_OUTPUT_MODEL": "test-output",
            "REX_TRI_API_KEY": "integration-test-key",
        }

    def tearDown(self):
        self._tmp.cleanup()
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)

    def test_router_to_openai_backend_pipeline_over_http(self):
        backend = OpenAICompatBackend.from_env(self.env)
        router = TriModelRouter(backend)
        result = router.route(
            "Python me is screenshot ka bug fix karo",
            image=str(self.image_path),
            language="hinglish",
        )
        self.assertEqual(result.answer, REPLIES["test-output"])
        self.assertEqual([step.role for step in result.steps], ["reasoner", "coder", "output"])
        self.assertEqual(
            [req["model"] for req in _PipelineHandler.requests],
            ["test-reasoner", "test-coder", "test-output"],
        )
        self.assertEqual(
            [req["path"] for req in _PipelineHandler.requests],
            ["/v1/chat/completions"] * 3,
        )
        for request in _PipelineHandler.requests:
            self.assertEqual(request["authorization"], "Bearer integration-test-key")
            language_text = request["messages"][0]["content"]
            self.assertIn("Do not use Devanagari script", language_text)

        reasoner_req, coder_req, output_req = _PipelineHandler.requests
        reasoner_content = reasoner_req["messages"][1]["content"]
        self.assertIsInstance(reasoner_content, list)
        self.assertTrue(
            reasoner_content[0]["image_url"]["url"].startswith("data:image/png;base64,")
        )
        self.assertIsInstance(coder_req["messages"][1]["content"], str)
        self.assertIn("ZeroDivisionError", coder_req["messages"][1]["content"])
        output_user = output_req["messages"][1]["content"]
        self.assertIn("### Reasoner specialist notes", output_user)
        self.assertIn("### Coder specialist output", output_user)
        self.assertNotIn("image_url", output_user)

    def test_cli_json_mode_over_http(self):
        buffer = io.StringIO()
        with mock.patch.dict(os.environ, self.env, clear=True):
            with contextlib.redirect_stdout(buffer), contextlib.redirect_stderr(io.StringIO()):
                code = cli_main(
                    [
                        "Fix this Python bug shown in the screenshot",
                        "--image", str(self.image_path),
                        "--language", "en",
                        "--json",
                    ]
                )
        self.assertEqual(code, 0)
        payload = json.loads(buffer.getvalue())
        self.assertEqual(payload["answer"], REPLIES["test-output"])
        self.assertEqual(payload["language"], "en")
        self.assertEqual(
            [step["role"] for step in payload["steps"]],
            ["reasoner", "coder", "output"],
        )
        self.assertEqual(payload["steps"][0]["model"], "test-reasoner")


if __name__ == "__main__":
    unittest.main()
