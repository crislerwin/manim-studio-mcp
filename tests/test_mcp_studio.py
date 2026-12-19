"""Unit tests for Manim Studio MCP linter, design system catalog, and tool contracts."""

from __future__ import annotations

import os
import sys
from pathlib import Path

from manim_studio_mcp.linter import lint_scene_code
from manim_studio_mcp.server import (
    KIT_DIR,
    video_get_design_system,
    video_save_scene,
    video_save_script,
)


def test_linter_rejects_manimgl_and_latex():
    bad = """
from manim import MathTex, ShowCreation, Scene
class Bad(Scene):
    def construct(self):
        self.play(ShowCreation(MathTex("x^2")))
"""
    issues = lint_scene_code(bad)
    codes = {i.code for i in issues if i.severity == "error"}
    assert "BANNED_API" in codes


def test_linter_accepts_clean_narrated_scene():
    good = """
from manim import FadeIn, UP
from style_3b1b import NarratedArchScene
from design_system import section_header

class CleanScene(NarratedArchScene):
    def construct(self):
        h = section_header("Hello")
        with self.voiceover("Teste"):
            self.play(FadeIn(h, shift=UP * 0.15))
"""
    issues = lint_scene_code(good)
    errors = [i for i in issues if i.severity == "error"]
    assert errors == []


def test_design_system_catalog_and_kit_imports():
    cat = video_get_design_system()
    assert "LEFT_GOLDEN" in cat["zones"]
    assert "RIGHT_GOLDEN" in cat["zones"]
    assert Path(cat["kit_dir"]) == KIT_DIR

    sys.path.insert(0, str(KIT_DIR))
    import design_system  # noqa: F401
    import geometry_kit  # noqa: F401
    import style_3b1b  # noqa: F401


def test_save_script_and_scene_roundtrip(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("MANIM_STUDIO_OUTPUT_DIR", str(tmp_path))
    s_res = video_save_script("demo-topic", "# Script\n")
    assert Path(s_res["script_path"]).exists()

    sc_res = video_save_scene(
        "demo-topic",
        "from style_3b1b import NarratedArchScene\nclass Demo(NarratedArchScene):\n    def construct(self):\n        pass\n",
    )
    assert sc_res["ok"] is True
    assert Path(sc_res["scene_path"]).exists()
