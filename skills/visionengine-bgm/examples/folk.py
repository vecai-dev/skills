"""Folk, 29 s: a red pickup on a forest road (bars 1-3), friends in the back (4-6), in the cab (7-9), dancing (10-12); last chord bar 13. 100 BPM in G."""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from score import Score, ramp, P
from band import piano, drums, bass, guitar, synth, machine, chords
HERE = Path(__file__).resolve().parent
ASSOC = {"none": "the user names the genre for each clip; the picture decides the rest"}
s = Score('Road trip, folk', bars=13, tempo=[[0, 100]], tail=4,
          rubato={'final_ratio': 0.85, 'final_beats': 4, 'phrase_ratio': 1.0, 'phrase_beats': 0, 'q': 2})
B = s.B
SEC = [{'id': 'road', 'start_bar': 0, 'bars': 3, 'intent': 'a strummed guitar alone'},
       {'id': 'back', 'start_bar': 3, 'bars': 3, 'intent': 'bass, kick and tambourine'},
       {'id': 'cab', 'start_bar': 6, 'bars': 3, 'intent': 'the fiddle tune'},
       {'id': 'dance', 'start_bar': 9, 'bars': 3, 'intent': 'everyone; the tune an octave up, piano'},
       {'id': 'end', 'start_bar': 12, 'bars': 1, 'intent': 'the last chord'}]
guitar(s, 'gtr', 'Nylon guitar, strummed', 'iowa_guitar', 'rhythm', level=-19, program=24, gm=24, pan=-0.2)
bass(s, level=-21, lowpass=2400); drums(s, level=-24, reverb=-22)
s.raw('tamb', 'Tambourine', 'drums', rng=(27, 86), sf='vcsl', patch={'bank': 128, 'program': 48}, drums=True,
      mix={'level_dbfs': -30, 'level_mode': 'active_rms', 'pan': 0.3, 'reverb_db': -20})
s.raw('fid', 'Solo violin, the tune', 'melody', rng=('G3', 'E7'), sf='vsco', patch={'bank': 0, 'program': 40}, gm=40,
      mix={'level_dbfs': -21, 'level_mode': 'active_rms', 'pan': 0.1, 'depth_m': 2, 'reverb_db': -16}, perf={'offset_ms': -60})
piano(s, 'piano', 'countermelody', level=-26, pan=0.25)
PROG = [('G', 'G2 D3 G3 B3 D4', 'G1'), ('D', 'D3 A3 D4 F#4', 'D2'), ('Em', 'E2 B2 E3 G3 B3', 'E1'), ('C', 'C3 G3 C4 E4', 'C2')]
for bar in range(1, 13):
    sym, v, root = PROG[(bar - 1) % 4]; s.H(bar, 0, sym)
    for o, d, vv in ((0, 1, 72), (1, .5, 62), (1.5, 1, 58), (2.5, .5, 64), (3, .5, 66), (3.5, .5, 56)):
        s.hold('gtr', B(bar, o), d, v, vv)
    if bar >= 4:
        s.N('bass', B(bar), 1.5, root, 80); s.N('bass', B(bar, 2), 1.5, root[:-1] + str(int(root[-1]) + 1) if sym in ('Em',) else root, 74)
        s.N('drums', B(bar), 0.5, 36, 84); s.N('drums', B(bar, 2), 0.5, 36, 78)
        for beat in (1, 3):
            s.N('tamb', B(bar, beat), 0.5, 54, 90)
        for beat in (0.5, 1.5, 2.5, 3.5):
            s.N('tamb', B(bar, beat), 0.25, 54, 62)
s.line('fid', 7, 'B4:1 E5:1 G5:1.5 F#5:.5 E5:1 G5:1 C5:2 D5:1 B4:1 G4:2', ramp([(B(7), 76), (B(10), 82)]))
s.line('fid', 10, 'F#5:1 A5:1 D5:1.5 E5:.5 G5:1 E5:1 B4:2 C5:1 E5:1 G5:1 D5:1', ramp([(B(10), 84), (B(13), 80)]))
s.line('piano', 10, 'r:2 F#5:.5 E5:.5 D5:1 r:2 G5:.5 F#5:.5 E5:1 r:2 E5:.5 D5:.5 C5:1', 60)
s.H(13, 0, 'G'); s.hold('gtr', B(13), 4, 'G2 D3 G3 B3 D4 G4', 70); s.N('bass', B(13), 4, 'G1', 74); s.N('fid', B(13), 4, 'B4', 74); s.N('tamb', B(13), 1, 54, 80)
s.save(HERE, 'folk/country', 'Folk for 29 s of a road trip: a red pickup on a forest road, friends in the back, in the cab, dancing; cuts at bars 4, 7, 10.', SEC,
       {'identity': 'a strummed guitar on I-V-vi-IV; a fiddle tune when we meet the friends', 'high_point': {'section': 'dance', 'means': 'the whole band with the tune and piano answers'},
        'sections': [{'section': 'road', 'sounds': ['gtr'], 'leads': 'gtr'}, {'section': 'back', 'leads': 'gtr', 'answers': ['bass'], 'dynamics': 'louder'},
                     {'section': 'cab', 'leads': 'fid', 'dynamics': 'same'}, {'section': 'dance', 'leads': 'fid', 'answers': ['piano'], 'dynamics': 'louder'},
                     {'section': 'end', 'leads': 'gtr', 'dynamics': 'softer'}]},
       decisions=['melody_durations:piano: three short answers to the fiddle, on purpose.', 'vertical: a passing collision between the piano answer and the strum, an eighth long.', 'outside_chord.melody: passing tones of the answers.', 'plan:dance: louder through the piano answers and the full band.', 'plan:end: one last chord, let ring.', 'Cuts at 7.2, 14.4 and 21.6 s are the downbeats of bars 4, 7 and 10 at 100 BPM.', 'stiffness:gtr: a strummed guitar strikes whole chords, the style.',
                  'parallels: the strummed open-position chords move in parallel, as a guitarist plays them.', 'repetition: the four-chord loop is the style.'],
       mix={'chain': 'bus', 'rules': 2, 'dynamics': 'glue', 'target_lufs': -16}, association=ASSOC)
