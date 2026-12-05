"""Funk, 30 s: retro group dance (bars 1-5), solo by a car (6-8), solo on a deck (9-13); hit bar 14. 105 BPM on E9."""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from score import Score, ramp, P
from band import piano, drums, bass, guitar, synth, machine, chords
HERE = Path(__file__).resolve().parent
ASSOC = {"none": "the user names the genre for each clip; the picture decides the rest"}
s = Score('Street dance, funk', bars=14, tempo=[[0, 105]], tail=3)
B = s.B
SEC = [{'id': 'group', 'start_bar': 0, 'bars': 5, 'intent': 'bass, drums and scratch guitar lock in on E9'},
       {'id': 'car', 'start_bar': 5, 'bars': 3, 'intent': 'A9 for the solo by the car; a horn stab on the cut'},
       {'id': 'deck', 'start_bar': 8, 'bars': 5, 'intent': 'back to E9 with the clavinet and horn stabs'},
       {'id': 'hit', 'start_bar': 13, 'bars': 1, 'intent': 'one last stab'}]
SW = {'ratio': 0.56, 'unit': 0.25}
bass(s, level=-18, swing=SW, lowpass=3500); drums(s, level=-19, swing=SW, reverb=-28)
guitar(s, 'gtr', 'Clean guitar, sixteenth scratch', 'fsbs_clean', 'rhythm', level=-24, pan=-0.35, swing=SW)
s.raw('clav', 'Clavinet (TX81Z Clavisynth)', 'rhythm', rng=('A#1', 'D8'), sf='vcsl_keys', patch={'bank': 0, 'program': 7}, gm=7,
      mix={'level_dbfs': -24, 'level_mode': 'active_rms', 'pan': 0.35, 'highpass': 120}, perf={'swing': SW})
s.part('tp', 'Trumpets, stabs', 'melody', 'tp'); s.part('tb', 'Trombones, stabs', 'accent', 'tb')
CH = {'E9': ('G#3 D4 F#4', 'E1', 'E2'), 'A9': ('C#4 G4 B4', 'A1', 'A2')}
BL = [(0, .5, 'r'), (.75, .25, 'r8'), (1.5, .25, 'r'), (1.75, .25, 'b7'), (2.5, .5, 'r'), (3.25, .25, 'r8'), (3.5, .5, '5')]
def bassbar(bar, ch):
    r, r8 = CH[ch][1], CH[ch][2]
    m = {'r': r, 'r8': r8, 'b7': {'E9': 'D2', 'A9': 'G2'}[ch], '5': {'E9': 'B1', 'A9': 'E2'}[ch]}
    for o, d, k in BL:
        s.N('bass', B(bar, o), d, m[k], 98 if o in (0, 2.5) else 84)
for bar in range(1, 14):
    ch = 'A9' if 6 <= bar <= 8 else 'E9'; s.H(bar, 0, ch)
    bassbar(bar, ch)
    for k in range(16):
        acc = k in (2, 6, 10, 14)
        s.hold('gtr', B(bar, k * .25), 0.15, CH[ch][0], 92 if acc else 48)
    if bar >= 9:
        for o in (0.5, 1.75, 2.5, 3.75):
            s.hold('clav', B(bar, o), 0.2, CH[ch][0], 84)
    for k in range(16):
        s.N('drums', B(bar, k * .25), 0.2, 42, 72 if k % 4 == 0 else (60 if k % 2 == 0 else 46))
    for o in (0, 0.75, 2.5):
        s.N('drums', B(bar, o), 0.25, 36, 110 if o == 0 else 96)
    s.N('drums', B(bar, 1), 0.25, 38, 112); s.N('drums', B(bar, 3), 0.25, 38, 116)
    for o in (1.75, 2.25, 3.75):
        s.N('drums', B(bar, o), 0.2, 38, 40)
for bar, o in ((6, 0), (9, 0), (11, 3.5), (13, 3.5)):
    a9 = bar == 6
    s.hold('tp', B(bar, o), 0.4, 'C#5 E5' if a9 else 'G#4 B4', 112); s.hold('tb', B(bar, o), 0.4, 'G3 B3' if a9 else 'E3 D4', 108)
s.line('tp', 12, 'r:2 E5:.5 D5:.25 B4:.25 G#4:.5 r:.5', 110)
s.H(14, 0, 'E9'); s.hold('tp', B(14), 1, 'G#4 B4', 118); s.hold('tb', B(14), 1, 'E3 D4', 112); s.N('bass', B(14), 1, 'E1', 110)
s.hold('gtr', B(14), 0.5, CH['E9'][0], 100); s.N('drums', B(14), 1, 49, 118); s.N('drums', B(14), 0.5, 36, 118)
s.save(HERE, 'jazz/funk', 'Funk for 30 s of street dance: a retro group, a solo by a car, a solo on a wooden deck; cuts at bars 6 and 9.', SEC,
       {'identity': 'a syncopated E9 vamp: bass, sixteenth scratch guitar, drums; horn stabs on the cuts', 'high_point': {'section': 'deck', 'means': 'the clavinet joins and the horns answer'},
        'sections': [{'section': 'group', 'leads': 'bass', 'answers': ['gtr']}, {'section': 'car', 'leads': 'bass', 'answers': ['tp'], 'dynamics': 'same'},
                     {'section': 'deck', 'leads': 'bass', 'answers': ['clav', 'tp'], 'dynamics': 'louder'}, {'section': 'hit', 'leads': 'tp', 'dynamics': 'louder'}]},
       decisions=['transposed_samples: the finger bass is sampled sparsely; its few far notes keep their tone in the mix.', 'plan:deck: louder through the clavinet and the horns, not the velocities.', 'Cuts at 11.43 and 18.29 s are the downbeats of bars 6 and 9 at 105 BPM.', 'repetition: the one-chord vamp is the style of funk.',
                  'stiffness:gtr: the scratch guitar strikes the same voicing in sixteenths, the style.', 'stiffness:clav: clavinet stabs on one voicing, the style.'],
       mix={'chain': 'bus', 'rules': 2, 'dynamics': 'glue', 'target_lufs': -14}, association=ASSOC)
