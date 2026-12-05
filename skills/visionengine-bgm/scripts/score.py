"""Small helpers for writing a music-production/v1 project (song.json) by hand: parts, notes, chords, rolls.

Usage in a piece script:
    from score import Score
    s = Score('Title', bars=5, meter=(4, 4), tempo=[[0, 62]], tail=6)
    s.part('hn', 'Horns', 'melody', **s.PRESET['hn'])
    s.line('hn', 1, 'C4:1.5 G4:.5 C5:2', 90)
    s.save(HERE, style='orchestral/cinematic', brief='...', sections=[...], plan={...})
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _bootstrap import ensure_runtime  # noqa: E402

ensure_runtime(("numpy",))

import _env  # noqa: E402

# music-skill (MIT, owoevan-dev) supplies the renderer and the musiclib helpers.
# _env resolves the cloud (/vec/tools/ve-bgm) or local (~/.music-skill) layout.
SKILL = _env.apply_engine_env()
sys.path.insert(0, str(SKILL))
from musiclib import expression, phrasing, blocks  # noqa: E402
from musiclib.model import Clock  # noqa: E402
from musiclib.phrasing import ramp  # noqa: E402,F401

PC = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}


def P(name):
    if isinstance(name, int):
        return name
    m = re.fullmatch(r'([A-G])([#b]?)(-?\d)', name)
    if not m:
        raise ValueError(name)
    return 12 * (int(m.group(3)) + 1) + PC[m.group(1)] + {'#': 1, 'b': -1, '': 0}[m.group(2)]


XF = lambda ms, port=0: {'mode': 'crossfade', 'crossfade_ms': ms, 'gap_ms': 60, **({'portamento_ms': port} if port else {})}

# presets: (soundfont, bank, program, gm, low, high, level, pan, depth, extra)
PRESET = {
    'vn1': dict(sf='vsco_strings', pb=0, pp=40, gm=48, lo='G3', hi='F#6', level=-21, pan=-0.5, depth=1.5, offset=-90, legato=XF(120, 70), bow=4, dyn=5),
    'vn2': dict(sf='vsco_strings', pb=0, pp=40, gm=48, lo='G3', hi='F#6', level=-22, pan=-0.25, depth=2, offset=-90, legato=XF(120), bow=4, dyn=5),
    'va': dict(sf='vsco_strings', pb=0, pp=41, gm=48, lo='C3', hi='F#6', level=-22, pan=0.2, depth=2.5, offset=-90, legato=XF(120), bow=4, dyn=5),
    'vc': dict(sf='vsco_strings', pb=0, pp=42, gm=48, lo='C2', hi='A5', level=-21, pan=0.45, depth=2.5, offset=-90, legato=XF(130), bow=4, dyn=5),
    'cb': dict(sf='vsco_extra', pb=1, pp=43, gm=43, lo='E1', hi='D4', level=-23, pan=0.55, depth=3.5, offset=-60),
    'vn_sp': dict(sf='vsco_strings', pb=1, pp=40, gm=48, lo='G3', hi='F#6', level=-28, pan=-0.4, depth=1.5, offset=-38),
    'va_sp': dict(sf='vsco_strings', pb=1, pp=41, gm=48, lo='C3', hi='F#6', level=-27, pan=0.2, depth=2.5, offset=-38),
    'vc_sp': dict(sf='vsco_strings', pb=1, pp=42, gm=48, lo='C2', hi='A5', level=-25, pan=0.45, depth=2.5, offset=-38),
    'cb_sp': dict(sf='vsco_extra', pb=2, pp=43, gm=43, lo='E1', hi='D4', level=-25, pan=0.55, depth=3.5, offset=-30),
    'vn_trem': dict(sf='vsco_strings', pb=0, pp=44, gm=44, lo='G3', hi='F#6', level=-27, pan=-0.4, depth=1.5, offset=-60, dyn=0),
    'va_trem': dict(sf='vsco_strings', pb=0, pp=45, gm=44, lo='C3', hi='F#6', level=-28, pan=0.2, depth=2.5, offset=-60, dyn=0),
    'picc': dict(sf='vsco_extra', pb=0, pp=72, gm=72, lo='D5', hi='C8', level=-27, pan=-0.05, depth=5.5, legato=XF(70), dyn=3),
    'fl': dict(sf='vsco', pb=0, pp=73, gm=73, lo='B3', hi='D7', level=-24, pan=-0.1, depth=5, offset=-35, legato=XF(80), dyn=4),
    'ob': dict(sf='vsco', pb=0, pp=68, gm=68, lo='Bb3', hi='A6', level=-27, pan=0.1, depth=5, legato=XF(70), dyn=4),
    'cl': dict(sf='vsco', pb=0, pp=71, gm=71, lo='D3', hi='E6', level=-27, pan=-0.15, depth=6, offset=-60, legato=XF(90), dyn=4),
    'bn': dict(sf='vsco', pb=0, pp=70, gm=70, lo='Bb1', hi='Eb5', level=-27, pan=0.15, depth=6, legato=XF(80), dyn=4),
    'hn': dict(sf='iowa_brass', pb=0, pp=60, gm=60, lo='Bb1', hi='F5', level=-23, pan=-0.3, depth=7, facing='back', legato=XF(80), dyn=4, rr=True),
    'hn2': dict(sf='iowa_brass', pb=0, pp=60, gm=60, lo='Bb1', hi='F5', level=-25, pan=-0.2, depth=7.5, facing='back', dyn=4, rr=True),
    'tp': dict(sf='vsco', pb=0, pp=56, gm=56, lo='F#3', hi='C6', level=-20, pan=0.2, depth=8, legato=XF(60), dyn=3, rr=True),
    'tb': dict(sf='vsco_extra', pb=0, pp=57, gm=57, lo='E2', hi='Bb4', level=-22, pan=0.35, depth=8.5, dyn=3, rr=True),
    'btb': dict(sf='iowa_brass', pb=0, pp=57, gm=57, lo='C1', hi='Bb4', level=-25, pan=0.4, depth=9, legato=XF(80), dyn=3, rr=True),
    'tuba': dict(sf='vsco_extra', pb=0, pp=58, gm=58, lo='F1', hi='C4', level=-24, pan=0.45, depth=9, legato=XF(80), dyn=3, rr=True),
    'harp': dict(sf='vcsl', pb=0, pp=46, gm=46, lo='C1', hi='G7', level=-27, pan=-0.45, depth=3.5),
    'timp': dict(sf='vcsl', pb=0, pp=47, gm=47, lo='D2', hi='B3', level=-7, pan=-0.1, depth=9.5, mode='peak'),
    'perc': dict(sf='vcsl', pb=128, pp=48, gm=48, lo=27, hi=86, level=-8, pan=0.1, depth=10, mode='peak', drums=True),
    'sus_cym': dict(sf='vcsl', pb=128, pp=48, gm=48, lo=27, hi=86, level=-12, pan=-0.2, depth=10, mode='peak', drums=True),
    'piano': dict(sf='vcsl', pb=0, pp=0, gm=0, lo='A0', hi='C8', level=-25, pan=-0.12, depth=4),
}


class Score:
    PRESET = PRESET

    def __init__(self, title, bars, meter=(4, 4), tempo=((0, 90),), tail=6, rubato=None):
        self.title, self.bars, self.meter = title, bars, list(meter)
        self.tempo = [list(t) for t in tempo]
        self.bpb = meter[0] * 4 / meter[1]
        self.clock = {'bars': bars, 'meter': list(meter), 'tempo': self.tempo, 'tail_seconds': tail}
        if rubato:
            self.clock['rubato'] = rubato
        self.tracks, self.order, self.count, self.swell, self.harm = {}, [], {}, {}, []

    # time
    def B(self, bar, beat=0.0):
        return (bar - 1) * self.bpb + beat

    def clk(self, sections):
        return Clock({'clock': self.clock, 'sections': sections})

    def tempo_at(self, beat):
        return next(v for b, v in reversed(self.tempo) if b <= beat + 1e-9)

    # parts
    def part(self, tid, name, role, preset=None, **kw):
        p = dict(PRESET[preset or tid]); p.update(kw)
        t = {'id': tid, 'name': name, 'role': role, 'engine': 'soundfont', 'program': p['gm'], 'bank': 0,
             'drums': p.get('drums', False), 'range': [P(p['lo']), P(p['hi'])], 'soundfont': p['sf'],
             'patch': {'bank': p['pb'], 'program': p['pp']}, 'notes': [], 'performance': {'notes': {}},
             'mix': {'level_dbfs': p['level'], 'level_mode': p.get('mode', 'active_rms'), 'pan': p['pan'],
                     'depth_m': p['depth'], 'space': p.get('space', 'hall'), 'reverb_db': p.get('reverb_db', -14)}}
        for k in ('facing', 'width'):
            if k in p:
                t['mix'][k] = p[k]
        if p.get('offset'):
            t['performance']['offset_ms'] = p['offset']
        if p.get('legato'):
            t['performance']['legato'] = p['legato']
        if p.get('bow'):
            t['performance']['bow_change_s'] = p['bow']
        if p.get('rr'):
            t['performance']['round_robin'] = True
        if 'dyn' in p:
            self.swell[tid] = p['dyn']
        self.tracks[tid] = t
        self.order.append(tid)

    def raw(self, tid, name, role, engine='soundfont', rng=(0, 127), sf=None, patch=None, gm=0, drums=False,
            mix=None, perf=None, dyn=None, extra=None):
        t = {'id': tid, 'name': name, 'role': role, 'engine': engine, 'drums': drums, 'range': [P(rng[0]), P(rng[1])],
             'notes': [], 'performance': {'notes': {}}, 'mix': dict(mix or {})}
        if engine == 'soundfont':
            t.update({'program': gm, 'bank': 0, 'soundfont': sf, 'patch': patch or {'bank': 0, 'program': gm}})
        if perf:
            t['performance'].update(perf)
        if extra:
            t.update(extra)
        if dyn is not None:
            self.swell[tid] = dyn
        self.tracks[tid] = t
        self.order.append(tid)

    def N(self, tid, on, dur, pitch, vel, gate=1.0, articulation=None):
        bar = int((on + 1e-6) // self.bpb) + 1
        k = self.count.get((tid, bar), 0)
        self.count[(tid, bar)] = k + 1
        nid = f'{tid}_b{bar:03d}_n{k:02d}'
        note = {'id': nid, 'on': round(on, 5), 'duration': round(dur, 5), 'pitch': int(P(pitch))}
        if articulation:
            note['articulation'] = articulation
        self.tracks[tid]['notes'].append(note)
        self.tracks[tid]['performance']['notes'][nid] = {'velocity': int(max(1, min(127, round(vel)))), 'timing_ms': 0, 'gate': gate}

    def line(self, tid, bar, spec, vel, octave=0, start=None):
        on = self.B(bar) if start is None else start
        for tok in spec.split():
            p, d = tok.split(':')
            d = float(d)
            if p != 'r':
                self.N(tid, on, d, P(p) + 12 * octave, vel(on) if callable(vel) else vel)
            on += d

    def hold(self, tid, on, dur, pitches, vel):
        for p in pitches.split():
            self.N(tid, on, dur, p, vel)

    def roll(self, tid, start, dur, pitch, v0, v1, rate=13.0):
        step = self.tempo_at(start) / 60.0 / rate
        n = max(2, int(round(dur / step)))
        for i in range(n):
            self.N(tid, start + dur * i / n, dur / n, pitch, v0 + (v1 - v0) * i / (n - 1) + (2 if i % 2 else -2))

    def H(self, bar, beat, sym):
        e = {'bar': bar, 'symbol': sym}
        if beat:
            e['beat'] = beat
        self.harm.append(e)

    # output
    def save(self, here, style, brief, sections, plan, decisions=(), mix=None, overrides=None, association=None,
             dynamics=None):
        here = Path(here)
        proj = {'schema': 'music-production/v1', 'title': self.title, 'version': '1.0', 'brief': brief, 'style': style,
                'clock': self.clock, 'sections': sections, 'harmony': self.harm,
                'plan': plan, 'decisions': list(decisions),
                'tracks': [self.tracks[t] for t in self.order],
                'mix': mix or {'chain': 'bus', 'rules': 2, 'dynamics': 'wide', 'target_lufs': -16, 'range_lu': 10, 'c80_db': 7}}
        if association:
            proj['association'] = association
        expression.apply(proj, overrides or {}, seed=blocks.seed(self.title), drift='time')
        for tid, sw in self.swell.items():
            t = self.tracks[tid]
            if t['notes']:
                t['performance']['dynamics'] = phrasing.dynamics(t, swell=sw, long_beats=2.0)
        for tid, pts in (dynamics or {}).items():
            self.tracks[tid]['performance']['dynamics'] = pts
        empty = [t for t in self.order if not self.tracks[t]['notes']]
        if empty:
            raise SystemExit(f'parts without notes: {empty}')
        (here / 'song.json').write_text(json.dumps(proj, indent=1, ensure_ascii=False), encoding='utf-8')
        c = self.clk(sections)
        n = sum(len(t['notes']) for t in proj['tracks'])
        print(f'song.json: {len(self.order)} parts, {n} notes, {c.seconds(self.B(self.bars + 1)):.2f} s of music')
        return proj
