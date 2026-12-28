"""Audio del promo de 10 s: musica electronica rapida 140 BPM + SFX, sin voz."""
import os

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, lfilter

BASE = os.path.join(os.path.dirname(__file__), "..")
AUDIO = os.path.join(BASE, "audio")
SR = 44100
DUR = 10.0
N = int(SR * DUR)
BPM = 140
BEAT = 60.0 / BPM
rng = np.random.default_rng(21)


def lowpass(x, fc, order=2):
    b, a = butter(order, fc / (SR / 2), btype="low")
    return lfilter(b, a, x)


def highpass(x, fc, order=2):
    b, a = butter(order, fc / (SR / 2), btype="high")
    return lfilter(b, a, x)


def bandpass(x, f1, f2, order=2):
    b, a = butter(order, [f1 / (SR / 2), f2 / (SR / 2)], btype="band")
    return lfilter(b, a, x)


def add(track, sig, t0, gain=1.0):
    i0 = int(t0 * SR)
    if i0 >= N:
        return
    n = min(len(sig), N - i0)
    track[i0:i0 + n] += sig[:n] * gain


def kick():
    t = np.arange(int(0.25 * SR)) / SR
    f = 45 + 90 * np.exp(-t * 30)
    phase = np.cumsum(2 * np.pi * f / SR)
    return np.sin(phase) * np.exp(-t * 16)


def hat():
    n = int(0.05 * SR)
    x = rng.standard_normal(n) * np.exp(-np.arange(n) / SR * 100)
    return highpass(x, 8000) * 0.5


def clap():
    n = int(0.14 * SR)
    x = rng.standard_normal(n) * np.exp(-np.arange(n) / SR * 28)
    return bandpass(x, 1400, 7000) * 0.6


def bass_note(freq, dur):
    t = np.arange(int(dur * SR)) / SR
    saw = 2 * ((t * freq) % 1.0) - 1
    env = np.minimum(1, t * 80) * np.exp(-t * 4)
    return lowpass(saw, 600) * env


def arp_note(freq, dur=0.1):
    t = np.arange(int(dur * SR)) / SR
    sq = np.sign(np.sin(2 * np.pi * freq * t))
    return lowpass(sq, 5000) * np.exp(-t * 26)


def pad_chord(freqs, dur):
    t = np.arange(int(dur * SR)) / SR
    x = np.zeros_like(t)
    for f in freqs:
        x += np.sin(2 * np.pi * f * t)
    env = np.minimum(1, t * 3) * np.minimum(1, (dur - t) * 3)
    return lowpass(x, 2200) * env / len(freqs)


def key_click():
    n = int(0.035 * SR)
    x = rng.standard_normal(n) * np.exp(-np.arange(n) / SR * 160)
    return bandpass(x, 2000, 9000)


def error_buzz(dur=0.45):
    t = np.arange(int(dur * SR)) / SR
    saw = 2 * ((t * 110) % 1.0) - 1
    sq = np.sign(np.sin(2 * np.pi * 55 * t))
    env = np.minimum(1, t * 40) * np.minimum(1, (dur - t) * 20)
    return lowpass(saw * 0.6 + sq * 0.4, 1200) * env


def glitch(dur=0.25):
    n = int(dur * SR)
    x = rng.standard_normal(n)
    gate = (np.arange(n) // 400) % 2
    return bandpass(x * gate, 800, 12000) * 0.7


def tick(freq=1800):
    t = np.arange(int(0.05 * SR)) / SR
    return np.sin(2 * np.pi * freq * t) * np.exp(-t * 90)


def shatter(dur=0.7):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = rng.standard_normal(n)
    out = np.zeros(n)
    seg = 1024
    for i in range(0, n, seg):
        u = i / n
        fc = 9000 - 6000 * u
        chunk = x[i:i + seg]
        if len(chunk) < 32:
            break
        out[i:i + len(chunk)] = highpass(chunk, fc * 0.5)
    return out * np.exp(-t * 6)


def whoosh(dur=0.45):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = rng.standard_normal(n)
    out = np.zeros(n)
    seg = 1024
    for i in range(0, n, seg):
        u = i / n
        fc = 500 + 6000 * u
        chunk = x[i:i + seg]
        if len(chunk) < 32:
            break
        out[i:i + len(chunk)] = bandpass(chunk, fc * 0.6, min(fc * 1.5, 20000))
    return out * np.sin(np.pi * t / dur) ** 2


def ding(freq=1568, dur=0.5):
    t = np.arange(int(dur * SR)) / SR
    return (np.sin(2 * np.pi * freq * t) + 0.4 * np.sin(2 * np.pi * freq * 2 * t)) * np.exp(-t * 7)


def pop(freq=700, dur=0.12):
    t = np.arange(int(dur * SR)) / SR
    f = freq * (1 + 0.5 * np.exp(-t * 40))
    phase = np.cumsum(2 * np.pi * f / SR)
    return np.sin(phase) * np.exp(-t * 35)


def impact():
    t = np.arange(int(0.5 * SR)) / SR
    f = 40 + 70 * np.exp(-t * 14)
    phase = np.cumsum(2 * np.pi * f / SR)
    return np.sin(phase) * np.exp(-t * 8) + lowpass(rng.standard_normal(len(t)), 800) * np.exp(-t * 12) * 0.4


def main():
    music = np.zeros(N)
    sfx = np.zeros(N)

    # Musica: C - F - G - Am, corcheas de bajo y arpegio
    chords = [
        ([130.81, 164.81, 196.00], 65.41),
        ([174.61, 220.00, 261.63], 87.31),
        ([196.00, 246.94, 293.66], 98.00),
        ([110.00, 130.81, 164.81], 55.00),
    ]
    bar = BEAT * 4
    for b in range(int(np.ceil(DUR / bar))):
        t0 = b * bar
        notes, root = chords[b % 4]
        add(music, pad_chord(notes, bar), t0, 0.14)
        for k in range(8):
            add(music, bass_note(root * (2 if k % 4 == 3 else 1), BEAT / 2 * 0.9),
                t0 + k * BEAT / 2, 0.26)
        arp_notes = [notes[0] * 4, notes[1] * 4, notes[2] * 4, notes[1] * 4]
        for k in range(16):
            add(music, arp_note(arp_notes[k % 4]), t0 + k * BEAT / 4, 0.09)
    for b in range(int(DUR / BEAT) + 1):
        t0 = b * BEAT
        add(music, kick(), t0, 0.5)
        add(music, hat(), t0 + BEAT / 2, 0.14)
        if b % 4 in (1, 3):
            add(music, clap(), t0, 0.18)

    # SFX escena 1: tecleado frenetico + buzz de error + impacto del cartel
    t = 0.05
    while t < 1.0:
        add(sfx, key_click(), t, 0.5)
        t += rng.uniform(0.05, 0.11)
    add(sfx, error_buzz(), 1.0, 0.55)
    add(sfx, impact(), 1.05, 0.6)

    # Escena 2: whoosh de transicion + tic tac del reloj
    add(sfx, whoosh(), 1.75, 0.5)
    for k in range(4):
        add(sfx, tick(1800 if k % 2 == 0 else 1400), 2.2 + k * 0.45, 0.4)

    # Escena 3: glitch + rompecristales + ding verde + whoosh
    add(sfx, glitch(), 3.85, 0.5)
    add(sfx, shatter(), 4.0, 0.6)
    add(sfx, ding(1568), 4.15, 0.5)
    add(sfx, whoosh(), 4.3, 0.35)
    t = 4.6
    while t < 5.9:
        add(sfx, key_click(), t, 0.25)
        t += 0.12

    # Escena 4: pops por cada bloque + dings de check
    for k, tt in enumerate([6.1, 6.35, 6.6, 6.85, 7.1, 7.35]):
        add(sfx, pop(600 + k * 90), tt, 0.45)
    add(sfx, ding(1318), 7.5, 0.4)
    add(sfx, ding(1568), 7.7, 0.4)

    # Escena 5: pop del boton + chispas + ding final
    add(sfx, whoosh(), 7.8, 0.4)
    add(sfx, pop(500), 8.05, 0.6)
    for tt in [8.3, 8.55, 8.8, 9.05, 9.3]:
        add(sfx, ding(2093, 0.25), tt, 0.18)
    add(sfx, ding(1568, 0.8), 9.4, 0.5)

    mix = music * 0.85 + sfx * 0.95
    peak = np.max(np.abs(mix))
    if peak > 0:
        mix = mix / peak * 0.89
    for name, arr in [("musica.wav", music), ("efectos.wav", sfx), ("mezcla_final.wav", mix)]:
        a = np.stack([arr, arr], axis=1)
        wavfile.write(os.path.join(AUDIO, name), SR, (np.clip(a, -1, 1) * 32767).astype(np.int16))
    print(f"Mezcla final: {DUR:.2f}s, pico {np.max(np.abs(mix)):.3f}")


main()
