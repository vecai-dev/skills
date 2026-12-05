"""Chiptune, 30.4 s, for a code-drawn pixel game: title (bars 1-2), overworld (3-10), cave (11-14), lava castle (15-16), warp (17), stage clear (18-19). 150 BPM, C major."""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from score import Score, ramp, P
from band import synth
HERE = Path(__file__).resolve().parent
ASSOC = {"none": "the user names the genre for each clip; the picture decides the rest"}
s = Score('Star Hopper, chiptune', bars=19, tempo=[[0, 150]], tail=4)
B = s.B
SEC = [{'id': 'title', 'start_bar': 0, 'bars': 2, 'intent': 'title fanfare; PRESS START blinks on the beat'},
       {'id': 'overworld', 'start_bar': 2, 'bars': 8, 'intent': 'the hero jumps on every downbeat; a gem blip at each pickup'},
       {'id': 'cave', 'start_bar': 10, 'bars': 4, 'intent': 'minor, thinner pulse; the hero stomps slimes on beats 1 and 3'},
       {'id': 'castle', 'start_bar': 14, 'bars': 2, 'intent': 'lava bridge, a snare roll into the jump'},
       {'id': 'warp', 'start_bar': 16, 'bars': 1, 'intent': 'flat VI - flat VII through the portal'},
       {'id': 'clear', 'start_bar': 17, 'bars': 2, 'intent': 'stage clear jingle, the score counts up'}]
synth(s, 'lead', 'Square lead (50%)', 'melody', 'chip_square', rng=('C4', 'C7'), level=-22, pan=-0.1)
synth(s, 'lead2', 'Thin pulse lead (12.5%)', 'melody', 'chip_pulse12', rng=('C4', 'C7'), level=-23, pan=-0.1)
synth(s, 'coin', 'Pickup blips (25% pulse)', 'accent', 'chip_pulse25', rng=('C5', 'C8'), level=-28, pan=0.15)
synth(s, 'arp', 'Arpeggiated chords', 'harmony', 'chip_arp', rng=('C3', 'C6'), level=-28, pan=0.1)
synth(s, 'bass', 'Triangle bass', 'bass', 'chip_triangle', rng=('C1', 'C5'), level=-19)
synth(s, 'noise', 'Noise drums', 'drums', 'chip_noise', rng=('C2', 'C8'), level=-25)
CH = {'C': ('C4 E4 G4', 'C'), 'Am': ('A3 C4 E4', 'A'), 'F': ('A3 C4 F4', 'F'), 'G': ('B3 D4 G4', 'G'), 'Dm': ('A3 D4 F4', 'D'),
      'E': ('G#3 B3 E4', 'E'), 'Ab': ('Ab3 C4 Eb4', 'Ab'), 'Bb': ('Bb3 D4 F4', 'Bb')}
def harm(bar, beat, beats, sym, bass=True, oct8=True, vel=80):
    on = B(bar, beat); v, r = CH[sym]; s.H(bar, beat, sym)
    for k in range(int(beats)):
        s.hold('arp', on + k, 0.75, v, 74)
    if bass:
        for k in range(int(beats * 2)):
            s.N('bass', on + k * .5, 0.45, f'{r}{2 if k % 2 == 0 or not oct8 else 3}', vel)
def kit(bar, kicks=(0, 2), snares=(1, 3), hats=True, v=1.0):
    for k in kicks: s.N('noise', B(bar, k), 0.2, 'C3', int(100 * v))
    for k in snares: s.N('noise', B(bar, k), 0.2, 'C5', int(92 * v))
    if hats:
        for i in range(8):
            if i / 2 not in kicks and i / 2 not in snares: s.N('noise', B(bar, i * .5), 0.08, 'C7', int(56 * v))
def blip(on, root):
    s.N('coin', on, 0.125, P(root) + 7, 84); s.N('coin', on + 0.125, 0.25, P(root) + 12, 88)
# title
harm(1, 0, 4, 'C', bass=False); harm(2, 0, 2, 'F'); harm(2, 2, 2, 'G')
s.line('lead', 1, 'C5:.5 E5:.5 G5:.5 C6:1.5 r:1 A5:.5 G5:.5 F5:.5 A5:.5 B5:.5 D6:1.5', 88)
blip(B(2, 2), 'C6')
s.N('noise', B(2, 3), 0.2, 'C5', 84); s.N('noise', B(2, 3.5), 0.2, 'C5', 92)
# overworld: jumps on downbeats, gems at beat 1.5, 3, 3.5
OW = ['C', 'Am', 'F', 'G', 'C', 'Am', ('F', 'G'), 'C']
for i, sym in enumerate(OW):
    bar = 3 + i
    if isinstance(sym, tuple): harm(bar, 0, 2, sym[0]); harm(bar, 2, 2, sym[1]); top = sym[1]
    else: harm(bar, 0, 4, sym); top = sym
    kit(bar)
    for b in (.5, 2, 2.5): blip(B(bar, b), CH[sym[0] if isinstance(sym, tuple) and b < 2 else top][1] + '6')
MEL = ['G4:.5 r:.5 C5:2 E5:1', 'E5:.5 r:.5 A5:2 G5:1', 'F5:.5 r:.5 A5:2 C6:1', 'B5:.5 r:.5 G5:2 D5:1',
       'G4:.5 r:.5 C5:2 E5:1', 'E5:.5 r:.5 A5:2 B5:1', 'C6:.5 r:.5 A5:1 B5:1 D6:1', 'C6:.5 r:.5 G5:1 E5:.5 G5:.5 C6:1']
for i, m in enumerate(MEL): s.line('lead', 3 + i, m, 92)
# cave: stomps at bar 11 beat 3 and then beats 1 and 3
for i, sym in enumerate(['Am', 'F', 'Dm', 'E']):
    bar = 11 + i; harm(bar, 0, 4, sym, oct8=False, vel=84); kit(bar, kicks=(0, 2), snares=(1, 3), hats=False)
    for b in (0, 2):
        if bar > 11 or b == 2: s.N('coin', B(bar, b), 0.25, {'Am': 'E6', 'F': 'F6', 'Dm': 'D6', 'E': 'E6'}[sym], 80)
s.line('lead2', 11, 'A4:.5 C5:.5 E5:.5 A5:.5 G5:1 E5:1 F5:.5 E5:.5 C5:.5 A4:.5 C5:2 D5:.5 F5:.5 A5:.5 D6:.5 C6:1 A5:1 G#5:.5 B5:.5 E6:1 D6:.5 B5:.5 G#5:1', 90)
# castle: driving, then a snare roll into the jump at bar 16 beat 4
harm(15, 0, 4, 'F', vel=88); harm(16, 0, 4, 'G', vel=88)
kit(15, kicks=(0, 1, 2, 3), snares=(1, 3), hats=True, v=1.05)
for i in range(16): s.N('noise', B(16, i * .25), 0.12, 'C5', 60 + i * 3)
s.N('noise', B(16), 0.2, 'C3', 104)
s.line('lead', 15, 'C6:1 A5:1 F5:1 A5:1 B5:1 D6:1 G6:2', 96)
# warp: flat VI - flat VII
harm(17, 0, 2, 'Ab', vel=92); harm(17, 2, 2, 'Bb', vel=92)
s.N('noise', B(17), 1, 'C6', 96)
for k in range(4): s.N('noise', B(17, k), 0.2, 'C3', 104)
s.N('noise', B(17, 3.5), 0.2, 'C5', 96)
s.line('lead', 17, 'Eb6:1.5 C6:.5 F6:1.5 D6:.5', 98)
# stage clear
s.H(18, 0, 'C'); s.hold('arp', B(18), 0.75, 'C4 E4 G4', 80); s.hold('arp', B(18, 1), 0.75, 'C4 E4 G4', 76)
s.N('bass', B(18), 1.5, 'C2', 88); s.N('noise', B(18), 1, 'C6', 98); s.N('noise', B(18), 0.2, 'C3', 106)
s.line('lead', 18, 'G5:.5 C6:.5 E6:.5 G6:.5 r:2', 96)
for i in range(4): s.N('coin', B(18, 2 + i * .5), 0.2, 'C7', 72 + i * 4)
s.H(19, 0, 'C'); s.hold('arp', B(19), 3, 'C4 E4 G4', 82); s.N('bass', B(19), 3, 'C2', 90); s.N('lead', B(19), 3, 'C6', 98)
s.N('noise', B(19), 1, 'C6', 100); s.N('noise', B(19), 0.2, 'C3', 108)
s.save(HERE, 'electronic/chiptune', 'Chiptune for a code-drawn pixel platformer of 30 s: title, overworld, cave, lava castle, warp, stage clear; scene cuts at bars 3, 11, 15, 17, 18.', SEC,
       {'identity': 'square lead over arpeggiated chords and an octave triangle bass; a pickup blip on every gem and stomp', 'high_point': {'section': 'warp', 'means': 'flat VI - flat VII after the snare roll, then the stage-clear jingle'},
        'sections': [{'section': 'title', 'leads': 'lead'}, {'section': 'overworld', 'leads': 'lead', 'answers': ['coin'], 'dynamics': 'louder'},
                     {'section': 'cave', 'leads': 'lead2', 'answers': ['coin'], 'dynamics': 'same'}, {'section': 'castle', 'leads': 'lead', 'dynamics': 'louder'},
                     {'section': 'warp', 'leads': 'lead', 'dynamics': 'louder'}, {'section': 'clear', 'leads': 'lead', 'dynamics': 'same'}]},
       decisions=['outside_chord.melody: sevenths and passing tones in the cave line, the game-music idiom.', 'outside_chord.accompaniment: the pickup blips sound a fifth then the octave of the chord root; short sound effects.', 'plan:overworld: louder through the full band and the drums, not the velocities.', 'plan:cave: the same energy in a thinner timbre; the 12.5% pulse is the change.', 'plan:castle: louder through kicks on every beat and the snare roll.', 'The video is drawn from this score\'s clock: each jump takes off on a downbeat, each gem and stomp lands on a blip.', 'Scene cuts at 3.2, 16.0, 22.4, 25.6 and 27.2 s are the downbeats of bars 3, 11, 15, 17 and 18 at 150 BPM.',
                  'stiffness:arp: chip_arp chords are struck as blocks by design; the arpeggio is the chip.', 'parallels: the octave triangle bass doubles its own roots, the style.', 'repetition: game loops, the style.'],
       mix={'chain': 'bus', 'rules': 2, 'dynamics': 'glue', 'target_lufs': -14}, association=ASSOC)
