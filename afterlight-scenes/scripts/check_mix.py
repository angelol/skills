"""Measure timing of a delivered audio track against its source mix.

Usage: python3 check_mix.py sound.wav render.mp4 --windows 5
Requires NumPy, ffmpeg and ffprobe. Use short clips with identical content.
A positive lag means the decoded track arrives late relative to the mix.
"""
import argparse
from pathlib import Path
import json
import subprocess

import numpy as np


def probe(path):
    args = ["ffprobe", "-loglevel", "error", "-show_streams", "-of", "json", str(path)]
    tracks = json.loads(subprocess.check_output(args))["streams"]
    return {t: next((s for s in tracks if s["codec_type"] == t), None)
            for t in ("video", "audio")}


def samples(path, rate, channels):
    buf = subprocess.check_output([
        "ffmpeg", "-nostdin", "-loglevel", "error", "-i", str(path),
        "-map", "0:a:0", "-ar", str(rate), "-ac", str(channels),
        "-f", "f32le", "-",
    ])
    return np.frombuffer(buf, dtype="<f4").reshape(-1, channels).astype(float)


def measure(source, delivered, bound):
    """Cross-correlate two same-length windows, then score the aligned overlap."""
    a, b = source - source.mean(), delivered - delivered.mean()
    n = len(a)
    if not (np.isfinite(a).all() and np.isfinite(b).all()):
        raise ValueError("Non-finite audio samples")
    if np.mean(a*a) < 1e-10:
        return None
    fft_size = 1 << (2*n-1).bit_length()
    spectrum = np.fft.rfft(b, fft_size) * np.fft.rfft(a, fft_size).conj()
    response = np.fft.irfft(spectrum, fft_size)
    limit = min(bound, n//4)
    lags = np.arange(-limit, limit+1)
    lag = int(lags[np.argmax(response[lags])])
    a = a[:n-lag] if lag >= 0 else a[-lag:]
    b = b[lag:] if lag >= 0 else b[:n+lag]
    norm = (np.sum(a*a)*np.sum(b*b))**.5
    return lag, float(np.sum(a*b)/max(norm, 1e-16))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("movie", type=Path)
    p.add_argument("--windows", type=int, default=4)
    p.add_argument("--search-ms", type=float, default=180)
    p.add_argument("--limit-ms", type=float, default=2)
    p.add_argument("--min-correlation", type=float, default=.95)
    args = p.parse_args()
    if args.windows < 1 or not (args.search_ms > args.limit_ms >= 0):
        p.error("Choose at least one window and search_ms > limit_ms >= 0.")
    src = probe(args.source)["audio"]
    dst = probe(args.movie)
    a,v = dst["audio"],dst["video"]
    if not src or not a or not v:
        p.error("Supply a mix and a movie containing both audio and video.")
    rate = int(src["sample_rate"])
    channels = src["channels"]
    raw = samples(args.source, rate, channels)
    played = samples(args.movie, rate, channels)
    n = min(len(raw),len(played))
    if n < args.windows*32:
        p.error("Insufficient samples for requested window count.")
    shift_ms = (float(a["start_time"])-float(v["start_time"]))*1000
    duration = len(raw)/rate
    errors = []
    if a["channels"] != channels:
        errors.append("Channel count changed.")
    for track in (a,v):
        if abs(float(track["duration"])-duration) > .001*args.limit_ms + 1/rate:
            errors.append(track["codec_type"] + " duration differs from mix.")
    if abs(len(raw)-len(played)) > 2048:
        errors.append("Decoded length differs by more than two AAC blocks.")
    rows = []
    bounds = np.linspace(0,n,args.windows+1,dtype=int)
    for ch in range(channels):
        active = 0
        for i,(lo,hi) in enumerate(zip(bounds[:-1],bounds[1:])):
            result = measure(raw[lo:hi,ch],played[lo:hi,ch],round(rate*args.search_ms/1000))
            if result is None:
                continue
            active += 1
            lag, coeff = result
            dt = shift_ms + 1000*lag/rate
            rows.append(dict(channel=ch,window=i,lag_samples=lag,
                             relative_ms=round(dt,6),correlation=round(coeff,6)))
            if abs(dt)>args.limit_ms or coeff < args.min_correlation:
                errors.append(f"Review channel {ch}, window {i}.")
        if not active:
            errors.append(f"Channel {ch} has no measurable source.")
    print(json.dumps(dict(source=str(args.source),movie=str(args.movie),rate=rate,
                          channels=channels,mix_seconds=duration,source_frames=len(raw),
                          decoded_audio_frames=len(played),track_start_difference_ms=shift_ms,
                          windows=rows,issues=errors,passed=not errors),indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
