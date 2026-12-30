from __future__ import annotations

import sys
import types
import unittest
from types import SimpleNamespace
from unittest import mock

from rex_tri.backends import HuggingFaceBackend, OpenAICompatBackend
from rex_tri.config import ROLES
from rex_tri.local_backend import DEFAULT_LOCAL_REPOS, LocalTransformersBackend
from rex_tri.runtime import (
    build_backend,
    has_openai_endpoints,
    is_zerogpu_runtime,
    local_gpu_duration,
    select_backend_kind,
)


class BackendSelectionTests(unittest.TestCase):
    def test_explicit_modes_and_aliases(self):
        for mode in ("openai", "local", "OPENAI", " local "):
            self.assertEqual(
                select_backend_kind({"REX_TRI_BACKEND": mode}), "openai", mode
            )
        for mode in ("hf", "huggingface", "inference-providers", "HF"):
            self.assertEqual(
                select_backend_kind({"REX_TRI_BACKEND": mode}), "hf", mode
            )
        for mode in ("local-models", "transformers", "zerogpu", "ZeroGPU"):
            self.assertEqual(
                select_backend_kind({"REX_TRI_BACKEND": mode}),
                "local-models",
                mode,
            )
        with self.assertRaises(ValueError):
            select_backend_kind({"REX_TRI_BACKEND": "invalid-mode"})

    def test_auto_selection_precedence(self):
        self.assertEqual(select_backend_kind({}), "hf")
        self.assertEqual(
            select_backend_kind({"REX_TRI_BASE_URL": "http://127.0.0.1:8081/v1"}),
            "openai",
        )
        self.assertEqual(
            select_backend_kind({"REX_TRI_OUTPUT_URL": "http://gpu-host/v1"}),
            "openai",
        )
        self.assertEqual(
            select_backend_kind({"SPACES_ZERO_GPU": "true"}), "local-models"
        )
        self.assertEqual(
            select_backend_kind(
                {
                    "SPACES_ZERO_GPU": "true",
                    "REX_TRI_BASE_URL": "http://127.0.0.1:8081/v1",
                }
            ),
            "openai",
        )
        # Explicit mode overrides both URL auto-detection and ZeroGPU.
        self.assertEqual(
            select_backend_kind(
                {
                    "REX_TRI_BACKEND": "local-models",
                    "REX_TRI_BASE_URL": "http://127.0.0.1:8081/v1",
                }
            ),
            "local-models",
        )
        self.assertEqual(
            select_backend_kind(
                {
                    "REX_TRI_BACKEND": "hf",
                    "SPACES_ZERO_GPU": "1",
                }
            ),
            "hf",
        )

    def test_runtime_helpers(self):
        for value in ("1", "true", "TRUE", "yes", "on"):
            self.assertTrue(is_zerogpu_runtime({"SPACES_ZERO_GPU": value}), value)
        for value in ("", "0", "false", "no"):
            self.assertFalse(is_zerogpu_runtime({"SPACES_ZERO_GPU": value}), value)
        self.assertFalse(has_openai_endpoints({}))
        self.assertTrue(
            has_openai_endpoints({"REX_TRI_CODER_URL": "http://x/v1"})
        )
        self.assertEqual(local_gpu_duration({}), 60)
        self.assertEqual(local_gpu_duration({"REX_TRI_GPU_DURATION": "120"}), 120)
        for bad in ("0", "-10", "abc", "1.5"):
            with self.assertRaises(ValueError):
                local_gpu_duration({"REX_TRI_GPU_DURATION": bad})


class BackendBuilderTests(unittest.TestCase):
    def test_build_openai_backend_from_env(self):
        backend = build_backend(
            {
                "REX_TRI_BASE_URL": "http://127.0.0.1:9000/v1",
                "REX_TRI_CODER_MODEL": "my-coder",
                "REX_TRI_API_KEY": "test-key",
            }
        )
        self.assertIsInstance(backend, OpenAICompatBackend)
        self.assertEqual(backend.endpoints["coder"].model, "my-coder")
        self.assertEqual(backend.endpoints["coder"].base_url, "http://127.0.0.1:9000/v1")
        self.assertEqual(backend.endpoints["reasoner"].model, "rex-reasoner-hi")

    def test_build_local_models_backend_with_runners(self):
        class StubRunner:
            def generate(self, messages, images, *, max_tokens, temperature):
                return f"stub:{max_tokens}"

        runner = StubRunner()
        backend = build_backend(
            {
                "REX_TRI_BACKEND": "local-models",
                "REX_TRI_CODER_MODEL": "me/coder",
                "REX_TRI_LOCAL_MAX_NEW_TOKENS": "99",
            },
            local_runners={"coder": runner},
        )
        self.assertIsInstance(backend, LocalTransformersBackend)
        self.assertEqual(backend.model_for("coder"), "me/coder")
        self.assertEqual(backend.model_for("reasoner"), DEFAULT_LOCAL_REPOS["reasoner"])
        self.assertEqual(backend.model_for("output"), DEFAULT_LOCAL_REPOS["output"])
        self.assertEqual(backend.max_new_tokens, 99)
        self.assertEqual(
            backend.complete("coder", [{"role": "user", "content": "hi"}]),
            "stub:99",
        )

    def test_zerogpu_auto_selects_local_models(self):
        backend = build_backend({"SPACES_ZERO_GPU": "true"}, local_runners={})
        self.assertIsInstance(backend, LocalTransformersBackend)
        self.assertEqual(
            backend.model_for("output"), DEFAULT_LOCAL_REPOS["output"]
        )

    def test_build_hf_backend_uses_env_overrides_and_placeholders(self):
        class FakeInferenceClient:
            last_init: dict = {}

            def __init__(self, **kwargs):
                type(self).last_init = kwargs

            def chat_completion(self, **kwargs):
                return SimpleNamespace(
                    choices=[
                        SimpleNamespace(
                            message=SimpleNamespace(content="ok")
                        )
                    ]
                )

        fake_module = types.SimpleNamespace(InferenceClient=FakeInferenceClient)
        with mock.patch.dict(sys.modules, {"huggingface_hub": fake_module}):
            backend = build_backend(
                {
                    "REX_TRI_BACKEND": "hf",
                    "HF_TOKEN": "hf_test_token",
                    "REX_TRI_HF_PROVIDER": "auto",
                    "REX_TRI_REASONER_MODEL": "me/reasoner",
                }
            )
            text = backend.complete(
                "reasoner", [{"role": "user", "content": "hi"}]
            )
        self.assertIsInstance(backend, HuggingFaceBackend)
        self.assertEqual(text, "ok")
        self.assertEqual(backend.models["coder"], ROLES["coder"].hf_repo)
        self.assertEqual(backend.models["reasoner"], "me/reasoner")
        self.assertEqual(backend.models["output"], ROLES["output"].hf_repo)
        self.assertEqual(FakeInferenceClient.last_init["token"], "hf_test_token")
        self.assertEqual(FakeInferenceClient.last_init["provider"], "auto")


class AppImportOrderTests(unittest.TestCase):
    def test_app_imports_spaces_before_gradio_or_torch(self):
        import ast
        from pathlib import Path

        source = (Path(__file__).resolve().parents[1] / "app.py").read_text(
            encoding="utf-8"
        )
        tree = ast.parse(source)
        imports: dict[str, int] = {}
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.setdefault(alias.name.split(".")[0], node.lineno)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imports.setdefault(node.module.split(".")[0], node.lineno)
        self.assertIn("spaces", imports)
        spaces_line = imports["spaces"]
        for other in ("gradio", "torch", "transformers"):
            if other in imports:
                self.assertLess(
                    spaces_line,
                    imports[other],
                    f"{other} is imported before spaces in app.py",
                )


if __name__ == "__main__":
    unittest.main()
