"""Hook v3, suspense: someone searching in the fog. Cuts at bars 2, 3, 5; hit and black at bar 7 (20.0 s)."""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from score import Score, ramp
HERE = Path(__file__).resolve().parent
s = Score('Foggy night walk, suspense', bars=7, tempo=[[0, 72]], tail=5)
B = s.B
SECTIONS = [{'id': 'far', 'start_bar': 0, 'bars': 2, 'intent': 'a drone; a sting when the flashlight sweeps'},
            {'id': 'closer', 'start_bar': 2, 'bars': 2, 'intent': 'a heartbeat as he walks closer'},
            {'id': 'rush', 'start_bar': 4, 'bars': 2, 'intent': 'the pulse doubles, a cluster swells as he fills the frame'},
            {'id': 'hit', 'start_bar': 6, 'bars': 1, 'intent': 'one hit on black, then the gong'}]
for tid, name, role, pre in [('vn1', 'Violins, high fragment', 'melody', 'vn1'), ('va_trem', 'Violas tremolo', 'texture', None),
                             ('vn_trem', 'Violins tremolo cluster', 'texture', None), ('vc', 'Cellos drone', 'bass', None),
                             ('cb', 'Double basses drone', 'bass', None), ('vn_sp', 'Violins spiccato', 'rhythm', None),
                             ('vc_sp', 'Cellos spiccato pulse', 'rhythm', None), ('cb_sp', 'Basses spiccato', 'bass', None),
                             ('tb', 'Trombones stab', 'accent', None), ('timp', 'Timpani heartbeat', 'accent', None),
                             ('perc', 'Bass drum and gong', 'drums', None), ('sus_cym', 'Suspended cymbal', 'drums', None)]:
    s.part(tid, name, role, pre)
for bar, sym in [(1, 'E5'), (3, 'Em'), (5, 'Em'), (7, 'E5')]:
    s.H(bar, 0, sym)
c = s.clk(SECTIONS); before = lambda beat, sec: c.beat(c.seconds(beat) - sec)
s.line('cb', 1, 'E1:24', 56); s.line('vc', 1, 'E2:24', 50)
s.line('vn1', 1, 'r:2 F6:2', 34)
s.hold('vn_sp', B(2), 0.5, 'E5 F5 Bb5', 96); s.N('perc', B(2), 1, 35, 92)     # the flashlight sweeps: a sting on the cut
s.line('va_trem', 2, 'Bb3:12', 60)
for bar in (3, 4):
    for beat in range(4):
        s.N('timp', B(bar, beat), 0.25, 'E2', 72 + 3 * beat + (bar - 3) * 10)
        s.N('timp', B(bar, beat) + 0.3, 0.25, 'E2', 58 + 3 * beat + (bar - 3) * 10)
        s.N('vc_sp', B(bar, beat), 0.5, 'E2', 80 + 3 * beat + (bar - 3) * 8)
pulse = ramp([(B(5), 92), (B(7), 114)])
for bar in (5, 6):
    s.line('vc_sp', bar, 'E2:.5 E2:.5 E2:.5 F2:.5 E2:.5 E2:.5 G2:.5 F2:.5', pulse)
    s.line('cb_sp', bar, 'E2:.5 E2:.5 E2:.5 F2:.5 E2:.5 E2:.5 G2:.5 F2:.5', lambda b: pulse(b) - 6, octave=-1)
    s.line('vn_sp', bar, 'E5:.5 F5:.5 ' * 4, lambda b: pulse(b) - 12)
    for beat in range(4):
        for h in (0, 0.5):
            s.N('timp', B(bar, beat + h), 0.25, 'E2', pulse(B(bar, beat)) - 20 - (10 if h else 0))
s.hold('vn_trem', B(5), 8, 'E6 F6', 80)
s.N('sus_cym', before(B(7), 1.5), 2, 28, 100)
for tid, p, v in (('perc', 35, 124), ('perc', 52, 106), ('timp', 'E2', 124)):
    s.N(tid, B(7), 1, p, v)
s.hold('tb', B(7), 0.5, 'E2 F2', 92); s.hold('vn_sp', B(7), 0.5, 'E5 F5 Bb5', 122); s.N('cb_sp', B(7), 0.5, 'E1', 118)
s.save(HERE, 'horror/ostinato-pulse', 'Hook v3, version B: a man with a flashlight walks through a foggy park at night toward the camera; '
       'cuts at bars 2, 3, 5; black at 20.0 s. Suspense: someone searching, coming for you.', SECTIONS,
       {'identity': 'a drone, a sting on the flashlight, a heartbeat that doubles, one hit on black',
        'high_point': {'section': 'hit', 'means': 'the hit as the silhouette fills the frame and the picture goes black'},
        'sections': [{'section': 'far', 'leads': 'vn1', 'dynamics': 'same'},
                     {'section': 'closer', 'leads': 'timp', 'dynamics': 'louder'},
                     {'section': 'rush', 'leads': 'vc_sp', 'answers': ['vn_sp', 'vn_trem'], 'dynamics': 'louder'},
                     {'section': 'hit', 'leads': 'tb', 'dynamics': 'louder'}]},
       decisions=['melody_durations:vn1: one lone high note, on purpose.', 'melody_velocities:vn1: one ghostly dynamic, on purpose.',
                  'vertical: the minor seconds against the drone, in the stabs and in the tremolo cluster are the language of the cue.',
                  'low_intervals: the E2-F2 stab over E1 is a low cluster on purpose.', 'parallels: the basses double the cellos\' pulse at the octave.',
                  'Cuts at 3.33, 6.67 and 13.33 s and black at 20.0 s are the downbeats of bars 2, 3, 5 and 7 at 72 BPM.'],
       overrides={'timp': {'spread': 0}}, association={'none': 'the user names the genre and the feeling for each cue'},
       dynamics={'va_trem': [[B(2), 20], [B(5), 70], [B(7) - 0.1, 90]], 'vn_trem': [[B(5), 25], [B(7) - 0.05, 112]], 'vn1': [[B(1), 30], [B(2), 36]]})
