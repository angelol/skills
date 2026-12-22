"""Turn timed phones into editable mouth poses, then sample the same curves for both renderers."""

import math
import numpy as np

LABELS = "REST M B P F V TH D T N L S Z SH CH R W UW IY IH EH AH AA AE AO OW".split()
CLOSE = {"M", "B", "P"}
CONTACT = CLOSE | {"F", "V", "TH", "L", "N", "T", "D"}
# English IPA as emitted by Kokoro. Map additional inventories explicitly per cast member.
PHONES = {
    s: label
    for label, symbols in {
        "M": "m",
        "B": "b",
        "P": "p",
        "F": "f",
        "V": "v",
        "TH": "ðθ",
        "L": "lɫ",
        "T": "t",
        "D": "dɾ",
        "N": "n",
        "S": "s",
        "Z": "z",
        "SH": "ʃʒ",
        "CH": "ʧʤ",
        "R": "ɹɻr",
        "W": "w",
        "IY": "ij",
        "UW": "uʉ",
        "IH": "ɪ",
        "EH": "ɛe",
        "AH": "ʌəɐɜɚɝ",
        "AA": "ɑ",
        "AE": "æa",
        "AO": "ɔɒ",
        "OW": "oʊ",
    }.items()
    for s in symbols
}
PHONES.update(
    {
        "tʃ": "CH",
        "dʒ": "CH",
        "aɪ": "AA",
        "eɪ": "EH",
        "oʊ": "OW",
        "əʊ": "OW",
        "aʊ": "AA",
        "ɔɪ": "AO",
    }
)
# No need to make a separate front-mouth gesture for a velar stop, /h/ or a pause.
QUIET = set(" .,!?:;—–-…‘’'\"()[]\n\tkɡgŋhʔɦɣ")


def validate_phones(phones, duration):
    end = 0
    for part in phones:
        a, b = part["start"], part["end"]
        if (
            not isinstance(part["phone"], str)
            or not 0 <= a <= b <= duration + 0.001
            or a < end - 0.001
        ):
            raise ValueError(
                f"Phone times must increase in seconds within the {duration:.4f} s take. Check {part}"
            )
        end = b
    if not phones:
        raise ValueError("Empty timing file")


def timing_hint(data, rate, phones, generated):
    """Compare synthesiser padding to audible PCM. Leave recorded alignments alone."""
    x = data.mean(axis=1)
    n = round(0.01 * rate)
    energy = np.sqrt(np.mean(np.pad(x, (0, -len(x) % n)).reshape(-1, n) ** 2, axis=1))
    active = np.flatnonzero(energy >= max(1e-9, 0.03 * energy.max()))
    if not len(active):
        raise ValueError("No audible part of this take")
    begin, end = active[0] * n / rate, min(len(x), (active[-1] + 1) * n) / rate
    # A bounded onset correction. The far end can be a held vowel or a breath.
    offset = (
        float(np.clip(begin - phones[0]["start"], -0.085, 0.025)) if generated else 0.0
    )
    return dict(audible_start=float(begin), audible_end=float(end), hint_offset=offset)


def estimate(phones, fps, overrides, warnings, timing=None):
    """Propose contacts on output frames. A timed phone is a hint, never an alignment guarantee."""
    spans, unknown = [], set()
    stress = None
    for part in phones:
        p, a, b = part["phone"], part["start"], part["end"]
        if p in ("ˈ", "ˌ"):
            stress = a
            continue
        if p in ("ː", "ˑ"):
            if spans and a - spans[-1][1] < 0.01:
                spans[-1][1] = b
            continue
        label = overrides.get(p, PHONES.get(p))
        if label is None and p not in QUIET and p not in overrides:
            unknown.add(p)
        if label and b > a:
            spans.append([a if stress is None else stress, b, label])
        stress = None
    if unknown:
        warnings.append("No mouth target for " + ", ".join(sorted(unknown)))
    if not spans:
        raise ValueError("No usable phones. Supply phone_map or edited keys.")
    # Dwell at a release. A short /mp/ must keep its seal across both sounds.
    candidates = []
    for i, (a, b, label) in enumerate(spans):
        length = b - a
        if label in CLOSE:
            priority, t = 5, a - 0.045
        elif label in CONTACT:
            priority, t = (
                (4 if label in {"TH", "F", "V"} else 3),
                a + min(0.035, length * 0.35) - 0.046,
            )
        else:
            priority, t = (
                (2 if length >= 0.055 else 1),
                a + min(0.105, length * 0.43) - 0.044,
            )
        if i and a - spans[i - 1][1] > 0.19:
            prev = spans[i - 1][1]
            candidates.extend([(3, prev + 0.047, "REST", 1), (3, a - 0.114, "REST", 1)])
        amp = 1 if label in CONTACT else min(0.99, 0.59 + length * 2.8)
        candidates.append((priority, t, label, amp))
        if label in ("B", "P"):
            # Prepare short plosives before their onset so the next vowel can open.
            hold = -0.04 if length < 0.065 else min(0.078, length * 0.64)
            candidates.append((2.5, t + hold, label, 1))
        elif label == "M" and length >= 0.07:
            candidates.append((2.5, b - 0.06, label, 1))
        elif length >= 0.178 and label not in CONTACT:
            candidates.append((1.5, b - 0.057, label, 0.78 * amp))
    chosen = {}
    for priority, t, label, amp in sorted(candidates, key=lambda x: (-x[0], x[1])):
        if timing:
            t += timing["hint_offset"]
            if priority == 1.5:
                t = max(t - 0.18, min(t, timing["audible_end"] - 0.03))
        frame = round(t * fps)
        if frame in chosen:
            if priority >= 3 and chosen[frame][0] != label:
                # Keep two nearby contacts if a neighbouring frame is free.
                second = frame + (1 if t * fps >= frame else -1)
                if second in chosen or abs(second - t * fps) > 1.01:
                    warnings.append(
                        f"Inspect competing contacts around {t:.3f}s ({label})"
                    )
                    continue
                frame = second
            else:
                continue
        chosen[frame] = (label, amp)
    return [
        [round(k / fps, 8), label, round(amp, 4)]
        for k, (label, amp) in sorted(chosen.items())
    ]


def check(keys, duration):
    prev = -math.inf
    if not keys:
        raise ValueError("Need at least one cue")
    for t, label, weight in keys:
        if (
            not -0.6 <= t <= duration + 0.6
            or not t > prev
            or label not in LABELS
            or not 0 <= weight <= 1
        ):
            raise ValueError(
                f"Check time order, label and strength at {t} {label} {weight}. Use take-local seconds."
            )
        prev = t


def mapping(poses, used):
    if poses is None:
        # Without an actor rig, emit a neutral one-hot track for authoring and handoff.
        poses = {
            "clear": LABELS[1:],
            "presets": {x: {x: 1} if x != "REST" else {} for x in LABELS},
        }
    channels = poses["clear"]
    presets = poses["presets"]
    if (
        not channels
        or len(set(channels)) != len(channels)
        or not all(isinstance(c, str) and c for c in channels)
    ):
        raise ValueError("Need unique non-empty mouth control names in clear")
    if presets.get("REST") != {}:
        raise ValueError("Use an empty REST preset. Zero must be the neutral mouth.")
    missing = set(used) - presets.keys()
    if missing:
        raise ValueError("Missing mouth presets: " + ", ".join(sorted(missing)))
    for label, values in presets.items():
        if (
            label not in LABELS
            or not values.keys() <= set(channels)
            or not all(0 <= v <= 1 for v in values.values())
        ):
            raise ValueError(f"Check preset {label} against clear and range 0..1")
    return channels, presets


def curves(lines, poses, seconds, fps):
    """Make absolute, linearly interpolated keys. Outside gestures the mouth returns to neutral."""
    points = []
    for start, keys in sorted(lines):
        for j, (t, label, weight) in enumerate(keys):
            when = start + t
            grid = round(when * fps) / fps
            if abs(grid - when) < 0.00002:
                when = grid
            if when < 0 and when >= -0.6:
                # Keep the last pre-roll pose at the first frame if the shot starts mid-word.
                if points and points[-1][0] == 0:
                    points.pop()
                when = 0
            if when > seconds or (points and when <= points[-1][0]):
                raise ValueError(
                    "Mouth cues overlap or run past the shot. Leave space around each line."
                )
            if j == 0 and points and when - points[-1][0] > 0.275:
                if points[-1][1] != "REST":
                    points.append((points[-1][0] + 0.115, "REST", 1))
                if label != "REST":
                    points.append((when - 0.115, "REST", 1))
            points.append((when, label, weight))
    if points[0][0] > 0:
        points.insert(0, (max(0, points[0][0] - 0.115), "REST", 1))
    if points[-1][0] < seconds:
        points.append((min(seconds, points[-1][0] + 0.125), "REST", 1))
    if points[0][0] > 0:
        points.insert(0, (0, "REST", 1))
    if points[-1][0] < seconds:
        points.append((seconds, "REST", 1))
    channels, presets = mapping(poses, {label for _, label, _ in points})
    result = []
    guard = (poses or {}).get("mask_on_seal", [])
    if (
        not isinstance(guard, list)
        or not all(isinstance(c, str) and c for c in guard)
        or set(guard) & set(channels)
        or len(set(guard)) != len(guard)
    ):
        raise ValueError("mask_on_seal takes unique expression names outside clear")
    seal = []

    def values(label, amp):
        return [presets[label].get(c, 0) * amp for c in channels]

    for (a, x, k), (b, y, h) in zip(points, points[1:]):
        first, last = values(x, k), values(y, h)
        # Preserve the author's knots. Blender merges keys only 0.01 frames apart.
        # Omit any generated quarter sample inside that margin, in both players.
        times = [a]
        if first != last or guard:
            q = fps * 4
            margin = 0.012 * 4
            times.extend(
                i / q
                for i in range(
                    math.floor(a * q + margin) + 1, math.ceil(b * q - margin)
                )
            )
        for absolute in times:
            u = (absolute - a) / (b - a)
            if guard:
                v = u * u * (3 - 2 * u)
                sealed = (1 - v) * int(x in CLOSE and k > 0) + v * int(
                    y in CLOSE and h > 0
                )
                seal.append(round(sealed, 7))
            row = [round(absolute, 9)]
            for c, left, right in zip(channels, first, last):
                phase = u
                if c in ("Purse", "Funnel") and y in ("UW", "W", "R", "OW"):
                    phase += 0.21 * u * (1 - u)
                if c == "JawOpen" and x in CLOSE:
                    phase -= 0.21 * u * (1 - u)
                if c in ("TongueDown", "TongueUp", "Alveolar"):
                    phase += 0.31 * u * (1 - u)
                eased = phase * (0.35 + 0.65 * phase * (3 - 2 * phase))
                row.append(round(left + (right - left) * eased, 7))
            result.append(row)
    result.append([round(points[-1][0], 9), *values(*points[-1][1:])])
    track = {"channels": channels, "keys": result}
    if guard:
        seal.append(int(points[-1][1] in CLOSE and points[-1][2] > 0))
        track.update(mask_on_seal=guard, seal=seal)
    return track
