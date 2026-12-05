#!/usr/bin/env python3
"""Find the speech intervals in a video/audio file for voice_duck.py.

    python voice_segments.py talk.mp4 --out voice.json
    python voice_segments.py talk.mp4 --out voice.json --threshold-db -38 --min-speech 0.35

This is an energy detector, not ASR: it is good at finding where someone is
speaking in a talking-head clip, and it will also flag loud music. If the clip
has a music bed, verify the intervals or use the platform's subtitle/ASR skill.

Writes JSON:
  {"segments":[{"start":..,"end":..}], "voice_duck_args":["start:end@start", ...]}
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _bootstrap import ensure_runtime  # noqa: E402

ensure_runtime(("numpy",))

import numpy as np  # noqa: E402

import _env  # noqa: E402

RATE = 16000
WINDOW = 0.05


def decode(path: str) -> np.ndarray:
    result = subprocess.run(
        [
            _env.ffmpeg_bin("ffmpeg"), "-v", "error", "-i", path,
            "-ac", "1", "-ar", str(RATE), "-f", "f32le", "-",
        ],
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        text = (result.stderr or b"").decode("utf-8", "replace").strip()
        raise SystemExit(f"ffmpeg failed ({result.returncode}): {text[:800]}")
    raw = result.stdout
    if not raw or len(raw) % 4:
        raise SystemExit(f"ffmpeg returned {len(raw)} bytes of audio; check the input")
    return np.frombuffer(raw, np.float32)


def runs(active: np.ndarray) -> list[tuple[int, int]]:
    indices = np.flatnonzero(active)
    if len(indices) == 0:
        return []
    result = []
    start = previous = int(indices[0])
    for index in indices[1:]:
        index = int(index)
        if index != previous + 1:
            result.append((start, previous))
            start = index
        previous = index
    result.append((start, previous))
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("--out", default="voice.json")
    ap.add_argument("--threshold-db", type=float, default=-38.0,
                    help="absolute floor; the noise floor + 8 dB is used when higher (default -38)")
    ap.add_argument("--min-speech", type=float, default=0.35)
    ap.add_argument("--merge-gap", type=float, default=0.5)
    ap.add_argument("--pad", type=float, default=0.1)
    a = ap.parse_args()

    samples = decode(a.input)
    window = int(RATE * WINDOW)
    frames = len(samples) // window
    if frames == 0:
        raise SystemExit("input is shorter than one analysis window")
    block = samples[: frames * window].reshape(frames, window)
    db = 20 * np.log10(np.sqrt((block ** 2).mean(axis=1)) + 1e-12)

    noise_floor = float(np.percentile(db, 10))
    threshold = max(a.threshold_db, noise_floor + 8.0)
    active = db > threshold

    raw_segments = []
    for start, end in runs(active):
        raw_segments.append([start * WINDOW, (end + 1) * WINDOW])

    merged = []
    for start, end in raw_segments:
        if merged and start - merged[-1][1] < a.merge_gap:
            merged[-1][1] = end
        else:
            merged.append([start, end])

    duration = len(samples) / RATE
    segments = []
    for start, end in merged:
        start = max(0.0, start - a.pad)
        end = min(duration, end + a.pad)
        if segments and start < segments[-1]["end"]:
            start = segments[-1]["end"]
        if end - start >= a.min_speech:
            segments.append({"start": round(start, 3), "end": round(end, 3)})

    args = [f"{item['start']:.3f}:{item['end']:.3f}@{item['start']:.3f}" for item in segments]
    payload = {
        "source": str(Path(a.input).resolve()),
        "duration": round(duration, 3),
        "threshold_db": round(threshold, 1),
        "noise_floor_db": round(noise_floor, 1),
        "segments": segments,
        "voice_duck_args": args,
    }
    Path(a.out).write_text(json.dumps(payload, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"duration": payload["duration"], "threshold_db": payload["threshold_db"],
                      "segments": segments}))
    if args:
        print("voice_duck.py --seg " + " --seg ".join(args))
    else:
        print("no speech found; pass a lower --threshold-db or use the platform ASR skill")


if __name__ == "__main__":
    main()
