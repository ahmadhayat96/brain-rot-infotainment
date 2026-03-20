"""
Module 1: The Mouth — Voice Synthesis
Modes:
  --mode test  : edge-tts (Microsoft neural TTS, instant, no download)
  --mode clone : XTTS-v2  (true voice cloning, requires /assets/voices/{name}.wav)

Usage:
    uv run python src/modules/voice_gen.py --text "Hello" --voice_name en-US-GuyNeural
    uv run python src/modules/voice_gen.py --text "Hello" --voice_name peter_griffin --mode clone
"""

import argparse
import asyncio
import sys
from pathlib import Path

# ── Paths ──────────────────────────────────────────────────────────────────────
PROJECT_ROOT = Path(__file__).resolve().parents[2]
VOICES_DIR   = PROJECT_ROOT / "assets" / "voices"
OUTPUT_DIR   = PROJECT_ROOT / "temp"
OUTPUT_PATH  = OUTPUT_DIR / "test_voice.wav"


# ── Mode: TEST (edge-tts) ──────────────────────────────────────────────────────
async def _edge_synthesise(text: str, voice: str) -> Path:
    """Use Microsoft edge-tts — no model download, instant synthesis."""
    import edge_tts

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # edge-tts outputs MP3 natively; save as .mp3 then convert to WAV
    mp3_path = OUTPUT_DIR / "test_voice.mp3"

    print(f"[voice_gen:test] Voice: {voice}")
    communicate = edge_tts.Communicate(text=text, voice=voice)
    await communicate.save(str(mp3_path))

    # Convert MP3 → WAV via ffmpeg for pipeline compatibility
    import subprocess
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(mp3_path), str(OUTPUT_PATH)],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    mp3_path.unlink(missing_ok=True)

    print(f"[voice_gen:test] ✅ Output saved → {OUTPUT_PATH}")
    return OUTPUT_PATH


def synthesise_test(text: str, voice: str = "en-US-GuyNeural") -> Path:
    return asyncio.run(_edge_synthesise(text, voice))


# ── Mode: CLONE (XTTS-v2) ─────────────────────────────────────────────────────
def get_device() -> str:
    import torch
    if torch.backends.mps.is_available():
        print("[voice_gen:clone] Using device: mps (Mac GPU)")
        return "mps"
    if torch.cuda.is_available():
        print("[voice_gen:clone] Using device: cuda")
        return "cuda"
    print("[voice_gen:clone] Falling back to device: cpu")
    return "cpu"


def synthesise_clone(text: str, voice_name: str, language: str = "en") -> Path:
    from TTS.api import TTS

    ref_audio = VOICES_DIR / f"{voice_name}.wav"
    if not ref_audio.exists():
        sys.exit(
            f"[voice_gen:clone] ERROR: Reference not found: {ref_audio}\n"
            f"  → Drop a ~6s WAV clip into assets/voices/{voice_name}.wav"
        )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    device = get_device()

    print("[voice_gen:clone] Loading XTTS-v2 model…")
    tts = TTS(model_name="tts_models/multilingual/multi-dataset/xtts_v2").to(device)

    print(f"[voice_gen:clone] Cloning '{voice_name}' | lang={language}")
    tts.tts_to_file(
        text=text,
        speaker_wav=str(ref_audio),
        language=language,
        file_path=str(OUTPUT_PATH),
    )

    print(f"[voice_gen:clone] ✅ Output saved → {OUTPUT_PATH}")
    return OUTPUT_PATH


# ── CLI ────────────────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(description="Module 1: The Mouth")
    parser.add_argument("--text",       required=True,  help="Text to synthesise")
    parser.add_argument("--voice_name", required=True,
                        help="edge-tts voice name (test mode) OR WAV filename without ext (clone mode)")
    parser.add_argument("--mode",       default="test", choices=["test", "clone"],
                        help="test = edge-tts (fast) | clone = XTTS-v2 (quality)")
    parser.add_argument("--language",   default="en",   help="Language for clone mode (default: en)")
    args = parser.parse_args()

    if args.mode == "test":
        print("[voice_gen] Mode: TEST (edge-tts)")
        out = synthesise_test(text=args.text, voice=args.voice_name)
    else:
        print("[voice_gen] Mode: CLONE (XTTS-v2)")
        out = synthesise_clone(text=args.text, voice_name=args.voice_name, language=args.language)

    print(f"[voice_gen] Done → {out}")


if __name__ == "__main__":
    main()
