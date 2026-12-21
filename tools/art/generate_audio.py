"""程序化生成原创 BGM / 环境音 / 音效（WAV，无第三方素材，无版权问题）。"""
from __future__ import annotations

import math
import random
import struct
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
AUDIO = ROOT / "helloagents-ai-town" / "assets" / "audio"
SR = 22050


def midi_freq(m: float) -> float:
    return 440.0 * (2 ** ((m - 69) / 12))


def write_wav(path: Path, samples: list[float], sr: int = SR) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    peak = max(1e-9, max(abs(s) for s in samples))
    scale = 0.86 / peak
    data = b"".join(struct.pack("<h", int(max(-1.0, min(1.0, s * scale)) * 32767)) for s in samples)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(data)


def add_note(buf: list[float], start: float, dur: float, freq: float, amp: float, wave_type: str = "sine",
             attack: float = 0.01, release: float = 0.08, vibrato: float = 0.0, detune: float = 0.0) -> None:
    i0 = int(start * SR)
    n = int(dur * SR)
    if i0 >= len(buf):
        return
    n = min(n, len(buf) - i0)
    w = 2 * math.pi * freq
    for i in range(n):
        t = i / SR
        env = 1.0
        if t < attack:
            env = t / attack
        elif t > dur - release:
            env = max(0.0, (dur - t) / release)
        ph = w * t
        if vibrato:
            ph += math.sin(2 * math.pi * 5.2 * t) * vibrato
        if wave_type == "sine":
            v = math.sin(ph)
        elif wave_type == "tri":
            v = (2 / math.pi) * math.asin(math.sin(ph))
        elif wave_type == "saw":
            v = 0.0
            for h in range(1, 6):
                v += math.sin(ph * h) / h
            v *= 0.6
        elif wave_type == "square":
            v = 1.0 if math.sin(ph) >= 0 else -1.0
            v *= 0.5
        else:
            v = math.sin(ph)
        if detune:
            v = 0.6 * v + 0.4 * math.sin(ph * (1 + detune))
        buf[i0 + i] += v * amp * env


def add_noise(buf: list[float], start: float, dur: float, amp: float, seed: int = 1, smooth: float = 0.85,
              lfo: float = 0.0) -> None:
    rng = random.Random(seed)
    i0 = int(start * SR)
    n = min(int(dur * SR), len(buf) - i0)
    prev = 0.0
    for i in range(n):
        t = i / SR
        env = min(1.0, t / 0.15) * min(1.0, (dur - t) / 0.15)
        prev = prev * smooth + (rng.random() * 2 - 1) * (1 - smooth)
        mod = 1.0 + (math.sin(2 * math.pi * lfo * t) * 0.3 if lfo else 0.0)
        buf[i0 + i] += prev * amp * env * mod


def crossfade_loop(buf: list[float], fade_seconds: float = 0.6) -> list[float]:
    n = int(fade_seconds * SR)
    if len(buf) <= 2 * n:
        return buf
    out = buf[: len(buf) - n]
    for i in range(n):
        t = i / n
        out[i] = out[i] * t + buf[len(buf) - n + i] * (1 - t)
    return out


def make_bgm(name: str, bpm: float, bars: int, chords: list[list[int]], arp_wave: str, pad_amp: float,
             bass_amp: float, arp_amp: float, drum: bool = False, seed: int = 1) -> None:
    beat = 60.0 / bpm
    total = bars * 4 * beat
    buf = [0.0] * int(total * SR)
    rng = random.Random(seed)
    for bar in range(bars):
        chord = chords[bar % len(chords)]
        bar_start = bar * 4 * beat
        # pad：长音和弦
        for m in chord:
            add_note(buf, bar_start, 4 * beat * 0.98, midi_freq(m - 12), pad_amp, "sine", attack=0.6, release=0.8, detune=0.006)
            add_note(buf, bar_start, 4 * beat * 0.98, midi_freq(m), pad_amp * 0.45, "tri", attack=0.8, release=0.8)
        # bass：每拍根音
        root = chord[0] - 24
        for b in range(4):
            add_note(buf, bar_start + b * beat, beat * 0.9, midi_freq(root + (12 if b == 2 else 0)), bass_amp, "tri", attack=0.02, release=0.15)
        # arp：八分音符琶音
        seq = [0, 1, 2, 1, 0, 2, 1, 2]
        for k in range(8):
            m = chord[seq[(k + bar) % len(seq)]] + 12 + (12 if (k == 5) else 0)
            add_note(buf, bar_start + k * beat * 0.5, beat * 0.46, midi_freq(m), arp_amp * (1.0 if k % 2 == 0 else 0.72),
                     arp_wave, attack=0.008, release=0.12, vibrato=0.004)
        # 鼓点
        if drum:
            for b in range(4):
                if b in (0, 2):
                    # 底鼓：短促低频
                    add_note(buf, bar_start + b * beat, 0.18, 55.0, 0.5, "sine", attack=0.004, release=0.14)
                    add_note(buf, bar_start + b * beat, 0.12, 110.0, 0.2, "sine", attack=0.004, release=0.1)
                else:
                    add_noise(buf, bar_start + b * beat, 0.09, 0.16, seed=seed + bar * 7 + b, smooth=0.3)
                for half in (0.5,):
                    add_noise(buf, bar_start + (b + half) * beat, 0.04, 0.08, seed=seed + bar * 13 + b, smooth=0.1)
        # 每两小节加入一点旋律点缀
        if bar % 2 == 1:
            lead = [chord[2] + 24, chord[1] + 24, chord[2] + 24, chord[0] + 24]
            for k, m in enumerate(lead):
                add_note(buf, bar_start + (k * 2 + 0.5) * beat, beat * 1.2, midi_freq(m), 0.12, "sine", attack=0.05, release=0.3, vibrato=0.01)
    write_wav(AUDIO / "bgm" / f"{name}.wav", crossfade_loop(buf, 0.05))


def make_ambient(name: str, seconds: float, kind: str, seed: int = 1) -> None:
    n = int(seconds * SR)
    buf = [0.0] * n
    rng = random.Random(seed)
    if kind == "street":
        add_noise(buf, 0, seconds, 0.5, seed=seed, smooth=0.92, lfo=0.11)
        add_noise(buf, 0, seconds, 0.25, seed=seed + 1, smooth=0.75, lfo=0.23)
        # 远处车流低频
        add_note(buf, 0, seconds, 62.0, 0.18, "sine", attack=1.0, release=1.0, vibrato=0.2)
    elif kind == "office":
        add_noise(buf, 0, seconds, 0.22, seed=seed, smooth=0.95)
        add_note(buf, 0, seconds, 60.0, 0.12, "sine", attack=0.5, release=0.5)
        add_note(buf, 0, seconds, 120.0, 0.05, "sine", attack=0.5, release=0.5)
        for k in range(5):
            t = rng.uniform(0.3, seconds - 0.3)
            add_note(buf, t, 0.08, rng.choice([880, 1040, 1320]), 0.05, "sine", attack=0.005, release=0.06)
    elif kind == "cafe":
        add_noise(buf, 0, seconds, 0.38, seed=seed, smooth=0.9, lfo=0.17)
        for k in range(9):
            t = rng.uniform(0.2, seconds - 0.4)
            add_note(buf, t, 0.22, rng.choice([1568, 1760, 2093, 2349]), 0.045, "sine", attack=0.004, release=0.2)
            add_noise(buf, t, 0.06, 0.05, seed=seed + k, smooth=0.4)
    elif kind == "room":
        add_noise(buf, 0, seconds, 0.18, seed=seed, smooth=0.96, lfo=0.07)
        add_note(buf, 0, seconds, 50.0, 0.1, "sine", attack=1.0, release=1.0)
        for k in range(4):
            add_note(buf, 1.0 + k * seconds / 4, 0.03, 1800, 0.035, "sine", attack=0.002, release=0.025)
    elif kind == "bar":
        add_noise(buf, 0, seconds, 0.4, seed=seed, smooth=0.9, lfo=0.13)
        beat = 0.48
        t = 0.0
        while t < seconds - 0.3:
            add_note(buf, t, 0.2, 58.0, 0.28, "sine", attack=0.005, release=0.16)
            t += beat
    write_wav(AUDIO / "ambient" / f"{name}.wav", crossfade_loop(buf, 0.5))


def make_sfx(name: str, notes: list[tuple[float, float, float, str]], amp: float = 0.6, noise: float = 0.0) -> None:
    total = max(t + d for t, d, _f, _w in notes) + 0.05
    buf = [0.0] * int(total * SR)
    for t, d, f, w in notes:
        add_note(buf, t, d, f, amp, w, attack=0.005, release=min(0.05, d * 0.5))
    if noise:
        add_noise(buf, 0, 0.06, noise, seed=3, smooth=0.5)
    write_wav(AUDIO / "sfx" / f"{name}.wav", buf)


def make_breath() -> None:
    """A pair of soft, filtered exhalations with a falling voiced component."""
    buf = [0.0] * int(1.34 * SR)
    for start, length, pitch, amp in [(0.0, .49, 182, 1.0), (.62, .63, 160, .82)]:
        add_noise(buf, start, length, amp, seed=pitch, smooth=.91)
        for i in range(int(length * SR)):
            t = i / SR
            env = math.sin(math.pi * t / length) ** 2
            phase = math.tau * (pitch * t - 28 * t * t)
            buf[int(start * SR) + i] += amp * .052 * env * math.sin(phase)
    write_wav(AUDIO / "sfx" / "sfx_breath.wav", buf)


def main():
    make_breath()
    # ---- BGM ----
    am = [57, 60, 64]      # Am
    fmaj = [53, 57, 60]    # F
    cmaj = [48, 52, 55]    # C
    gmaj = [55, 59, 62]    # G
    make_bgm("bgm_town", 96, 8, [am, fmaj, cmaj, gmaj], "tri", pad_amp=0.16, bass_amp=0.30, arp_amp=0.20, drum=True, seed=11)
    make_bgm("bgm_cafe", 84, 8, [[48, 52, 55, 59], [57, 60, 64, 67], [50, 53, 57, 60], [55, 59, 62, 65]],
             "sine", pad_amp=0.14, bass_amp=0.24, arp_amp=0.18, drum=False, seed=22)
    make_bgm("bgm_indoor", 72, 6, [[50, 53, 57, 60], [55, 58, 62, 65], [48, 52, 55, 59], [53, 57, 60, 64]],
             "sine", pad_amp=0.18, bass_amp=0.2, arp_amp=0.14, drum=False, seed=33)
    make_bgm("bgm_bar", 112, 8, [[52, 55, 59], [48, 52, 55], [50, 53, 57], [47, 50, 54]],
             "saw", pad_amp=0.12, bass_amp=0.36, arp_amp=0.18, drum=True, seed=44)

    # ---- 环境音 ----
    make_ambient("ambient_street", 9.0, "street", seed=101)
    make_ambient("ambient_office", 8.0, "office", seed=102)
    make_ambient("ambient_cafe", 9.0, "cafe", seed=103)
    make_ambient("ambient_room", 8.0, "room", seed=104)
    make_ambient("ambient_bar", 9.0, "bar", seed=105)

    # ---- 音效 ----
    make_sfx("sfx_click", [(0.0, 0.05, 880.0, "square")], amp=0.4)
    make_sfx("sfx_open", [(0.0, 0.07, 660.0, "tri"), (0.06, 0.1, 990.0, "tri")], amp=0.45)
    make_sfx("sfx_close", [(0.0, 0.07, 880.0, "tri"), (0.06, 0.1, 587.0, "tri")], amp=0.4)
    make_sfx("sfx_talk", [(0.0, 0.06, 740.0, "sine"), (0.07, 0.05, 880.0, "sine")], amp=0.35)
    make_sfx("sfx_coin", [(0.0, 0.06, 1318.0, "square"), (0.06, 0.14, 1760.0, "square")], amp=0.35)
    make_sfx("sfx_error", [(0.0, 0.12, 196.0, "saw"), (0.13, 0.12, 165.0, "saw")], amp=0.35)
    make_sfx("sfx_step", [(0.0, 0.03, 180.0, "tri")], amp=0.3, noise=0.12)
    print("audio generated")


if __name__ == "__main__":
    main()
