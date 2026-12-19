#!/bin/sh
# Portable launcher. Does not install anything or open a remote URL.
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cd "$ROOT"
if [ -d "$ROOT/bin" ]; then PATH="$ROOT/bin:$PATH"; export PATH; fi
if command -v python3 >/dev/null 2>&1 && python3 -c 'import sys; sys.exit(sys.version_info < (3,10))' 2>/dev/null; then
  PY=python3
elif command -v python >/dev/null 2>&1 && python -c 'import sys; sys.exit(sys.version_info < (3,10))' 2>/dev/null; then
  PY=python
else
  printf '%s\n' 'ClipDeck needs Python 3.10+; see README.md.' >&2; exit 1
fi
for tool in ffmpeg ffprobe; do
  if ! command -v "$tool" >/dev/null 2>&1; then printf '%s\n' "Missing $tool. See README.md (FFmpeg)." >&2; exit 1; fi
done
exec "$PY" "$ROOT/server.py" "$@"
