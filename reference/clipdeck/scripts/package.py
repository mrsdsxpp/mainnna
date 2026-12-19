"""Build a reproducible, source-only ClipDeck ZIP. No filesystem discovery or network."""
from __future__ import annotations

import argparse
import hashlib
import os
import subprocess
import sys
from pathlib import Path
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
PREFIX = 'ClipDeck/'
# Deliberate allowlist. Do not collect an entire checkout: it may contain user media,
# tokens, personal paths, previous archives, interpreter caches or session data.
FILES = (
    'README.md', 'REPORT.md', 'start.cmd', 'start.sh',
    'server.py', 'renderer.py', 'highlights.py', 'loops.py',
    'web/index.html', 'web/app.css', 'web/app.js',
    'tests/test_highlights.py', 'tests/test_e2e.py', 'tests/test_ui_logic.cjs',
    'qa/QA_REPORT.md',
    'scripts/package.py',
)


def build(output: Path) -> tuple[str, int]:
    raw_out = output.expanduser()
    if raw_out.is_symlink():
        raise ValueError('Refusing to overwrite an output symlink.')
    output = raw_out.resolve()
    if output.suffix.lower() != '.zip':
        raise ValueError('Output must have a .zip extension.')
    payload = {}
    for name in sorted(FILES):
        path = ROOT / name
        if path.resolve(strict=True) != path or not path.is_file():
            raise ValueError(f'Expected an ordinary release file: {name}')
        if path.stat().st_size > 4 * 1024 * 1024:
            raise ValueError(f'Text release file unexpectedly large: {name}')
        data = path.read_bytes()
        if not data or b'\x00' in data:
            raise ValueError(f'Expected nonempty text: {name}')
        data.decode('utf-8')
        payload[name] = data
    output.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.NamedTemporaryFile(prefix='.clipdeck-', dir=output.parent, delete=False) as tmp:
        temporary = Path(tmp.name)
    try:
        with ZipFile(temporary, 'w', compression=ZIP_DEFLATED) as z:
            for name, data in payload.items():
                zi = ZipInfo(PREFIX + name, (2026, 1, 1, 0, 0, 0))
                zi.create_system = 3
                zi.external_attr = (0o100755 if name == 'start.sh' else 0o100644) << 16
                z.writestr(zi, data, compress_type=ZIP_DEFLATED, compresslevel=9)
        with ZipFile(temporary) as z:
            if z.testzip() is not None or z.namelist() != [PREFIX + n for n in payload]:
                raise ValueError('Archive verification failed.')
            for name, data in payload.items():
                if z.read(PREFIX + name) != data:
                    raise ValueError(f'Readback mismatch: {name}')
        digest = hashlib.sha256(temporary.read_bytes()).hexdigest()
        os.replace(temporary, output)
        return digest, len(payload)
    finally:
        temporary.unlink(missing_ok=True)


def clean_room(archive: Path, ui_logic: bool = False) -> None:
    """Only called on our newly built, allowlisted archive; never extract user ZIPs."""
    with tempfile.TemporaryDirectory(prefix='clipdeck-release-') as name:
        scratch = Path(name)
        project = scratch / 'ClipDeck'
        with ZipFile(archive) as z:
            if set(z.namelist()) != {PREFIX + n for n in FILES} or z.testzip() is not None:
                raise ValueError('Unexpected archive contents.')
            z.extractall(scratch)
        alternate = scratch / 'rebuilt.zip'
        def run(*cmd):
            subprocess.run(cmd, check=True, cwd=project, timeout=600)
        run(sys.executable, 'scripts/package.py', str(alternate))
        if alternate.read_bytes() != archive.read_bytes():
            raise ValueError('The rebuild was not byte-identical.')
        if os.name == 'nt':
            run('cmd.exe', '/d', '/c', 'start.cmd', '--help')
        else:
            run('sh', 'start.sh', '--help')
        run(sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_highlights.py')
        run(sys.executable, 'tests/test_e2e.py', *(['--ui-logic'] if ui_logic else []))
        print('Extract / rebuild / launcher / highlights / E2E: PASS')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, nargs='?', default=ROOT / 'dist' / 'ClipDeck.zip')
    parser.add_argument('--test', action='store_true', help='rebuild and run tests in a clean extracted copy')
    parser.add_argument('--ui-logic', action='store_true', help='include Node.js UI logic in clean-room tests')
    args = parser.parse_args()
    digest, count = build(args.output)
    print(f'{args.output.name}: {count} files; SHA256 {digest}', flush=True)
    if args.test or args.ui_logic:
        clean_room(args.output.expanduser().resolve(), args.ui_logic)
