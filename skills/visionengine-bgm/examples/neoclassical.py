"""Neoclassical, 30 s: snowy peaks (bars 1-3), a ridge (4-5), fog in the forest (6-8); last chord bar 9. 64 BPM, D minor."""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from score import Score, ramp, P
from band import piano, drums, bass, guitar, synth, machine, chords
HERE = Path(__file__).resolve().parent
ASSOC = {"none": "the user names the genre for each clip; the picture decides the rest"}
s = Score('Snow, glacier and aurora, neoclassical', bars=8, tempo=[[0, 64]], tail=6,
          rubato={'final_ratio': 0.8, 'final_beats': 4, 'phrase_ratio': 1.0, 'phrase_beats': 0, 'q': 2})
B = s.B
SEC = [{'id': 'peaks', 'start_bar': 0, 'bars': 2, 'intent': 'sunrise on the peaks, fog in the forest: piano arpeggios, cellos join'},
       {'id': 'glacier', 'start_bar': 2, 'bars': 3, 'intent': 'snow range and glacier: strings and the violin line rise'},
       {'id': 'lake', 'start_bar': 5, 'bars': 2, 'intent': 'fog, ridge and the frozen lake: the line settles'},
       {'id': 'end', 'start_bar': 7, 'bars': 1, 'intent': 'aurora on the last chord'}]
piano(s, 'piano', 'harmony', level=-21, room='hall', lowpass=12000)
for tid, name, role in [('vn1', 'Violins I', 'melody'), ('vn2', 'Violins II', 'harmony'), ('va', 'Violas', 'harmony'), ('vc', 'Cellos', 'bass')]:
    s.part(tid, name, role)
ARP = {'Dm': 'D3 A3 E4 F4 A4 F4 E4 A3', 'Bb': 'Bb2 F3 C4 D4 F4 D4 C4 F3', 'F': 'F2 C3 G3 A3 C4 A3 G3 C3', 'C': 'C3 G3 D4 E4 G4 E4 D4 G3'}
SYM = {'Dm': 'Dm9', 'Bb': 'Bbadd9', 'F': 'Fadd9', 'C': 'Cadd9'}
PROG = ['Dm', 'Bb', 'F', 'C', 'Dm', 'Bb', 'F']
dyn = ramp([(B(1), 50), (B(4), 64), (B(6), 62), (B(8), 50)])
for i, ch in enumerate(PROG):
    bar = i + 1; s.H(bar, 0, SYM[ch])
    for k, p in enumerate(ARP[ch].split()):
        s.N('piano', B(bar, k * 0.5), 0.5 if k else 1.0, p, dyn(B(bar, k * 0.5)) + (6 if k == 0 else 0))
s.H(8, 0, 'Dm9'); s.hold('piano', B(8), 4, 'D2 A2 F3 A3 E4', 54)
ROOT = {'Dm': 'D3', 'Bb': 'Bb2', 'F': 'F2', 'C': 'C3'}
for i, ch in enumerate(PROG[1:], start=2):
    s.N('vc', B(i), 4, ROOT[ch], 50 + (8 if 3 <= i <= 6 else 0))
s.N('vc', B(8), 4, 'D3', 52)
PAD = {'Dm': 'A3 F4', 'Bb': 'F3 D4', 'F': 'A3 F4', 'C': 'G3 E4'}
for i in range(3, 8):
    ch = PROG[i - 1]; a, b2 = PAD[ch].split()
    s.N('va', B(i), 4, a, 54); s.N('vn2', B(i), 4, b2, 52)
s.N('va', B(8), 4, 'A3', 50); s.N('vn2', B(8), 4, 'D4', 48)
s.line('vn1', 3, 'A4:2 C5:1 F5:1 E5:3 G5:1 F5:2 E5:1 D5:1 D5:3 C5:1 C5:2 A4:2 D5:4', ramp([(B(3), 56), (B(4), 68), (B(6), 62), (B(9), 50)]))
s.save(HERE, 'orchestral/neoclassical', 'Neoclassical for 30 s: eight wide winter shots, one per bar (peaks at sunrise, fog, glacier, a frozen lake), aurora on the last chord.', SEC,
       {'identity': 'a piano arpeggio on i-VI-III-VII, strings joining and leaving', 'high_point': {'section': 'glacier', 'means': 'the violin line over the full strings'},
        'sections': [{'section': 'peaks', 'leads': 'piano'}, {'section': 'glacier', 'leads': 'vn1', 'answers': ['piano'], 'dynamics': 'louder'},
                     {'section': 'lake', 'leads': 'vn1', 'dynamics': 'softer'}, {'section': 'end', 'leads': 'piano', 'dynamics': 'softer'}]},
       decisions=['vertical: the arpeggio\'s ninth passes against the violins\' pad in the background.', 'parallels: the violas double the cello roots at the fifth in a sustained pad, meant.', 'low_intervals: the arpeggio starts on the low root under the cellos, a piano texture.', 'Every cut is on a downbeat at 64 BPM (every 3.75 s); the piano\'s low root marks each one.',
                  'repetition: the arpeggio repeating its four chords is the style (minimalist neoclassical piano).'],
       overrides={'piano': {'spread': 2}}, association=ASSOC)
