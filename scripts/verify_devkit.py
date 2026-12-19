"""Verify the KINETRA development kit itself; not product or OS acceptance."""
from pathlib import Path, PurePosixPath
import hashlib
import sys

ROOT = Path(__file__).resolve().parents[1]
MANDATORY = {
    'README.md', 'AGENTS.md', 'TASK.md', 'SOURCE_INDEX.md', 'CLAUDE_PROMPT.txt',
    'SHARING.md', 'PROVENANCE.md', 'docs/REDACTIONS.md',
    'docs/engineering/10_CONSOLIDATED_SPECIFICATION.md',
    'docs/engineering/12_MASTER_ACCEPTANCE_CRITERIA.md',
    'docs/engineering/08_PROTOTYPES/architecture/spec-core.schema.json',
    'docs/engineering/08_PROTOTYPES/motion/motion_spike.py',
    'docs/research/00_EXECUTIVE_SUMMARY.md',
    'reference/clipdeck/server.py', 'reference/clipdeck/renderer.py',
    'reference/clipdeck/tests/test_e2e.py',
}

def check():
    entries = {}
    for number, line in enumerate((ROOT / 'MANIFEST.sha256').read_text(encoding='utf-8').splitlines(), 1):
        digest, raw = line.split('  ', 1)
        posix = PurePosixPath(raw)
        assert len(digest) == 64 and all(ch in '0123456789abcdef' for ch in digest), f'Bad digest line {number}'
        assert not posix.is_absolute() and '..' not in posix.parts and '\\' not in raw and raw != 'MANIFEST.sha256', raw
        assert raw not in entries, f'Duplicate manifest entry {raw}'
        entries[raw] = digest
    assert MANDATORY <= entries.keys(), 'Missing required manifest entries'
    for name, digest in entries.items():
        p = ROOT.joinpath(*PurePosixPath(name).parts)
        assert p.is_file() and p.resolve().is_relative_to(ROOT) and not p.is_symlink(), f'Invalid path {name}'
        assert hashlib.sha256(p.read_bytes()).hexdigest() == digest, f'Hash mismatch {name}'
    engineering = sum(x.startswith('docs/engineering/') for x in entries)
    research = sum(x.startswith('docs/research/') for x in entries)
    baseline = sum(x.startswith('reference/clipdeck/') for x in entries)
    assert (engineering, research, baseline) == (84, 18, 16), (engineering, research, baseline)
    print(f'PASS: {len(entries)} manifest payloads, Phase 02={engineering}, Phase 01={research}, ClipDeck={baseline}.')
    print('This verifies the development kit, not the future KINETRA application.')

if __name__ == '__main__':
    try:
        check()
    except (AssertionError, OSError, ValueError) as error:
        print(f'FAIL: {error}', file=sys.stderr)
        sys.exit(1)
