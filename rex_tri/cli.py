"""Command-line entry point for the REX tri-model router.

Examples:
    python -m rex_tri "Python me list reverse karne ka function likho" --language hinglish
    python -m rex_tri --image chart.png "Is chart ka analysis karo"
    python -m rex_tri --backend hf "Explain why the sky is blue" --json
"""
from __future__ import annotations

import argparse
import json
import os
import sys

from .backends import BackendError, HuggingFaceBackend, OpenAICompatBackend
from .config import ROLES
from .router import TASK_CHOICES, TriModelRouter


def build_backend(name: str):
    if name == "hf":
        token = os.getenv("HF_TOKEN") or None
        provider = os.getenv("REX_TRI_HF_PROVIDER") or None
        models = {
            role: os.getenv(f"REX_TRI_{role.upper()}_MODEL", cfg.hf_repo)
            for role, cfg in ROLES.items()
        }
        return HuggingFaceBackend(models, token=token, provider=provider)
    return OpenAICompatBackend.from_env()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="rex_tri",
        description="Route a request through REX Coder, Reasoner+Vision and Output.",
    )
    parser.add_argument("prompt", nargs="?", help="User request. Reads stdin when omitted.")
    parser.add_argument("--image", help="Optional local image path, URL or data URI.")
    parser.add_argument("--language", default="auto", choices=["auto", "hi", "hinglish", "en"])
    parser.add_argument("--task", default="auto", choices=TASK_CHOICES)
    parser.add_argument("--backend", default="openai", choices=["openai", "hf"])
    parser.add_argument("--json", action="store_true", help="Print the full result as JSON.")
    args = parser.parse_args(argv)

    prompt = args.prompt if args.prompt is not None else sys.stdin.read()
    try:
        router = TriModelRouter(build_backend(args.backend))
        result = router.route(
            prompt,
            image=args.image,
            language=args.language,
            task=args.task,
        )
    except (BackendError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
    else:
        print(result.answer)
        print(f"[language={result.language}; route={result.plan.reason}]", file=sys.stderr)
        for step in result.steps:
            print(f"[{step.role} {step.elapsed_seconds:.2f}s]", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
