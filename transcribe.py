"""Transcribe an Instagram reel from the command line.

Usage:
    python transcribe.py <reel_url>

Requires: ffmpeg on PATH, OPENAI_API_KEY in env, and the deps in requirements.txt.
"""

import os
import sys
import tempfile
from pathlib import Path

from dotenv import load_dotenv
import yt_dlp
from openai import OpenAI

load_dotenv()  # reads .env in the current directory if it exists


def download_audio(url: str, out_dir: Path) -> Path:
    out_template = str(out_dir / "audio.%(ext)s")
    opts = {
        "format": "bestaudio/best",
        "outtmpl": out_template,
        "quiet": True,
        "no_warnings": True,
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "128",
            }
        ],
    }
    with yt_dlp.YoutubeDL(opts) as ydl:
        ydl.download([url])

    mp3 = out_dir / "audio.mp3"
    if not mp3.exists():
        raise RuntimeError("yt-dlp finished but no audio.mp3 was produced")
    return mp3


def transcribe(audio_path: Path):
    """Returns Whisper's verbose_json response (has .text and .segments)."""
    client = OpenAI()
    with audio_path.open("rb") as f:
        return client.audio.transcriptions.create(
            model="whisper-1",
            file=f,
            response_format="verbose_json",
        )


def _fmt_ts(seconds: float) -> str:
    s = int(seconds)
    return f"{s // 60:02d}:{s % 60:02d}"


def format_with_timestamps(result) -> str:
    segments = getattr(result, "segments", None) or []
    if not segments:
        return getattr(result, "text", "") or ""
    lines = []
    for seg in segments:
        start = getattr(seg, "start", 0.0)
        end = getattr(seg, "end", start)
        text = (getattr(seg, "text", "") or "").strip()
        lines.append(f"({_fmt_ts(start)}-{_fmt_ts(end)}) {text}")
    return "\n\n".join(lines)


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: python transcribe.py <reel_url>", file=sys.stderr)
        return 2
    if not os.environ.get("OPENAI_API_KEY"):
        print("error: OPENAI_API_KEY is not set", file=sys.stderr)
        return 2

    url = sys.argv[1]
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        print("downloading...", file=sys.stderr)
        audio = download_audio(url, tmp_dir)
        print("transcribing...", file=sys.stderr)
        result = transcribe(audio)
    print(format_with_timestamps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
