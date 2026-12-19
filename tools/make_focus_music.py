"""Synthesize the Focus timer's sounds (original, no samples, so no licence issues).

    focus_ambient.m4a  a calm, seamless 96-second loop: warm pad chords, a few
                       soft bell-piano notes and a little "air" noise. Plays
                       quietly while a focus session runs.
    focus_chime.m4a    a gentle two-note chime when a session finishes.

Run:  python tools/make_focus_music.py   (needs numpy, scipy and ffmpeg)
Writes to src/life_up/assets/audio/.
"""

import subprocess
import tempfile
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

SR = 44100
rng = np.random.default_rng(19)
OUT = Path(__file__).resolve().parents[1] / "src" / "life_up" / "assets" / "audio"

LOOP = 96.0  # seconds; 8 chords x 12 s
CHORD_LEN = 12.0
# Slow, warm progression (MIDI notes): Fmaj9, Am7, Dm9, Cadd9 ... twice, voiced low and open.
CHORDS = [
    [41, 53, 57, 60, 64, 67],
    [45, 52, 55, 60, 64],
    [38, 50, 57, 60, 64, 65],
    [36, 48, 55, 62, 64],
    [41, 53, 57, 60, 64, 69],
    [45, 52, 57, 60, 67],
    [43, 50, 55, 59, 62, 67],
    [36, 48, 55, 60, 64, 67],
]
PENTA = [60, 62, 64, 67, 69, 72, 74, 76, 79]  # C major pentatonic, never clashes


def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)


def lp(x, f):
    return sosfilt(butter(2, f, "low", fs=SR, output="sos"), x)


def place(buf, sig, t):
    """Add `sig` into the looping buffer at time t, wrapping past the end (seamless loop)."""
    i = int(t * SR) % len(buf)
    end = i + len(sig)
    if end <= len(buf):
        buf[i:end] += sig
    else:
        cut = len(buf) - i
        buf[i:] += sig[:cut]
        rest = sig[cut:]
        while len(rest):
            take = min(len(rest), len(buf))
            buf[:take] += rest[:take]
            rest = rest[take:]


def pad(note, dur):
    """Soft detuned saw-ish pad: a few sines per voice, slow swell in and out."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = midi(note)
    sig = np.zeros(n)
    for detune in (-0.12, 0.0, 0.11):
        ff = f * 2 ** (detune / 12)
        ph = rng.uniform(0, 2 * np.pi)
        sig += np.sin(2 * np.pi * ff * t + ph) + 0.25 * np.sin(4 * np.pi * ff * t + ph)
    env = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 1.5  # long swell
    return sig * env / 3


def bell(note, vel):
    dur = 5.0
    t = np.arange(int(dur * SR)) / SR
    f = midi(note)
    sig = (
        np.sin(2 * np.pi * f * t) * np.exp(-t * 0.9)
        + 0.3 * np.sin(2 * np.pi * 2.01 * f * t) * np.exp(-t * 1.8)
        + 0.08 * np.sin(2 * np.pi * 4.2 * f * t) * np.exp(-t * 5)
    )
    return vel * sig * np.minimum(1, t / 0.012)


def echo(x, delay, fb, mix):
    """Cheap wrap-around feedback delay so the tail of the loop flows into its start."""
    d = int(delay * SR)
    y = x.copy()
    for k in range(1, 6):
        y += mix * (fb ** (k - 1)) * np.roll(x, d * k)
    return y


def ambient() -> np.ndarray:
    n = int(LOOP * SR)
    pads = np.zeros(n)
    for i, chord in enumerate(CHORDS):
        start = i * CHORD_LEN - 3  # overlap so chords melt into each other
        for note in chord:
            vel = 0.9 if note < 48 else 0.55
            place(pads, vel * pad(note, CHORD_LEN + 6), start)
    pads = lp(np.concatenate([pads[-SR:], pads]), 1400)[SR:]  # filter with wrap-around warm-up

    bells = np.zeros(n)
    t = 2.0
    while t < LOOP:
        place(bells, bell(int(rng.choice(PENTA)), rng.uniform(0.18, 0.32)), t)
        t += rng.choice([3.0, 4.5, 6.0, 7.5])
    bells = echo(lp(bells, 3500), 0.62, 0.55, 0.45)

    air = lp(rng.normal(0, 1, n), 900) * 0.05
    air *= 0.7 + 0.3 * np.sin(2 * np.pi * np.arange(n) / SR / 12)

    mix = 0.55 * pads + 0.5 * bells + air
    return mix / np.max(np.abs(mix)) * 0.6


def chime() -> np.ndarray:
    out = np.zeros(int(3.5 * SR))
    for note, at in ((76, 0.0), (83, 0.28)):
        s = bell(note, 0.6)[: len(out) - int(at * SR)]
        out[int(at * SR) : int(at * SR) + len(s)] += s
    out = echo(np.concatenate([out, np.zeros(SR)]), 0.25, 0.4, 0.3)
    fade = np.ones(len(out))
    fade[-SR:] = np.linspace(1, 0, SR)
    out *= fade
    return out / np.max(np.abs(out)) * 0.7


def save_m4a(x: np.ndarray, name: str, kbps: int) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    stereo = np.stack([x, np.roll(x, int(0.011 * SR))], axis=1)  # tiny offset = wider sound
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "x.wav"
        wavfile.write(wav, SR, (stereo * 32767).astype(np.int16))
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-loglevel",
                "error",
                "-i",
                str(wav),
                "-c:a",
                "aac",
                "-b:a",
                f"{kbps}k",
                str(OUT / name),
            ],
            check=True,
        )
    print("wrote", OUT / name)


if __name__ == "__main__":
    save_m4a(ambient(), "focus_ambient.m4a", 96)
    save_m4a(chime(), "focus_chime.m4a", 96)
