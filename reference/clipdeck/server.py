"""Loopback-only local video editor API; no accounts or network media inputs."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import json
import math
import mimetypes
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlsplit
from uuid import uuid4
import webbrowser

BASE = Path(__file__).resolve().parent
WEB = BASE / "web"
ID = r"[0-9a-f]{32}"
MIB = 1024**2
GIB = 1024**3
MAX_UPLOAD = 8 * GIB
MAX_CLIP = 600
LOOP_STYLES = ("neon", "orbit", "tiles")
FORMATS = {"mov": (".mp4", "video/mp4"), "matroska": (".mkv", "video/x-matroska"),
           "avi": (".avi", "video/x-msvideo"), "mpegts": (".ts", "video/mp2t"),
           "mpeg": (".mpg", "video/mpeg"), "flv": (".flv", "video/x-flv"),
           "ogg": (".ogv", "video/ogg"), "asf": (".wmv", "video/x-ms-wmv")}
NO_CONSOLE = getattr(subprocess, "CREATE_NO_WINDOW", 0)


class Fault(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def num(obj, key, default=None):
    value = obj.get(key, default)
    if type(value) not in (int, float) or not math.isfinite(value):
        raise Fault(400, f"Неверное число: {key}")
    return value


def probe(path, display_name):
    if not shutil.which("ffprobe"):
        raise Fault(503, "Не найден ffprobe. Установите FFmpeg вместе с ffprobe.")
    try:
        proc = subprocess.run(
            ["ffprobe", "-v", "error", "-protocol_whitelist", "file",
             "-format_whitelist", ",".join(FORMATS), "-show_entries",
             "format=format_name,duration:stream=codec_type,width,height,duration:stream_disposition=attached_pic:stream_side_data=rotation",
             "-of", "json", str(path)], capture_output=True, timeout=60, creationflags=NO_CONSOLE)
        if proc.returncode:
            raise ValueError()
        result = json.loads(proc.stdout)
        streams = result["streams"]
        video = next(s for s in streams if s.get("codec_type") == "video"
                     and not s.get("disposition", {}).get("attached_pic"))
        width, height = int(video["width"]), int(video["height"])
        rotation = next((int(d["rotation"]) for d in video.get("side_data_list", []) if "rotation" in d), 0)
        if rotation % 180 == 90:
            width, height = height, width
        f = result["format"]
        duration = float(video.get("duration") or f["duration"])
        if not math.isfinite(duration) or duration <= 0 or duration > 7 * 86400 or min(width, height) <= 0 or width * height > 67108864:
            raise ValueError()
        fmt = next(k for k in f["format_name"].split(",") if k in FORMATS)
        ext, mime = FORMATS[fmt]
        if fmt == "matroska" and display_name.lower().endswith(".webm"):
            ext, mime = ".webm", "video/webm"
        elif fmt == "mov" and display_name.lower().endswith(".mov"):
            ext, mime = ".mov", "video/quicktime"
        return dict(width=width, height=height, duration=duration,
                    has_audio=any(s.get("codec_type") == "audio" for s in streams)), ext, mime
    except subprocess.TimeoutExpired:
        raise Fault(422, "Не удалось прочитать видеозапись за 60 секунд.") from None
    except (ValueError, StopIteration, KeyError, TypeError, IndexError, OSError):
        raise Fault(422, "Не удалось открыть видео. Выберите локальную запись с видеодорожкой и известной длительностью.") from None


class Studio:
    def __init__(self, data_dir):
        if data_dir is not None:
            data_dir.mkdir(parents=True, exist_ok=True)
        self.session = tempfile.TemporaryDirectory(prefix="vertical-cut-", dir=data_dir)
        self.root = Path(self.session.name).resolve()
        self.media, self.jobs = {}, {}
        self.lock = threading.RLock()
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="encoder")
        self.readers = self.previews = self.uploads = self.analyses = self.reserved = 0

    def media_entry(self, ident):
        if not isinstance(ident, str) or ident not in self.media:
            raise Fault(404, "Видеозапись не найдена. Импортируйте её заново.")
        return self.media[ident]

    @contextmanager
    def busy(self, key, limit=None):
        with self.lock:
            if limit is not None and getattr(self, key) >= limit:
                raise Fault(429, "Уже выполняется другая операция. Дождитесь её завершения.")
            setattr(self, key, getattr(self, key) + 1)
        try:
            yield
        finally:
            with self.lock:
                setattr(self, key, getattr(self, key) - 1)

    def upload(self, handler, length, kind, name):
        uid = uuid4().hex
        with self.busy("uploads", 2):
            with self.lock:
                if len(self.media) >= 128:
                    raise Fault(409, "Сеанс заполнен. Сохраните результаты и очистите рабочую папку.")
                if shutil.disk_usage(self.root).free < self.reserved + length + 64 * MIB:
                    raise Fault(507, "Недостаточно места для импорта в рабочей папке.")
                self.reserved += length
            path = self.root / (uid + ".part")
            try:
                with path.open("xb") as out:
                    remain = length
                    while remain:
                        chunk = handler.rfile.read(min(MIB, remain))
                        if not chunk:
                            raise Fault(400, "Загрузка прервалась. Попробуйте ещё раз.")
                        out.write(chunk)
                        remain -= len(chunk)
                meta, ext, mime = probe(path, name)
                target = self.root / (uid + ext)
                path.replace(target)
                info = dict(meta, id=uid, name=name, kind=kind, url=f"/api/media/{uid}")
                with self.lock:
                    self.media[uid] = (target, mime, info)
                return info
            finally:
                with self.lock:
                    self.reserved -= length
                path.unlink(missing_ok=True)

    def clear(self):
        with self.lock:
            if self.readers or self.previews or self.uploads or self.analyses or any(
                    j["status"] in ("queued", "running") for j in self.jobs.values()):
                raise Fault(409, "Дождитесь окончания обработки, просмотра или скачивания.")
            # This private session is the only directory ever removed. Original user files stay intact.
            for path in self.root.iterdir():
                if path.is_file() or path.is_symlink():
                    path.unlink()
                elif path.is_dir():
                    shutil.rmtree(path)
            self.jobs.clear()
            self.media.clear()

    def queue(self, body):
        with self.lock:
            if not shutil.which("ffmpeg"):
                raise Fault(503, "Не найден FFmpeg.")
            if sum(v["status"] in ("running", "queued") for v in self.jobs.values()) >= 8:
                raise Fault(429, "Очередь заполнена. Дождитесь готовности клипа.")
            if len(self.jobs) >= 256:
                raise Fault(409, "Сохраните готовые клипы и очистите сеанс.")
            top, _, info = self.media_entry(body.get("media_id"))
            lower_id = body.get("lower_id")
            lower = self.media_entry(lower_id)[0] if lower_id not in (None, "") else None
            start, end = num(body, "start"), num(body, "end")
            end = min(end, info["duration"]) if end <= info["duration"] + .05 else end
            if not 0 <= start < end <= info["duration"] or not 1 / 30 - 1e-8 <= end - start <= MAX_CLIP + .00001:
                raise Fault(400, f"Проверьте границы отрезка: максимум {MAX_CLIP} секунд, внутри записи.")
            split = num(body, "split", .62)
            if not .2 <= split <= .85:
                raise Fault(400, "Доля верхнего видео вне допустимых границ.")
            framing, loop = body.get("framing", "cover"), body.get("loop", "neon")
            if framing not in ("cover", "contain"):
                raise Fault(400, "Неизвестный режим кадрирования.")
            if loop not in LOOP_STYLES:
                raise Fault(400, "Неизвестный фон.")
            if shutil.disk_usage(self.root).free < 64 * MIB:
                raise Fault(507, "Недостаточно места для экспорта.")
            uid = uuid4().hex
            self.jobs[uid] = {"id": uid, "status": "queued", "progress": 0}
            self.pool.submit(self.encode, uid, top, lower, start, end, split, framing, loop)
            return {"id": uid}

    def encode(self, uid, top, lower, start, end, split, framing, loop):
        out = self.root / ("clip-" + uid + ".mp4")
        def update(pct):
            with self.lock:
                self.jobs[uid]["progress"] = max(self.jobs[uid]["progress"], min(99, max(0, int(pct))))
        try:
            with self.lock:
                self.jobs[uid]["status"] = "running"
            from renderer import render_clip
            render_clip(top, lower, out, start, end, split=split, framing=framing, loop=loop, progress=update)
            if not out.is_file() or not out.stat().st_size:
                raise RuntimeError("Рендер не создал видео.")
            with self.lock:
                self.jobs[uid].update(status="done", progress=100, url=f"/api/jobs/{uid}/download")
        except Exception as exc:
            with self.lock:
                out.unlink(missing_ok=True)
                self.jobs[uid].update(status="error", error=str(exc)[:650] or "Не удалось выполнить рендер.")
            traceback.print_exc()

    def close(self):
        self.pool.shutdown(wait=True)
        self.session.cleanup()


def selected_range(value, size):
    if not value:
        return 0, size - 1
    m = re.fullmatch(r"bytes=([0-9]{0,20})-([0-9]{0,20})", value.strip())
    if not m or not any(m.groups()) or size == 0:
        raise ValueError()
    first, last = m.groups()
    if not first:
        if int(last) <= 0:
            raise ValueError()
        return max(size - int(last), 0), size - 1
    start = int(first)
    end = min(int(last), size - 1) if last else size - 1
    if start >= size or end < start:
        raise ValueError()
    return start, end


class LocalServer(ThreadingHTTPServer):
    daemon_threads = False  # allow in-flight uploads and reads to finish before cleanup
    allow_reuse_address = True

    def get_request(self):
        sock, addr = super().get_request()
        sock.settimeout(45)
        return sock, addr

    @property
    def hosts(self):
        port = self.server_address[1]
        hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
        return hosts | ({"127.0.0.1", "localhost"} if port == 80 else set())


class Handler(BaseHTTPRequestHandler):
    server_version = "VerticalCut/1.0"
    sys_version = ""

    def end_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; media-src 'self' blob:; connect-src 'self'; font-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        super().end_headers()

    def reply(self, body, status=200):
        data = json.dumps(body, ensure_ascii=False, allow_nan=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def serve_file(self, path, mime, filename=None):
        with path.open("rb") as file:
            size = os.fstat(file.fileno()).st_size
            rng = self.headers.get("Range")
            try:
                first, last = selected_range(rng, size)
            except ValueError:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            remain = last - first + 1
            self.send_response(206 if rng else 200)
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Length", str(remain))
            self.send_header("Content-Type", mime)
            if filename:
                self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
            if rng:
                self.send_header("Content-Range", f"bytes {first}-{last}/{size}")
            self.end_headers()
            if self.command == "HEAD":
                return
            file.seek(first)
            while remain > 0:
                data = file.read(min(remain, 256 * 1024))
                if not data:
                    return
                self.wfile.write(data)
                remain -= len(data)

    def size(self, bound):
        lengths = self.headers.get_all("Content-Length") or []
        if len(lengths) != 1 or self.headers.get("Transfer-Encoding"):
            raise Fault(411, "Требуется точный размер запроса.")
        if not re.fullmatch(r"[0-9]{1,15}", lengths[0]):
            raise Fault(400, "Недопустимый размер запроса.")
        n = int(lengths[0])
        if n > bound:
            raise Fault(413, "Слишком большой файл или запрос. Максимум для видео: 8 ГиБ.")
        if not n:
            raise Fault(400, "Получен пустой запрос.")
        return n

    def read_json(self):
        if self.headers.get_content_type() != "application/json":
            raise Fault(415, "Требуется JSON.")
        try:
            body = json.loads(self.rfile.read(self.size(16 * 1024)))
            if not isinstance(body, dict):
                raise ValueError()
            return body
        except (ValueError, RecursionError, UnicodeError):
            raise Fault(400, "Повреждён JSON-запрос.") from None

    def check_request(self):
        hosts = self.headers.get_all("Host") or []
        if len(hosts) != 1 or hosts[0].lower() not in self.server.hosts:
            raise Fault(403, "Этот сервер доступен только на localhost.")
        return hosts[0].lower()

    def same_site(self, host):
        origin = self.headers.get("Origin")
        if origin is not None and origin.lower() != "http://" + host:
            raise Fault(403, "Запрос с другой страницы запрещён.")
        if self.headers.get("Sec-Fetch-Site", "").lower() in ("cross-site", "same-site"):
            raise Fault(403, "Запрос с другой страницы запрещён.")

    def route(self):
        host = self.check_request()
        if self.command == "POST":
            self.same_site(host)
        parts = urlsplit(self.path)
        if parts.netloc or parts.scheme or not self.path.startswith("/") or self.path.startswith("//"):
            raise Fault(400, "Недопустимый адрес.")
        path = unquote(parts.path)
        state = self.server.studio
        if self.command in ("GET", "HEAD"):
            if path == "/api/health":
                ff = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))
                return self.reply({"ok": True, "ffmpeg": ff, "max_upload": MAX_UPLOAD, "max_clip": MAX_CLIP})
            if path.startswith("/api/loops/"):
                style = path.removeprefix("/api/loops/")
                if style not in LOOP_STYLES:
                    raise Fault(404, "Такая сцена не найдена.")
                # The first request may generate a file: disallow foreign pages from
                # initiating this work, but permit commands from local native clients.
                self.same_site(host)
                if not shutil.which("ffmpeg"):
                    raise Fault(503, "Не найден FFmpeg.")
                from loops import ensure_loop
                # ensure_loop serializes per style and writes atomically. Use the
                # same private cache as the encoder and prevent clear while serving.
                with state.busy("previews", 12):
                    src = ensure_loop(style, state.root / ".loop-cache")
                    return self.serve_file(src, "video/mp4")
            m = re.fullmatch(r"/api/media/(" + ID + ")", path)
            if m:
                with state.busy("readers"):
                    with state.lock:
                        src, mime, _ = state.media_entry(m[1])
                    return self.serve_file(src, mime)
            m = re.fullmatch(r"/api/jobs/(" + ID + ")(/download)?", path)
            if m:
                with state.busy("readers"):
                    with state.lock:
                        if m[1] not in state.jobs:
                            raise Fault(404, "Задание не найдено.")
                        job = state.jobs[m[1]].copy()
                    if not m[2]:
                        return self.reply(job)
                    if job["status"] != "done":
                        raise Fault(409, "Экспорт пока не готов.")
                    return self.serve_file(state.root / ("clip-" + m[1] + ".mp4"), "video/mp4",
                                           "vertical-cut-" + m[1][:10] + ".mp4")
            if path.startswith("/api/"):
                raise Fault(404, "Неизвестный адрес API.")
            if path == "/":
                path = "/index.html"
            if "\\" in path or "\x00" in path or ":" in path or ".." in path.split("/"):
                raise Fault(404, "Страница не найдена.")
            candidate = (WEB / path.lstrip("/")).resolve()
            if WEB.resolve() not in candidate.parents or not candidate.is_file():
                raise Fault(404, "Страница не найдена.")
            mime = {".js": "text/javascript", ".css": "text/css", ".html": "text/html",
                    ".svg": "image/svg+xml"}.get(candidate.suffix.lower()) or mimetypes.guess_type(str(candidate))[0] or "application/octet-stream"
            return self.serve_file(candidate, mime)
        if path == "/api/media":
            qs = parse_qs(parts.query, max_num_fields=16)
            kind = (qs.get("kind") or ["main"])[0]
            if kind not in ("main", "lower"):
                raise Fault(400, "Неизвестный тип дорожки.")
            name = (qs.get("name") or ["video"])[0]
            name = re.split(r"[/\\]", name)[-1]
            name = "".join(c for c in name if c.isprintable())[:220] or "video"
            length = self.size(MAX_UPLOAD)
            return self.reply(state.upload(self, length, kind, name), 201)
        if path not in ("/api/jobs", "/api/clear", "/api/highlights"):
            raise Fault(404, "Неизвестный адрес API.")
        body = self.read_json()
        if path == "/api/jobs":
            return self.reply(state.queue(body), 202)
        if path == "/api/clear":
            state.clear()
            return self.reply({"ok": True})
        with state.busy("analyses", 1):
            with state.lock:
                src, _, info = state.media_entry(body.get("media_id"))
            length, count = num(body, "length", 30), num(body, "count", 3)
            if not 0 < length <= MAX_CLIP or not isinstance(count, int) or not 1 <= count <= 12:
                raise Fault(400, "Проверьте длину отрезка и количество вариантов.")
            from highlights import suggest_clips
            clips = suggest_clips(src, info["duration"], length, count)
            return self.reply({"clips": clips})

    def dispatch(self):
        try:
            self.route()
        except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError, socket.timeout):
            self.close_connection = True
        except Exception as exc:
            self.close_connection = True
            if isinstance(exc, Fault):
                status, msg = exc.status, str(exc)
            elif isinstance(exc, FileNotFoundError):
                status, msg = 404, "Файл не найден."
            elif isinstance(exc, (ValueError, OverflowError)):
                status, msg = 400, "Неверные параметры запроса."
            elif isinstance(exc, OSError) and exc.errno == 28:
                status, msg = 507, "В рабочей папке закончилось место."
            else:
                traceback.print_exc()
                status, msg = 500, "Ошибка обработки. Подробности в окне приложения."
            try:
                self.reply({"error": msg}, status)
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, socket.timeout):
                pass

    do_POST = do_GET = do_HEAD = dispatch

    def log_request(self, code="-", size="-"):
        # Keep the user's input filenames out of request logs.
        self.log_message("%s %s [%s]", self.command, self.path.split("?", 1)[0], code)


def main():
    parser = argparse.ArgumentParser(description="Локальный редактор вертикальных клипов")
    parser.add_argument("--port", type=int, default=8765, help="порт localhost (по умолчанию 8765)")
    parser.add_argument("--no-browser", action="store_true", help="не открывать браузер")
    parser.add_argument("--data-dir", type=Path, help="родительская папка временного рабочего сеанса")
    args = parser.parse_args()
    if not 0 <= args.port <= 65535:
        parser.error("Номер порта должен быть в диапазоне 0–65535.")
    if (BASE / "bin").is_dir():
        os.environ["PATH"] = str(BASE / "bin") + os.pathsep + os.environ.get("PATH", "")
    try:
        httpd = LocalServer(("127.0.0.1", args.port), Handler)
    except OSError as exc:
        print(f"Не удалось открыть локальный порт {args.port}: {exc}", file=sys.stderr)
        return 1
    with httpd:
        studio = Studio(args.data_dir)
        httpd.studio = studio
        url = f"http://127.0.0.1:{httpd.server_port}/"
        print(f"Vertical Cut: {url}\nОставьте это окно открытым. Остановка: Ctrl+C.", flush=True)
        if not args.no_browser:
            threading.Timer(.3, webbrowser.open, args=(url,)).start()
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            httpd.server_close()
            studio.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
