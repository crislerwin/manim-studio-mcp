"""Static AST + regex linter for Manim Community v0.22+ scenes."""

from __future__ import annotations

import ast
import re
from dataclasses import dataclass

BANNED_MANIMGL_NAMES = {
    "ShowCreation": "Use `Create` (Manim Community).",
    "TextMobject": "Use `Text` (Manim Community).",
    "TexText": "Use `Text` (no LaTeX dependency).",
    "VFadeIn": "Use `FadeIn` (Manim Community).",
    "MathTex": "Avoid LaTeX dependency; use `Text` or `live_number()`.",
    "Tex": "Avoid LaTeX dependency; use `Text`.",
    "DecimalNumber": "Avoid LaTeX dependency; use `live_number()` inside `state_cell()`.",
}


@dataclass(frozen=True)
class LintIssue:
    severity: str  # "error" | "warning"
    line: int
    code: str
    message: str


def lint_scene_code(source: str) -> list[LintIssue]:
    """Validate Python syntax and enforce Manim CE + 3B1B Design System guardrails."""
    issues: list[LintIssue] = []

    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        issues.append(
            LintIssue(
                severity="error",
                line=exc.lineno or 1,
                code="SYNTAX_ERROR",
                message=f"SyntaxError: {exc.msg}",
            )
        )
        return issues

    has_narrated_scene = False
    for node in ast.walk(tree):
        # Detect class inheriting NarratedArchScene
        if isinstance(node, ast.ClassDef):
            for base in node.bases:
                if isinstance(base, ast.Name) and base.id == "NarratedArchScene":
                    has_narrated_scene = True

        # Detect banned ManimGL / LaTeX identifiers in imports or calls
        if isinstance(node, ast.ImportFrom):
            for alias in node.names:
                if alias.name in BANNED_MANIMGL_NAMES:
                    issues.append(
                        LintIssue(
                            severity="error",
                            line=node.lineno,
                            code="BANNED_API",
                            message=f"`{alias.name}` is disallowed. {BANNED_MANIMGL_NAMES[alias.name]}",
                        )
                    )
        elif isinstance(node, ast.Call):
            fn = node.func
            fn_name = fn.id if isinstance(fn, ast.Name) else (fn.attr if isinstance(fn, ast.Attribute) else None)
            if fn_name in BANNED_MANIMGL_NAMES:
                issues.append(
                    LintIssue(
                        severity="error",
                        line=node.lineno,
                        code="BANNED_API",
                        message=f"`{fn_name}(...)` is disallowed. {BANNED_MANIMGL_NAMES[fn_name]}",
                    )
                )
            elif fn_name == "Write":
                issues.append(
                    LintIssue(
                        severity="warning",
                        line=node.lineno,
                        code="NO_WRITE_ON_UI",
                        message="Avoid `Write(...)` on UI text/titles; use `FadeIn(mob, shift=UP * 0.15)` instead.",
                    )
                )

    if not has_narrated_scene:
        issues.append(
            LintIssue(
                severity="warning",
                line=1,
                code="MISSING_BASE_SCENE",
                message="No class inherits from `NarratedArchScene` (required for cached Gemini TTS + Bronze grid).",
            )
        )

    # Warn if raw Transform(...) is chained instead of ReplacementTransform
    if re.search(r"\bTransform\s*\(", source) and "ReplacementTransform" not in source:
        issues.append(
            LintIssue(
                severity="warning",
                line=1,
                code="PREFER_REPLACEMENT_TRANSFORM",
                message="Prefer `ReplacementTransform` or `ValueTracker` over chaining plain `Transform(...)`.",
            )
        )

    return issues
