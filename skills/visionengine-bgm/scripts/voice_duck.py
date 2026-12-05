#!/usr/bin/env python3
"""Mix a voice (from a video or audio file) over a music bed, ducking the bed while anyone speaks.

python voice_duck.py --voice talk.mkv --music r1/render/master.wav --out mix.wav --length 72.5 \
    --seg 2.0:16.5@3.0 --seg 18.8:34.0@17.9 [--duck 11 --voice-rms -19 --hold 0.8]
    # or: --seg-file voice.json  (written by voice_segments.py)

Each --seg is SRC_START:SRC_END@TIMELINE_START (seconds). Voice is normalised to --voice-rms dBFS while active;
the bed drops --duck dB while speech is active and for --hold seconds after it, with a smooth 0.25 s ramp.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _bootstrap import ensure_runtime  # noqa: E402

ensure_runtime(("numpy", "scipy", "soundfile"))

import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402
from scipy.ndimage import uniform_filter1d  # noqa: E402

import _env  # noqa: E402


def read_segments(path: str) -> list[str]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(data, dict) and isinstance(data.get("voice_duck_args"), list):
        return [str(item) for item in data["voice_duck_args"]]
    if isinstance(data, dict) and isinstance(data.get("segments"), list):
        result = []
        for item in data["segments"]:
            if not isinstance(item, dict):
                continue
            start = float(item["start"])
            end = float(item["end"])
            at = float(item.get("timeline_start", start))
            result.append(f"{start:.3f}:{end:.3f}@{at:.3f}")
        return result
    if isinstance(data, list):
        return [str(item) for item in data]
    raise SystemExit(f"{path}: expected voice_duck_args, segments, or a list of --seg strings")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--voice", required=True)
    ap.add_argument("--music", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--length", type=float, required=True)
    ap.add_argument("--seg", action="append", default=[], help="SRC_START:SRC_END@TIMELINE_START")
    ap.add_argument("--seg-file", help="JSON written by voice_segments.py")
    ap.add_argument("--duck", type=float, default=11)
    ap.add_argument("--voice-rms", type=float, default=-19)
    ap.add_argument("--hold", type=float, default=0.8)
    ap.add_argument("--fadeout", type=float, default=2.5)
    a = ap.parse_args()

    segments = list(a.seg)
    if a.seg_file:
        segments += read_segments(a.seg_file)
    if not segments:
        raise SystemExit("no speech segments: pass --seg or --seg-file (voice_segments.py writes one)")

    sr = 48000
    n_samples = int(a.length * sr)

    def load(path: str):
        raw = subprocess.run(
            [_env.ffmpeg_bin("ffmpeg"), "-v", "error", "-i", path,
             "-ac", "2", "-ar", str(sr), "-f", "f32le", "-"],
            capture_output=True, check=True,
        ).stdout
        return np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64)

    voice_source, music_source = load(a.voice), load(a.music)
    voice = np.zeros((n_samples, 2))
    for seg in segments:
        src, at = seg.split("@")
        start, end = map(float, src.split(":"))
        clip = voice_source[int(start * sr):int(end * sr)].copy()
        fade = int(0.04 * sr)
        if len(clip) > 2 * fade:
            clip[:fade] *= np.linspace(0, 1, fade)[:, None]
            clip[-fade:] *= np.linspace(1, 0, fade)[:, None]
        offset = int(float(at) * sr)
        count = min(len(clip), n_samples - offset)
        if count > 0:
            voice[offset:offset + count] += clip[:count]

    window = int(0.05 * sr)
    frames = n_samples // window
    frames_rms = voice[:frames * window].mean(1).reshape(frames, window)
    active = np.sqrt((frames_rms ** 2).mean(1)) > 10 ** (-42 / 20)
    if not active.any():
        raise SystemExit("no speech energy found in the selected segments")
    voice *= 10 ** (a.voice_rms / 20) / np.sqrt((frames_rms[active] ** 2).mean())

    hold = np.convolve(active.astype(float), np.ones(max(1, int(a.hold / 0.05))), "full")[:frames] > 0
    gain = np.repeat(np.where(hold, 10 ** (-a.duck / 20), 1.0), window)
    gain = np.concatenate([gain, np.ones(n_samples - len(gain))])
    gain = uniform_filter1d(gain, int(0.25 * sr))

    music = np.zeros((n_samples, 2))
    length = min(n_samples, len(music_source))
    music[:length] = music_source[:length]
    mix = voice + music * gain[:, None] * 10 ** (-1 / 20)

    fadeout = min(int(a.fadeout * sr), n_samples)
    if fadeout > 0:
        mix[-fadeout:] *= np.linspace(1, 0, fadeout)[:, None]
    mix /= max(1, np.abs(mix).max() / 0.89)
    sf.write(a.out, mix, sr, subtype="PCM_24")
    print("wrote", a.out)


if __name__ == "__main__":
    main()
