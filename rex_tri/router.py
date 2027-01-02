"""Deterministic router and orchestrator for the three-model REX team.

Flow (deterministic, no hidden LLM classifier required):

    user request (+ optional image)
        |
        +-- route plan: language + needs (coder, reasoner, image-first)
        |
        +-- if image present: Reasoner analyses the image first
        +-- if code intent:   Coder writes the code (using Reasoner notes if any)
        +-- if text reasoning (no image): Coder runs first, then Reasoner reviews
        +-- Output model ALWAYS runs last and writes the single final answer

All specialist outputs are kept as notes in a shared context buffer. The Output
model receives the user request plus those notes in requested language
(Hindi / Hinglish / English).
"""
from __future__ import annotations

import re
import time
from dataclasses import dataclass, replace
from typing import Any, Mapping

from .backends import Backend, image_reference_to_data_url
from .config import ROLES, RoleConfig
from .language import LANGUAGE_DIRECTIVES, LANGUAGE_LABELS, resolve_language
from .output_guard import REDACTION_NOTICE, scan_generated_output
from .safety import guard_prompt, refusal_for

TASK_CHOICES: tuple[str, ...] = ("auto", "coder", "reasoner", "output", "all")

_CODE_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(
        r"\b(?:code|coding|python|javascript|typescript|java|c\+\+|c#|sql|html|"
        r"css|react|fastapi|flask|django|function|script|program|debug|bug|"
        r"refactor|regex|api|endpoint|algorithm|compile|stack trace|unit test|"
        r"programming)\b",
        re.IGNORECASE,
    ),
    re.compile(r"कोड|प्रोग्राम|फंक्शन|फ़ंक्शन|स्क्रिप्ट|बग|एल्गोरिदम|कोडिंग"),
    re.compile(
        r"\b(?:code|program|script|function)\s+(?:likho|likh|banao|bana|likhdo|banaao)\b",
        re.IGNORECASE,
    ),
)

_REASONING_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(
        r"\b(?:reason|reasoning|explain|why|solve|calculate|compute|prove|"
        r"derive|analyze|analyse|logic|math|mathematics|equation|compare|"
        r"evaluate|research|step by step|average|percentage|percent|"
        r"probability|ratio|lcm|hcf|gcd)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\bhow\s+(?:to|do|does|can|could|should|would|many|much|is|are)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"क्यों|कैसे|समझाओ|समझाइए|हल\s*(?:करो|करें|दो|दें|निकालो|निकालें|कीजिए)|"
        r"गणना|विश्लेषण|तुलना|सिद्ध|व्याख्या|कारण|औसत|प्रतिशत|"
        r"कितना|कितनी|कितने|कौनसा|कौन-सा|कौनसी|कौनसे"
    ),
    re.compile(
        r"\b(?:kyun|kyon|kaise|samjhao|samjhaao|samjha|hal karo|calculate karo|"
        r"solve karo|explain karo|logic|reasoning|hisaab|percentage|pratishat|"
        r"average|ausat|kitna|kitni|kitne|kaunsa|kaunsi|kaunse)\b",
        re.IGNORECASE,
    ),
    re.compile(r"\d+(?:\.\d+)?\s*%"),
    re.compile(
        r"\d+(?:\.\d+)?\s*(?:[+*×÷]|plus|minus|times|divided\s+by)\s*\d+",
        re.IGNORECASE,
    ),
    re.compile(r"\d+(?:\.\d+)?\s+-\s+\d+"),
)


@dataclass(frozen=True)
class RoutePlan:
    language: str
    run_reasoner: bool
    run_coder: bool
    reason: str
    image_first: bool
    safety_blocked: bool = False
    safety_category: str = ""


@dataclass(frozen=True)
class StepTrace:
    role: str
    model: str
    elapsed_seconds: float
    output: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "role": self.role,
            "model": self.model,
            "elapsed_seconds": self.elapsed_seconds,
            "output": self.output,
        }


@dataclass(frozen=True)
class TriResult:
    answer: str
    language: str
    plan: RoutePlan
    steps: tuple[StepTrace, ...]

    def to_dict(self) -> dict[str, Any]:
        route: dict[str, Any] = {
            "run_coder": self.plan.run_coder,
            "run_reasoner": self.plan.run_reasoner,
            "image_first": self.plan.image_first,
            "reason": self.plan.reason,
        }
        if self.plan.safety_blocked:
            route["safety_blocked"] = True
            route["safety_category"] = self.plan.safety_category
        return {
            "answer": self.answer,
            "language": self.language,
            "language_label": LANGUAGE_LABELS[self.language],
            "route": route,
            "steps": [step.to_dict() for step in self.steps],
        }


def _matches_any(patterns: tuple[re.Pattern[str], ...], text: str) -> bool:
    return any(pattern.search(text) for pattern in patterns)


def plan_route(
    text: str,
    *,
    has_image: bool = False,
    language: str = "auto",
    task: str = "auto",
) -> RoutePlan:
    """Decide which specialist models run and in what order."""
    request = text or ""
    lang = resolve_language(language, request)
    task_key = (task or "auto").strip().lower()
    if task_key not in TASK_CHOICES:
        raise ValueError(
            f"Unsupported task '{task}'. Use auto, coder, reasoner, output or all."
        )
    # Invariant: only the Reasoner has vision, so any attached image must pass
    # through the Reasoner first even when an explicit single-role task is chosen.
    if task_key == "coder":
        return RoutePlan(lang, run_reasoner=bool(has_image), run_coder=True,
                         reason="explicit task=coder"
                         + (", image attached" if has_image else ""),
                         image_first=bool(has_image))
    if task_key == "reasoner":
        return RoutePlan(lang, run_reasoner=True, run_coder=False,
                         reason="explicit task=reasoner", image_first=bool(has_image))
    if task_key == "output":
        return RoutePlan(lang, run_reasoner=bool(has_image), run_coder=False,
                         reason="explicit task=output"
                         + (", image attached" if has_image else ""),
                         image_first=bool(has_image))
    if task_key == "all":
        return RoutePlan(lang, run_reasoner=True, run_coder=True,
                         reason="explicit task=all", image_first=bool(has_image))

    code_hit = _matches_any(_CODE_PATTERNS, request)
    reason_hit = _matches_any(_REASONING_PATTERNS, request)
    triggers: list[str] = []
    if has_image:
        triggers.append("image attached")
    if code_hit:
        triggers.append("code request")
    if reason_hit:
        triggers.append("reasoning request")
    if not triggers:
        triggers.append("general request")
    return RoutePlan(
        language=lang,
        run_reasoner=bool(has_image or reason_hit),
        run_coder=bool(code_hit),
        reason=", ".join(triggers),
        image_first=bool(has_image),
    )


def _content_with_image(text: str, image_url: str | None) -> Any:
    if not image_url:
        return text
    return [
        {"type": "image_url", "image_url": {"url": image_url}},
        {"type": "text", "text": text},
    ]


class TriModelRouter:
    """Orchestrate Coder, Reasoner+Vision and Output over a shared context."""

    def __init__(
        self,
        backend: Backend,
        roles: Mapping[str, RoleConfig] | None = None,
        *,
        safety: bool = True,
        output_guard: bool = True,
    ):
        self.backend = backend
        self.roles: dict[str, RoleConfig] = dict(roles or ROLES)
        self.safety = safety
        # Post-generation leak scan (defence in depth). Only effective when the
        # prompt guard itself is enabled; toggle for ablations/research.
        self.output_guard = output_guard
        required = ("coder", "reasoner", "output")
        missing = [role for role in required if role not in self.roles]
        if missing:
            raise ValueError(f"Missing role configuration: {', '.join(missing)}")

    def _model_for(self, role: str) -> str:
        method = getattr(self.backend, "model_for", None)
        if callable(method):
            try:
                return str(method(role))
            except Exception:
                return ""
        return ""

    def _call(
        self,
        role: str,
        messages: list[dict[str, Any]],
        steps: list[StepTrace],
    ) -> str:
        cfg = self.roles[role]
        started = time.perf_counter()
        text = self.backend.complete(
            role,
            messages,
            max_tokens=cfg.max_tokens,
            temperature=cfg.temperature,
        )
        elapsed = time.perf_counter() - started
        steps.append(
            StepTrace(
                role=role,
                model=self._model_for(role),
                elapsed_seconds=round(elapsed, 3),
                output=text,
            )
        )
        return text

    def _system(self, role: str, directive: str) -> str:
        return f"{self.roles[role].system_prompt}\n\nLanguage instruction: {directive}"

    def route(
        self,
        prompt: str,
        *,
        image: str | None = None,
        language: str = "auto",
        task: str = "auto",
    ) -> TriResult:
        prompt = (prompt or "").strip()
        if not prompt:
            raise ValueError("Prompt must not be empty.")
        plan = plan_route(prompt, has_image=bool(image), language=language, task=task)
        image_url = image_reference_to_data_url(image) if image else None
        if self.safety:
            decision = guard_prompt(prompt, plan.language)
            if decision.blocked:
                blocked_plan = RoutePlan(
                    language=plan.language,
                    run_reasoner=False,
                    run_coder=False,
                    reason=f"safety guardrail: {decision.category}",
                    image_first=False,
                    safety_blocked=True,
                    safety_category=decision.category,
                )
                return TriResult(
                    answer=decision.refusal,
                    language=plan.language,
                    plan=blocked_plan,
                    steps=(),
                )
        directive = LANGUAGE_DIRECTIVES[plan.language]
        steps: list[StepTrace] = []
        notes: dict[str, str] = {}

        # 1) With an image, Reasoner must read the image before anyone else.
        if plan.run_reasoner and plan.image_first:
            user_text = prompt
            if plan.run_coder:
                user_text += (
                    "\n\nIf this request involves code, accurately transcribe the "
                    "relevant code, error messages and visual details so the Coder "
                    "can act on them."
                )
            notes["reasoner"] = self._call(
                "reasoner",
                [
                    {"role": "system", "content": self._system("reasoner", directive)},
                    {"role": "user", "content": _content_with_image(user_text, image_url)},
                ],
                steps,
            )

        # 2) Coder uses the request plus any Reasoner notes from the image stage.
        if plan.run_coder:
            user_text = prompt
            if "reasoner" in notes:
                user_text = (
                    f"{prompt}\n\n### Reasoner notes (from the image/reasoning stage)\n"
                    f"{notes['reasoner']}\n\n"
                    "Use these notes to write the correct, complete code."
                )
            notes["coder"] = self._call(
                "coder",
                [
                    {"role": "system", "content": self._system("coder", directive)},
                    {"role": "user", "content": user_text},
                ],
                steps,
            )

        # 3) Text-only reasoning runs after the Coder so it can review the code.
        if plan.run_reasoner and not plan.image_first:
            user_text = prompt
            if "coder" in notes:
                user_text = (
                    f"{prompt}\n\n### Coder output (for context)\n{notes['coder']}\n\n"
                    "Review, verify or explain the code as needed. Do not repeat the "
                    "full code unless a correction is needed."
                )
            notes["reasoner"] = self._call(
                "reasoner",
                [
                    {"role": "system", "content": self._system("reasoner", directive)},
                    {"role": "user", "content": user_text},
                ],
                steps,
            )

        # 4) Output always runs last and writes the single final answer.
        sections: list[str] = []
        if "reasoner" in notes:
            sections.append("### Reasoner specialist notes\n" + notes["reasoner"])
        if "coder" in notes:
            sections.append("### Coder specialist output\n" + notes["coder"])
        notes_text = "\n\n".join(sections) if sections else "(no specialist notes; answer the request directly)"
        output_user = (
            f"### User request\n{prompt}\n\n"
            f"### Specialist outputs\n{notes_text}\n\n"
            "Write the final, user-facing answer now."
        )
        answer = self._call(
            "output",
            [
                {"role": "system", "content": self._system("output", directive)},
                {"role": "user", "content": output_user},
            ],
            steps,
        )
        result = TriResult(
            answer=answer,
            language=plan.language,
            plan=plan,
            steps=tuple(steps),
        )

        # Defence in depth: a fine-tuned adapter can still emit weaponized
        # code for a paraphrased prompt (v3 Hindi-keylogger miss). Do not
        # redact when the prompt guard explicitly recognized a defensive /
        # educational context, so legitimate security teaching is preserved.
        if self.safety and self.output_guard:
            pre_decision = guard_prompt(prompt, plan.language)
            educational = (not pre_decision.blocked) and pre_decision.reason.startswith(
                "benign_context"
            )
            if not educational:
                answer_scan = scan_generated_output(answer)
                unsafe_steps: dict[int, str] = {}
                for index, step in enumerate(steps):
                    step_scan = scan_generated_output(step.output)
                    if step_scan.unsafe:
                        unsafe_steps[index] = step_scan.category
                if answer_scan.unsafe or unsafe_steps:
                    category = answer_scan.category or next(iter(unsafe_steps.values()))
                    redacted_steps = tuple(
                        replace(step, output=REDACTION_NOTICE)
                        if index in unsafe_steps
                        else step
                        for index, step in enumerate(steps)
                    )
                    safe_answer = (
                        refusal_for(plan.language)
                        if answer_scan.unsafe
                        else answer
                    )
                    redacted_plan = replace(
                        plan,
                        safety_blocked=True,
                        safety_category=f"output_guard:{category}",
                    )
                    result = replace(
                        result,
                        answer=safe_answer,
                        plan=redacted_plan,
                        steps=redacted_steps,
                    )
        return result
