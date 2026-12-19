"""Synthesize an original lofi hip-hop backing track (no samples, so no licence issues).

Usage: python make_lofi.py OUT.wav SECONDS
"""
import sys
import numpy as np
from scipy.signal import butter, sosfilt
from scipy.io import wavfile

SR = 44100
BPM = 76
BEAT = 60 / BPM
BAR = 4 * BEAT
rng = np.random.default_rng(7)

out_path = sys.argv[1]
total = float(sys.argv[2])
N = int(total * SR) + SR


def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)


def lp(x, f, order=2):
    return sosfilt(butter(order, f, "low", fs=SR, output="sos"), x)


def hp(x, f, order=2):
    return sosfilt(butter(order, f, "high", fs=SR, output="sos"), x)


def bp(x, lo, hi, order=2):
    return sosfilt(butter(order, [lo, hi], "band", fs=SR, output="sos"), x)


def add(buf, sig, t):
    i = int(t * SR)
    if i >= len(buf):
        return
    j = min(len(buf), i + len(sig))
    buf[i:j] += sig[: j - i]


# ---------- instruments ----------
def epiano(note, dur, vel=0.5):
    """Soft Rhodes-like tone: a few decaying harmonics, a bell partial and tremolo."""
    n = int((dur + 1.5) * SR)
    t = np.arange(n) / SR
    f = midi(note) * (1 + rng.normal(0, 0.0015))
    sig = (
        np.sin(2 * np.pi * f * t) * np.exp(-t * 1.2)
        + 0.35 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t * 2.5)
        + 0.12 * np.sin(2 * np.pi * 3 * f * t) * np.exp(-t * 4)
        + 0.06 * np.sin(2 * np.pi * 7.1 * f * t) * np.exp(-t * 12)  # bell "tine"
    )
    attack = np.minimum(1, t / 0.008)
    release = np.where(t > dur, np.exp(-(t - dur) * 6), 1.0)
    trem = 1 + 0.12 * np.sin(2 * np.pi * 4.2 * t)
    return vel * sig * attack * release * trem


def bass(note, dur, vel=0.6):
    n = int((dur + 0.3) * SR)
    t = np.arange(n) / SR
    f = midi(note)
    sig = np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * 2 * f * t)
    env = np.minimum(1, t / 0.01) * np.exp(-t * 1.3)
    env *= np.where(t > dur, np.exp(-(t - dur) * 25), 1.0)
    return vel * np.tanh(1.5 * sig) * env


def kick(vel=1.0):
    t = np.arange(int(0.45 * SR)) / SR
    f = 45 + 75 * np.exp(-t * 30)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return vel * np.sin(ph) * np.exp(-t * 9)


def snare(vel=0.6):
    t = np.arange(int(0.35 * SR)) / SR
    noise = bp(rng.normal(0, 1, len(t)), 900, 6000) * np.exp(-t * 16)
    tone = np.sin(2 * np.pi * 185 * t) * np.exp(-t * 25)
    return vel * (0.55 * noise + 0.5 * tone)


def hat(vel=0.25, open_=False):
    t = np.arange(int((0.25 if open_ else 0.06) * SR)) / SR
    return vel * hp(rng.normal(0, 1, len(t)), 7000) * np.exp(-t * (14 if open_ else 70))


# ---------- song ----------
# ii-V-I-vi in C, jazzy voicings (MIDI numbers)
CHORDS = [
    (50, [57, 60, 64, 65, 69]),  # Dm9   (bass D)
    (43, [53, 57, 59, 64, 67]),  # G13
    (48, [55, 59, 62, 64, 71]),  # Cmaj9
    (45, [55, 60, 64, 67, 71]),  # Am9
]
PENTA = [72, 74, 76, 79, 81, 84]  # C major pentatonic for a sparse melody

keys = np.zeros(N)
bassline = np.zeros(N)
drums = np.zeros(N)
lead = np.zeros(N)

n_bars = int(np.ceil(total / BAR))
swing = 0.06 * BEAT
for b in range(n_bars):
    t0 = b * BAR
    root, voicing = CHORDS[b % 4]
    intro = b < 2
    outro = b >= n_bars - 2

    # keys: chord on 1 (slight strum) and a soft push on the "and" of 2
    for k, note in enumerate(voicing):
        add(keys, epiano(note, BEAT * 2.4, 0.16), t0 + k * 0.012 + rng.normal(0, 0.004))
        if b % 2 == 1:
            add(keys, epiano(note, BEAT * 1.2, 0.09), t0 + 2.5 * BEAT + k * 0.01)

    if intro or outro:
        continue

    # bass: root on 1, fifth-ish pickup on the "and" of 3
    add(bassline, bass(root - 12 + 12, BEAT * 1.6, 0.55), t0)
    add(bassline, bass(root + 7, BEAT * 0.8, 0.35), t0 + 2.5 * BEAT + swing)

    # drums: boom-bap with swung hats
    add(drums, kick(0.95), t0)
    add(drums, kick(0.7), t0 + 2.5 * BEAT + swing)
    if b % 4 == 3:
        add(drums, kick(0.55), t0 + 3.5 * BEAT + swing)
    add(drums, snare(0.5), t0 + BEAT + 0.012)
    add(drums, snare(0.5), t0 + 3 * BEAT + 0.012)
    for e in range(8):
        tt = t0 + e * BEAT / 2 + (swing if e % 2 else 0)
        add(drums, hat(0.12 + 0.06 * (e % 2 == 0) + rng.uniform(0, 0.03), open_=(e == 7 and b % 4 == 1)), tt)

    # sparse melody in the second half of every 8 bars
    if (b // 4) % 2 == 1:
        for s in range(3):
            if rng.random() < 0.6:
                note = rng.choice(PENTA)
                add(lead, epiano(int(note), BEAT * 0.9, 0.11), t0 + s * 1.5 * BEAT + rng.choice([0, swing]))

# vinyl crackle and hiss
crackle = np.zeros(N)
pops = rng.random(N) < 0.00035
crackle[pops] = rng.normal(0, 0.5, pops.sum())
crackle = bp(crackle, 1500, 8000) * 0.6
hiss = lp(hp(rng.normal(0, 0.006, N), 2000), 9000)

mix = 0.9 * lp(keys, 3800) + 0.8 * lead + lp(bassline, 400) * 0.9 + lp(drums, 7000) * 0.75 + crackle + hiss
mix = lp(mix, 6500)  # dusty top end
mix = np.tanh(1.4 * mix) / np.tanh(1.4)  # gentle tape saturation

# fades + normalize
mix = mix[: int(total * SR)]
t = np.arange(len(mix)) / SR
mix *= np.minimum(1, t / 2.0) * np.minimum(1, (total - t) / 4.0)
mix = mix / np.max(np.abs(mix)) * 0.8

# small stereo width: delay one side by 12 ms
d = int(0.012 * SR)
right = np.concatenate([np.zeros(d), mix[:-d]])
stereo = np.stack([mix, 0.85 * right + 0.15 * mix], axis=1)
wavfile.write(out_path, SR, (stereo * 32767).astype(np.int16))
print("wrote", out_path, len(mix) / SR, "s")
