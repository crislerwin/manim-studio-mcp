# Manim Studio MCP

MCP server (`stdio`) for producing **3Blue1Brown-style** educational videos with **Manim Community**, a **Bronze Editorial Mathematical Design System** (`φ` golden-ratio zones, safe-bounds assertions, parametric containers), **Gemini TTS** (`gemini-3.8-flash-lite-tts` with SHA-256 audio caching), automated keyframe extraction, and post-render `ffmpeg silencedetect` verification.

## Features

- **Mathematical Design System (`kit/design_system.py` + `kit/geometry_kit.py` + `kit/style_3b1b.py`)**:
  - Safe-frame zones (`HEADER`, `FOOTER`, `STAGE`, `LEFT_HALF`, `RIGHT_HALF`, `LEFT_GOLDEN`, `RIGHT_GOLDEN`) with `place_in_zone(...)`.
  - Parametric containers: `ProbBarGroup`, `token_strip`, `layer_stack` (external return arc), `causal_matrix`, `tradeoff_pair`, `cta_banner`.
  - Pre-render assertions: `assert_in_safe_bounds`, `assert_no_overlap`, `assert_inside_zone`, `assert_min_font_size`, `assert_euler`.
- **Static Linter (`linter.py`)**:
  - Rejects legacy ManimGL APIs (`ShowCreation`, `TextMobject`, `TexText`, `VFadeIn`) and LaTeX-dependent classes (`MathTex`, `Tex`, `DecimalNumber`) before rendering.
- **Audio Quality Gate**:
  - `video_render_final` runs `ffmpeg -af "silencedetect=noise=-45dB:d=2.0"` automatically so silent scenes are caught immediately.

## MCP Tools

| Tool | Description |
| :--- | :--- |
| `video_get_design_system` | Returns palette tokens, zones, container signatures, transitions, and guardrails. |
| `video_save_script` | Saves a 2-column AV script (`script.md`) for human-in-the-loop approval. |
| `video_save_scene` | Saves `scene.py` and runs static Manim CE + 3B1B linting immediately. |
| `video_render_preview` | Renders `480p15` (`-ql`), validates geometry assertions, and extracts PNG keyframes. |
| `video_render_final` | Renders `1080p60` (`-qh`) and verifies audio with `ffmpeg silencedetect`. |
| `video_list_projects` | Lists projects and rendered `1080p60` MP4 outputs. |
| `video_open` | Opens the latest rendered MP4 (macOS `open`). |

## Installation

```bash
pip install -e .
```

## MCP Client Configuration

Example for `~/.gemini/config/mcp_config.json` (Antigravity) or Claude/Cursor/OpenBot:

```json
{
  "mcpServers": {
    "manim-studio": {
      "command": "/path/to/your/.venv/bin/manim-studio-mcp",
      "env": {
        "GEMINI_API_KEY": "your-gemini-api-key",
        "MANIM_STUDIO_OUTPUT_DIR": "~/OpenBot/Shared/videos"
      }
    }
  }
}
```

## Environment Variables

- `GEMINI_API_KEY` — Required for `gemini-3.8-flash-lite-tts` voiceover synthesis.
- `MANIM_STUDIO_OUTPUT_DIR` — Root folder for video projects (defaults to `~/OpenBot/Shared/videos` if present, else `~/manim-studio-videos`).
- `MANIM_STUDIO_BIN` — Optional explicit path to `manim` binary.
- `MANIM_STUDIO_FFMPEG` — Optional explicit path to `ffmpeg` binary.
