"""Synthwave, 30 s: neon dashboard (bars 1-3), hyperlapse tunnels (4-8), a long tunnel (9-13); hit bar 14. 104 BPM, A minor."""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from score import Score, ramp, P
from band import piano, drums, bass, guitar, synth, machine, chords
HERE = Path(__file__).resolve().parent
ASSOC = {"none": "the user names the genre for each clip; the picture decides the rest"}
s = Score('Night drive, synthwave', bars=14, tempo=[[0, 104]], tail=4)
B = s.B
SEC = [{'id': 'cabin', 'start_bar': 0, 'bars': 3, 'intent': 'pad and arpeggio in the neon cabin'},
       {'id': 'drive', 'start_bar': 3, 'bars': 5, 'intent': 'octave bass and gated drums as the hyperlapse starts'},
       {'id': 'tunnel', 'start_bar': 8, 'bars': 5, 'intent': 'the lead melody through the long tunnel'},
       {'id': 'hit', 'start_bar': 13, 'bars': 1, 'intent': 'one last chord'}]
synth(s, 'pad', 'String-machine pad', 'pad', 'pwm_strings', rng=('C2', 'C6'), level=-25, highpass=120, reverb_db=-14, effects=[{'type': 'chorus', 'depth': 0.6}])
synth(s, 'bass', 'Synthwave octave bass', 'bass', 'synthwave_bass', rng=('E1', 'E3'), level=-20, highpass=35,
      duck={'by': 'drums', 'keys': [36], 'depth_db': 4, 'attack_ms': 5, 'hold_ms': 30, 'release_ms': 140})
synth(s, 'arp', 'Pluck arpeggio', 'texture', 'pluck', rng=('A3', 'A6'), level=-27, pan=0.2, reverb_db=-16, delay={'beats': 0.75, 'feedback': 0.35, 'send_db': -12})
synth(s, 'lead', 'Supersaw lead', 'melody', 'supersaw_lead', rng=('A3', 'C7'), level=-21, reverb_db=-12, delay={'beats': 0.5, 'feedback': 0.3, 'send_db': -14})
machine(s, 'drums', '808', level=-19, gated_ms=320)
PROG = [('Am', 'A3 C4 E4', 'A1'), ('F', 'F3 A3 C4', 'F1'), ('C', 'G3 C4 E4', 'C2'), ('G', 'G3 B3 D4', 'G1')]
ARPN = {'Am': 'A4 C5 E5 C5', 'F': 'F4 A4 C5 A4', 'C': 'E4 G4 C5 G4', 'G': 'D4 G4 B4 G4'}
for bar in range(1, 14):
    sym, v, root = PROG[(bar - 1) % 4]; s.H(bar, 0, sym)
    s.hold('pad', B(bar), 4, v, 62 if bar < 4 else 68)
    for i in range(16):
        s.N('arp', B(bar, i * .25), 0.25, ARPN[sym].split()[i % 4], 70 + (8 if i % 4 == 0 else 0))
    if bar >= 4:
        for i in range(8):
            s.N('bass', B(bar, i * .5), 0.45, root if i % 2 == 0 else root[:-1] + str(int(root[-1]) + 1), 96 - (8 if i % 2 else 0))
        for beat in range(4):
            s.N('drums', B(bar, beat), 0.5, 36, 108 if beat in (0, 2) else 92)
            for h in (0, .5):
                s.N('drums', B(bar, beat + h), 0.25, 42, 56 + (10 if h == 0 else 0))
        s.N('drums', B(bar, 1), 0.5, 38, 110); s.N('drums', B(bar, 3), 0.5, 38, 112)
    if bar in (4, 9):
        s.N('drums', B(bar), 1, 49, 112)
s.line('lead', 9, 'E5:1.5 D5:.5 C5:1 B4:1 A4:2 C5:2 G5:1.5 F5:.5 E5:1 D5:1 E5:4 E5:1.5 D5:.5 C5:1 D5:1', ramp([(B(9), 96), (B(14), 108)]))
s.H(14, 0, 'Am'); s.hold('pad', B(14), 4, 'A3 C4 E4', 72); s.N('bass', B(14), 3, 'A1', 108); s.N('lead', B(14), 3, 'A4', 104)
s.N('drums', B(14), 1, 49, 116); s.N('drums', B(14), 1, 36, 118)
s.save(HERE, 'electronic/synthwave', 'Synthwave for 30 s of a night drive: a neon dashboard, then hyperlapse tunnels; cuts at bars 4, 7, 8, 9.', SEC,
       {'identity': 'i-VI-III-VII under an arpeggio; octave bass and an 808 with a gated snare', 'high_point': {'section': 'tunnel', 'means': 'the supersaw lead through the long tunnel'},
        'sections': [{'section': 'cabin', 'sounds': ['pad', 'arp'], 'leads': 'arp'}, {'section': 'drive', 'leads': 'bass', 'answers': ['drums'], 'dynamics': 'louder'},
                     {'section': 'tunnel', 'leads': 'lead', 'dynamics': 'louder'}, {'section': 'hit', 'leads': 'lead', 'dynamics': 'same'}]},
       decisions=['vertical: the lead passes over the pad\'s chord tones, short passing collisions.', 'outside_chord.melody: the lead\'s E over G is the sixth, the synthwave colour.', 'stiffness:pad: a string-machine pad holds block chords, the style.', 'plan:tunnel: louder through the lead, not the velocities.', 'plan:hit: one last chord at full strength.', 'Cuts at 6.92, 13.85, 16.15 and 18.46 s are the downbeats of bars 4, 7, 8 and 9 at 104 BPM.', 'repetition: the four-chord loop under the arpeggio is the style.',
                  'parallels: the octave bass doubles its own roots; the pad moves in blocks, the style.'],
       mix={'chain': 'bus', 'rules': 2, 'dynamics': 'glue', 'target_lufs': -14}, association=ASSOC)
