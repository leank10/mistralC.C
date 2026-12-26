"""Musica electronica futurista (124 BPM), SFX digitales y mezcla con ducking bajo la voz. 30 s."""
import json
import os
import subprocess

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, lfilter

BASE = os.path.join(os.path.dirname(__file__), "..")
AUDIO = os.path.join(BASE, "audio")
FFMPEG = subprocess.check_output(
    ["python3", "-c", "import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())"]
).decode().strip()

SR = 44100
DUR = 45.0
N = int(SR * DUR)
BPM = 128
BEAT = 60.0 / BPM
rng = np.random.default_rng(11)

SCENE_START = {"01_gancho": 0.3, "02_toby": 6.3, "03_michi": 13.3,
               "04_nube": 20.3, "05_revelacion": 27.3, "06_cta": 35.3}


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
    t = np.arange(int(0.28 * SR)) / SR
    f = 45 + 90 * np.exp(-t * 30)
    phase = np.cumsum(2 * np.pi * f / SR)
    return np.sin(phase) * np.exp(-t * 14)


def hat():
    n = int(0.06 * SR)
    x = rng.standard_normal(n) * np.exp(-np.arange(n) / SR * 90)
    return highpass(x, 7000) * 0.5


def clap():
    n = int(0.16 * SR)
    x = rng.standard_normal(n) * np.exp(-np.arange(n) / SR * 25)
    return bandpass(x, 1200, 6500) * 0.6


def bass_note(freq, dur):
    t = np.arange(int(dur * SR)) / SR
    saw = 2 * ((t * freq) % 1.0) - 1
    env = np.minimum(1, t * 60) * np.exp(-t * 3)
    return lowpass(saw, 500) * env


def arp_note(freq, dur=0.12):
    t = np.arange(int(dur * SR)) / SR
    sq = np.sign(np.sin(2 * np.pi * freq * t))
    env = np.exp(-t * 22)
    return lowpass(sq, 4000) * env


def pad_chord(freqs, dur):
    t = np.arange(int(dur * SR)) / SR
    x = np.zeros_like(t)
    for f in freqs:
        x += np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * f * 2 * t)
    env = np.minimum(1, t * 2) * np.minimum(1, (dur - t) * 2)
    return lowpass(x, 1800) * env / len(freqs)


def whoosh(dur=0.7):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = rng.standard_normal(n)
    # barrido de banda ascendente
    out = np.zeros(n)
    seg = 2048
    for i in range(0, n, seg):
        u = i / n
        fc = 400 + 5000 * u
        chunk = x[i:i + seg]
        if len(chunk) < 32:
            break
        out[i:i + len(chunk)] = bandpass(chunk, fc * 0.6, min(fc * 1.6, 20000))
    env = np.sin(np.pi * t / dur) ** 2
    return out * env


def riser(dur=1.6):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = rng.standard_normal(n)
    out = np.zeros(n)
    seg = 2048
    for i in range(0, n, seg):
        u = i / n
        fc = 300 + 6000 * u * u
        chunk = x[i:i + seg]
        if len(chunk) < 32:
            break
        out[i:i + len(chunk)] = bandpass(chunk, fc * 0.7, min(fc * 1.4, 20000))
    return out * (t / dur) ** 2


def impact():
    t = np.arange(int(0.9 * SR)) / SR
    f = 40 + 60 * np.exp(-t * 12)
    phase = np.cumsum(2 * np.pi * f / SR)
    boom = np.sin(phase) * np.exp(-t * 5)
    noise = lowpass(rng.standard_normal(len(t)), 900) * np.exp(-t * 9) * 0.4
    return boom + noise


def blip(freq=1200, dur=0.09):
    t = np.arange(int(dur * SR)) / SR
    return np.sin(2 * np.pi * freq * t) * np.exp(-t * 30)


def main():
    music = np.zeros(N)
    sfx = np.zeros(N)

    # Acordes: Am - F - C - G (4 tiempos cada uno)
    chords = [
        ([130.81, 164.81, 196.00], 65.41),   # C
        ([174.61, 220.00, 261.63], 87.31),   # F
        ([196.00, 246.94, 293.66], 98.00),   # G
        ([130.81, 164.81, 196.00], 65.41),   # C
    ]
    bar = BEAT * 4
    n_bars = int(np.ceil(DUR / bar))
    for b in range(n_bars):
        t0 = b * bar
        notes, root = chords[b % 4]
        add(music, pad_chord(notes, bar), t0, 0.16)
        # Bajo en corcheas
        for k in range(8):
            f = root * (2 if k % 4 == 3 else 1)
            add(music, bass_note(f, BEAT / 2 * 0.9), t0 + k * BEAT / 2, 0.30)
        # Arpegio en semicorcheas
        arp_notes = [notes[0] * 4, notes[1] * 4, notes[2] * 4, notes[1] * 4]
        for k in range(16):
            f = arp_notes[k % 4]
            add(music, arp_note(f), t0 + k * BEAT / 4, 0.10)

    # Bateria
    n_beats = int(DUR / BEAT) + 1
    for b in range(n_beats):
        t0 = b * BEAT
        add(music, kick(), t0, 0.55)
        add(music, hat(), t0 + BEAT / 2, 0.16)
        if b % 4 in (1, 3):
            add(music, clap(), t0, 0.22)

    # SFX de transicion e impacto
    for tt in [6.0, 13.0, 20.0, 27.0, 35.0]:
        add(sfx, whoosh(), tt - 0.35, 0.5)
        add(sfx, impact(), tt, 0.5)
    add(sfx, riser(), 4.4, 0.30)
    add(sfx, riser(), 33.4, 0.30)
    add(sfx, impact(), 44.2, 0.5)
    for tt in [1.5, 7.0, 14.0, 21.0, 28.0, 36.0, 40.0]:
        add(sfx, blip(1400 if tt % 2 else 1000), tt, 0.18)

    # Narracion
    with open(os.path.join(AUDIO, "narration_segments.json")) as f:
        segments = json.load(f)
    narration = np.zeros(N)
    for seg in segments:
        wav_path = seg["mp3"].replace(".mp3", ".wav")
        subprocess.run([FFMPEG, "-y", "-i", seg["mp3"], "-ar", str(SR), "-ac", "1", wav_path],
                       check=True, capture_output=True)
        sr, data = wavfile.read(wav_path)
        data = data.astype(np.float32) / 32768.0
        add(narration, data, SCENE_START[seg["name"]], 1.0)

    # Ducking: bajamos musica y sfx cuando hay voz
    env = np.abs(narration)
    win = int(0.05 * SR)
    kernel = np.ones(win) / win
    env = np.convolve(env, kernel, mode="same")
    duck = 1.0 - 0.65 * np.clip(env * 8, 0, 1)
    music *= duck
    sfx *= duck

    mix = music * 0.9 + sfx * 0.9 + narration * 1.15
    peak = np.max(np.abs(mix))
    if peak > 0:
        mix = mix / peak * 0.89

    stereo = np.stack([mix, mix], axis=1)
    for name, arr in [("musica_ambiental.wav", music), ("efectos_sonidos.wav", sfx),
                      ("narracion_completa.wav", narration), ("mezcla_final.wav", mix)]:
        a = arr if arr.ndim == 2 else np.stack([arr, arr], axis=1)
        wavfile.write(os.path.join(AUDIO, name), SR, (np.clip(a, -1, 1) * 32767).astype(np.int16))
    print(f"Mezcla final: {DUR:.2f}s, pico {np.max(np.abs(mix)):.3f}")


main()
