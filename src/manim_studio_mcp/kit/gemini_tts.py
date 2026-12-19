#!/usr/bin/env python3
"""
gemini_tts.py — Unified TTS helper for Manim architecture videos.

Supports:
  1. `gemini` (default): Gemini Native TTS (`gemini-2.5-flash-preview-tts`) via GEMINI_API_KEY.
  2. `kokoro-api`: Local Kokoro-FastAPI server (`http://localhost:8880/v1/audio/speech`, zero extra Python deps).
  3. `kokoro`: Local Python `kokoro` package (`KPipeline(lang_code='p')`, 100% offline).

Features:
- Content-addressed disk cache (SHA-256 of provider + model + voice + style + text) so
  re-rendering Manim scenes never re-fetches or re-synthesizes unchanged narration lines.
- Returns `(wav_path, duration_seconds)` so Manim animations stay synced to speech.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import sys
import urllib.error
import urllib.request
import wave
from pathlib import Path

DEFAULT_PROVIDER = "gemini"
DEFAULT_MODEL = "gemini-3.8-flash-lite-tts"
DEFAULT_VOICE = "Charon"  # Gemini: Charon (grave/calma), Fenrir, Kore, Puck, Aoede, Leda, Orus, Zephyr
DEFAULT_CHATTERBOX_MODEL = "theoracleguy/Chatterbox-Multilingual-pt-br-MLX"
DEFAULT_CHATTERBOX_EXAGGERATION = 0.35
DEFAULT_QWEN3_MODEL = "mlx-community/Qwen3-TTS-12Hz-1.7B-Base-8bit"
DEFAULT_QWEN3_VOICE = ""
DEFAULT_QWEN3_INSTRUCT = (
    "A calm, clear Brazilian Portuguese male voice, natural São Paulo accent, educational documentary tone."
)
DEFAULT_REF_AUDIO = Path(__file__).resolve().parent / "voice_anchor.wav"
DEFAULT_REF_TEXT = Path(__file__).resolve().parent / "voice_anchor.txt"
DEFAULT_KOKORO_VOICE = "pm_alex"  # PT-BR: pf_dora, pm_alex, pm_santa
SAMPLE_RATE = 24000
CHANNELS = 1
SAMPLE_WIDTH = 2  # 16-bit PCM

_MLX_MODEL_CACHE: dict[str, object] = {}


def write_pcm_to_wav(pcm_bytes: bytes, output_path: Path, sample_rate: int = SAMPLE_RATE) -> float:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(output_path), "wb") as wf:
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(SAMPLE_WIDTH)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_bytes)
    num_frames = len(pcm_bytes) / (CHANNELS * SAMPLE_WIDTH)
    return num_frames / float(sample_rate)


def get_wav_duration(wav_path: Path) -> float:
    with wave.open(str(wav_path), "rb") as wf:
        return wf.getnframes() / float(wf.getframerate())


def _load_api_key() -> str | None:
    if os.environ.get("GEMINI_API_KEY"):
        return os.environ["GEMINI_API_KEY"]
    for env_path in (Path.home() / "OpenBot/Shared/videos/.env", Path(__file__).parent / ".env"):
        if env_path.is_file():
            for line in env_path.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if line.startswith("GEMINI_API_KEY="):
                    return line.split("=", 1)[1].strip().strip('"').strip("'")
    return None


def _synthesize_gemini(text: str, voice: str, style: str, model: str | None, out_path: Path) -> float:
    chosen_model = model or os.environ.get("GEMINI_TTS_MODEL", DEFAULT_MODEL)

    api_key = _load_api_key()
    if not api_key:
        raise RuntimeError(
            "Missing GEMINI_API_KEY. Set it in ~/.zshrc or in ~/OpenBot/Shared/videos/.env."
        )

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{chosen_model}:generateContent?key={api_key}"
    part: dict[str, object] = {"text": text}
    if style and "3.8" in chosen_model:
        part["speechMetadata"] = {"style": style}
    elif style and "2.5" in chosen_model:
        part["text"] = f"{style}: {text}"

    payload = {
        "contents": [{"role": "user", "parts": [part]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {
                "voiceConfig": {
                    "prebuiltVoiceConfig": {"voiceName": voice}
                }
            },
        },
    }

    import time

    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    last_exc: Exception | None = None
    data = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=90) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            break
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")[:400]
            if exc.code in (429, 500, 502, 503, 504) and attempt < 2:
                last_exc = exc
                time.sleep(2 * (attempt + 1))
                continue
            raise RuntimeError(f"Gemini TTS HTTP {exc.code}: {body}") from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last_exc = exc
            if attempt < 2:
                time.sleep(2 * (attempt + 1))
                continue
            raise RuntimeError(f"Gemini TTS network/timeout error: {exc}") from exc
    if data is None:
        raise RuntimeError(f"Gemini TTS failed after retries: {last_exc}")

    parts = data["candidates"][0]["content"]["parts"]
    inline = next((p["inlineData"] for p in parts if "inlineData" in p), None)
    if not inline or "data" not in inline:
        raise RuntimeError(f"Gemini TTS returned no audio inlineData: {json.dumps(data)[:300]}")

    audio_bytes = base64.b64decode(inline["data"])
    mime_type = str(inline.get("mimeType", "")).lower()
    if audio_bytes.startswith(b"RIFF") or "wav" in mime_type:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(audio_bytes)
        return get_wav_duration(out_path)
    return write_pcm_to_wav(audio_bytes, out_path)


def _synthesize_kokoro_api(text: str, voice: str, out_path: Path) -> float:
    base_url = os.environ.get("KOKORO_API_URL", "http://localhost:8880").rstrip("/")
    speed = float(os.environ.get("KOKORO_SPEED", "1.0"))
    payload = {
        "model": "kokoro",
        "input": text,
        "voice": voice,
        "response_format": "wav",
        "speed": speed,
    }
    req = urllib.request.Request(
        f"{base_url}/v1/audio/speech",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            wav_bytes = resp.read()
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")[:400]
        raise RuntimeError(f"Kokoro API HTTP {exc.code}: {body}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(
            f"Could not reach Kokoro-FastAPI at {base_url}: {exc.reason}. "
            "Start it with: docker run -d -p 8880:8880 ghcr.io/remsky/kokoro-fastapi-cpu"
        ) from exc

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(wav_bytes)
    return get_wav_duration(out_path)


def _synthesize_kokoro_local(text: str, voice: str, out_path: Path) -> float:
    try:
        import numpy as np  # type: ignore
        from kokoro import KPipeline  # type: ignore
    except ImportError as exc:
        raise RuntimeError(
            "Local Kokoro requires `kokoro` installed in the venv: "
            "brew install espeak-ng && ~/OpenBot/Shared/videos/.venv/bin/pip install -U 'kokoro>=0.9.4' soundfile"
        ) from exc

    lang_code = os.environ.get("KOKORO_LANG", "p")  # 'p' = Português (pt-br)
    speed = float(os.environ.get("KOKORO_SPEED", "1.0"))
    pipeline = KPipeline(lang_code=lang_code)

    chunks = [audio for _, _, audio in pipeline(text, voice=voice, speed=speed, split_pattern=r"\n+")]
    if not chunks:
        raise RuntimeError("Kokoro returned empty audio.")

    combined = np.concatenate(chunks) if len(chunks) > 1 else chunks[0]
    pcm_int16 = (np.clip(combined, -1.0, 1.0) * 32767.0).astype(np.int16)
    return write_pcm_to_wav(pcm_int16.tobytes(), out_path, sample_rate=SAMPLE_RATE)


def _resolve_ref_voice() -> tuple[str | None, str | None]:
    env_audio = os.environ.get("QWEN3_REF_AUDIO")
    env_text = os.environ.get("QWEN3_REF_TEXT")
    if env_audio and Path(env_audio).is_file():
        return env_audio, env_text
    if DEFAULT_REF_AUDIO.is_file() and DEFAULT_REF_TEXT.is_file():
        return str(DEFAULT_REF_AUDIO), DEFAULT_REF_TEXT.read_text(encoding="utf-8").strip()
    return None, None


def _synthesize_qwen3_mlx(
    text: str,
    voice: str | None,
    instruct: str | None,
    ref_audio: str | None,
    ref_text: str | None,
    model_id: str,
    out_path: Path,
) -> float:
    try:
        from mlx_audio.tts.generate import generate_audio  # type: ignore
        from mlx_audio.tts.utils import load_model  # type: ignore
    except ImportError as exc:
        raise RuntimeError(
            "Qwen3-TTS local requires `mlx-audio` in the venv: "
            "~/OpenBot/Shared/videos/.venv/bin/pip install -U mlx-audio"
        ) from exc

    if model_id not in _MLX_MODEL_CACHE:
        _MLX_MODEL_CACHE[model_id] = load_model(model_id)
    loaded_model = _MLX_MODEL_CACHE[model_id]

    lang_code = os.environ.get("QWEN3_LANG", "portuguese")
    speed = float(os.environ.get("QWEN3_SPEED", "1.0"))
    out_path.parent.mkdir(parents=True, exist_ok=True)

    generate_audio(
        text=text,
        model=loaded_model,
        voice=voice or None,
        instruct=instruct or None,
        ref_audio=ref_audio,
        ref_text=ref_text,
        speed=speed,
        lang_code=lang_code,
        output_path=str(out_path.parent),
        file_prefix=out_path.stem,
        audio_format="wav",
        join_audio=True,
        play=False,
        verbose=False,
    )
    if not out_path.is_file():
        raise RuntimeError(f"Qwen3-TTS did not produce expected file: {out_path}")
    return get_wav_duration(out_path)


def _synthesize_chatterbox_mlx(
    text: str,
    ref_audio: str,
    exaggeration: float,
    model_id: str,
    out_path: Path,
) -> float:
    try:
        from mlx_audio.tts.generate import generate_audio  # type: ignore
        from mlx_audio.tts.utils import load_model  # type: ignore
    except ImportError as exc:
        raise RuntimeError(
            "Chatterbox PT-BR local requires `mlx-audio` in the venv: "
            "~/OpenBot/Shared/videos/.venv/bin/pip install -U mlx-audio"
        ) from exc

    if model_id not in _MLX_MODEL_CACHE:
        _MLX_MODEL_CACHE[model_id] = load_model(model_id)
    loaded_model = _MLX_MODEL_CACHE[model_id]

    speed = float(os.environ.get("CHATTERBOX_SPEED", "1.0"))
    out_path.parent.mkdir(parents=True, exist_ok=True)

    generate_audio(
        text=text,
        model=loaded_model,
        ref_audio=ref_audio,
        exaggeration=exaggeration,
        speed=speed,
        lang_code="pt",
        output_path=str(out_path.parent),
        file_prefix=out_path.stem,
        audio_format="wav",
        join_audio=True,
        play=False,
        verbose=False,
    )
    if not out_path.is_file():
        raise RuntimeError(f"Chatterbox did not produce expected file: {out_path}")
    return get_wav_duration(out_path)


def synthesize(
    text: str,
    cache_dir: str | Path = "audio_cache",
    voice: str | None = None,
    style: str = "calm, clear, educational documentary tone, Brazilian Portuguese",
    model: str | None = None,
    provider: str | None = None,
) -> tuple[Path, float]:
    """Synthesize speech via `chatterbox` (default, PT-BR local MLX), `qwen3`, `gemini`, `kokoro-api`, or `kokoro`."""
    chosen_provider = (provider or os.environ.get("TTS_PROVIDER", DEFAULT_PROVIDER)).strip().lower()
    ref_audio: str | None = None
    ref_text: str | None = None
    exaggeration = DEFAULT_CHATTERBOX_EXAGGERATION
    if chosen_provider == "chatterbox":
        chosen_model = model or os.environ.get("CHATTERBOX_MODEL", DEFAULT_CHATTERBOX_MODEL)
        ref_audio, _ = _resolve_ref_voice()
        if not ref_audio:
            raise RuntimeError(
                "Chatterbox PT-BR requires voice_anchor.wav in _template/ or QWEN3_REF_AUDIO."
            )
        exaggeration = float(os.environ.get("CHATTERBOX_EXAGGERATION", str(DEFAULT_CHATTERBOX_EXAGGERATION)))
        speed = os.environ.get("CHATTERBOX_SPEED", "1.0")
        file_tag = "chatterbox_ptbr"
        ref_sig = f"{Path(ref_audio).stat().st_size}|{exaggeration}|{speed}"
        cache_input = f"{chosen_provider}|{chosen_model}|{ref_sig}|{text}"
    elif chosen_provider == "qwen3":
        chosen_model = model or os.environ.get("QWEN3_MODEL", DEFAULT_QWEN3_MODEL)
        is_voicedesign = "voicedesign" in chosen_model.lower()
        is_base = "base" in chosen_model.lower()
        if is_base:
            ref_audio, ref_text = _resolve_ref_voice()
            if not ref_audio:
                raise RuntimeError(
                    "Qwen3 Base voice cloning requires voice_anchor.wav + voice_anchor.txt in _template/ "
                    "or QWEN3_REF_AUDIO + QWEN3_REF_TEXT."
                )
            chosen_voice = ""
            file_tag = "qwen3_anchor"
        elif is_voicedesign:
            chosen_voice = ""
            file_tag = "qwen3_ptbr"
        else:
            chosen_voice = voice if voice and voice != DEFAULT_VOICE else os.environ.get("QWEN3_VOICE", DEFAULT_QWEN3_VOICE)
            file_tag = (chosen_voice or "qwen3").lower()
        lang_code = os.environ.get("QWEN3_LANG", "portuguese")
        instruct = os.environ.get("QWEN3_INSTRUCT", DEFAULT_QWEN3_INSTRUCT if is_voicedesign else "")
        ref_sig = f"{Path(ref_audio).stat().st_size if ref_audio else ''}|{ref_text or ''}"
        cache_input = f"{chosen_provider}|{chosen_model}|{chosen_voice}|{lang_code}|{instruct}|{ref_sig}|{text}"
    elif chosen_provider in ("kokoro", "kokoro-api"):
        chosen_voice = voice if voice and voice != DEFAULT_VOICE else os.environ.get("KOKORO_VOICE", DEFAULT_KOKORO_VOICE)
        file_tag = chosen_voice.lower()
        chosen_model = "kokoro-82m"
        instruct = ""
        cache_input = f"{chosen_provider}|{chosen_model}|{chosen_voice}|{text}"
    else:
        chosen_voice = voice or DEFAULT_VOICE
        file_tag = chosen_voice.lower()
        chosen_model = model or os.environ.get("GEMINI_TTS_MODEL", DEFAULT_MODEL)
        instruct = ""
        prompt_text = f"{style}: {text}" if style else text
        cache_input = f"{chosen_model}|{chosen_voice}|{prompt_text}"

    key = hashlib.sha256(cache_input.encode("utf-8")).hexdigest()[:16]
    out_path = Path(cache_dir) / f"{file_tag}_{key}.wav"
    if out_path.is_file() and out_path.stat().st_size > 44:
        return out_path, get_wav_duration(out_path)

    if chosen_provider == "chatterbox":
        duration = _synthesize_chatterbox_mlx(text, ref_audio, exaggeration, chosen_model, out_path)
    elif chosen_provider == "qwen3":
        duration = _synthesize_qwen3_mlx(text, chosen_voice, instruct, ref_audio, ref_text, chosen_model, out_path)
    elif chosen_provider == "gemini":
        duration = _synthesize_gemini(text, chosen_voice, style, model, out_path)
    elif chosen_provider == "kokoro-api":
        duration = _synthesize_kokoro_api(text, chosen_voice, out_path)
    elif chosen_provider == "kokoro":
        duration = _synthesize_kokoro_local(text, chosen_voice, out_path)
    else:
        raise ValueError(f"Unsupported TTS_PROVIDER: {chosen_provider} (use chatterbox | qwen3 | gemini | kokoro-api | kokoro)")

    return out_path, duration


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: TTS_PROVIDER=qwen3|gemini|kokoro-api|kokoro python3 gemini_tts.py \"Texto\" [VoiceName]")
        raise SystemExit(1)
    sample_text = sys.argv[1]
    voice_name = sys.argv[2] if len(sys.argv) > 2 else None
    wav_file, dur = synthesize(sample_text, voice=voice_name)
    print(f"Generated: {wav_file} ({dur:.2f}s)")
