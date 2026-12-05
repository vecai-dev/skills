"""Epic orchestral, 30 s: a daytime launch (bars 1-3), the rocket camera (4-5), clouds from orbit (6-7), Earth's edge (8-9). 72 BPM, D major."""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from score import Score, ramp, P
from band import piano, drums, bass, guitar, synth, machine, chords
HERE = Path(__file__).resolve().parent
ASSOC = {"none": "the user names the genre for each clip; the picture decides the rest"}
s = Score('Launch to orbit v2, epic orchestral', bars=9, tempo=[[0, 72]], tail=6,
          rubato={'final_ratio': 0.9, 'final_beats': 4, 'phrase_ratio': 1.0, 'phrase_beats': 0, 'q': 2})
B = s.B
SEC = [{'id': 'launch', 'start_bar': 0, 'bars': 2, 'intent': 'four launch shots cut every half bar; a hit on each cut over the engine ostinato'},
       {'id': 'orbit', 'start_bar': 2, 'bars': 3, 'intent': 'into space: gong and crash, the horns state the theme, the violins take it up'},
       {'id': 'station', 'start_bar': 5, 'bars': 2, 'intent': 'the station and the typhoon; the theme climbs'},
       {'id': 'earth', 'start_bar': 7, 'bars': 2, 'intent': 'flat VI - flat VII, trumpets enter, tutti D major'}]
for tid, name, role in [('vn1', 'Violins I', 'melody'), ('vn2', 'Violins II', 'harmony'), ('va', 'Violas', 'harmony'), ('vc', 'Cellos', 'bass'),
                        ('cb', 'Double basses', 'bass'), ('vc_sp', 'Cellos spiccato ostinato', 'rhythm'), ('cb_sp', 'Basses spiccato ostinato', 'bass'),
                        ('fl', 'Flutes', 'countermelody'), ('cl', 'Clarinets', 'countermelody'), ('bn', 'Bassoons', 'bass'), ('hn', 'Horns 1-2', 'melody'),
                        ('hn2', 'Horns 3-4', 'harmony'), ('tp', 'Trumpets', 'melody'), ('tb', 'Trombones', 'harmony'), ('tuba', 'Tuba', 'bass'),
                        ('timp', 'Timpani', 'accent'), ('perc', 'Bass drum and cymbals', 'drums'), ('sus_cym', 'Suspended cymbal', 'drums')]:
    s.part(tid, name, role)
c = s.clk(SEC); before = lambda beat, sec: c.beat(c.seconds(beat) - sec)
# (bar, beat, beats, symbol, root, va, vn2, hn2, tb)
H = [(1, 0, 2, 'D', 'D2', 'A3 D4', 'F#4', 'A3 D4', 'D3 A3'), (1, 2, 2, 'D', 'D2', 'A3 D4', 'F#4', 'A3 D4', 'D3 A3'), (2, 0, 2, 'Bb', 'Bb1', 'F3 Bb3', 'D4', 'F3 Bb3', 'Bb2 F3'), (2, 2, 2, 'C', 'C2', 'G3 C4', 'E4', 'G3 C4', 'C3 G3'),
     (3, 0, 2, 'D', 'D2', 'A3 D4', 'F#4', 'A3 D4', 'A3 D4'), (3, 2, 2, 'A', 'A1', 'A3 C#4', 'E4', 'A3 C#4', 'A3 C#4'),
     (4, 0, 4, 'G', 'G1', 'B3 D4', 'G4', 'B3 D4', 'G3 B3'), (5, 0, 4, 'A', 'A1', 'C#4 E4', 'A4', 'C#4 E4', 'A3 C#4'),
     (6, 0, 2, 'Bm', 'B1', 'D4 F#4', 'B4', 'D4 F#4', 'B3 D4'), (6, 2, 2, 'G', 'G1', 'D4 G4', 'B4', 'D4 G4', 'B3 D4'),
     (7, 0, 2, 'Em', 'E1', 'B3 E4', 'G4', 'B3 E4', 'G3 B3'), (7, 2, 2, 'A', 'A1', 'C#4 E4', 'A4', 'A3 E4', 'A3 C#4'),
     (8, 0, 2, 'Bb', 'Bb1', 'F4 Bb4', 'D5', 'F4 Bb4', 'Bb3 D4'), (8, 2, 2, 'C', 'C2', 'G4 C5', 'E5', 'G4 C5', 'C4 E4'),
     (9, 0, 4, 'D', 'D2', 'D4 A4', 'D5 F#5', 'F#4 A4', 'A3 D4')]
dyn = ramp([(B(1), 92), (B(2, 3), 100), (B(3), 96), (B(8), 108), (B(9), 118)])
for bar, beat, d, sym, root, va, vn2, hn2, tb in H:
    on = B(bar, beat); v = dyn(on); s.H(bar, beat, sym)
    s.hold('va', on, d, va, v - 10); s.hold('vn2', on, d, vn2, v - 10)
    if hn2: s.hold('hn2', on, d, hn2, v - 12)
    if tb: s.hold('tb', on, d, tb, v - 10)
    s.N('cb', on, d, root, v - 8)
    if bar >= 4: s.N('tuba', on, d, P(root) + (12 if P(root) < P('F1') else 0), v - 12); s.N('vc', on, d, P(root) + 12, v - 8); s.N('bn', on, d, P(root) + 12, v - 14)
    if bar <= 8:
        for k in range(int(d * 2)):
            p = P(root) + (19 if k == 6 else 12)
            s.N('vc_sp', on + k * .5, 0.5, p, v - (0 if k % 2 == 0 else 10))
            if bar <= 2: s.N('cb_sp', on + k * .5, 0.5, P(root) if P(root) >= P('E1') else P(root) + 12, v - 12)
s.line('hn', 3, 'D4:1.5 A4:.5 C#5:1 E5:1', dyn)
s.line('cl', 3, 'D4:1.5 A4:.5 C#5:1 E5:1', lambda b: dyn(b) - 12)
for k in range(4):
    on = B(1 + k // 2, (k % 2) * 2); s.N('perc', on, 1, 35, 108); s.N('timp', on, 1, ['D3', 'D3', 'Bb2', 'C3'][k], 112)
s.line('tp', 2, 'D5:2 E5:2', 100)
MEL = 'G4:1 B4:1 D5:1 E5:1 C#5:2 E5:2 D5:1.5 F#5:.5 E5:2 G5:2 E5:1 C#5:1'
s.line('vn1', 4, MEL, lambda b: dyn(b) - 4); s.line('fl', 4, MEL, lambda b: dyn(b) - 10, octave=1)
s.line('hn', 4, 'G4:1 B4:1 D5:1 E5:1 C#5:2 E5:2', dyn); s.line('hn', 6, 'D4:1.5 F#4:.5 E4:2 G4:2 E4:1 C#4:1', dyn)
s.line('tp', 8, 'F5:2 G5:2', dyn); s.line('vn1', 8, 'F5:2 G5:2', dyn); s.line('fl', 8, 'F6:2 G6:2', lambda b: dyn(b) - 8); s.line('hn', 8, 'D5:2 E5:2', dyn)
s.hold('tp', B(9), 4, 'F#5 A5', 118); s.line('vn1', 9, 'A5:4', 114); s.line('fl', 9, 'D6:4', 106); s.line('hn', 9, 'D5:4', 116); s.line('cl', 9, 'F#5:4', 100)
s.N('perc', B(1), 2, 49, 110); s.roll('timp', B(2, 3), 1, 'C3', 80, 112); s.N('timp', B(3), 1, 'D3', 118); s.N('timp', B(4), 1, 'G2', 104); s.N('timp', B(6), 1, 'B2', 104)
s.roll('timp', B(8, 2), 2, 'C3', 84, 118); s.N('timp', B(9), 1, 'D3', 122); s.roll('timp', B(9, 1), 3, 'D3', 90, 70)
s.N('sus_cym', before(B(3), 1.2), 2, 27, 104); s.N('perc', B(3), 2, 49, 110); s.N('perc', B(3), 1, 35, 110); s.N('perc', B(3), 4, 52, 84); s.N('sus_cym', before(B(6), 1.0), 2, 27, 92)
s.N('sus_cym', before(B(9), 1.5), 2, 28, 106); s.N('perc', B(9), 2, 49, 114); s.N('perc', B(9), 1, 35, 114); s.N('perc', B(9), 4, 52, 88)
s.save(HERE, 'orchestral/cinematic', 'Epic orchestral for 30 s: four daytime launch shots cut every half bar, then seven shots from the space station, one per bar.', SEC,
       {'identity': 'a string ostinato like an engine under a horn theme that climbs; flat VI - flat VII - I at the Earth', 'high_point': {'section': 'earth', 'means': 'trumpets entering on the flat VI - flat VII climb to tutti D major'},
        'sections': [{'section': 'launch', 'leads': 'tp', 'answers': ['vc_sp']}, {'section': 'orbit', 'leads': 'hn', 'answers': ['vn1'], 'dynamics': 'same'},
                     {'section': 'station', 'leads': 'vn1', 'dynamics': 'louder'}, {'section': 'earth', 'leads': 'tp', 'answers': ['vn1', 'hn'], 'dynamics': 'louder'}]},
       decisions=['peak_level:perc: the bass drum and cymbals are single hits on the cuts; levelling by the peak is meant.', 'melody_durations:tp: the trumpets hold the climb and the last chord.', 'plan:earth: louder through the trumpets and cymbals; the mean counts the held final chord.', 'Cuts every half bar in bars 1-2 (1.67 s), then on every downbeat from bar 3 at 72 BPM; each launch cut has a bass drum and timpani hit.', 'No bass trombone; the low brass is the tuba.',
                  'parallels: the climb moves whole chords in parallel and the bass is doubled at the octave, the cinematic style.',
                  'low_intervals: the ostinato and the doubled bass sit low on purpose, the engine of the launch.'],
       overrides={'timp': {'spread': 0}}, association=ASSOC)
