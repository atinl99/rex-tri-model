from __future__ import annotations

import base64
import tempfile
import unittest
from pathlib import Path

from rex_tri.backends import BackendError
from rex_tri.config import ROLES
from rex_tri.language import (
    LANGUAGE_DIRECTIVES,
    detect_language,
    resolve_language,
)
from rex_tri.router import TriModelRouter, plan_route

PNG_1X1 = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk"
    "+A8AAQUBAScY42YAAAAASUVORK5CYII="
)


class FakeBackend:
    def __init__(self, outputs: dict[str, str] | None = None, fail_role: str | None = None):
        self.calls: list[dict] = []
        self.outputs = outputs or {}
        self.fail_role = fail_role
        self.models = {
            "coder": "fake-coder-model",
            "reasoner": "fake-reasoner-model",
            "output": "fake-output-model",
        }

    def model_for(self, role: str) -> str:
        return self.models.get(role, "")

    def complete(self, role, messages, *, max_tokens=768, temperature=0.2):
        self.calls.append(
            {
                "role": role,
                "messages": messages,
                "max_tokens": max_tokens,
                "temperature": temperature,
            }
        )
        if role == self.fail_role:
            raise BackendError(f"boom from {role}")
        return self.outputs.get(role, f"{role} specialist output")

    def roles(self) -> list[str]:
        return [call["role"] for call in self.calls]

    def call_for(self, role: str) -> dict:
        matches = [call for call in self.calls if call["role"] == role]
        if len(matches) != 1:
            raise AssertionError(f"expected exactly one call for {role}, got {len(matches)}")
        return matches[0]


class LanguageTests(unittest.TestCase):
    def test_detects_devanagari_as_hindi(self):
        self.assertEqual(detect_language("अच्छी नींद के लिए क्या करें?"), "hi")

    def test_detects_hinglish_markers(self):
        self.assertEqual(
            detect_language("Mujhe ek Python function likho jo list reverse kare"),
            "hinglish",
        )
        self.assertEqual(
            detect_language("Aaj mangalwar hai, 10 din baad kaunsa din hoga?"),
            "hinglish",
        )

    def test_plain_english_falls_back_to_english(self):
        self.assertEqual(
            detect_language("Explain why a balanced binary search tree has O(log n) lookup"),
            "en",
        )

    def test_resolve_language_explicit_and_auto(self):
        self.assertEqual(resolve_language("auto", "Mujhe batao"), "hinglish")
        self.assertEqual(resolve_language("hindi", "Hello there"), "hi")
        self.assertEqual(resolve_language("HINGLISH", "Hello there"), "hinglish")
        self.assertEqual(resolve_language("EN", "नमस्ते दुनिया"), "en")

    def test_resolve_language_accepts_jharkhand_codes(self):
        # v4: Nagpuri and the other Jharkhand languages are first-class codes.
        self.assertEqual(resolve_language("nagpuri", "Hello"), "nagpuri")
        self.assertEqual(resolve_language("Sadri", "Hello"), "nagpuri")
        self.assertEqual(resolve_language("santali", "Hello"), "santali")
        self.assertEqual(resolve_language("kurukh", "Hello"), "kurukh")

    def test_resolve_language_rejects_unknown(self):
        with self.assertRaises(ValueError):
            resolve_language("klingon", "Hello")


class RoutePlanTests(unittest.TestCase):
    def test_hinglish_code_request_routes_to_coder(self):
        plan = plan_route("Python me list reverse karne ka function likho")
        self.assertEqual(plan.language, "hinglish")
        self.assertTrue(plan.run_coder)
        self.assertFalse(plan.run_reasoner)
        self.assertFalse(plan.image_first)

    def test_hindi_math_request_routes_to_reasoner(self):
        plan = plan_route("5 कलमों की कीमत 60 रुपये है, चरणबद्ध हल दें")
        self.assertEqual(plan.language, "hi")
        self.assertTrue(plan.run_reasoner)
        self.assertFalse(plan.run_coder)

    def test_english_percentage_question_routes_to_reasoner(self):
        plan = plan_route("What is 15% of 200?")
        self.assertTrue(plan.run_reasoner)
        self.assertFalse(plan.run_coder)

    def test_arithmetic_expression_routes_to_reasoner(self):
        plan = plan_route("2 + 2 = ?")
        self.assertTrue(plan.run_reasoner)

    def test_iso_date_does_not_trigger_math_route(self):
        plan = plan_route("Today is 2026-12-27")
        self.assertFalse(plan.run_reasoner)
        self.assertFalse(plan.run_coder)

    def test_image_always_runs_reasoner_first(self):
        plan = plan_route("What is wrong in this dashboard?", has_image=True)
        self.assertTrue(plan.run_reasoner)
        self.assertTrue(plan.image_first)
        self.assertFalse(plan.run_coder)

    def test_image_plus_code_runs_reasoner_then_coder(self):
        plan = plan_route(
            "Python me is screenshot ka bug fix karo", has_image=True
        )
        self.assertEqual(plan.language, "hinglish")
        self.assertTrue(plan.run_reasoner)
        self.assertTrue(plan.run_coder)
        self.assertTrue(plan.image_first)

    def test_explicit_coder_override(self):
        plain = plan_route("hello", task="coder")
        self.assertEqual(
            (plain.run_reasoner, plain.run_coder, plain.image_first),
            (False, True, False),
        )
        with_image = plan_route("hello", has_image=True, task="coder")
        self.assertEqual(
            (with_image.run_reasoner, with_image.run_coder, with_image.image_first),
            (True, True, True),
        )

    def test_explicit_reasoner_override(self):
        plain = plan_route("hello", task="reasoner")
        self.assertEqual(
            (plain.run_reasoner, plain.run_coder, plain.image_first),
            (True, False, False),
        )
        with_image = plan_route("hello", has_image=True, task="reasoner")
        self.assertTrue(with_image.image_first)

    def test_explicit_output_override(self):
        plain = plan_route("hello", task="output")
        self.assertEqual(
            (plain.run_reasoner, plain.run_coder, plain.image_first),
            (False, False, False),
        )
        with_image = plan_route("hello", has_image=True, task="output")
        self.assertEqual(
            (with_image.run_reasoner, with_image.run_coder, with_image.image_first),
            (True, False, True),
        )

    def test_explicit_all_override_keeps_image_first_order(self):
        plain = plan_route("hello", task="all")
        self.assertEqual(
            (plain.run_reasoner, plain.run_coder, plain.image_first),
            (True, True, False),
        )
        with_image = plan_route("hello", has_image=True, task="all")
        self.assertEqual(
            (with_image.run_reasoner, with_image.run_coder, with_image.image_first),
            (True, True, True),
        )

    def test_invalid_task_raises(self):
        with self.assertRaises(ValueError):
            plan_route("hello", task="math")


class RouterTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmp.name)
        self.image_path = self.tmp_path / "tiny.png"
        self.image_path.write_bytes(PNG_1X1)

    def tearDown(self):
        self._tmp.cleanup()

    def test_image_and_code_pipeline_order_and_context(self):
        backend = FakeBackend(
            outputs={
                "reasoner": "Screenshot shows a failing test assertion.",
                "coder": "```python\nassert add(1, 2) == 3\n```",
                "output": "Final answer with code.",
            }
        )
        router = TriModelRouter(backend)
        result = router.route(
            "Python me is screenshot ka bug fix karo",
            image=str(self.image_path),
        )

        self.assertEqual(backend.roles(), ["reasoner", "coder", "output"])
        self.assertEqual(result.answer, "Final answer with code.")
        self.assertEqual(result.language, "hinglish")
        self.assertTrue(result.plan.image_first)
        self.assertEqual([step.role for step in result.steps], ["reasoner", "coder", "output"])
        self.assertEqual(result.steps[0].model, "fake-reasoner-model")
        self.assertEqual(result.steps[1].model, "fake-coder-model")
        self.assertEqual(result.steps[2].model, "fake-output-model")

        reasoner_call = backend.call_for("reasoner")
        reasoner_user = reasoner_call["messages"][1]["content"]
        self.assertIsInstance(reasoner_user, list)
        self.assertEqual(reasoner_user[0]["type"], "image_url")
        self.assertTrue(
            reasoner_user[0]["image_url"]["url"].startswith("data:image/png;base64,")
        )
        encoded = reasoner_user[0]["image_url"]["url"].split(",", 1)[1]
        self.assertEqual(base64.b64decode(encoded), PNG_1X1)
        self.assertIn("transcribe", reasoner_user[1]["text"])

        coder_call = backend.call_for("coder")
        self.assertIn("Reasoner notes", coder_call["messages"][1]["content"])
        self.assertIn("failing test assertion", coder_call["messages"][1]["content"])

        output_call = backend.call_for("output")
        output_text = output_call["messages"][1]["content"]
        self.assertIn("### Reasoner specialist notes", output_text)
        self.assertIn("### Coder specialist output", output_text)
        self.assertIn("failing test assertion", output_text)
        self.assertIn("assert add(1, 2) == 3", output_text)
        self.assertNotIn("image_url", output_text)

    def test_text_code_and_reasoning_runs_coder_before_reasoner(self):
        backend = FakeBackend()
        router = TriModelRouter(backend)
        result = router.route(
            "Explain why this Python code fails and fix the bug: print(1 / 0)"
        )

        self.assertEqual(backend.roles(), ["coder", "reasoner", "output"])
        self.assertFalse(result.plan.image_first)
        coder_call = backend.call_for("coder")
        self.assertNotIn("Reasoner notes", coder_call["messages"][1]["content"])
        reasoner_call = backend.call_for("reasoner")
        self.assertIn("Coder output (for context)", reasoner_call["messages"][1]["content"])
        self.assertIn("coder specialist output", reasoner_call["messages"][1]["content"])

    def test_general_chat_uses_output_only(self):
        backend = FakeBackend(outputs={"output": "Namaste!"})
        router = TriModelRouter(backend)
        result = router.route("अच्छी नींद के लिए क्या करें?")

        self.assertEqual(backend.roles(), ["output"])
        self.assertEqual(result.language, "hi")
        output_text = backend.call_for("output")["messages"][1]["content"]
        self.assertIn("(no specialist notes", output_text)
        self.assertEqual(result.to_dict()["language_label"], "Hindi")

    def test_language_directive_is_injected_into_every_system_prompt(self):
        backend = FakeBackend()
        router = TriModelRouter(backend)
        router.route("Mujhe batao HTTP aur HTTPS ka difference")
        output_system = backend.call_for("output")["messages"][0]["content"]
        self.assertIn(ROLES["output"].system_prompt, output_system)
        self.assertIn(LANGUAGE_DIRECTIVES["hinglish"], output_system)

        backend2 = FakeBackend()
        router2 = TriModelRouter(backend2)
        router2.route("अच्छी नींद के लिए क्या करें?", language="hi")
        output_system2 = backend2.call_for("output")["messages"][0]["content"]
        self.assertIn(LANGUAGE_DIRECTIVES["hi"], output_system2)

    def test_role_generation_settings_are_forwarded(self):
        backend = FakeBackend()
        router = TriModelRouter(backend)
        router.route("Write a Python function to add two numbers", task="coder")
        coder_call = backend.call_for("coder")
        self.assertEqual(coder_call["max_tokens"], ROLES["coder"].max_tokens)
        self.assertEqual(coder_call["temperature"], ROLES["coder"].temperature)

    def test_to_dict_is_json_safe_and_complete(self):
        backend = FakeBackend(outputs={"output": "Done"})
        router = TriModelRouter(backend)
        result = router.route("Hello there")
        payload = result.to_dict()
        self.assertEqual(payload["answer"], "Done")
        self.assertEqual(payload["language"], "en")
        self.assertEqual(payload["language_label"], "English")
        self.assertEqual(
            set(payload["route"]),
            {"run_coder", "run_reasoner", "image_first", "reason"},
        )
        self.assertEqual(payload["steps"][0]["role"], "output")
        self.assertIsInstance(payload["steps"][0]["elapsed_seconds"], float)

    def test_empty_prompt_raises(self):
        router = TriModelRouter(FakeBackend())
        with self.assertRaises(ValueError):
            router.route("   ")

    def test_missing_image_raises_before_any_model_call(self):
        backend = FakeBackend()
        router = TriModelRouter(backend)
        with self.assertRaises(ValueError):
            router.route("Analyze this image", image=str(self.tmp_path / "missing.png"))
        self.assertEqual(backend.calls, [])

    def test_backend_error_propagates(self):
        backend = FakeBackend(fail_role="output")
        router = TriModelRouter(backend)
        with self.assertRaises(BackendError):
            router.route("Hello")

    def test_missing_role_configuration_rejected(self):
        with self.assertRaises(ValueError):
            TriModelRouter(FakeBackend(), roles={"coder": ROLES["coder"]})


if __name__ == "__main__":
    unittest.main()
