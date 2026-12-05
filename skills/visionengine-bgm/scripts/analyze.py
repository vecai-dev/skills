#!/usr/bin/env python3
"""Turn a video into what a language model can read before scoring it.

    python analyze.py VIDEO OUTDIR [--fps 2]

Writes OUTDIR/analysis.json   duration, size, cut times, per-0.25 s motion and brightness, peaks of motion
       OUTDIR/frames/t_XX.XX.jpg  frames every 1/fps s (look at them)
       OUTDIR/strip.jpg        all frames on one sheet, time-stamped
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _bootstrap import ensure_runtime  # noqa: E402

ensure_runtime(("numpy", "PIL"))

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

import _env  # noqa: E402


def run(cmd, *, check=True):
    result = subprocess.run(cmd, capture_output=True)
    if check and result.returncode != 0:
        text = (result.stderr or result.stdout or b"").decode("utf-8", "replace").strip()
        raise SystemExit(f"{cmd[0]} failed ({result.returncode}): {text[:800]}")
    return result


def probe(path):
    out = run([
        _env.ffmpeg_bin("ffprobe"), "-v", "error",
        "-show_entries", "format=duration:stream=width,height,r_frame_rate",
        "-select_streams", "v:0", "-of", "json", path,
    ]).stdout
    data = json.loads(out)
    stream = (data.get("streams") or [{}])[0]
    rate = stream.get("r_frame_rate") or "30/1"
    try:
        num, den = rate.split("/")
        fps = float(num) / float(den or 1)
    except (ValueError, ZeroDivisionError):
        fps = 30.0
    return {
        "duration": float(data["format"]["duration"]),
        "width": int(stream.get("width") or 0),
        "height": int(stream.get("height") or 0),
        "fps": round(fps, 3),
    }


def gray_stream(path, w=96, h=54, fps=8):
    raw = run([
        _env.ffmpeg_bin("ffmpeg"), "-v", "error", "-i", path,
        "-vf", f"fps={fps},scale={w}:{h},format=gray",
        "-f", "rawvideo", "-",
    ]).stdout
    frame_size = w * h
    if not raw or len(raw) % frame_size:
        raise SystemExit(f"ffmpeg returned {len(raw)} bytes; cannot split into {w}x{h} frames")
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(np.float32), fps


def load_font(size=18):
    font = _env.find_font()
    if font is not None:
        try:
            return ImageFont.truetype(str(font), size)
        except OSError:
            pass
    # Timestamps are ASCII, so Pillow's default font is a safe last resort.
    return ImageFont.load_default()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("outdir")
    ap.add_argument("--fps", type=float, default=2.0)
    a = ap.parse_args()
    os.makedirs(f"{a.outdir}/frames", exist_ok=True)
    info = probe(a.video)
    dur = info["duration"]

    g, gf = gray_stream(a.video)
    diff = np.abs(np.diff(g, axis=0)).mean(axis=(1, 2))  # motion between frames
    hist = [np.histogram(f, 32, (0, 255))[0] / f.size for f in g]
    hd = np.array([np.abs(hist[i + 1] - hist[i]).sum() for i in range(len(hist) - 1)])
    cuts = [round((i + 1) / gf, 2) for i in range(len(hd)) if hd[i] > 0.5 and diff[i] > 12]
    motion = [round(float(x), 2) for x in diff]
    bright = [round(float(f.mean()), 1) for f in g]
    # peaks of motion (smoothed), at least 1.5 s apart
    sm = np.convolve(diff, np.ones(4) / 4, "same")
    peaks = []
    for i in np.argsort(-sm):
        t = (i + 1) / gf
        if sm[i] < np.median(sm) * 1.6:
            break
        if all(abs(t - p) >= 1.5 for p in peaks):
            peaks.append(round(t, 2))
        if len(peaks) >= 8:
            break

    step = 1.0 / a.fps
    times = list(np.arange(0, dur - 0.05, step))
    ffmpeg = _env.ffmpeg_bin("ffmpeg")
    for t in times:
        run([
            ffmpeg, "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", a.video,
            "-frames:v", "1", "-vf", "scale=480:-2",
            f"{a.outdir}/frames/t_{t:05.2f}.jpg",
        ])

    # contact strip
    font = load_font()
    tw, th, cols = 240, 135, 8
    rows = (len(times) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (tw + 4) + 4, rows * (th + 4) + 4), "black")
    d = ImageDraw.Draw(sheet)
    for k, t in enumerate(times):
        im = Image.open(f"{a.outdir}/frames/t_{t:05.2f}.jpg").resize((tw, th))
        x, y = 4 + (k % cols) * (tw + 4), 4 + (k // cols) * (th + 4)
        sheet.paste(im, (x, y))
        d.rectangle([x, y, x + 62, y + 22], fill="black")
        d.text((x + 4, y), f"{t:.1f}s", fill="white", font=font)
    sheet.save(f"{a.outdir}/strip.jpg", quality=85)

    res = {
        "video": os.path.abspath(a.video),
        "duration": round(dur, 3),
        "width": info["width"],
        "height": info["height"],
        "fps": info["fps"],
        "cuts": cuts,
        "motion_peaks": sorted(peaks),
        "motion_8fps": motion,
        "brightness_8fps": bright,
        "frame_step_s": step,
    }
    with open(f"{a.outdir}/analysis.json", "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1)
    print(json.dumps({k: res[k] for k in ("duration", "width", "height", "cuts", "motion_peaks")}))
    m = np.array(motion)
    print("motion per second:", [round(float(m[int(i * gf):int((i + 1) * gf)].mean()), 1) for i in range(int(dur))])


if __name__ == "__main__":
    main()
