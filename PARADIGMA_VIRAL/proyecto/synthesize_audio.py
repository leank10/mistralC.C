"""Sintetiza musica ambiental, efectos sonoros y mezcla final (44.1 kHz stereo)."""
import json
import os

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

BASE = os.path.join(os.path.dirname(__file__), "..")
AUDIO = os.path.join(BASE, "audio")
SR = 44100
rng = np.random.default_rng(42)

with open(os.path.join(BASE, "proyecto", "timeline.json")) as f:
    TL = json.load(f)
DUR = TL["total_duration"]
N = int(DUR * SR)
t = np.arange(N) / SR


def note(freq, start, dur, amp, harmonics=(1.0, 0.35, 0.18, 0.09), decay=None, detune=0.0012):
    """Nota con armónicos y leve detune stereo. Devuelve par L/R."""
    n0, n1 = int(start * SR), min(N, int((start + dur) * SR))
    if n1 <= n0:
        return None
    tt = np.arange(n1 - n0) / SR
    out = []
    for ch in range(2):
        d = 1.0 + (detune if ch == 0 else -detune)
        sig = np.zeros_like(tt)
        for h, a in enumerate(harmonics, 1):
            sig += a * np.sin(2 * np.pi * freq * h * d * tt + rng.uniform(0, 2 * np.pi))
        lfo = 0.82 + 0.18 * np.sin(2 * np.pi * rng.uniform(0.04, 0.11) * tt + rng.uniform(0, 6))
        env = np.ones_like(tt)
        atk = min(int(0.8 * SR), len(tt) // 3)
        if atk > 0:
            env[:atk] = np.linspace(0, 1, atk)
        if decay:
            env *= np.exp(-tt / decay)
        else:
            rel = min(int(1.2 * SR), len(tt) // 3)
            if rel > 0:
                env[-rel:] *= np.linspace(1, 0, rel)
        out.append(sig * lfo * env * amp)
    return n0, n1, out[0], out[1]


def add(track, res):
    if res is None:
        return
    n0, n1, l, r = res
    track[0, n0:n1] += l
    track[1, n0:n1] += r


# ---------- MUSICA ----------
music = np.zeros((2, N))

# Progresion ambiental Re menor: Dm(add9) - Bb - F - Dm
chords = [
    (0.0, 12.0, [73.42, 110.00, 174.61, 329.63]),
    (10.0, 12.5, [58.27, 87.31, 146.83, 261.63]),
    (21.5, 12.0, [87.31, 130.81, 220.00, 392.00]),
    (32.5, 12.0, [73.42, 110.00, 174.61, 329.63]),
    (43.0, 11.0, [58.27, 87.31, 146.83, 261.63]),
    (53.0, 10.0, [73.42, 110.00, 174.61, 329.63]),
    (62.0, 8.5, [87.31, 130.81, 220.00, 392.00]),
]
for start, dur, freqs in chords:
    for i, f in enumerate(freqs):
        add(music, note(f, start, dur, amp=0.055 if i < 2 else 0.032))
    add(music, note(freqs[0] / 2, start, dur, amp=0.05, harmonics=(1.0, 0.1)))

# Textura de ruido brownvery tenue
for ch in range(2):
    noise = np.cumsum(rng.standard_normal(N))
    noise -= np.linspace(noise[0], noise[-1], N)
    noise /= np.max(np.abs(noise)) + 1e-9
    sos = butter(2, 900, fs=SR, output="sos")
    music[ch] += sosfilt(sos, noise) * 0.016

# Campanas escasas pentatonicas de Re menor
bells_times = [2.5, 7.8, 13.2, 18.6, 24.4, 29.0, 34.5, 38.2, 41.0, 45.5, 49.0, 52.5, 57.5, 61.5, 64.5, 67.5]
bell_freqs = [587.33, 698.46, 783.99, 880.0, 1046.5]
for i, bt in enumerate(bells_times):
    f = bell_freqs[i % len(bell_freqs)]
    add(music, note(f, bt, 3.0, amp=0.05, harmonics=(1.0, 0.5, 0.25, 0.12), decay=0.9, detune=0.0004))

# Pulso grave muy suave cada 2 s
for bt in np.arange(0.2, DUR - 1, 2.0):
    add(music, note(55.0, bt, 0.55, amp=0.05, harmonics=(1.0,), decay=0.16, detune=0.0))

music /= np.max(np.abs(music)) + 1e-9
music *= 0.60

# ---------- EFECTOS ----------
sfx = np.zeros((2, N))

# Boom de apertura
n1 = int(1.6 * SR)
tt = np.arange(n1) / SR
f_sweep = 90 * np.exp(-tt / 0.55) + 36
phase = 2 * np.pi * np.cumsum(f_sweep) / SR
boom = np.sin(phase) * np.exp(-tt / 0.5) * 0.5
sfx[0, :n1] += boom
sfx[1, :n1] += boom

# Whooshes en transiciones de escena
for st in [s["start"] for s in TL["scenes"][1:]]:
    dur = 0.85
    n1 = int(dur * SR)
    tt = np.arange(n1) / SR
    noise = rng.standard_normal(n1)
    sos = butter(2, [250, 4200], btype="band", fs=SR, output="sos")
    noise = sosfilt(sos, noise)
    env = np.sin(np.pi * tt / dur) ** 2
    sweep_f = 180 + 1250 * (tt / dur) ** 2
    sweep = np.sin(2 * np.pi * np.cumsum(sweep_f) / SR) * 0.25
    sig = (noise * 0.5 + sweep) * env * 0.42
    n0 = int((st - 0.35) * SR)
    n0 = max(0, min(n0, N - n1))
    pan = np.linspace(0.25, 1.0, n1)
    sfx[0, n0:n0 + n1] += sig * pan
    sfx[1, n0:n0 + n1] += sig * (1.25 - pan)

# Destello de campanas en la tarjeta final
for i, f in enumerate([1174.66, 1396.91, 1760.0, 2349.32]):
    add(sfx, note(f, TL["final_card_start"] + 0.15 + i * 0.16, 2.6,
                  amp=0.10, harmonics=(1.0, 0.4, 0.2), decay=0.8, detune=0.0003))

sfx /= np.max(np.abs(sfx)) + 1e-9
sfx *= 0.55

# ---------- NARRACION ----------
narr = np.zeros((2, N))
for seg in TL["segments"]:
    sr, data = wavfile.read(os.path.join(AUDIO, f"narr_{seg['name']}.wav"))
    data = data.astype(np.float64) / 32768.0
    n0 = int(seg["start"] * SR)
    n1 = min(N, n0 + len(data))
    narr[0, n0:n1] += data[:n1 - n0]
    narr[1, n0:n1] += data[:n1 - n0]
narr /= np.max(np.abs(narr)) + 1e-9
narr *= 0.89

# Ducking: musica baja cuando hay voz
env = np.abs(narr[0])
win = int(0.05 * SR)
kernel = np.ones(win) / win
env = np.convolve(env, kernel, mode="same")
active = np.clip(env / 0.02, 0, 1)
duck = 1.0 - 0.62 * active
# Suavizado del ducking
duck = np.convolve(duck, np.ones(int(0.15 * SR)) / int(0.15 * SR), mode="same")

mix = narr + music * duck + sfx
if np.max(np.abs(mix)) > 0.95:
    mix = np.tanh(mix * 1.4) * 0.82
mix *= 0.89 / (np.max(np.abs(mix)) + 1e-9)


def save(name, arr):
    wavfile.write(os.path.join(AUDIO, name), SR, (arr.T * 32767).astype(np.int16))
    print(name, "guardado")


save("musica_ambiental.wav", music)
save("efectos_sonidos.wav", sfx)
save("narracion_completa.wav", narr)
save("mezcla_final.wav", mix)
print(f"Mezcla final: {DUR:.2f}s, pico {np.max(np.abs(mix)):.3f}")
