"""Bossa nova, 30 s: coffee close-up (bars 1-8), a pour-over (9-16); last chord bar 17. 128 BPM in C."""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from score import Score, ramp, P
from band import piano, drums, bass, guitar, synth, machine, chords
HERE = Path(__file__).resolve().parent
ASSOC = {"none": "the user names the genre for each clip; the picture decides the rest"}
s = Score('Coffee, bossa nova', bars=17, tempo=[[0, 128]], tail=4,
          rubato={'final_ratio': 0.85, 'final_beats': 4, 'phrase_ratio': 1.0, 'phrase_beats': 0, 'q': 2})
B = s.B
SEC = [{'id': 'cup', 'start_bar': 0, 'bars': 8, 'intent': 'guitar and bass; the flute states the tune'},
       {'id': 'pour', 'start_bar': 8, 'bars': 8, 'intent': 'the tune again, an octave higher, with piano answers'},
       {'id': 'end', 'start_bar': 16, 'bars': 1, 'intent': 'the last chord'}]
guitar(s, 'gtr', 'Nylon guitar, bossa comp', 'iowa_guitar', 'rhythm', level=-20, program=24, gm=24, pan=-0.15)
bass(s, level=-21, lowpass=2200); drums(s, level=-27, reverb=-24, lowpass=10000)
s.part('fl', 'Flute, the tune', 'melody', 'fl')
piano(s, 'piano', 'countermelody', level=-27, pan=0.2)
PROG = [('Dm9', 'F3 A3 C4 E4', 'D2', 'A1'), ('G13', 'F3 B3 E4', 'G1', 'D2'), ('Cmaj9', 'E3 G3 B3 D4', 'C2', 'G1'), ('Cmaj9', 'E3 G3 B3 D4', 'C2', 'G1'),
        ('Fmaj7', 'E3 A3 C4', 'F1', 'C2'), ('Bb7#11', 'Ab3 D4 E4', 'Bb1', 'F1'), ('Em7', 'G3 B3 D4', 'E1', 'B1'), ('A7b9', 'G3 Bb3 C#4', 'A1', 'E1')]
for rep in (0, 1):
    for i, (sym, v, r, f) in enumerate(PROG):
        bar = rep * 8 + i + 1
        if rep == 1 and i >= 6:
            sym, v, r, f = [('Dm9', 'F3 A3 C4 E4', 'D2', 'A1'), ('G13', 'F3 B3 E4', 'G1', 'D2')][i - 6]
        s.H(bar, 0, sym)
        for o, d, vv in ((0, 1.0, 60), (1.5, 1.0, 54), (3.0, 1.0, 56)) if bar % 2 else ((0.5, 1.0, 56), (2.0, 1.0, 58), (3.5, 0.5, 52)):
            s.hold('gtr', B(bar, o), d, v, vv)
        for o, d, p in ((0, 1.5, r), (1.5, 0.5, f), (2, 1.5, f), (3.5, 0.5, r)):
            s.N('bass', B(bar, o), d, p, 74)
        for o in (0.0, 1.5, 3.0) if bar % 2 else (1.0, 2.5):
            s.N('drums', B(bar, o), 0.5, 37, 64)
        for k in range(8):
            s.N('drums', B(bar, k * 0.5), 0.25, 42, 40 + (8 if k % 2 == 0 else 0))
s.H(17, 0, 'Cmaj9'); s.hold('gtr', B(17), 4, 'C3 E3 G3 B3 D4', 58); s.N('bass', B(17), 4, 'C2', 70)
TUNE = ('r:1 A4:1 C5:1 E5:1 D5:1.5 B4:.5 G4:2 E5:2 D5:1 B4:1 G4:4 '
        'r:1 C5:1 E5:1 A5:1 Ab5:1.5 F5:.5 D5:2 G5:1 E5:1 D5:1 B4:1 C#5:2 A4:2')
s.line('fl', 1, TUNE, ramp([(B(1), 66), (B(9), 70)]))
s.line('fl', 9, TUNE.replace('C#5:2 A4:2', 'D5:2 B4:2'), ramp([(B(9), 70), (B(17), 66)]), octave=1)
s.line('fl', 17, 'C6:4', 64)
for bar, ph in ((10, 'r:2 B4:.5 D5:.5 G5:1'), (12, 'r:2 E5:.5 G5:.5 B5:1'), (14, 'r:2 E5:.5 G#5:.5 D6:1')):
    s.line('piano', bar, ph, 54)
s.save(HERE, 'latin/bossa-nova', 'Bossa nova for 30 s of coffee: a close-up of the cup, then a pour-over; the cut at bar 9.', SEC,
       {'identity': 'nylon guitar and bass in the bossa rhythm; a flute tune on jazz chords', 'high_point': {'section': 'pour', 'means': 'the tune an octave higher with piano answers'},
        'sections': [{'section': 'cup', 'leads': 'fl', 'answers': ['gtr']}, {'section': 'pour', 'leads': 'fl', 'answers': ['piano'], 'dynamics': 'same'},
                     {'section': 'end', 'leads': 'gtr', 'dynamics': 'softer'}]},
       decisions=['melody_durations:piano: three short answers to the flute, on purpose.', 'outside_chord.melody: the flute leans on ninths and elevenths, the jazz colour of bossa nova.', 'plan:end: kept as planned; one soft last chord.', 'The cut at 15.0 s is the downbeat of bar 9 at 128 BPM.', 'stiffness:gtr: the bossa guitar comp strikes whole chords in the clave-like rhythm, the style.'],
       mix={'chain': 'bus', 'rules': 2, 'dynamics': 'glue', 'target_lufs': -16}, association=ASSOC)
