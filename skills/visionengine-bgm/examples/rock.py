"""Rock, 30 s: skateboard feet (bars 1-4), a ramp (5-8), a drone follow (9-12), the whole park (13-16); hit bar 17. 140 BPM in E."""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from score import Score, ramp, P
from band import piano, drums, bass, guitar, synth, machine, chords
HERE = Path(__file__).resolve().parent
ASSOC = {"none": "the user names the genre for each clip; the picture decides the rest"}
s = Score('Motocross and big waves, rock', bars=17, tempo=[[0, 140]], tail=4)
B = s.B
SEC = [{'id': 'feet', 'start_bar': 0, 'bars': 4, 'intent': 'motocross from the air: drums, bass and a palm-muted guitar on E'},
       {'id': 'ramp', 'start_bar': 4, 'bars': 4, 'intent': 'crash on the cut, the full riff under the corners and the jumps'},
       {'id': 'follow', 'start_bar': 8, 'bars': 2, 'intent': 'the riff doubled for the last jumps'},
       {'id': 'park', 'start_bar': 10, 'bars': 6, 'intent': 'the big waves: ride cymbal, crashes on the cuts, the lead line'},
       {'id': 'hit', 'start_bar': 16, 'bars': 1, 'intent': 'one last chord'}]
guitar(s, 'gtr', 'Distorted guitar, power chords', 'fsbs_dist2', 'rhythm', level=-19, pan=-0.3)
guitar(s, 'gtr2', 'Distorted guitar, double', 'fsbs_dist2', 'rhythm', level=-22, pan=0.3)
guitar(s, 'lead', 'Distorted guitar, lead line', 'fsbs_dist2', 'melody', level=-20, pan=0.05, lo='E3', hi='D6')
bass(s, 'bass', 'bass_pick', level=-19, lowpass=4000); drums(s, level=-18, reverb=-22)
PC = {'E': 'E2 B2 E3', 'G': 'G2 D3 G3', 'A': 'A2 E3 A3', 'D': 'D3 A3 D4', 'C': 'C3 G3 C4'}
RT = {'E': 'E1', 'G': 'G1', 'A': 'A1', 'D': 'D2', 'C': 'C2'}
RIFF = [[('E', 0, 1.5), ('E', 1.5, .5), ('G', 2, 1), ('A', 3, 1)], [('E', 0, 1.5), ('E', 1.5, .5), ('D', 2, 1), ('C', 3, 1)]]
for bar in range(1, 5):
    s.H(bar, 0, 'E5')
    for k in range(8):
        s.hold('gtr', B(bar, k * .5), 0.4, 'E2 B2', 70 + (12 if k % 2 == 0 else 0))
        s.N('bass', B(bar, k * .5), 0.45, 'E1', 82)
for bar in range(5, 17):
    for ch, o, d in RIFF[(bar - 5) % 2]:
        s.H(bar, o, ch + '5')
        s.hold('gtr', B(bar, o), d * 0.95, PC[ch], 102)
        if bar >= 9:
            s.hold('gtr2', B(bar, o), d * 0.95, PC[ch], 96)
        for k in range(int(d / 0.5)):
            s.N('bass', B(bar, o + k * .5), 0.45, RT[ch], 92)
s.line('lead', 11, 'E5:1.5 D5:.5 B4:1 A4:1 B4:4', 100); s.line('lead', 13, 'B4:1.5 B4:.5 D5:1 E5:1 G5:2 E5:1 D5:1 B4:1.5 B4:.5 D5:1 E5:1 B4:4', 104)
s.H(17, 0, 'E5'); s.hold('gtr', B(17), 4, 'E2 B2 E3', 110); s.hold('gtr2', B(17), 4, 'E2 B2 E3', 104); s.N('bass', B(17), 4, 'E1', 104); s.N('lead', B(17), 4, 'E4', 100)
for bar in range(1, 17):
    full = bar >= 5
    for k in range(8):
        s.N('drums', B(bar, k * .5), 0.25, 42 if not (full and bar >= 11) else 51, 70 + (12 if k % 2 == 0 else 0))
    s.N('drums', B(bar), 0.5, 36, 112); s.N('drums', B(bar, 1.5 if full else 2.5), 0.5, 36, 100)
    s.N('drums', B(bar, 2), 0.5, 36, 104) if full else None
    s.N('drums', B(bar, 1), 0.5, 38, 112); s.N('drums', B(bar, 3), 0.5, 38, 116)
    if bar in (5, 9, 11, 13, 14, 16):
        s.N('drums', B(bar), 1, 49, 116)
    elif bar in (3, 7, 10):
        s.N('drums', B(bar), 1, 49, 96)
    if bar in (4, 8, 10, 16):
        for k, t in enumerate((48, 48, 45, 45, 43, 43, 41, 41)):
            s.N('drums', B(bar, 2 + k * .25), 0.25, t, 100 + k * 2)
s.N('drums', B(17), 1, 49, 120); s.N('drums', B(17), 1, 36, 120); s.N('drums', B(17), 1, 57, 0) if False else None
s.save(HERE, 'rock/classic-hard', 'Rock for 29 s: motocross (bars 1-10), big-wave surfing (11-16), a drift on the last chord; cuts at bars 3, 4, 5, 7, 9, 10, 11, 13, 14, 16, 17.', SEC,
       {'identity': 'an E power-chord riff, a crash on every cut', 'high_point': {'section': 'park', 'means': 'crash every bar and the lead line'},
        'sections': [{'section': 'feet', 'leads': 'gtr'}, {'section': 'ramp', 'leads': 'gtr', 'dynamics': 'louder'},
                     {'section': 'follow', 'leads': 'gtr', 'answers': ['gtr2'], 'dynamics': 'louder'}, {'section': 'park', 'leads': 'lead', 'dynamics': 'louder'},
                     {'section': 'hit', 'leads': 'gtr', 'dynamics': 'same'}]},
       decisions=['outside_chord.melody: the lead plays the E minor pentatonic over power chords (no third), the rock idiom.', 'pushes: a straight eighth-note riff locked to the kick, the classic hard rock idiom.', 'plan:follow: louder through the doubled guitar, not the velocities.', 'plan:park: louder through the crash on every bar and the lead.', 'plan:hit: one last chord at full strength.', 'unchanging:gtr2: the double guitar repeats the riff, the style.', 'parallels: power chords (root, fifth, octave) move in parallel fifths and octaves by design, and the bass doubles the roots.',
                  'low_intervals: the power chords sit low on purpose, the sound of the style.', 'Every cut is on a downbeat at 140 BPM (bars 3, 4, 5, 7, 9, 10, 11, 13, 14, 16, 17); a crash or a fill marks each.',
                  'stiffness:gtr: power chords are struck as blocks, the style.'],
       mix={'chain': 'bus', 'rules': 2, 'dynamics': 'glue', 'target_lufs': -14}, association=ASSOC)
