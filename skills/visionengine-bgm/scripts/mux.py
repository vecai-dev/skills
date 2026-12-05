#!/usr/bin/env python3
"""Put a rendered score under a video: loudness-matched, the last frame held while the music rings out, both faded.

    python mux.py VIDEO MUSIC OUT.mp4 [--end 20] [--fade 1.5] [--lufs -16] [--offset 0]
                    [--size 1080x1920] [--fit pad|crop] [--fps 30] [--black 12.5]
--end     total length of the result in seconds (default: the music's length, capped at video + 4 s)
--offset  seconds to delay the music against the picture (positive = later)
--size    output size; default is the input's size (portrait stays portrait)
--fit     when --size has a different aspect: pad (default) or crop
--black   cut the picture to black at this second and let the music ring
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _bootstrap  # noqa: F401,E402  (sets sys.dont_write_bytecode before _env)
import _env  # noqa: E402


def run(cmd, *, check=True, mute=False):
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=False if mute else True,
    )
    if check and result.returncode != 0:
        err = result.stderr or b""
        if isinstance(err, bytes):
            err = err.decode("utf-8", "replace")
        raise SystemExit(f"{cmd[0]} failed ({result.returncode}): {str(err)[:800]}")
    return result


def probe(path):
    out = run([
        _env.ffmpeg_bin("ffprobe"), "-v", "error",
        "-show_entries", "format=duration:stream=width,height",
        "-select_streams", "v:0", "-of", "json", path,
    ]).stdout
    data = json.loads(out)
    stream = (data.get("streams") or [{}])[0]
    return {
        "duration": float(data["format"]["duration"]),
        "width": int(stream.get("width") or 0),
        "height": int(stream.get("height") or 0),
    }


def even(value: int) -> int:
    return max(2, value - value % 2)


def parse_size(text: str | None, info: dict) -> tuple[int, int]:
    if text:
        parts = text.lower().replace("*", "x").split("x")
        if len(parts) != 2:
            raise SystemExit(f"--size must be WxH, got {text!r}")
        try:
            width, height = int(parts[0]), int(parts[1])
        except ValueError:
            raise SystemExit(f"--size must be WxH, got {text!r}")
    else:
        width, height = info["width"], info["height"]
    if width <= 0 or height <= 0:
        width, height = 1920, 1080
    return even(width), even(height)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("music")
    ap.add_argument("out")
    ap.add_argument("--end", type=float)
    ap.add_argument("--fade", type=float, default=1.5)
    ap.add_argument("--lufs", type=float, default=-16)
    ap.add_argument("--offset", type=float, default=0.0)
    ap.add_argument("--black", type=float, help="cut the picture to black at this second and let the music ring")
    ap.add_argument("--size", help="output WxH (default: the input's size)")
    ap.add_argument("--fit", choices=("pad", "crop"), default="pad",
                    help="how to fit when --size changes the aspect (default: pad)")
    ap.add_argument("--fps", type=float, default=30.0)
    a = ap.parse_args()

    info = probe(a.video)
    vd, md = info["duration"], probe_music_duration(a.music)
    width, height = parse_size(a.size, info)
    end = a.end or min(md + a.offset, vd + 4)
    hold = max(0.0, end - vd)

    # measure loudness for a linear two-pass normalisation
    ffmpeg = _env.ffmpeg_bin("ffmpeg")
    m = subprocess.run(
        [ffmpeg, "-hide_banner", "-i", a.music, "-af",
         f"loudnorm=I={a.lufs}:TP=-1:LRA=20:print_format=json", "-f", "null", "-"],
        capture_output=True, text=True,
    ).stderr
    try:
        j = json.loads(m[m.rindex("{"):m.rindex("}") + 1])
    except ValueError:
        raise SystemExit("ffmpeg loudnorm did not return JSON; check the music file")
    ln = (
        f"loudnorm=I={a.lufs}:TP=-1:LRA=20:measured_I={j['input_i']}:measured_TP={j['input_tp']}:"
        f"measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true"
    )
    delay = int(a.offset * 1000)
    af = (f"adelay={delay}|{delay}," if delay > 0 else "") + (
        f"{ln},atrim=0:{end},afade=t=out:st={end - a.fade}:d={a.fade},aresample=48000"
    )

    if a.black:
        black = max(0.0, min(a.black, end))
        vf = (
            f"trim=0:{black},setpts=PTS-STARTPTS,"
            f"tpad=stop_mode=add:stop_duration={end - black}:color=black,trim=0:{end}"
        )
    else:
        vf = (f"tpad=stop_mode=clone:stop_duration={hold}," if hold > 0 else "") + (
            f"trim=0:{end},fade=t=out:st={end - a.fade}:d={a.fade}"
        )

    if a.fit == "crop":
        fit = f"scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height}"
    else:
        fit = (
            f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
            f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:color=black"
        )
    vf = f"{vf},{fit},setsar=1,fps={a.fps:g},format=yuv420p"

    cmd = [
        ffmpeg, "-v", "error", "-y", "-i", a.video, "-i", a.music, "-filter_complex",
        f"[0:v]{vf}[v];[1:a]{af}[a]",
        "-map", "[v]", "-map", "[a]",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
        "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", a.out,
    ]
    run(cmd)
    print(f"{a.out}: {end:.2f} s, {width}x{height} (picture {vd:.2f} s, held {hold:.2f} s)")


def probe_music_duration(path: str) -> float:
    out = run([
        _env.ffmpeg_bin("ffprobe"), "-v", "error",
        "-show_entries", "format=duration", "-of", "csv=p=0", path,
    ]).stdout
    return float(out.strip())


if __name__ == "__main__":
    main()
