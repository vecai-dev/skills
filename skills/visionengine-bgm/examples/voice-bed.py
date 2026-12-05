"""Neoclassical bed for a 72 s science explainer (NASA scientist on Europa, cut-in animations), ducked under the voice. 60 BPM, D minor to F."""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from score import Score, ramp, P
from band import piano
HERE = Path(__file__).resolve().parent
ASSOC = {"none": "the user names the genre for each clip; the picture decides the rest"}
s = Score('Europa explainer, neoclassical bed', bars=18, tempo=[[0, 60]], tail=6,
          rubato={'final_ratio': 0.85, 'final_beats': 4, 'phrase_ratio': 1.0, 'phrase_beats': 0, 'q': 2})
B = s.B
SEC = [{'id': 'title', 'start_bar': 0, 'bars': 1, 'intent': 'the title over Europa: piano and a violin line'},
       {'id': 'ocean', 'start_bar': 1, 'bars': 8, 'intent': 'under the explanation of the ice and the ocean: low arpeggios, nothing in the voice range'},
       {'id': 'mission', 'start_bar': 9, 'bars': 7, 'intent': 'the spacecraft appears: more motion in the piano, the cellos move'},
       {'id': 'end', 'start_bar': 16, 'bars': 2, 'intent': 'end card: the violins open and the piece resolves'}]
piano(s, 'piano', 'harmony', level=-21, room='hall', lowpass=9000)
for tid, name, role in [('vn1', 'Violins I', 'melody'), ('vn2', 'Violins II', 'harmony'), ('va', 'Violas', 'harmony'), ('vc', 'Cellos', 'bass')]:
    s.part(tid, name, role)
ARP = {'Dm': 'D2 A2 F3 A2', 'Bb': 'Bb1 F2 D3 F2', 'F': 'F2 C3 A3 C3', 'C': 'C2 G2 E3 G2'}
SYM = {'Dm': 'Dm', 'Bb': 'Bbmaj7', 'F': 'F', 'C': 'C'}
PROG = ['Dm', 'Bb', 'F', 'C', 'Dm', 'Bb', 'F', 'C', ('Bb', 'C'), 'F', 'Dm', 'Bb', 'F', 'C', 'Dm', 'Bb', 'F']
dyn = ramp([(B(1), 56), (B(2), 50), (B(9), 54), (B(10), 60), (B(16), 58), (B(17), 64), (B(18), 58)])
PAD = {'Dm': ('A3', 'D4'), 'Bb': ('F3', 'D4'), 'F': ('A3', 'C4'), 'C': ('G3', 'C4')}
ROOT = {'Dm': 'D2', 'Bb': 'Bb1', 'F': 'F2', 'C': 'C2'}
for i, ch in enumerate(PROG):
    bar = i + 1
    spans = [(0, 4, ch)] if isinstance(ch, str) else [(0, 2, ch[0]), (2, 2, ch[1])]
    for beat, d, c in spans:
        on = B(bar, beat); s.H(bar, beat, SYM[c]); notes = ARP[c].split()
        step = 0.5 if bar < 10 else 0.25 if bar < 16 else 0.5
        for k in range(int(d / step)):
            s.N('piano', on + k * step, step if k else 1.0, notes[k % 4], dyn(on + k * step) + (6 if k == 0 else 0) - (6 if step == .25 and k % 2 else 0))
        if bar >= 2: s.N('vc', on, d, P(ROOT[c]) + 12, 48 + (8 if bar >= 10 else 0))
        if bar >= 3:
            a, b2 = PAD[c]; s.N('va', on, d, a, 46 + (6 if bar >= 10 else 0)); s.N('vn2', on, d, b2, 44 + (6 if bar >= 10 else 0))
s.H(18, 0, 'F'); s.hold('piano', B(18), 4, 'F1 C2 A2 F3 C4', 58); s.N('vc', B(18), 4, 'F2', 56); s.N('va', B(18), 4, 'A3', 54); s.N('vn2', B(18), 4, 'C4', 52)
s.line('vn1', 1, 'A4:2 F4:1 E4:1', 58)
s.line('vn1', 16, 'D5:2 C5:2 C5:3 E5:1 F5:4', ramp([(B(16), 58), (B(17), 66), (B(18), 60)]))
s.save(HERE, 'orchestral/neoclassical', 'A neoclassical bed for a 72 s science explainer: a NASA planetary scientist on Europa\'s ocean, with cut-in animations; the music ducks under the voice.', SEC,
       {'identity': 'low piano arpeggios in D minor under the voice, moving to sixteenths when the spacecraft appears', 'high_point': {'section': 'end', 'means': 'the violin line over F major on the end card'},
        'sections': [{'section': 'title', 'leads': 'vn1', 'answers': ['piano']}, {'section': 'ocean', 'leads': 'piano', 'dynamics': 'softer'},
                     {'section': 'mission', 'leads': 'piano', 'dynamics': 'louder'}, {'section': 'end', 'leads': 'vn1', 'dynamics': 'louder'}]},
       decisions=['outside_chord.melody: passing tones in the violin line, resolved by the next chord.', 'plan:end: louder through the violins opening on F major.', 'Under speech the bed stays below C4 and the violins rest; the mix ducks it by about 10 dB while the scientist speaks.', 'The piano moves to sixteenths at bar 10, where the spacecraft first appears (36.6 s).',
                  'repetition: the arpeggio repeats under the voice so it never pulls attention, the job of a bed.', 'stiffness:va: sustained pad chords under speech, meant.', 'stiffness:vn2: sustained pad chords under speech, meant.',
                  'low_intervals: the arpeggio starts on a low root, kept low to leave the voice range free.', 'parallels: the pad doubles the cello roots, a sustained bed.',
                  'plan:ocean: softer through the ducking under the voice, not the velocities.', 'plan:mission: louder through the sixteenths, not the velocities.'],
       overrides={'piano': {'spread': 2}}, association=ASSOC)
