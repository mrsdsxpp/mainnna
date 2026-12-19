"""Local, deterministic sound-level suggestions. No AI or network services."""
from __future__ import annotations

import array
import bisect
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

_HZ = 4000
_SCALE = 1_000_000  # integer microseconds for gap and boundary checks
_WINDOW = 12         # one subprocess produces at most 96 kB of mono PCM
_MAX_WINDOWS = 24
_BUDGET = 35.0
_SILENCE = 0.06


def _uniform(total: int, length: int, n: int) -> list[int]:
    if n == 1:
        return [(total - length) // 2]
    return [i * (total - length) // (n - 1) for i in range(n)]


def _sample_windows(duration: float) -> list[tuple[float, float]]:
    if duration <= _WINDOW * _MAX_WINDOWS:
        return [(i * _WINDOW, min(_WINDOW, duration - i * _WINDOW))
                for i in range(math.ceil(duration / _WINDOW))]
    # Sample equally across the recording, including the opening and ending.
    return [(i * (duration - _WINDOW) / (_MAX_WINDOWS - 1), _WINDOW)
            for i in range(_MAX_WINDOWS)]


def _audibility(amplitude: float) -> float:
    return max(0., min(1., (20 * math.log10(max(amplitude, 1.) / 32768.) + 72) / 72))


def _scan(path: Path, duration: float) -> tuple[list[tuple[int, float]], bool]:
    exe = os.environ.get("FFMPEG_BIN") or shutil.which("ffmpeg")
    if not exe or not path.is_file():
        return [], False
    points = []
    windows = _sample_windows(duration)
    partial = duration > _WINDOW * _MAX_WINDOWS
    deadline = time.monotonic() + _BUDGET
    for start, span in windows:
        left = deadline - time.monotonic()
        if left <= 0.05:
            return points, True
        command = [exe, "-hide_banner", "-loglevel", "error", "-nostdin",
                   "-protocol_whitelist", "file,pipe", "-ss", f"{start:.6f}",
                   "-i", str(path.resolve()), "-map", "0:a:0", "-vn", "-sn", "-dn",
                   "-t", f"{span:.6f}", "-ac", "1", "-ar", str(_HZ),
                   "-f", "s16le", "pipe:1"]
        try:
            ret = subprocess.run(command, stdin=subprocess.DEVNULL,
                                 stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                 timeout=min(6., left), check=False)
        except (OSError, subprocess.TimeoutExpired):
            return points, True
        if ret.returncode:
            return points, True
        raw = ret.stdout
        if not raw:
            partial = True
            continue
        for offset in range(0, len(raw) - 1, 2 * _HZ):
            block = raw[offset:offset + 2 * _HZ]
            samples = array.array("h")
            samples.frombytes(block[:len(block) & ~1])
            if sys.byteorder != "little":
                samples.byteswap()
            rms = math.sqrt(sum(x * x for x in samples) / len(samples))
            peak = max(abs(x) for x in samples)
            level = 0.78 * _audibility(rms) + 0.22 * _audibility(peak)
            t = start + (offset / 2 + len(samples) / 2) / _HZ
            points.append((round(t * _SCALE), level))
    return points, partial


def _optimize(starts: list[int], weights: list[float], length: int, n: int) -> list[int]:
    """Maximum-weight exactly-n disjoint intervals; uniform candidates guarantee feasibility."""
    size = len(starts)
    back = [bisect.bisect_right(starts, pos - length, 0, i)
            for i, pos in enumerate(starts)]
    prev = [0.] * (size + 1)
    choices = []
    for _ in range(n):
        best = [-math.inf] * (size + 1)
        take = bytearray(size + 1)
        for j in range(1, size + 1):
            v = prev[back[j - 1]] + weights[j - 1]
            if v > best[j - 1]:
                best[j] = v
                take[j] = 1
            else:
                best[j] = best[j - 1]
        prev = best
        choices.append(take)
    result = []
    j = size
    for take in reversed(choices):
        while j > 0 and not take[j]:
            j -= 1
        if not j:
            raise RuntimeError("No feasible clip allocation")
        result.append(j - 1)
        j = back[j - 1]
    return result[::-1]


def suggest_clips(path: Path, duration: float, length: float, count: int) -> list[dict]:
    """Produce up to count disjoint intervals (seconds), in chronological order.

    score is a relative sound-level heuristic in [0,1], not an AI probability;
    uniform fallback suggestions have score zero. At most 24 x 12 seconds of
    audio are decoded at 4 kHz across a recording, under a 35-second subprocess
    budget. A short source yields one whole-file clip. Positive inputs only.
    """
    if not (math.isfinite(duration) and duration > 0 and math.isfinite(length) and length > 0):
        raise ValueError("Длительности должны быть положительными и конечными")
    if isinstance(count, bool) or not isinstance(count, int) or not 1 <= count <= 50:
        raise ValueError("Число клипов должно быть от 1 до 50")
    d = max(1, math.floor(duration * _SCALE))
    w = max(1, min(d, round(length * _SCALE)))
    n = min(count, d // w)
    uniform = _uniform(d, w, n)

    def clip(start: int, score: float, label: str) -> dict:
        return {"start": start / _SCALE, "end": min(duration, (start + w) / _SCALE),
                "score": round(score, 4), "label": label}

    points, partial = _scan(Path(path), duration)
    if not points or max(level for _, level in points) <= _SILENCE:
        label = ("Равномерно: аудио недоступно" if not points else
                 "Равномерно: в проверенных фрагментах тишина")
        return [clip(t, 0., label) for t in uniform]
    levels = [v for _, v in points]
    if max(levels) - min(levels) < 0.018:
        return [clip(t, 0., "Равномерно: громкость почти постоянна") for t in uniform]

    starts = sorted(set(uniform) | {min(d - w, max(0, t - w // 2))
                                    for t, _ in points})
    scores = []
    for start in starts:
        # Prefer events near the middle, retaining preceding and following context.
        # Two to three loud seconds score better than a single loud click.
        vals = sorted((v * (1 - 0.52 * abs(2 * (t - start) / w - 1))
                       for t, v in points if start <= t < start + w), reverse=True)[:3]
        scores.append((0.55 * vals[0] + 0.45 * sum(vals) / len(vals)) if vals else 0.)
    baseline = set(uniform)
    picked = _optimize(starts, [s + (0.000001 if t in baseline else 0.)
                                for t, s in zip(starts, scores)], w, n)
    label = ("По громкости: выборочный анализ" if partial else "По громкости: звуковой акцент")
    return [clip(starts[i], scores[i] if scores[i] > _SILENCE else 0.,
                 label if scores[i] > _SILENCE else "Без выраженного звукового акцента")
            for i in picked]
