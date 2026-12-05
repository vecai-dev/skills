#!/usr/bin/env python3
"""Cut shots into one edit at a consistent size.

    python cut.py OUT.mp4 SRC:IN:DUR [SRC:IN:DUR ...] [--size 1080x1920] [--fps 30]

The default output size is the first source's size, so portrait footage stays
portrait; pass --size only when you want a different frame. Each source is
scaled up to cover the frame and cropped (no distortion).
"""
import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _bootstrap  # noqa: F401,E402  (sets sys.dont_write_bytecode before _env)
import _env  # noqa: E402


def run(cmd, *, check=True):
    result = subprocess.run(cmd, capture_output=True, text=True)
    if check and result.returncode != 0:
        raise SystemExit(f"{cmd[0]} failed ({result.returncode}): {result.stderr[:800]}")
    return result


def probe_size(path: str) -> tuple[int, int]:
    out = run([
        _env.ffmpeg_bin("ffprobe"), "-v", "error", "-show_entries", "stream=width,height",
        "-select_streams", "v:0", "-of", "json", path,
    ]).stdout
    stream = (json.loads(out).get("streams") or [{}])[0]
    return int(stream.get("width") or 0), int(stream.get("height") or 0)


def even(value: int) -> int:
    return max(2, value - value % 2)


def parse_size(text: str | None, source: str) -> tuple[int, int]:
    if text:
        parts = text.lower().replace("*", "x").split("x")
        if len(parts) != 2:
            raise SystemExit(f"--size must be WxH, got {text!r}")
        width, height = int(parts[0]), int(parts[1])
    else:
        width, height = probe_size(source)
    if width <= 0 or height <= 0:
        width, height = 1920, 1080
    return even(width), even(height)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("shots", nargs="+", help="SRC:IN:DUR")
    ap.add_argument("--size", help="output WxH (default: the first source's size)")
    ap.add_argument("--fps", type=float, default=30.0)
    a = ap.parse_args()

    first_src = a.shots[0].rsplit(":", 2)[0]
    width, height = parse_size(a.size, first_src)

    tmp = tempfile.mkdtemp()
    parts = []
    cum = 0.0
    ffmpeg = _env.ffmpeg_bin("ffmpeg")
    for index, shot in enumerate(a.shots):
        src, t0, duration = shot.rsplit(":", 2)
        frames = round((cum + float(duration)) * a.fps) - round(cum * a.fps)
        cum += float(duration)
        part = f"{tmp}/{index}.mp4"
        run([
            ffmpeg, "-v", "error", "-y", "-ss", t0, "-i", src,
            "-frames:v", str(frames), "-an",
            "-vf", (
                f"scale={width}:{height}:force_original_aspect_ratio=increase,"
                f"crop={width}:{height},fps={a.fps:g},format=yuv420p"
            ),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", part,
        ])
        parts.append(part)

    listing = f"{tmp}/l.txt"
    with open(listing, "w", encoding="utf-8") as fh:
        fh.write("".join(f"file '{part}'\n" for part in parts))
    run([ffmpeg, "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", listing, "-c", "copy", a.out])
    duration = run([
        _env.ffmpeg_bin("ffprobe"), "-v", "error", "-show_entries", "format=duration",
        "-of", "csv=p=0", a.out,
    ]).stdout.strip()
    print(f"{a.out}: {width}x{height}, {duration} s")


if __name__ == "__main__":
    main()
