"""REX Tri-Model (Coder + Reasoner/Vision + Output) Gradio Space.

Three deployment modes, selected automatically from environment variables:

* OpenAI-compatible mode — set ``REX_TRI_BASE_URL`` (or per-role
  ``REX_TRI_CODER_URL`` / ``REX_TRI_REASONER_URL`` / ``REX_TRI_OUTPUT_URL``)
  to OpenAI-compatible servers such as LocalAI, llama.cpp server or vLLM.
* Local Transformers / ZeroGPU mode — set ``REX_TRI_BACKEND=local-models``
  (or run on a ZeroGPU Space with no endpoint URLs). The three merged role
  models are loaded in-process from the Hugging Face Hub on CUDA.
* Hugging Face Inference Providers mode (default off ZeroGPU) — uses
  ``HF_TOKEN`` and the three model repos in ``rex_tri.config`` (override names
  with ``REX_TRI_<ROLE>_MODEL``).
"""
from __future__ import annotations

import os
from typing import Any

try:  # ZeroGPU must be imported before torch/transformers/gradio touch CUDA.
    import spaces as _spaces
except ImportError:  # pragma: no cover - local dev without the spaces package
    _spaces = None

import gradio as gr

from rex_tri.backends import BackendError
from rex_tri.router import TASK_CHOICES, TriModelRouter
from rex_tri.runtime import (
    build_backend as _runtime_build_backend,
    local_gpu_duration,
    select_backend_kind,
)


def _use_openai_backend() -> bool:
    return select_backend_kind() == "openai"


def _use_local_models_backend() -> bool:
    return select_backend_kind() == "local-models"


def build_backend() -> Any:
    return _runtime_build_backend()


router = TriModelRouter(build_backend())


def _route_request(prompt: str, image: str | None, language: str, task: str):
    return router.route(prompt, image=image, language=language, task=task)


def _build_route_fn():
    if _spaces is None or not _use_local_models_backend():
        return _route_request
    # One decorated call covers all specialist generations so ZeroGPU moves
    # the loaded role models onto the shared GPU once per request. Outside a
    # ZeroGPU runtime the spaces.GPU decorator is a no-op.
    return _spaces.GPU(duration=local_gpu_duration())(_route_request)


_route_fn = _build_route_fn()


def format_trace(result: Any) -> str:
    lines = [
        f"**Language:** {result.language}  ",
        f"**Route:** {result.plan.reason}  ",
        "",
    ]
    for step in result.steps:
        model = f" (`{step.model}`)" if step.model else ""
        lines.append(
            f"### {step.role.capitalize()} specialist — {step.elapsed_seconds:.2f}s{model}"
        )
        lines.append("")
        body = step.output
        if len(body) > 4000:
            body = body[:4000] + "\n\n... (truncated)"
        lines.append(body)
        lines.append("")
    return "\n".join(lines)


def run(prompt: str, image: str | None, language: str, task: str):
    if not (prompt or "").strip():
        raise gr.Error("Please enter a question first.")
    try:
        result = _route_fn(prompt, image or None, language, task)
    except (BackendError, ValueError) as exc:
        raise gr.Error(str(exc)) from exc
    return result.answer, format_trace(result)


with gr.Blocks(title="REX Tri-Model (Hindi / Hinglish)") as demo:
    gr.Markdown(
        "# REX Tri-Model · Coder + Reasoner/Vision + Output\n"
        "Three small open-weight models work in sequence and hand notes to each "
        "other. The Output model always writes the final answer in **Hindi**, "
        "**Hinglish** or **English**.\n\n"
        "_Experimental demo (v3): the published adapters were trained on a "
        "synthetic, machine-verified corpus that is not native-speaker reviewed. "
        "They can still produce incomplete, wrong or incoherent answers, and "
        "the small pre-model safety filter is a pattern heuristic, not a "
        "safety guarantee. Treat responses as previews, not verified product "
        "advice._"
    )
    with gr.Row():
        with gr.Column(scale=3):
            prompt = gr.Textbox(
                label="Your request",
                lines=4,
                placeholder="Python me CSV padhne ka function likho aur samjhao (Hinglish)",
            )
            image = gr.Image(type="filepath", label="Optional image (screenshot, chart, diagram)")
            with gr.Row():
                language = gr.Dropdown(
                    choices=["auto", "hi", "hinglish", "en"],
                    value="auto",
                    label="Reply language (auto / hi = Hindi / hinglish / en)",
                )
                task = gr.Dropdown(
                    choices=list(TASK_CHOICES),
                    value="auto",
                    label="Route override",
                )
            submit = gr.Button("Ask REX Tri-Model", variant="primary")
        with gr.Column(scale=2):
            answer = gr.Markdown(label="Final answer")
            with gr.Accordion("Specialist trace (Coder / Reasoner / Output)", open=False):
                trace = gr.Markdown()

    submit.click(run, inputs=[prompt, image, language, task], outputs=[answer, trace])
    prompt.submit(run, inputs=[prompt, image, language, task], outputs=[answer, trace])

    gr.Examples(
        examples=[
            ["Python me ek function likho jo list ko reverse kare", None, "hinglish", "auto"],
            ["इमेज में दिख रहे चार्ट का विश्लेषण करो", None, "hi", "auto"],
            ["Explain why a balanced binary search tree has O(log n) lookup", None, "en", "auto"],
            ["Write a Python function to add two numbers", None, "en", "coder"],
        ],
        inputs=[prompt, image, language, task],
    )

if __name__ == "__main__":
    demo.queue(default_concurrency_limit=1).launch()
