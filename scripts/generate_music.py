"""Writes the game's background music loops into assets/audio/music/.

The tracks are synthesised from scratch by this script, so they are original to the project and
carry no third-party licence. Each is rendered as one seamless loop: notes and the reverb tail
wrap around the end, so the loop point cannot be heard.

Needs numpy (not a runtime dependency of the game) and ffmpeg with libvorbis on the PATH:

    pip install numpy
    python scripts/generate_music.py

Output: station.ogg (docked and menus), flight.ogg (flying), danger.ogg (a hostile is close).
"""

import os
import subprocess
import sys
import tempfile
import wave

import numpy as np

RATE = 44100
OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       "assets", "audio", "music")


def hz(midi):
    return 440.0 * 2.0 ** ((midi - 69) / 12.0)


class Loop:
    """A stereo buffer of a fixed length. Anything written past the end wraps to the start."""

    def __init__(self, seconds):
        self.n = int(round(seconds * RATE))
        self.buf = np.zeros((self.n, 2))

    def add(self, start, signal, pan=0.0, gain=1.0):
        """Mix a mono signal in at `start` seconds; pan runs from -1 (left) to 1 (right)."""
        left = gain * np.cos((pan + 1) * np.pi / 4)
        right = gain * np.sin((pan + 1) * np.pi / 4)
        i = int(round(start * RATE)) % self.n
        length = len(signal)
        while length > 0:
            take = min(length, self.n - i)
            self.buf[i:i + take, 0] += signal[:take] * left
            self.buf[i:i + take, 1] += signal[:take] * right
            signal = signal[take:]
            length -= take
            i = 0


def tone(freq, seconds, harmonics, attack, release, detune=0.0, vibrato=0.0, phase=0.0):
    """One note: a stack of harmonics with a soft attack and release."""
    n = int(seconds * RATE)
    t = np.arange(n) / RATE
    f = freq * (1.0 + detune)
    if vibrato:
        f = f * (1.0 + vibrato * np.sin(2 * np.pi * 5.2 * t) * np.minimum(1.0, t / 0.6))
        phase_arg = 2 * np.pi * np.cumsum(f) / RATE + phase
    else:
        phase_arg = 2 * np.pi * f * t + phase
    out = np.zeros(n)
    for k, weight in enumerate(harmonics, start=1):
        if weight:
            out += weight * np.sin(k * phase_arg)
    env = np.ones(n)
    a = max(1, int(attack * RATE))
    r = max(1, int(release * RATE))
    env[:a] = np.linspace(0, 1, a)
    env[-r:] *= np.linspace(1, 0, r)
    return out * env


def pluck(freq, seconds, bright=0.5):
    """A short plucked note: bright at the start, then it rounds off as it decays."""
    n = int(seconds * RATE)
    t = np.arange(n) / RATE
    out = np.sin(2 * np.pi * freq * t) * np.exp(-t * 5.0)
    out += bright * 0.5 * np.sin(2 * np.pi * 2 * freq * t) * np.exp(-t * 9.0)
    out += bright * 0.25 * np.sin(2 * np.pi * 3 * freq * t) * np.exp(-t * 14.0)
    out[:40] *= np.linspace(0, 1, 40)
    return out


def bell(freq, seconds):
    """A soft bell with inharmonic partials and a long decay."""
    n = int(seconds * RATE)
    t = np.arange(n) / RATE
    out = np.zeros(n)
    for ratio, amp, decay in ((1.0, 1.0, 1.6), (2.76, 0.35, 2.4), (5.4, 0.12, 3.5), (1.5, 0.25, 2.0)):
        out += amp * np.sin(2 * np.pi * freq * ratio * t) * np.exp(-t * decay)
    out[:60] *= np.linspace(0, 1, 60)
    return out


def kick(seconds=0.35):
    n = int(seconds * RATE)
    t = np.arange(n) / RATE
    freq = 45 + 90 * np.exp(-t * 28)
    out = np.sin(2 * np.pi * np.cumsum(freq) / RATE) * np.exp(-t * 11)
    return out


def noise_hit(rng, seconds, decay, tilt=0.0):
    """Filtered noise burst for hats and snares; `tilt` blends towards a darker sound."""
    n = int(seconds * RATE)
    t = np.arange(n) / RATE
    raw = rng.standard_normal(n)
    smooth = np.convolve(raw, np.ones(6) / 6, mode="same")
    mix = (1 - tilt) * (raw - smooth) + tilt * smooth
    return mix * np.exp(-t * decay)


def reverb(loop, rng, seconds=3.0, wet=0.35, decay=2.2):
    """Circular reverb: the tail wraps around the loop, so the loop point stays seamless."""
    n = loop.n
    ir_len = int(seconds * RATE)
    t = np.arange(ir_len) / RATE
    out = np.zeros_like(loop.buf)
    for ch in range(2):
        ir = rng.standard_normal(ir_len) * np.exp(-t * decay)
        ir = np.convolve(ir, np.ones(4) / 4, mode="same")          # take the fizz off the top
        ir[0] = 0
        ir /= np.sqrt(np.sum(ir ** 2))
        padded = np.zeros(n)
        padded[:min(n, ir_len)] = ir[:n]
        out[:, ch] = np.fft.irfft(np.fft.rfft(loop.buf[:, ch]) * np.fft.rfft(padded), n)
    loop.buf = loop.buf * (1 - wet) + out * wet


def echo(loop, delay, feedback, mix, repeats=4):
    """Wrapping echo (ping-pong between the channels)."""
    shift = int(delay * RATE)
    dry = loop.buf.copy()
    wet = np.zeros_like(dry)
    layer = dry
    for r in range(repeats):
        layer = np.roll(layer, shift, axis=0)[:, ::-1] * feedback
        wet += layer
    loop.buf = dry + wet * mix


def finish(loop, name, peak=0.55):
    audio = loop.buf
    audio = audio / (np.max(np.abs(audio)) + 1e-9) * peak
    pcm = (audio * 32767).astype("<i2")
    os.makedirs(OUT_DIR, exist_ok=True)
    out_path = os.path.join(OUT_DIR, f"{name}.ogg")
    with tempfile.TemporaryDirectory() as tmp:
        wav_path = os.path.join(tmp, f"{name}.wav")
        with wave.open(wav_path, "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(RATE)
            w.writeframes(pcm.tobytes())
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav_path, "-c:a", "libvorbis",
                        "-q:a", "3", out_path], check=True)
    print(f"{out_path}: {loop.n / RATE:.1f} s, {os.path.getsize(out_path) / 1024:.0f} KB")


PAD = [1.0, 0.45, 0.22, 0.1, 0.05]
SOFT = [1.0, 0.25, 0.08]
SAW = [1.0, 0.5, 0.33, 0.25, 0.2, 0.16, 0.14, 0.12]


def pad_chord(loop, start, seconds, notes, gain, harmonics=PAD, attack=1.6, release=2.0):
    for i, midi in enumerate(notes):
        for detune, pan in ((-0.003, -0.5), (0.0, 0.0), (0.003, 0.5)):
            sig = tone(hz(midi), seconds, harmonics, attack, release, detune=detune,
                       phase=i * 0.7 + detune * 40)
            loop.add(start, sig, pan=pan + (i - len(notes) / 2) * 0.1, gain=gain / 3)


def station(rng):
    """Calm and warm: slow pads and sparse bells. Plays while docked and in menus."""
    bpm = 60
    bar = 4 * 60 / bpm
    prog = [  # bass, pad, bell scale tones
        (45, [60, 64, 67, 71], [69, 72, 76, 79, 81]),     # Am9
        (41, [57, 60, 64, 69], [65, 69, 72, 76, 77]),     # Fmaj7
        (48, [55, 59, 64, 67], [67, 71, 72, 76, 79]),     # Cmaj7
        (43, [57, 62, 64, 71], [67, 69, 71, 74, 76]),     # G6/9
    ]
    cycles = 2
    loop = Loop(bar * 2 * len(prog) * cycles)
    for cycle in range(cycles):
        for c, (bass, pad, scale) in enumerate(prog):
            start = (cycle * len(prog) + c) * bar * 2
            pad_chord(loop, start, bar * 2 + 1.0, pad, 0.36)
            loop.add(start, tone(hz(bass), bar * 2 + 0.5, [1.0, 0.3], 0.8, 1.5), gain=0.5)
            loop.add(start, tone(hz(bass + 12), bar * 2 + 0.5, [1.0, 0.2], 0.9, 1.5), gain=0.14, pan=0.2)
            # Bells land on the eighth-note grid; the second cycle is a touch busier
            density = 0.22 if cycle == 0 else 0.34
            for step in range(16):
                if rng.random() < density and step % 2 == 0:
                    note = int(rng.choice(scale))
                    loop.add(start + step * bar / 8, bell(hz(note), 5.0),
                             pan=float(rng.uniform(-0.6, 0.6)), gain=0.17)
    echo(loop, bar * 0.375, 0.5, 0.35)
    reverb(loop, rng, seconds=3.5, wet=0.4, decay=1.7)
    finish(loop, "station")


def flight(rng):
    """Steady and open: a slow arpeggio over a pad with a quiet lead. Plays in open space."""
    bpm = 100
    beat = 60 / bpm
    bar = 4 * beat
    prog = [  # bass, chord tones (arp), lead scale
        (38, [62, 65, 69, 74], [74, 76, 77, 79, 81, 84]),      # Dm
        (34, [58, 62, 65, 70], [74, 77, 79, 81, 82, 86]),      # Bb
        (41, [60, 65, 69, 72], [72, 74, 77, 79, 81, 84]),      # F
        (36, [60, 64, 67, 72], [72, 74, 76, 79, 81, 84]),      # C
        (38, [62, 65, 69, 74], [74, 76, 77, 81, 84, 86]),      # Dm
        (34, [58, 62, 65, 70], [74, 77, 79, 82, 86, 89]),      # Bb
        (43, [58, 62, 67, 70], [74, 77, 79, 82, 84, 86]),      # Gm
        (33, [61, 64, 69, 73], [73, 76, 77, 81, 85, 88]),      # A
    ]
    loop = Loop(bar * 2 * len(prog) * 2)                       # 32 bars
    for half in range(2):
        for c, (bass, chord, scale) in enumerate(prog):
            start = (half * len(prog) + c) * bar * 2
            pad_chord(loop, start, bar * 2 + 0.8, [n for n in chord], 0.30, attack=1.2, release=1.5)
            for b in range(8):                                  # quarter-note bass
                loop.add(start + b * beat, tone(hz(bass), beat * 1.1, [1.0, 0.4, 0.15], 0.02, 0.2),
                         gain=0.42 if b % 2 == 0 else 0.3)
            for step in range(16):                              # eighth-note arpeggio
                order = (0, 1, 2, 3, 2, 1, 2, 3)
                midi = chord[order[step % 8]] + (12 if step % 8 in (3, 4) else 0)
                loop.add(start + step * beat / 2, pluck(hz(midi + 12), 1.4),
                         pan=-0.5 + (step % 4) * 0.33, gain=0.13 if half == 0 else 0.15)
            if half == 1:                                       # a quiet lead joins for the second pass
                t = 0.0
                while t < bar * 2 - beat:
                    dur = float(rng.choice([beat, beat * 2, beat * 3]))
                    if rng.random() < 0.7:
                        midi = int(rng.choice(scale))
                        loop.add(start + t, tone(hz(midi), dur + 0.6, SOFT, 0.15, 0.6, vibrato=0.004),
                                 pan=0.25, gain=0.13)
                    t += dur
    echo(loop, beat * 0.75, 0.45, 0.3)
    reverb(loop, rng, seconds=2.8, wet=0.3, decay=2.0)
    finish(loop, "flight")


def danger(rng):
    """Tense and driving: a pulsing bass, a kick, ticking hats and stabs. Plays when pirates are near."""
    bpm = 128
    beat = 60 / bpm
    bar = 4 * beat
    prog = [  # bass, pad/stab tones
        (40, [64, 67, 71, 76]),     # Em
        (36, [60, 64, 67, 72]),     # C
        (33, [57, 60, 64, 69]),     # Am
        (35, [59, 63, 66, 71]),     # B (major, so it pulls back to Em)
    ]
    loop = Loop(bar * 2 * len(prog) * 2)                        # 16 bars
    for half in range(2):
        for c, (bass, chord) in enumerate(prog):
            start = (half * len(prog) + c) * bar * 2
            pad_chord(loop, start, bar * 2 + 0.5, [n - 12 for n in chord], 0.30, harmonics=SAW,
                      attack=0.4, release=0.8)
            for step in range(16):                              # eighth-note bass pulse
                accent = 1.0 if step % 4 == 0 else 0.7
                loop.add(start + step * beat / 2, tone(hz(bass), beat / 2 * 0.9, SAW[:6], 0.01, 0.08),
                         gain=0.3 * accent)
            for b in range(8):
                loop.add(start + b * beat, kick(), gain=0.7)
                loop.add(start + b * beat + beat / 2, noise_hit(rng, 0.06, 70), gain=0.09,
                         pan=0.35)
                if b % 2 == 1:
                    loop.add(start + b * beat, noise_hit(rng, 0.2, 18, tilt=0.4), gain=0.16)
            for step in range(16):                              # stabs on the off-beat 16ths
                if step % 4 in (2, 3) or (half == 1 and rng.random() < 0.3):
                    loop.add(start + step * beat / 2, pluck(hz(chord[step % 4] + 12), 0.35, bright=1.0),
                             pan=-0.4 + (step % 3) * 0.4, gain=0.14)
            if half == 1:
                for k in range(4):
                    loop.add(start + k * beat * 2, tone(hz(chord[k] + 24), beat * 2, SOFT, 0.1, 0.3,
                                                       vibrato=0.006), gain=0.08, pan=-0.3)
    echo(loop, beat * 0.75, 0.4, 0.22)
    reverb(loop, rng, seconds=1.8, wet=0.2, decay=3.0)
    finish(loop, "danger")


if __name__ == "__main__":
    wanted = sys.argv[1:] or ["station", "flight", "danger"]
    makers = {"station": station, "flight": flight, "danger": danger}
    for index, name in enumerate(["station", "flight", "danger"]):
        if name in wanted:
            makers[name](np.random.default_rng(1000 + index))
