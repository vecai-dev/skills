"""Synthwave for a 23.7 s product-launch film of a fictional calendar app (Lumo 2.0), drawn as real UI in a browser. 108 BPM, A minor to C."""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from score import Score, ramp, P
from band import synth, machine
HERE = Path(__file__).resolve().parent
ASSOC = {"none": "the user names the genre for each clip; the picture decides the rest"}
s = Score('Lumo 2.0 launch film, synthwave', bars=10, tempo=[[0, 108]], tail=4)
B = s.B
SEC = [{'id': 'logo', 'start_bar': 0, 'bars': 1, 'intent': 'logo reveal: pad swell and a riser'},
       {'id': 'app', 'start_bar': 1, 'bars': 2, 'intent': 'the app flies in: impact, bass and arpeggio'},
       {'id': 'type', 'start_bar': 3, 'bars': 1, 'intent': 'the prompt is typed: drums drop to hats, a riser'},
       {'id': 'result', 'start_bar': 4, 'bars': 1, 'intent': 'AI answers: impact, three stabs as three meetings move, the focus block glows'},
       {'id': 'devices', 'start_bar': 5, 'bars': 2, 'intent': 'phone and watch sync: full groove and the lead'},
       {'id': 'words', 'start_bar': 7, 'bars': 1, 'intent': 'four words, four stabs'},
       {'id': 'lockup', 'start_bar': 8, 'bars': 2, 'intent': 'logo lockup on the last hit'}]
synth(s, 'pad', 'String-machine pad', 'pad', 'pwm_strings', rng=('C2', 'C6'), level=-24, highpass=120, reverb_db=-14, effects=[{'type': 'chorus', 'depth': 0.6}])
synth(s, 'bass', 'Synthwave octave bass', 'bass', 'synthwave_bass', rng=('E1', 'E3'), level=-20, highpass=35, duck={'by': 'drums', 'keys': [36], 'depth_db': 4, 'attack_ms': 5, 'hold_ms': 30, 'release_ms': 140})
synth(s, 'arp', 'Pluck arpeggio', 'texture', 'pluck', rng=('A3', 'A6'), level=-27, pan=0.2, reverb_db=-16, delay={'beats': 0.75, 'feedback': 0.35, 'send_db': -12})
synth(s, 'lead', 'Supersaw lead', 'melody', 'supersaw_lead', rng=('A3', 'C7'), level=-21, reverb_db=-12, delay={'beats': 0.5, 'feedback': 0.3, 'send_db': -14})
synth(s, 'stab', 'Brass stab', 'accent', 'brass_stab', rng=('C3', 'C6'), level=-22, pan=-0.1, reverb_db=-14)
machine(s, 'drums', '808', level=-19, gated_ms=320)
s.raw('fx', 'Riser and impact', 'effect', engine='noise', rng=(0, 127), mix={'level_dbfs': -26, 'level_mode': 'peak', 'pan': 0.0})
CH = {'Am': ('A3 C4 E4', 'A1', 'A4 C5 E5 C5'), 'F': ('F3 A3 C4', 'F1', 'F4 A4 C5 A4'), 'C': ('G3 C4 E4', 'C2', 'E4 G4 C5 G4'), 'G': ('G3 B3 D4', 'G1', 'D4 G4 B4 G4')}
PLAN = {1: 'Am', 2: 'F', 3: 'C', 4: 'G', 5: 'Am', 6: 'F', 7: 'C', 8: 'G', 9: 'C', 10: 'C'}
for bar, ch in PLAN.items():
    v, root, arp = CH[ch]; s.H(bar, 0, ch)
    s.hold('pad', B(bar), 4, v, 58 if bar == 1 else 66)
    if 2 <= bar <= 8:
        quiet = bar == 4
        for i in range(16):
            s.N('arp', B(bar, i * .25), 0.25, arp.split()[i % 4], (54 if quiet else 68) + (8 if i % 4 == 0 else 0))
        for i in range(8):
            s.N('bass', B(bar, i * .5), 0.45, root if i % 2 == 0 else P(root) + 12, 92 - (8 if i % 2 else 0) - (14 if quiet else 0))
    for i in range(8):
        if bar >= 3 and bar <= 8: s.N('drums', B(bar, i * .5), 0.25, 42, 50 + (10 if i % 2 == 0 else 0))
    if bar in (3, 5, 6, 7):
        for b in range(4): s.N('drums', B(bar, b), 0.5, 36, 104 if b in (0, 2) else 92)
        s.N('drums', B(bar, 1), 0.5, 38, 104); s.N('drums', B(bar, 3), 0.5, 38, 110)
# riser into the app, impact on its arrival
s.N('fx', 0.0, B(2), 60, 80, articulation='rise'); s.N('fx', B(2), 2, 60, 110, articulation='impact')
# typing: riser into the answer
s.N('fx', B(4), 4, 60, 84, articulation='rise'); s.N('fx', B(5), 2, 60, 116, articulation='impact'); s.N('drums', B(5), 1, 49, 112)
# three meetings move on beats 2-4 of bar 5, the focus block on 4.5
for k, v in enumerate(('C4 E4 A4', 'C4 F4 A4', 'D4 G4 B4')): s.hold('stab', B(5, 1 + k), 0.4, v, 104 + k * 4)
s.line('lead', 5, 'r:3.5 E5:.5', 96)
s.line('lead', 6, 'A5:1.5 G5:.5 E5:1 C5:1 G5:2 E5:1 D5:1', ramp([(B(6), 100), (B(8), 108)]))
s.N('drums', B(6), 1, 49, 108)
# four words, four stabs
for k in range(4): s.hold('stab', B(8, k), 0.45, CH['G'][0], 108 + k * 3); s.N('drums', B(8, k), 0.5, 38, 100 + k * 5); s.N('drums', B(8, k), 0.5, 36, 108)
s.N('fx', B(8), 4, 60, 76, articulation='rise')
# lockup
s.hold('stab', B(9), 1, 'G3 C4 E4', 120); s.N('lead', B(9), 4, 'C5', 104); s.N('bass', B(9), 4, 'C2', 108); s.N('drums', B(9), 1, 49, 120); s.N('drums', B(9), 0.5, 36, 120)
s.N('fx', B(9), 2, 60, 120, articulation='impact')
for i in range(16): s.N('arp', B(9, i * .25), 0.25, CH['C'][2].split()[i % 4], 64 - i * 2)
s.save(HERE, 'electronic/synthwave', 'Synthwave for a 23.7 s launch film of a fictional calendar app: logo reveal, the app flying in, a typed AI prompt, three meetings moving on three beats, devices syncing, four words, logo lockup.', SEC,
       {'identity': 'i-VI-III-VII under a pluck arpeggio; impacts and stabs land on the UI events', 'high_point': {'section': 'result', 'means': 'impact as the AI answers and a stab for each moved meeting'},
        'sections': [{'section': 'logo', 'leads': 'pad'}, {'section': 'app', 'leads': 'arp', 'dynamics': 'louder'}, {'section': 'type', 'leads': 'arp', 'dynamics': 'softer'},
                     {'section': 'result', 'leads': 'stab', 'dynamics': 'louder'}, {'section': 'devices', 'leads': 'lead', 'dynamics': 'louder'},
                     {'section': 'words', 'leads': 'stab', 'dynamics': 'louder'}, {'section': 'lockup', 'leads': 'lead', 'dynamics': 'same'}]},
       decisions=['outside_chord.melody: the lead\'s sevenths and sixths over the loop, the synthwave colour.', 'outside_chord.accompaniment: the three stabs climb as the meetings move, a rising cue rather than the chord.', 'plan:devices: louder through the full groove and the lead, not the velocities.', 'plan:lockup: the last hit then the arpeggio fades under the logo, meant.', 'The film is rendered from the same clock at 108 BPM: the app lands on bar 2, the AI answers on bar 5, the meetings move on its beats 2, 3 and 4, the words fall on bar 8\'s beats, the logo on bar 9.',
                  'repetition: the four-chord loop under the arpeggio is the style.', 'stiffness:pad: a string-machine pad holds block chords, the style.', 'stiffness:stab: brass stabs are struck as blocks, the style.',
                  'parallels: the octave bass doubles its own roots; the pad moves in blocks, the style.'],
       mix={'chain': 'bus', 'rules': 2, 'dynamics': 'glue', 'target_lufs': -14}, association=ASSOC)
