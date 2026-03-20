"""
Module 3: The Eyes & Stitcher — FFmpeg Overlay + Subtitle Engine
Usage:
    uv run python src/modules/stitcher.py
    uv run python src/modules/stitcher.py --voice temp/test_voice.wav --output output/final.mp4
    uv run python src/modules/stitcher.py --no-subtitles --no-overlay
"""

import argparse
import json
import random
import re
import subprocess
from pathlib import Path

import ffmpeg

# ── Paths ──────────────────────────────────────────────────────────────────────
PROJECT_ROOT = Path(__file__).resolve().parents[2]
BG_VIDEO_DIR = PROJECT_ROOT / "assets" / "bg_video"
OVERLAYS_DIR = PROJECT_ROOT / "assets" / "overlays"
VOICE_PATH   = PROJECT_ROOT / "temp" / "test_voice.wav"
WORDS_JSON   = PROJECT_ROOT / "temp" / "words.json"
OUTPUT_DIR   = PROJECT_ROOT / "output"
OUTPUT_PATH  = OUTPUT_DIR / "final.mp4"
DIAGRAM_PATH = OVERLAYS_DIR / "diagram.png"


# ── Utilities ──────────────────────────────────────────────────────────────────
def get_audio_duration(wav_path: Path) -> float:
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(wav_path)],
        capture_output=True, text=True, check=True,
    )
    return float(result.stdout.strip())


def pick_random_video(directory: Path) -> Path:
    clips = list(directory.glob("*.mp4"))
    if not clips:
        raise FileNotFoundError(
            f"[stitcher] No .mp4 files found in {directory}\n"
            "  → Drop a background clip into assets/bg_video/"
        )
    chosen = random.choice(clips)
    print(f"[stitcher] Selected background: {chosen.name}")
    return chosen


def sanitize_drawtext(text: str) -> str:
    """Escape special characters for FFmpeg drawtext filter."""
    text = text.strip()
    # Strip ALL characters that could break FFmpeg filter graph parsing
    text = re.sub(r"[^A-Za-z0-9 ]", "", text)
    return text.upper()


# ── Subtitle Engine ────────────────────────────────────────────────────────────
def transcribe_audio(wav_path: Path, output_json: Path) -> list[dict]:
    """
    Run Whisper base model with word-level timestamps.
    Returns list of {word, start, end} dicts.
    Caches result to JSON — delete temp/words.json to force re-transcription.
    """
    if output_json.exists():
        print(f"[subtitles] Using cached timestamps: {output_json.name}")
        with open(output_json) as f:
            return json.load(f)

    print("[subtitles] Transcribing with Whisper (base)…")
    import whisper

    model = whisper.load_model("base")
    result = model.transcribe(
        str(wav_path),
        word_timestamps=True,
        verbose=False,
    )

    words = []
    for segment in result.get("segments", []):
        for w in segment.get("words", []):
            words.append({
                "word":  w["word"].strip(),
                "start": round(w["start"], 3),
                "end":   round(w["end"],   3),
            })

    output_json.parent.mkdir(parents=True, exist_ok=True)
    with open(output_json, "w") as f:
        json.dump(words, f, indent=2)

    print(f"[subtitles] {len(words)} words timestamped → {output_json.name}")
    return words


def render_subtitle_video(
    words: list[dict],
    duration: float,
    video_w: int,
    video_h: int,
    fps: int,
    output_path: Path,
) -> None:
    """
    Render a per-word subtitle video (RGBA frames → lossless video) using Pillow.
    Each frame shows the current active word centered on a transparent background:
      - Shadow layer  : black offset
      - Body layer    : Yellow (#FFFF00)
      - Onset layer   : White for first 55% of word duration
    The result is a lossless video composited over the background via FFmpeg overlay.
    """
    from PIL import Image, ImageDraw, ImageFont

    FONT_PATH = "/System/Library/Fonts/Supplemental/Impact.ttf"
    FONT_SIZE = 100
    SHADOW_OFFSET = 5

    try:
        font = ImageFont.truetype(FONT_PATH, FONT_SIZE)
    except OSError:
        print("[subtitles] Impact not found — falling back to default font")
        font = ImageFont.load_default()

    total_frames = int(duration * fps) + 1

    # Build a lookup: frame_index → (word_text, is_onset)
    frame_word: dict[int, tuple[str, bool]] = {}
    for w in words:
        word_text  = w["word"].strip().upper()
        onset_end  = w["start"] + (w["end"] - w["start"]) * 0.55
        for fi in range(total_frames):
            t = fi / fps
            if w["start"] <= t < w["end"]:
                frame_word[fi] = (word_text, t < onset_end)

    # Pipe raw RGBA frames into ffmpeg to produce a subtitle video
    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-s", f"{video_w}x{video_h}",
        "-pix_fmt", "rgba",
        "-r", str(fps),
        "-i", "pipe:0",
        "-vcodec", "qtrle",   # lossless, supports alpha
        "-t", str(duration),
        str(output_path),
    ]

    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)

    for fi in range(total_frames):
        frame = Image.new("RGBA", (video_w, video_h), (0, 0, 0, 0))

        if fi in frame_word:
            word_text, is_onset = frame_word[fi]
            draw = ImageDraw.Draw(frame)

            # Measure text to center it
            bbox = draw.textbbox((0, 0), word_text, font=font)
            tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
            x = (video_w - tw) // 2
            y = (video_h - th) // 2

            # Shadow
            draw.text((x + SHADOW_OFFSET, y + SHADOW_OFFSET), word_text,
                      font=font, fill=(0, 0, 0, 200))
            # Body: white onset flash OR yellow body
            color = (255, 255, 255, 255) if is_onset else (255, 255, 0, 255)
            # Outline (fake bold border)
            for dx, dy in [(-3,0),(3,0),(0,-3),(0,3)]:
                draw.text((x + dx, y + dy), word_text, font=font, fill=(0, 0, 0, 230))
            # Main text
            draw.text((x, y), word_text, font=font, fill=color)

        proc.stdin.write(frame.tobytes())

    proc.stdin.close()
    proc.wait()
    print(f"[subtitles] Subtitle video rendered → {output_path.name}")


# ── Main Stitch ────────────────────────────────────────────────────────────────
def stitch(
    voice_path: Path,
    output_path: Path,
    use_overlay: bool  = True,
    use_subtitles: bool = True,
) -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    if not voice_path.exists():
        raise FileNotFoundError(
            f"[stitcher] Voice file not found: {voice_path}\n"
            "  → Run voice_gen.py first"
        )

    duration = get_audio_duration(voice_path)
    print(f"[stitcher] Audio duration: {duration:.2f}s")
    bg_clip = pick_random_video(BG_VIDEO_DIR)

    # ── Probe video dimensions ─────────────────────────────────────────────────
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=width,height,r_frame_rate",
         "-of", "default=noprint_wrappers=1", str(bg_clip)],
        capture_output=True, text=True, check=True,
    )
    video_w, video_h, fps = 1080, 1920, 30  # sensible defaults
    for line in probe.stdout.splitlines():
        if line.startswith("width="):
            video_w = int(line.split("=")[1])
        elif line.startswith("height="):
            video_h = int(line.split("=")[1])
        elif line.startswith("r_frame_rate="):
            num, den = line.split("=")[1].split("/")
            fps = round(int(num) / int(den))

    # ── Subtitle pipeline ──────────────────────────────────────────────────────
    subtitle_video: Path | None = None
    if use_subtitles:
        words = transcribe_audio(voice_path, WORDS_JSON)
        subtitle_video = OUTPUT_DIR / "subtitles.mov"
        render_subtitle_video(words, duration, video_w, video_h, fps, subtitle_video)

    # ── Diagram overlay ────────────────────────────────────────────────────────
    has_diagram = use_overlay and DIAGRAM_PATH.exists()
    if has_diagram:
        print(f"[stitcher] Overlaying: {DIAGRAM_PATH.name}")
    elif use_overlay:
        print("[stitcher] No diagram.png found — skipping overlay")

    # ── Encode via filter_complex ──────────────────────────────────────────────
    # Input 0: bg video (looped), Input 1: voice, [opt] Input 2: subtitle video
    cmd = ["ffmpeg", "-y",
           "-stream_loop", "-1", "-t", str(duration), "-i", str(bg_clip),
           "-i", str(voice_path)]

    filter_parts = []
    last_v = "[0:v]"

    if has_diagram:
        cmd += ["-i", str(DIAGRAM_PATH)]
        diagram_idx = len(cmd) // 2 - 1  # rough input index
        filter_parts.append(f"[0:v][2:v]overlay=(W-w)/2:20[diag]")
        last_v = "[diag]"

    if subtitle_video:
        sub_idx = 2 + (1 if has_diagram else 0)
        cmd += ["-i", str(subtitle_video)]
        tag = f"[sub{sub_idx}]"
        filter_parts.append(f"{last_v}[{sub_idx}:v]overlay=0:0{tag}")
        last_v = tag

    if filter_parts:
        cmd += ["-filter_complex", ";".join(filter_parts),
                "-map", last_v, "-map", "1:a:0"]
    else:
        cmd += ["-map", "0:v:0", "-map", "1:a:0"]

    cmd += ["-vcodec", "libx264", "-acodec", "aac",
            "-preset", "ultrafast", "-crf", "28",
            "-movflags", "+faststart", "-t", str(duration),
            str(output_path)]

    print(f"[stitcher] Encoding final video…")
    subprocess.run(cmd, check=True)

    print(f"[stitcher] ✅ Done → {output_path}")
    return output_path


# ── CLI ────────────────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(description="Module 3: The Eyes & Stitcher")
    parser.add_argument("--voice",        default=str(VOICE_PATH))
    parser.add_argument("--output",       default=str(OUTPUT_PATH))
    parser.add_argument("--no-overlay",   action="store_true")
    parser.add_argument("--no-subtitles", action="store_true")
    args = parser.parse_args()

    stitch(
        voice_path=Path(args.voice),
        output_path=Path(args.output),
        use_overlay=not args.no_overlay,
        use_subtitles=not args.no_subtitles,
    )


if __name__ == "__main__":
    main()
