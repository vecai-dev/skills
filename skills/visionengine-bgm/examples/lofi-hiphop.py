"""Lo-fi hip hop, 30 s: rain on glass (bars 1-4), a rainy street lamp (5-7), raindrops (8-10), last chord bar 11. 85 BPM."""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from score import Score, ramp, P
from band import piano, drums, bass, guitar, synth, machine, chords
HERE = Path(__file__).resolve().parent
ASSOC = {"none": "the user names the genre for each clip; the picture decides the rest"}
s = Score('Rain on glass, lo-fi hip hop', bars=11, tempo=[[0, 85]], tail=4,
          rubato={'final_ratio': 0.9, 'final_beats': 4, 'phrase_ratio': 1.0, 'phrase_beats': 0, 'q': 2})
B = s.B
SEC = [{'id': 'glass', 'start_bar': 0, 'bars': 4, 'intent': 'piano and rain alone'},
       {'id': 'street', 'start_bar': 4, 'bars': 3, 'intent': 'the beat and bass enter on the cut'},
       {'id': 'drops', 'start_bar': 7, 'bars': 3, 'intent': 'the melody again, a little higher'},
       {'id': 'end', 'start_bar': 10, 'bars': 1, 'intent': 'the last chord'}]
SW = {'ratio': 0.6, 'unit': 0.5}
piano(s, 'keys', 'harmony', level=-23, lowpass=7000, swing=SW); piano(s, 'lead', 'melody', level=-21, pan=0.1, lowpass=8000, swing=SW)
bass(s, swing=SW, lowpass=2400); drums(s, level=-24, swing=SW, reverb=-26, lowpass=9000)
s.raw('vinyl', 'Vinyl, very low', 'effect', engine='noise', rng=(0, 127), mix={'level_dbfs': -40, 'level_mode': 'peak', 'pan': 0.0})
CY = [('Fmaj9', 'A3 C4 E4 G4', 4, 'F1'), ('Em7', 'G3 B3 D4', 2, 'E1'), ('A7', 'G3 C#4 E4', 2, 'A1'), ('Dm9', 'F3 A3 C4 E4', 4, 'D2'), ('G13', 'F3 B3 E4', 4, 'G1')]
bar = 1
plan = []
while bar <= 10:
    beat = 0
    for sym, v, d, root in CY:
        if bar > 10: break
        plan.append((bar, beat, d, sym, v, root)); beat += d
        if beat >= 4: beat = 0; bar += 1
for bar, beat, d, sym, v, root in plan:
    s.H(bar, beat, sym)
    vel = 50 if bar < 5 else 56
    if d > 2:
        s.hold('keys', B(bar, beat), d - 0.5, v, vel); s.hold('keys', B(bar, beat + d - 0.5), 0.5, v, vel - 14)
    else:
        s.hold('keys', B(bar, beat), d, v, vel)
    if bar >= 5:
        s.N('bass', B(bar, beat), 1.5 if d > 2 else 1.5, root, 80)
        if d > 2: s.N('bass', B(bar, beat + 2), 2, root, 72)
s.H(11, 0, 'Cmaj9'); s.hold('keys', B(11), 4, 'E3 G3 B3 D4', 54); s.N('bass', B(11), 4, 'C2', 74)
MEL = 'r:1 A4:.5 C5:.5 E5:2 D5:1 B4:.5 G4:1.5 r:1 r:1 F4:.5 A4:.5 B4:2 B4:1 A4:.5 G4:1.5 r:1'
s.line('lead', 2, MEL, ramp([(B(2), 60), (B(5), 66)]))
s.line('lead', 6, MEL, ramp([(B(6), 66), (B(9), 70)]), octave=0)
s.line('lead', 10, 'r:1 A4:.5 B4:.5 E5:2', 64); s.line('lead', 11, 'E5:4', 60)
for bar in range(5, 11):
    for beat in range(4):
        for h in (0, 0.5):
            s.N('drums', B(bar, beat + h), 0.25, 42, (46 if h else 58) + (6 if beat in (1, 3) and not h else 0))
    s.N('drums', B(bar), 0.5, 36, 80); s.N('drums', B(bar, 2.5), 0.5, 36, 66)
    s.N('drums', B(bar, 1), 0.5, 37, 72); s.N('drums', B(bar, 3), 0.5, 37, 74)
s.N('drums', B(11), 0.5, 36, 72)
s.N('vinyl', 0.0, B(12), 60, 70, articulation='vinyl')
s.save(HERE, 'beats/lo-fi', 'Lo-fi hip hop for 28 s of rain: drops on glass, a rainy street lamp, drops again; cuts at bars 5 and 8.', SEC,
       {'identity': 'warm piano on a jazz loop; the beat arrives with the street lamp', 'high_point': {'section': 'drops', 'means': 'the melody again over the beat'},
        'sections': [{'section': 'glass', 'sounds': ['keys', 'lead', 'vinyl'], 'leads': 'lead'}, {'section': 'street', 'leads': 'lead', 'answers': ['drums', 'bass'], 'dynamics': 'louder'},
                     {'section': 'drops', 'leads': 'lead', 'dynamics': 'same'}, {'section': 'end', 'leads': 'keys', 'dynamics': 'softer'}]},
       decisions=['vertical: the melody touches ninths and elevenths against the voicings for a beat or less, the jazz colour.', 'outside_chord.melody: the melody leans on ninths and elevenths, the jazz colour of lo-fi.', 'arrivals_thinner:drops: the groove continues under the new picture; the change at the cut is the picture.', 'sections_alike:street+drops: the same groove on purpose, lo-fi loops.', 'plan:end: kept as planned; the last chord rings softly, the mean counts one attack.', 'Clean lo-fi: no bit reduction, saturation or tape wobble; vinyl far down.', "stiffness:keys: block chords with a soft re-strike is the lo-fi pianist's comp.",
                  'Cuts at 11.29 and 19.76 s are the downbeats of bars 5 and 8 at 85 BPM.'],
       mix={'chain': 'bus', 'rules': 2, 'dynamics': 'glue', 'target_lufs': -16}, association=ASSOC)
