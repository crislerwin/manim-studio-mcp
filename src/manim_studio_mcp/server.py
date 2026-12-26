"""Manim Studio MCP Server (stdio) — 3Blue1Brown + Bronze Editorial pipeline."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

try:
    from mcp.server.mcpserver import MCPServer as _MCPServer
except ImportError:  # mcp 1.x fallback
    from mcp.server.fastmcp import FastMCP as _MCPServer  # type: ignore[no-redef]

from manim_studio_mcp.linter import lint_scene_code

KIT_DIR = Path(__file__).resolve().parent / "kit"

mcp = _MCPServer(
    "manim-studio",
    instructions=(
        "Production server for 3Blue1Brown-style educational videos with Manim Community, "
        "Bronze Editorial Design System, Gemini TTS, preview keyframe inspection, and "
        "post-render ffmpeg silence detection."
    ),
)


def _output_root() -> Path:
    env_dir = os.environ.get("MANIM_STUDIO_OUTPUT_DIR")
    if env_dir:
        root = Path(env_dir).expanduser().resolve()
    else:
        default_shared = Path("~/OpenBot/Shared/videos").expanduser()
        root = default_shared if default_shared.exists() else Path("~/manim-studio-videos").expanduser()
    root.mkdir(parents=True, exist_ok=True)
    return root


def _manim_bin() -> str:
    env_bin = os.environ.get("MANIM_STUDIO_BIN")
    if env_bin:
        return env_bin
    for candidate in (
        Path(sys.executable).parent / "manim",
        Path(sys.prefix) / "bin" / "manim",
        _output_root() / ".venv" / "bin" / "manim",
        Path("~/OpenBot/Shared/videos/.venv/bin/manim").expanduser(),
    ):
        if candidate.exists():
            return str(candidate)
    found = shutil.which("manim")
    if found:
        return found
    raise FileNotFoundError("Could not locate `manim` binary. Set MANIM_STUDIO_BIN.")


def _ffmpeg_bin() -> str:
    env_bin = os.environ.get("MANIM_STUDIO_FFMPEG")
    if env_bin:
        return env_bin
    for candidate in (shutil.which("ffmpeg"), "/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg"):
        if candidate and Path(candidate).exists():
            return candidate
    raise FileNotFoundError("Could not locate `ffmpeg` binary. Set MANIM_STUDIO_FFMPEG.")


def _safe_slug(slug: str) -> str:
    clean = re.sub(r"[^a-zA-Z0-9_-]+", "-", slug.strip().lower()).strip("-")
    if not clean:
        raise ValueError("Invalid empty slug.")
    return clean


def _resolve_gemini_api_key(env: dict[str, str]) -> str | None:
    key = env.get("GEMINI_API_KEY", "").strip()
    if key:
        return key
    # Fallback: read from user's login shell (~/.zshrc) when GUI MCP hosts omit shell exports
    try:
        out = subprocess.check_output(
            ["/bin/zsh", "-ic", 'printf "%s" "${GEMINI_API_KEY:-}"'],
            text=True,
            stderr=subprocess.DEVNULL,
            timeout=5,
        ).strip()
        if out:
            return out
    except Exception:
        pass
    return None


def _build_env() -> dict[str, str]:
    env = os.environ.copy()
    existing_pp = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{KIT_DIR}:{existing_pp}" if existing_pp else str(KIT_DIR)
    env["PATH"] = f"/opt/homebrew/bin:/usr/local/bin:{env.get('PATH', '')}"
    key = _resolve_gemini_api_key(env)
    if key:
        env["GEMINI_API_KEY"] = key
    return env


def _probe_silence(mp4_path: Path, noise_db: str = "-45dB", min_dur: float = 2.0) -> dict[str, Any]:
    cmd = [
        _ffmpeg_bin(),
        "-i",
        str(mp4_path),
        "-af",
        f"silencedetect=noise={noise_db}:d={min_dur}",
        "-f",
        "null",
        "-",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    stderr = proc.stderr
    dur_match = re.search(r"Duration:\s*([0-9:.]+).*?bitrate:\s*([0-9]+\s*\w+/s)", stderr)
    silences = re.findall(r"silence_start:\s*([0-9.]+)", stderr)
    return {
        "duration": dur_match.group(1) if dur_match else "unknown",
        "bitrate": dur_match.group(2) if dur_match else "unknown",
        "silence_gaps_detected": len(silences),
        "silence_starts_sec": [float(s) for s in silences],
        "audio_ok": len(silences) == 0,
    }


@mcp.tool()
def video_get_design_system() -> dict[str, Any]:
    """Return the 3B1B + Bronze Editorial Design System catalog (zones, tokens, containers, transitions)."""
    return {
        "kit_dir": str(KIT_DIR),
        "palette": {
            "BG_OBSIDIAN": "#0B0A09",
            "SURFACE_CARD": "#171412",
            "SURFACE_BORDER": "#3A2E25",
            "BRONZE_PRIMARY": "#CD7F32",
            "BRONZE_LIGHT": "#E6A86E",
            "GOLD_WARM": "#F3C677",
            "COPPER_DEEP": "#A05A2C",
            "SAGE_SUCCESS": "#7FB685",
            "TERRACOTTA_ERR": "#E06D53",
            "SLATE_INFO": "#7AA2C4",
            "TEXT_PRIMARY": "#F5EFE6",
            "TEXT_MUTED": "#A69888",
        },
        "zones": ["HEADER", "FOOTER", "STAGE", "LEFT_HALF", "RIGHT_HALF", "LEFT_GOLDEN", "RIGHT_GOLDEN"],
        "typography_tokens": {
            "TYPE_H1": 36,
            "TYPE_H2": 28,
            "TYPE_BODY": 21,
            "TYPE_MONO": 16,
            "TYPE_SUPER": 19,
            "MIN_FONT_SIZE": 14,
        },
        "containers": {
            "design_system": [
                "section_header(text, color=BRONZE_LIGHT, size=TYPE_H2)",
                "footer_super(text, color=TEXT_MUTED)",
                "place_in_zone(mobject, zone_name, max_fill=0.96, validate=True)",
                "ProbBarGroup(items=[(label, pct, color), ...], bar_width=3.5, row_buff=0.52)",
                "token_strip(tokens, sublabels=None, highlight_indices=())",
                "layer_stack(labels, width=3.6, with_return_arc=False, arc_side=LEFT)",
                "causal_matrix(n, total_size=2.2, active_color=GOLD_WARM, causal=True)",
                "tradeoff_pair(pro_title, pro_sub, con_title, con_sub)",
                "cta_banner(headline, cta_line='Like  •  Comente o próximo tema  •  Inscreva-se')",
            ],
            "style_3b1b": [
                "NarratedArchScene (context manager: with self.voiceover(text): ...)",
                "GlowDot",
                "FlashAround",
                "VHighlight",
                "attach_trail",
                "arch_node",
                "flow_arrow",
                "live_number",
                "state_cell",
                "db_icon / queue_icon / lock_icon / clock_icon",
            ],
            "geometry_kit": [
                "safe_bounds()",
                "phi_anchor(x_ratio, y_ratio)",
                "assert_in_safe_bounds(mob, label)",
                "assert_no_overlap(*named_mobjects, min_gap=0.05)",
                "regular_ngon / golden_rectangle / log_spiral / platonic_mesh / assert_euler",
            ],
        },
        "transitions": [
            "transition_beat(scene, outgoing, incoming, run_time=0.85)",
            "reveal_staggered(items, shift=UP*0.14, lag=0.14)",
            "connect_arc(src_box, dst_box, weight=1.0, color=GOLD_WARM, above=True)",
            "highlight_beat(scene, target, color=GOLD_WARM, run_time=0.9)",
        ],
        "guardrails": [
            "assert_inside_zone(mob, zone_name, label)",
            "assert_min_font_size(mob, min_pt=14, label)",
            "Never use MathTex, Tex, DecimalNumber, ShowCreation, TextMobject, or Write() on UI text.",
        ],
    }


@mcp.tool()
def video_save_script(slug: str, script_markdown: str) -> dict[str, Any]:
    """Save a 2-column AV Script (`script.md`) for human-in-the-loop approval before rendering."""
    clean = _safe_slug(slug)
    proj_dir = _output_root() / clean
    proj_dir.mkdir(parents=True, exist_ok=True)
    script_path = proj_dir / "script.md"
    script_path.write_text(script_markdown, encoding="utf-8")
    return {
        "slug": clean,
        "script_path": str(script_path),
        "bytes": len(script_markdown.encode("utf-8")),
        "next_step": "Ask user to approve script.md (HITL gate) before calling video_save_scene / video_render_preview.",
    }


@mcp.tool()
def video_save_scene(slug: str, python_code: str) -> dict[str, Any]:
    """Save `scene.py` and run static Manim CE + 3B1B Design System linting immediately."""
    clean = _safe_slug(slug)
    issues = lint_scene_code(python_code)
    errors = [i for i in issues if i.severity == "error"]
    warnings = [i for i in issues if i.severity == "warning"]

    proj_dir = _output_root() / clean
    proj_dir.mkdir(parents=True, exist_ok=True)
    scene_path = proj_dir / "scene.py"
    scene_path.write_text(python_code, encoding="utf-8")

    return {
        "slug": clean,
        "scene_path": str(scene_path),
        "ok": len(errors) == 0,
        "errors": [{"line": e.line, "code": e.code, "message": e.message} for e in errors],
        "warnings": [{"line": w.line, "code": w.code, "message": w.message} for w in warnings],
    }


@mcp.tool()
def video_render_preview(
    slug: str,
    scene_name: str,
    keyframe_interval_sec: int = 20,
) -> dict[str, Any]:
    """Render 480p15 preview (`-ql`), validate geometry assertions, and extract PNG keyframes for visual inspection."""
    clean = _safe_slug(slug)
    proj_dir = _output_root() / clean
    scene_file = proj_dir / "scene.py"
    if not scene_file.exists():
        raise FileNotFoundError(f"Scene file not found: {scene_file}")

    lint_errors = [i for i in lint_scene_code(scene_file.read_text(encoding="utf-8")) if i.severity == "error"]
    if lint_errors:
        return {
            "ok": False,
            "stage": "lint",
            "errors": [{"line": e.line, "code": e.code, "message": e.message} for e in lint_errors],
        }

    cmd = [_manim_bin(), "-ql", "scene.py", scene_name]
    proc = subprocess.run(cmd, cwd=str(proj_dir), env=_build_env(), capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        return {
            "ok": False,
            "stage": "manim_preview",
            "returncode": proc.returncode,
            "stderr_tail": proc.stderr[-2500:],
            "stdout_tail": proc.stdout[-1500:],
        }

    mp4_path = proj_dir / "media" / "videos" / "scene" / "480p15" / f"{scene_name}.mp4"
    frames_dir = Path("/tmp") / f"manim_studio_frames_{clean}"
    frames_dir.mkdir(parents=True, exist_ok=True)
    for old in frames_dir.glob("frame_*.png"):
        old.unlink()

    ff_cmd = [
        _ffmpeg_bin(),
        "-y",
        "-i",
        str(mp4_path),
        "-vf",
        f"fps=1/{max(5, int(keyframe_interval_sec))}",
        str(frames_dir / "frame_%02d.png"),
    ]
    subprocess.run(ff_cmd, capture_output=True, text=True, check=False)
    keyframes = sorted(str(p) for p in frames_dir.glob("frame_*.png"))

    return {
        "ok": True,
        "preview_mp4": str(mp4_path),
        "keyframes": keyframes,
        "next_step": "Visually inspect keyframes before calling video_render_final.",
    }


@mcp.tool()
def video_render_final(slug: str, scene_name: str) -> dict[str, Any]:
    """Render final 1080p60 (`-qh`) video and run mandatory post-render `ffmpeg silencedetect` verification."""
    clean = _safe_slug(slug)
    proj_dir = _output_root() / clean
    scene_file = proj_dir / "scene.py"
    if not scene_file.exists():
        raise FileNotFoundError(f"Scene file not found: {scene_file}")

    cmd = [_manim_bin(), "-qh", "scene.py", scene_name]
    proc = subprocess.run(cmd, cwd=str(proj_dir), env=_build_env(), capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        return {
            "ok": False,
            "stage": "manim_final",
            "returncode": proc.returncode,
            "stderr_tail": proc.stderr[-2500:],
        }

    mp4_path = proj_dir / "media" / "videos" / "scene" / "1080p60" / f"{scene_name}.mp4"
    audio_check = _probe_silence(mp4_path)
    return {
        "ok": audio_check["audio_ok"],
        "final_mp4": str(mp4_path),
        "audio_check": audio_check,
        "open_command": f"open {mp4_path}",
    }


@mcp.tool()
def video_list_projects() -> dict[str, Any]:
    """List video projects stored in the studio output directory and their rendered MP4s."""
    root = _output_root()
    projects = []
    for entry in sorted(root.iterdir()):
        if not entry.is_dir() or entry.name.startswith(("_", ".")):
            continue
        mp4s = sorted(str(p) for p in entry.glob("media/videos/scene/1080p60/*.mp4"))
        projects.append(
            {
                "slug": entry.name,
                "has_script": (entry / "script.md").exists(),
                "has_scene": (entry / "scene.py").exists(),
                "final_mp4s": mp4s,
            }
        )
    return {"output_root": str(root), "projects": projects}


@mcp.tool()
def video_open(slug: str) -> dict[str, Any]:
    """Open the latest rendered 1080p60 MP4 for a project using macOS `open`."""
    clean = _safe_slug(slug)
    proj_dir = _output_root() / clean
    mp4s = sorted(proj_dir.glob("media/videos/scene/1080p60/*.mp4"))
    if not mp4s:
        raise FileNotFoundError(f"No 1080p60 MP4 found under {proj_dir}")
    target = mp4s[-1]
    subprocess.run(["open", str(target)], check=False)
    return {"opened": str(target)}


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
