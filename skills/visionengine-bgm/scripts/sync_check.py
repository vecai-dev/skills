#!/usr/bin/env python3
"""Check a render before it goes out: cuts against downbeats, and clipping in every stem.

python sync_check.py --render r1/render --bpm 72 [--beats 4] [--cuts 0,3.33,...  | --analysis analysis.json] [--offset 0]
Prints each cut's distance to the nearest downbeat (or half-bar) and every stem or master whose peak is above -1 dBFS.
Float stems above 0 dBFS are only a warning: check the master and listen; a hard-clipped stem shows many samples at the same peak."""
import argparse, glob, json, os, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _bootstrap import ensure_runtime  # noqa: E402

ensure_runtime(("numpy", "soundfile"))

import numpy as np, soundfile as sf  # noqa: E402
ap = argparse.ArgumentParser()
ap.add_argument('--render', required=True); ap.add_argument('--bpm', type=float, required=True); ap.add_argument('--beats', type=int, default=4)
ap.add_argument('--cuts'); ap.add_argument('--analysis'); ap.add_argument('--offset', type=float, default=0.0)
a = ap.parse_args()
cuts = [float(x) for x in a.cuts.split(',')] if a.cuts else (json.load(open(a.analysis))['cuts'] if a.analysis else [])
bar = 60 / a.bpm * a.beats; half = bar / 2
for c in cuts:
    t = c - a.offset; e_bar = (t / bar - round(t / bar)) * bar; e_half = (t / half - round(t / half)) * half
    ok = 'OK ' if abs(e_bar) <= 0.05 else ('half' if abs(e_half) <= 0.05 else 'OFF')
    print(f'cut {c:7.3f}s  bar {t/bar+1:6.2f}  error {e_bar*1000:+5.0f} ms  {ok}')
bad = 0
for f in sorted(glob.glob(os.path.join(a.render, '**', '*.wav'), recursive=True)):
    x, sr = sf.read(f); m = np.abs(x).max(axis=1) if x.ndim > 1 else np.abs(x); pk = m.max()
    db = 20 * np.log10(pk + 1e-12); flat = int(np.sum(m >= pk * 0.9999))
    if db > -1.0 or f.endswith('master.wav'):
        tag = 'master' if f.endswith('master.wav') else ('CLIP?' if flat > 8 else 'hot (float, not clipped)')
        print(f'{os.path.relpath(f, a.render):40s} peak {db:+5.1f} dBFS  {tag}')
        bad += (tag == 'CLIP?') or (f.endswith('master.wav') and db > -0.9)
print('PEAKS OK' if not bad else f'{bad} file(s) need attention: lower that part\'s velocity or level and render again')
