"""Sound design for short dialogue shots. Used by dialogue.py."""

from math import gcd, pi
from pathlib import Path
from zlib import crc32
import numpy as np
from scipy.ndimage import uniform_filter1d
from scipy.signal import butter, sosfilt, resample_poly, fftconvolve
import soundfile as sf

RATE = 48000


def db(value):
    return 10 ** (value / 20)


def read(path):
    data, rate = sf.read(path, always_2d=True)
    if data.shape[1] > 2 or not len(data) or not np.isfinite(data).all():
        raise ValueError(f"Expected finite mono or stereo sound in {path}")
    if rate != RATE:
        unit = gcd(RATE, rate)
        data = resample_poly(data, RATE // unit, rate // unit, axis=0)
    return data


def band(x, lo, hi):
    return sosfilt(butter(3, [lo, hi], btype="bandpass", fs=RATE, output="sos"), x)


def voice_colour(data, profile):
    """Preserve duration. Apply EQ, short-window level control and soft saturation."""
    x = data.mean(axis=1)
    if profile.get("dry", False):
        return x
    x = band(x, 71, 10800)
    body = db(profile.get("warmth_db", 1.6)) - 1
    clarity = db(profile.get("presence_db", 0.55)) - 1
    x = x + body * band(x, 112, 258) + clarity * band(x, 1950, 4000)
    level = np.sqrt(np.maximum(0, uniform_filter1d(x * x, 1440)))
    gain = np.minimum(2.69, 1.34 * (0.092 / np.maximum(0.001, level)) ** 0.43)
    return np.tanh(1.43 * gain * x)


def stereo(x, pan):
    if not -1 <= pan <= 1:
        raise ValueError("Pan must be between −1 and 1")
    if x.ndim == 1:
        x = x[:, None]
    return x * np.sqrt([1 - pan, 1 + pan])


def noise(rng, n, lo, hi):
    v = band(rng.standard_normal(n), lo, hi)
    return v / max(1.0e-12, np.sqrt(np.mean(v * v)))


def space(x, seed, wet, decay):
    """Early reflections and a darker decorrelated stereo tail. Keep the dry onset."""
    if not wet:
        return x
    if not 0 < wet <= 1 or not 0.08 <= decay <= 5:
        raise ValueError("Use wet in 0..1 and decay in .08..5 seconds")
    rng = np.random.default_rng(seed)
    result = x.copy()
    t = np.arange(round(RATE * max(0.14, decay * 1.2))) / RATE
    for i in range(2):
        ir = (
            noise(rng, len(t), 145, 3700)
            * np.exp(-6.91 * t / decay)
            * (1 - np.exp(-85 * t))
        )
        ir *= 0.43 / max(1.0e-12, np.linalg.norm(ir))
        for time, level in [
            (11, 0.53),
            (18, 0.37),
            (29, 0.33),
            (49, 0.27),
            (59, 0.17),
            (92, 0.13),
        ]:
            ir[round(RATE * (time + rng.uniform(-1, 1)) / 1000)] += level
        echo = fftconvolve(band(x[:, i], 139, 5070), ir)
        result[:, i] += wet * echo[: len(x)]
    return result


# Frequency, decay in reciprocal seconds, relative amplitude. Tune to a prop.
RESONANCES = {
    "wood": [(83, 19, 0.83), (179, 32, 0.53), (256, 55, 0.45), (374, 66, 0.23)],
    "metal": [
        (187, 18, 0.64),
        (366, 12, 0.46),
        (926, 21, 0.33),
        (1504, 9, 0.23),
        (2746, 16, 0.18),
    ],
    "glass": [
        (566, 18, 0.46),
        (1320, 5, 0.75),
        (2012, 7, 0.55),
        (3690, 11, 0.28),
        (6014, 14, 0.09),
    ],
    "bell": [
        (419, 3.5, 0.45),
        (833, 3, 0.99),
        (1006, 3.8, 0.29),
        (1682, 5, 0.46),
        (2285, 7, 0.23),
        (3470, 8, 0.1),
    ],
}


def effect(event, n, seed):
    # Each named event has its own generator. Moving a cue cannot change the rain.
    rng = np.random.default_rng([seed, crc32(event["id"].encode())])
    t = np.arange(n) / RATE
    phase = np.arange(n) / n
    kind = event["kind"]

    def hiss(low, high):
        return noise(rng, n, low, high)

    if kind in ("rain", "air"):
        result = np.empty((n, 2))
        for c in range(2):
            result[:, c] = 0.42 * hiss(52, 183) * (
                0.8 + 0.16 * np.sin(2.3 * t + c * 0.3)
            ) + 0.13 * hiss(270, 1680)
            if kind == "rain":
                result[:, c] += 0.4 * hiss(320, 2970) + 0.21 * hiss(2550, 6170)
        if kind == "rain":
            for _ in range(round(23 * n / RATE)):
                start = rng.integers(n)
                z = t[: min(4000, n - start)]
                f = rng.uniform(1080, 3670)
                drop = (
                    noise(rng, len(z), f * 0.8, f * 1.23)
                    + 0.32 * np.sin(2 * pi * f * z)
                ) * np.exp(-z * rng.uniform(84, 222))
                result[start : start + len(z)] += stereo(
                    drop, rng.uniform(-1, 0.61)
                ) * rng.uniform(0.3, 2.5)
        return result
    if kind in ("cloth", "paper", "breath"):
        lo, hi = {"paper": (750, 5200), "cloth": (420, 1550), "breath": (405, 1310)}[
            kind
        ]
        if kind == "breath":
            return (0.72 * hiss(lo, hi) + 0.38 * hiss(1380, 3102)) * np.sin(
                pi * phase
            ) ** 2
        speed = 1.0 if kind == "paper" else 0.37
        envelope = np.sin(pi * phase) ** 1.6 * (
            0.65 + 0.25 * np.cos(t * 64 * speed) + 0.11 * np.sin(t * 157 * speed)
        )
        return (0.72 * hiss(lo, hi) + 0.23 * hiss(90, lo)) * envelope
    if kind in RESONANCES:
        pitch = event.get("pitch", 1)
        if not 0.2 <= pitch <= 3:
            raise ValueError("Pitch must be in .2..3")
        v = hiss(92, 1368) * np.exp(-95 * t)
        for hz, q, g in RESONANCES[kind]:
            v += np.sin(2 * pi * hz * pitch * t) * np.exp(-q * t) * g
        return v * (1 - np.exp(-2180 * t))
    raise ValueError(f"Unknown sound kind {kind!r}")


def prepare_effect(event, root, seed, available):
    kind = event["kind"]
    if kind == "file":
        src = read(root / event["wav"])
        if "seconds" in event:
            src = src[: round(RATE * event["seconds"])]
    else:
        default = (
            available / RATE
            if kind in ("air", "rain")
            else {"bell": 1.65, "breath": 0.46, "paper": 0.32, "cloth": 0.5}.get(
                kind, 0.7
            )
        )
        n = round(RATE * event.get("seconds", default))
        if not 2 <= n <= available:
            raise ValueError(
                f"Check duration for {event['id']}. Available {available / RATE:.4f} s"
            )
        src = effect(event, n, seed)
    if not 2 <= len(src) <= available or not np.isfinite(src).all():
        raise ValueError(
            f"Sound {event['id']} has an invalid length or exceeds the shot"
        )
    out = stereo(src, event.get("pan", 0))
    fade = min(
        len(out) // 2, round(RATE * (0.06 if kind in ("air", "rain") else 0.006))
    )
    env = np.sin(np.linspace(0, pi / 2, fade)) ** 2
    if kind not in RESONANCES:
        out[:fade] *= env[:, None]
    out[-fade:] *= env[::-1, None]
    peak = np.max(np.abs(out))
    if peak < 1.0e-10:
        raise ValueError(f"Silent sound {event['id']}")
    return out * (db(event["peak_db"]) / peak)


def mix(scene, root, out, takes, sample, total):
    """Write additive stereo stems and master with a single gain before quantisation."""
    seed = scene.get("seed", 52438)
    room = scene.get("room", {})
    decay, wet = room.get("decay", 0.55), room.get("wet", 0.28)

    def empty():
        return np.zeros((total, 2))

    speakers = {}
    timeline = []
    for take in takes:
        line = take["line"]
        actor = line["actor"]
        profile = scene["cast"][actor]
        if actor not in speakers:
            speakers[actor] = empty()
        x = voice_colour(take["samples"], profile)
        offset = sample(line["frame"])
        pan = line.get("pan", profile.get("pan", 0))
        gain = profile.get("gain_db", 0) + line.get("gain_db", 0)
        speakers[actor][offset : offset + len(x)] += stereo(x, pan) * db(gain)
        timeline.append(
            dict(id=line["id"], bus=actor, start_sample=offset, samples=len(x))
        )
    buses = {"foley": empty(), "ambience": empty()}
    for ev in scene.get("sounds", []):
        start = sample(ev["frame"])
        bus = ev.get("bus", "ambience" if ev["kind"] in ("rain", "air") else "foley")
        if bus not in buses:
            raise ValueError("Sound bus must be foley or ambience")
        if start >= total or ev.get("seconds", 1) <= 0:
            raise ValueError(f"Check start and length of {ev['id']}")
        y = prepare_effect(ev, root, seed, total - start)
        buses[bus][start : start + len(y)] += y
        timeline.append(dict(id=ev["id"], bus=bus, start_sample=start, samples=len(y)))
    for actor, signal in speakers.items():
        speakers[actor] = space(signal, seed, wet, decay)
    buses["dialogue"] = sum(speakers.values(), empty())
    buses["foley"] = space(buses["foley"], seed, wet, decay)
    buses["mix"] = sum(buses.values(), empty())
    if len(speakers) > 1:
        buses.update({"voice-" + k: v for k, v in speakers.items()})
    peak = max(float(np.max(np.abs(x))) for x in buses.values())
    if not np.isfinite(peak) or peak < 1.0e-8:
        raise ValueError("Empty or invalid mix")
    ceiling = scene.get("ceiling_db", -2.0)
    if not -60 <= ceiling < 0:
        raise ValueError("Use a negative sample peak ceiling in dBFS")
    gain = min(1.0, db(ceiling) / peak)
    levels = {}
    for name, x in buses.items():
        y = x * gain
        # Short end fade for room tails. Keep onset and absolute sample offsets intact.
        fade = min(len(y), round(0.007 * RATE))
        y[-fade:] *= np.linspace(1, 0, fade)[:, None]
        if not np.isfinite(y).all():
            raise ValueError("Non-finite sound " + name)
        sf.write(Path(out) / (name + ".wav"), y, RATE, subtype="PCM_24")
        levels[name] = dict(
            peak=float(np.max(abs(y))), rms=float(np.sqrt(np.mean(y * y)))
        )
    return dict(
        rate=RATE, samples=total, common_gain=gain, levels=levels, events=timeline
    )
