"""Frame-accurate, two-panel local MP4 renderer for Vertical Cut (stdlib + FFmpeg)."""
from __future__ import annotations

import json
import math
import os
import shutil
import subprocess
import tempfile
import threading
from collections import deque
from pathlib import Path
from typing import Callable

WIDTH, HEIGHT, FPS = 1080, 1920, 30
_NO_CONSOLE = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def _tool(name: str) -> str:
    location = shutil.which(os.environ.get(name.upper() + "_PATH") or name)
    if not location:
        raise RuntimeError(f"Не найден {name}. Установите FFmpeg и добавьте его папку bin в PATH.")
    return location


def _media(path: Path) -> tuple[dict, dict, dict | None]:
    # Only allow self-contained local media, never URLs, remote manifests or playlists.
    # An explicit demuxer list prevents nested-file demuxers (e.g. HLS/concat).
    command = [_tool("ffprobe"), "-v", "error", "-protocol_whitelist", "file",
               "-format_whitelist", _FORMATS, "-show_entries",
               "format=duration,start_time:stream=index,codec_type,width,height,start_time,duration:stream_disposition=attached_pic",
               "-of", "json", str(path)]
    try:
        proc = subprocess.run(command, capture_output=True, timeout=60, check=False, creationflags=_NO_CONSOLE)
        if proc.returncode:
            raise ValueError(f"Не удалось прочитать видео «{path.name}»: {proc.stderr.decode('utf-8','replace')[-600:]}")
        meta = json.loads(proc.stdout)
        streams = meta.get("streams", [])
        video = next((s for s in streams if s.get("codec_type") == "video"
                      and not s.get("disposition", {}).get("attached_pic")
                      and s.get("width", 0) > 0 and s.get("height", 0) > 0), None)
        if video is None:
            raise ValueError(f"В файле «{path.name}» нет видеодорожки.")
        return (meta.get("format", {}), video,
                next((s for s in streams if s.get("codec_type") == "audio"), None))
    except subprocess.TimeoutExpired as e:
        raise RuntimeError(f"Истекло время проверки «{path.name}».") from e


_FORMATS = "mov,matroska,webm,avi,mpegts,mpeg,flv,asf,ogg,mxf,hevc,h264"


def _number(value, label: str) -> float:
    try:
        n = float(value)
    except (ValueError, TypeError, OverflowError):
        raise ValueError(f"Некорректное значение: {label}.") from None
    if not math.isfinite(n):
        raise ValueError(f"Неконечное значение: {label}.")
    return n


def _duration(value):
    try:
        n = float(value)
        return n if math.isfinite(n) and n >= 0 else None
    except (ValueError, TypeError, OverflowError):
        return None


def _file(value) -> Path:
    p = Path(value).expanduser().resolve(strict=True)
    if not p.is_file():
        raise ValueError(f"Нужен обычный видеофайл: {p.name}")
    return p


def _panel(height: int, framing: str) -> str:
    ratio = f"({WIDTH}/{height})"
    # Honour anamorphic sources. Cover crops before scaling, avoiding enormous
    # intermediates for panoramas. Autorotation is performed by FFmpeg on decode.
    pixel = "if(gt(sar,0),sar,1)"
    dar = f"(iw*{pixel}/ih)"
    if framing == "cover":
        resize = (f"crop=w='max(1,min(iw,ih*{ratio}/{pixel}))':h='max(1,min(ih,iw*{pixel}/{ratio}))':exact=1,"
                  f"scale={WIDTH}:{height}:flags=bicubic,setsar=1")
    else:
        resize = (f"scale=w='if(gte({dar},{ratio}),{WIDTH},max(2,2*round({height}*{dar}/2)))':"
                  f"h='if(gte({dar},{ratio}),max(2,2*round({WIDTH}/{dar}/2)),{height})':flags=bicubic,"
                  f"setsar=1,pad={WIDTH}:{height}:(ow-iw)/2:(oh-ih)/2:color=black")
    return f"fps=fps={FPS}:start_time=0,{resize},format=yuv420p"


def render_clip(main: Path, lower: Path | None, output: Path, start: float,
                end: float, split: float = .62, framing: str = "cover",
                loop: str = "neon", progress: Callable[[float], None] | None = None) -> Path:
    """Render [start,end) from main, with the muted lower clip looping from zero.

    split = fraction of output height occupied by main. If no lower is supplied,
    materialise a built-in loop via loops.ensure_loop. A clip with no source audio
    stays silent (no audio stream). Output video timing is quantised to 1/30 s.
    Progress is monotonically 0..100. Writes atomically, retaining any old file if
    rendering fails. Calls do not publish or upload anything.
    """
    s, e = _number(start, "начало"), _number(end, "конец")
    split = _number(split, "разделитель")
    if s < 0 or e <= s or e - s < 1 / FPS - 1e-8:
        raise ValueError("Отрезок должен начинаться не раньше нуля и длиться хотя бы один кадр (1/30 с).")
    if not 0 < split < 1 or framing not in ("cover", "contain"):
        raise ValueError("Нужны 0 < split < 1 и режим cover или contain.")
    main = _file(main)
    output = Path(output).expanduser().absolute()
    if output.suffix.lower() != ".mp4" or output.is_symlink() or output.is_dir():
        raise ValueError("Результат должен быть обычным файлом .mp4.")
    output.parent.mkdir(parents=True, exist_ok=True)
    output = output.resolve()
    if output == main or (output.exists() and output.samefile(main)):
        raise ValueError("Нельзя перезаписывать исходник результатом.")
    ffmpeg = _tool("ffmpeg")
    fmt, vmain, amain = _media(main)
    duration = _duration(fmt.get("duration"))
    # Some transport streams start at a nonzero timestamp: duration is already
    # relative to the beginning of playback; never subtract start_time from it.
    if duration is not None and (s >= duration or e > duration + 1/FPS + 1e-6):
        raise ValueError(f"Отрезок выходит за пределы исходника ({duration:.3f} с).")
    vdur = _duration(vmain.get("duration"))
    if vdur is not None:
        try:
            video_end = float(vmain.get("start_time", 0)) - float(fmt.get("start_time", 0)) + vdur
        except (ValueError, TypeError):
            video_end = None
        if video_end is not None and s >= video_end:
            raise ValueError("Этот отрезок начинается после окончания видеодорожки.")
    if lower is None:
        from loops import ensure_loop
        lower = ensure_loop(loop, output.parent / ".loop-cache")
    lower = _file(lower)
    if output == lower or (output.exists() and output.samefile(lower)):
        raise ValueError("Нельзя перезаписывать нижний видеоряд.")
    _, vlower, _ = _media(lower)
    seconds = e - s
    ts = f"{seconds:.9f}"
    top = max(2, min(HEIGHT - 2, 2 * round(split * HEIGHT / 2)))
    graph = (f"[0:{vmain['index']}]{_panel(top, framing)},tpad=stop_mode=clone:stop=-1[t];"
             f"[1:{vlower['index']}]{_panel(HEIGHT-top,'cover')}[b];"
             "[t][b]vstack=inputs=2:shortest=1[v]")
    if amain:
        # Keep audio in the input timeline rather than resetting it to STARTPTS:
        # first_pts=0 inserts silence for late audio, trims pre-roll. Explicit
        # zero-volume bed also supports excerpts outside a shorter audio track.
        graph += (f";anullsrc=r=48000:cl=stereo,atrim=duration={ts}[sil];"
                  f"[0:{amain['index']}]aresample=48000:async=1:first_pts=0,"
                  "aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo[a0];"
                  "[sil][a0]amix=inputs=2:duration=first:normalize=0[a]")
    args = [ffmpeg, "-hide_banner", "-nostdin", "-loglevel", "error", "-nostats", "-y",
            "-progress", "pipe:1", "-filter_complex_threads", "2"]
    input_args = ["-protocol_whitelist", "file", "-format_whitelist", _FORMATS, "-threads", "2"]
    args += [*input_args, "-ss", f"{s:.9f}", "-i", str(main),
             *input_args, "-stream_loop", "-1", "-i", str(lower),
             "-filter_complex", graph, "-map", "[v]"]
    if amain:
        args += ["-map", "[a]", "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2"]
    args += ["-map_metadata", "-1", "-map_chapters", "-1", "-t", ts, "-c:v", "libx264",
             "-threads:v", "3", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p",
             "-r", str(FPS), "-movflags", "+faststart", "-f", "mp4"]
    last = -1.0

    def emit(value):
        nonlocal last
        if progress and value > last:
            progress(value)
            last = value

    emit(0.0)
    fd, part = tempfile.mkstemp(prefix=".vertical-cut-", suffix=".mp4", dir=output.parent)
    os.close(fd)
    try:
        with subprocess.Popen([*args, part], stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                              encoding="utf-8", errors="replace", bufsize=1, creationflags=_NO_CONSOLE) as proc:
            assert proc.stdout is not None
            errors: deque[str] = deque(maxlen=10)
            expired = threading.Event()

            def timeout():
                expired.set()
                if proc.poll() is None:
                    proc.kill()

            timer = threading.Timer(max(300.0, seconds*30), timeout)
            timer.daemon = True
            timer.start()
            try:
                for line in proc.stdout:
                    line = line.strip()
                    if line.startswith("out_time_us="):
                        val = line.partition("=")[2]
                        if val.lstrip("-").isdigit():
                            emit(min(99.9, max(0.0, 100*int(val) / (seconds*1_000_000))))
                    elif "=" not in line or line.startswith("["):
                        errors.append(line[:400])
                code = proc.wait()
            finally:
                timer.cancel()
                if proc.poll() is None:
                    proc.kill()
                    proc.wait()
                proc.stdout.close()
            if expired.is_set():
                raise RuntimeError("Рендер превысил допустимое время и остановлен.")
            if code or os.path.getsize(part) == 0:
                raise RuntimeError("Ошибка FFmpeg: " + (" ".join(errors)[-1200:] or f"код {code}"))
        # Some damaged files contain stream headers but no decodable frames.
        # Probe the completed temp file before replacing a previous good export.
        _, final_video, final_audio = _media(Path(part))
        video_length = _duration(final_video.get("duration"))
        if ((final_video["width"], final_video["height"]) != (WIDTH, HEIGHT)
                or video_length is None or abs(video_length-seconds) > 1/FPS + .002
                or bool(final_audio) != bool(amain)):
            raise RuntimeError("Проверка результата не пройдена: дорожки или длительность не совпали.")
        os.replace(part, output)
    finally:
        try:
            os.unlink(part)
        except FileNotFoundError:
            pass
    emit(100.0)
    return output
