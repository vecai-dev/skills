"""Part declarations for the band and synth genres (on top of score.Score)."""


def piano(s, tid='piano', role='harmony', level=-23, pan=-0.1, lowpass=9000, swing=None, room='room'):
    s.raw(tid, 'Piano', role, rng=('A0', 'C8'), sf='vcsl', patch={'bank': 0, 'program': 0}, gm=0,
          mix={'level_dbfs': level, 'level_mode': 'active_rms', 'pan': pan, 'space': room, 'highpass': 30, 'lowpass': lowpass,
               'reverb_db': -16}, perf={'swing': swing} if swing else None)


def drums(s, tid='drums', level=-21, swing=None, reverb=-24, lowpass=14000):
    s.raw(tid, 'Drum kit', 'drums', rng=(35, 59), sf='rusty', patch={'bank': 0, 'program': 0}, drums=True,
          mix={'level_dbfs': level, 'level_mode': 'active_rms', 'pan': 0.0, 'highpass': 35, 'lowpass': lowpass, 'reverb_db': reverb},
          perf={'swing': swing} if swing else None)


def bass(s, tid='bass', bank='bass_finger', level=-20, swing=None, lowpass=3000):
    s.raw(tid, 'Electric bass', 'bass', rng=('C1', 'G3'), sf=bank, patch={'bank': 0, 'program': 0}, gm=33 if bank == 'bass_finger' else 34,
          mix={'level_dbfs': level, 'level_mode': 'active_rms', 'pan': 0.0, 'highpass': 28, 'lowpass': lowpass},
          perf={'swing': swing} if swing else None)


def guitar(s, tid, name, bank, role='rhythm', level=-22, pan=0.0, program=0, gm=27, swing=None, reverb=-22, lo='E2', hi='D6'):
    s.raw(tid, name, role, rng=(lo, hi), sf=bank, patch={'bank': 0, 'program': program}, gm=gm,
          mix={'level_dbfs': level, 'level_mode': 'active_rms', 'pan': pan, 'highpass': 40, 'reverb_db': reverb},
          perf={'swing': swing} if swing else None)


def synth(s, tid, name, role, preset, rng=('C1', 'C7'), level=-22, pan=0.0, **mix):
    m = {'level_dbfs': level, 'level_mode': 'active_rms', 'pan': pan}
    m.update(mix)
    s.raw(tid, name, role, engine='synth', rng=rng, mix=m, extra={'synth': {'preset': preset}})


def machine(s, tid='drums', style='808', level=-20, gated_ms=None, **mix):
    kit = {'style': style}
    if gated_ms:
        kit['gated_ms'] = gated_ms
    m = {'level_dbfs': level, 'level_mode': 'active_rms', 'pan': 0.0, 'highpass': 25}
    m.update(mix)
    s.raw(tid, 'Drum machine', 'drums', engine='drum_synth', rng=(35, 81), drums=True, mix=m, extra={'kit': kit})


def chords(s, tid, plan, onsets, vel, length=None, accent=None):
    """plan: list of (bar, beat, beats, 'C3 E3 G3'); onsets: beats within each chord span where it is struck."""
    for bar, beat, beats, voicing in plan:
        start = s.B(bar, beat)
        for k, o in enumerate(onsets):
            if o >= beats - 1e-6:
                continue
            nxt = [x for x in onsets if x > o and x < beats]
            d = length or ((nxt[0] if nxt else beats) - o)
            v = vel(start + o) if callable(vel) else vel
            if accent and k in accent:
                v += accent[k]
            s.hold(tid, start + o, d, voicing, v)
