import array
import math
from pathlib import Path
import random
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import wave

import highlights


class HighlightsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def signal(self, name, seconds, loud_sections):
        path = self.root / name
        hz = 4000
        data = array.array("h")
        for i in range(math.ceil(seconds * hz)):
            gain = 23000 if any(lo <= i / hz < hi for lo, hi in loud_sections) else 0
            data.append(round(gain * math.sin(2 * math.pi * 250 * i / hz)))
        if sys.byteorder != "little":
            data.byteswap()
        with wave.open(str(path), "wb") as target:
            target.setparams((1, 2, hz, len(data), "NONE", "not compressed"))
            target.writeframes(data.tobytes())
        return path

    def assertBounds(self, clips, duration):
        last_end = 0.
        for clip in clips:
            self.assertGreaterEqual(clip["start"], last_end)
            self.assertGreater(clip["end"], clip["start"])
            self.assertLessEqual(clip["end"], duration)
            self.assertTrue(0 <= clip["score"] <= 1)
            last_end = clip["end"]

    def test_find_two_loud_moments(self):
        if not shutil.which("ffmpeg"):
            self.skipTest("requires FFmpeg on PATH")
        path = self.signal("two.wav", 26, [(4, 7), (18, 21)])
        clips = highlights.suggest_clips(path, 26., 6., 2)
        self.assertBounds(clips, 26.)
        for t, c in zip((5.5, 19.5), clips, strict=True):
            self.assertTrue(c["start"] <= t <= c["end"], clips)
            self.assertGreater(c["score"], .6)
            self.assertIn("громкости", c["label"])

    def test_silence_spacing_and_determinism(self):
        if not shutil.which("ffmpeg"):
            self.skipTest("requires FFmpeg on PATH")
        p = self.signal("silence.wav", 15, [])
        clips = highlights.suggest_clips(p, 15, 3, 3)
        self.assertEqual([x["start"] for x in clips], [0, 6, 12])
        self.assertTrue(all(c["score"] == 0 and "тишина" in c["label"] for c in clips))
        self.assertEqual(clips, highlights.suggest_clips(p, 15, 3, 3))

    def test_video_only_fallback(self):
        if not shutil.which("ffmpeg"):
            self.skipTest("requires FFmpeg on PATH")
        p = self.root / "silent.mkv"
        subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-f", "lavfi",
                        "-i", "color=s=32x32:r=1", "-t", "4", "-c:v", "ffv1", str(p)],
                       check=True, timeout=6)
        c = highlights.suggest_clips(p, 4, 5, 3)
        self.assertEqual([(v["start"], v["end"]) for v in c], [(0., 4.)])
        self.assertIn("аудио недоступно", c[0]["label"])

    def test_invalid_args(self):
        for d, length, count in [(0, 2, 1), (float("nan"), 3, 1), (4, float("inf"), 1),
                                 (4, 3, 0), (3, 3, True), (3, 3, 100000)]:
            with self.assertRaises(ValueError):
                highlights.suggest_clips(self.root / "missing", d, length, count)

    def test_invalid_audio_budget(self):
        p = self.root / "placeholder.wav"
        p.touch()
        with patch("highlights.shutil.which", return_value="ffmpeg"), \
             patch("highlights.subprocess.run", side_effect=subprocess.TimeoutExpired("ffmpeg", 6)) as run:
            clips = highlights.suggest_clips(p, 3600, 12, 4)
        self.assertEqual(run.call_count, 1)
        self.assertTrue(0 < run.call_args.kwargs["timeout"] <= 6)
        self.assertEqual(len(clips), 4)
        self.assertTrue(all(c["score"] == 0 for c in clips))

    def test_long_file_coverage_bounded(self):
        windows = highlights._sample_windows(10 * 3600)
        self.assertEqual(len(windows), 24)
        self.assertEqual(sum(span for _, span in windows), 288)
        self.assertEqual(windows[0][0], 0)
        self.assertEqual(sum(windows[-1]), 36000)

    def test_cardinality_and_nonoverlap_under_tight_packing(self):
        rng = random.Random(19)
        for _ in range(60):
            duration = rng.uniform(0.5, 40)
            length = rng.uniform(.12, 12)
            count = rng.randint(1, 12)
            points = [(int(t * 500000), rng.random()) for t in range(int(duration * 2))]
            with patch("highlights._scan", return_value=(points, False)):
                clips = highlights.suggest_clips(Path("synthetic"), duration, length, count)
            self.assertEqual(len(clips), max(1, min(count, int(duration / length))))
            self.assertBounds(clips, duration)


if __name__ == "__main__":
    unittest.main()
