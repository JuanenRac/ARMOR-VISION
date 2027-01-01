# ARMOR-VISION - tests/test_cuts_and_damaged_files.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>. GPL-3.0-or-later.
"""Cut answers and an audit log whose last line was cut."""
from __future__ import annotations

import http.client
import sys
import atexit
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from armor_vision import context_sync, delivery, phase2  # noqa: E402
import threading
from armor_vision import video_source as vs  # noqa: E402
from armor_vision.recording import ClipPlanner, RecordingSettings  # noqa: E402
from armor_vision.sources import FileSource, SourceError  # noqa: E402


def _scratch() -> str:
    """A folder of its own that is removed when the tests of the program end."""
    folder = tempfile.mkdtemp()
    atexit.register(shutil.rmtree, folder, True)
    return folder

BROKEN = (http.client.IncompleteRead(b"{", 100), http.client.BadStatusLine("x"))


class CutAnswerTests(unittest.TestCase):
    def test_a_cut_context_answer_is_a_sync_error(self) -> None:
        settings = mock.Mock(max_bytes=100, timeout_s=1)
        for broken in BROKEN:
            opener = mock.Mock()
            opener.open.side_effect = broken
            with self.assertRaises(context_sync.SyncError):
                context_sync._call(opener, mock.Mock(host="h"), settings)

    def test_a_cut_delivery_answer_is_not_reached(self) -> None:
        for broken in BROKEN:
            opener = mock.Mock()
            opener.open.side_effect = broken
            with mock.patch.object(delivery.urllib.request, "build_opener", return_value=opener):
                self.assertEqual(delivery.http_post("http://127.0.0.1:1", b"{}", "t", 1), 0)


class DamagedFileTests(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def test_an_audit_log_with_a_cut_last_line_goes_on(self) -> None:
        path = self.folder / "audit.log"
        actor = phase2.Actor("someone", "operator")
        first = phase2.AuditLog(str(path))
        first.record(actor, "read", "plates")
        first.record(actor, "read", "plates")
        raw = path.read_bytes()
        path.write_bytes(raw[:-20] + b"\xf1")   # the second line is cut, with a byte that is not UTF-8
        again = phase2.AuditLog(str(path))
        again.record(actor, "read", "plates")
        self.assertEqual(len(again.entries()), 2)   # the damaged line is left out, the new one is not glued to it
        self.assertEqual(again.verify(), 2)         # and the chain still says which line is damaged
        self.assertEqual(len(phase2.AuditLog(str(path)).entries()), 2)


HUGE = 10 ** 400


def record(timestamp=1.0, confidence=0.9, x=0.1):
    return {"camera_id": "cam", "timestamp": timestamp, "detections": [{"label": "person", "confidence": confidence, "box": [x, 0.1, 0.5, 0.5]}]}


def program(body: str) -> list[str]:
    script = Path(_scratch()) / "fake_ffmpeg.py"
    script.write_text("import sys\n" + body, encoding="utf-8")
    return [sys.executable, "-I", str(script)]


class HostileNumbersTests(unittest.TestCase):
    def test_a_number_too_large_for_a_float_is_a_source_error(self):
        for bad in (record(timestamp=HUGE), record(confidence=HUGE), record(x=HUGE)):
            with self.assertRaises(SourceError):
                FileSource._observation(bad, 1)

    def test_a_deeply_nested_line_is_a_source_error(self):
        path = Path(_scratch()) / "d.jsonl"
        path.write_text("[" * 100_000 + "\n", encoding="utf-8")
        with self.assertRaises(SourceError):
            list(FileSource(path).observations())


class NoisyStreamTests(unittest.TestCase):
    def test_a_lot_of_error_output_does_not_stop_the_pictures(self):
        command = program("sys.stderr.write('x' * 1_000_000)\nsys.stderr.flush()\nsys.stdout.buffer.write(bytes(24))\n")
        frames = list(vs.read_frames("unused", 4, 3, idle_timeout=30.0, command=command))
        self.assertEqual(len(frames), 2)

    def test_the_reading_threads_end_when_the_caller_stops_early(self):
        before = threading.active_count()
        command = program("sys.stdout.buffer.write(bytes(12 * 200))\n")
        self.assertEqual(len(list(vs.read_frames("unused", 4, 3, max_frames=1, command=command))), 1)
        for thread in threading.enumerate():
            if thread is not threading.current_thread() and thread.daemon:
                thread.join(5)
        self.assertLessEqual(threading.active_count(), before)


class FullClipTests(unittest.TestCase):
    def test_an_event_after_a_full_clip_opens_the_next_one(self):
        planner = ClipPlanner(RecordingSettings(pre_seconds=5, post_seconds=10, max_clip_seconds=30))
        planner.trigger("cam", "person", 100.0)
        planner.trigger("cam", "vehicle", 500.0)
        first = planner.due(130.0, lambda _: [])
        self.assertEqual([(c.label, c.start, c.end, c.triggers) for c in first], [("person", 95.0, 110.0, 1)])
        self.assertEqual(planner.open_cameras, ["cam"])
        second = planner.due(600.0, lambda _: [])
        self.assertEqual([(c.label, c.start, c.end) for c in second], [("vehicle", 495.0, 510.0)])
        self.assertEqual(planner.open_cameras, [])


if __name__ == "__main__":
    unittest.main()
