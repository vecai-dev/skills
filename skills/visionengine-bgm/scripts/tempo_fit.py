#!/usr/bin/env python3
"""Find tempos that put a video's cuts on bar downbeats.

python tempo_fit.py analysis.json [--min 60 --max 150 --beats 4 --top 5]
python tempo_fit.py --cuts 0,3.2,6.4,11.1 [...]

Scores each tempo (0.5 BPM steps) by the mean distance of every cut to the nearest downbeat
(music starts at 0 s). Prints the best tempos with each cut's error in ms.
If no tempo lands every cut within ~60 ms, recut the footage to whole bars instead (cut.py)."""
import argparse, json
ap = argparse.ArgumentParser()
ap.add_argument('analysis', nargs='?'); ap.add_argument('--cuts')
ap.add_argument('--min', type=float, default=60); ap.add_argument('--max', type=float, default=150)
ap.add_argument('--beats', type=int, default=4); ap.add_argument('--top', type=int, default=5)
ap.add_argument('--half', action='store_true', help='also accept half-bar positions')
a = ap.parse_args()
cuts = [float(x) for x in a.cuts.split(',')] if a.cuts else json.load(open(a.analysis))['cuts']
cuts = [c for c in cuts if c > 0.05]
res = []
bpm = a.min
while bpm <= a.max + 1e-9:
    unit = 60 / bpm * a.beats / (2 if a.half else 1)
    errs = [((c / unit) - round(c / unit)) * unit for c in cuts]
    res.append((sum(abs(e) for e in errs) / max(1, len(errs)), bpm, errs))
    bpm += 0.5
res.sort()
print(f'{len(cuts)} cuts: ' + ', '.join(f'{c:.2f}' for c in cuts))
for score, bpm, errs in res[:a.top]:
    bar = 60 / bpm * a.beats
    print(f'{bpm:6.1f} BPM  bar {bar:.3f}s  mean |err| {score*1000:5.0f} ms  worst {max(abs(e) for e in errs)*1000:5.0f} ms  bars at cuts: ' +
          ' '.join(f'{c/bar+1:.2f}' for c in cuts))
