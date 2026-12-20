# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The reading of pictures from a program when the program or the reader misbehaves: a reader slower than the stream, a stream that ends without a picture (with and without a word from
ffmpeg), a stream that closes its output and stays alive, and one that never gives a picture. The program is a stand-in written in Python; no camera and no ffmpeg are needed."""
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from armor_vision import video_source as vs  # noqa: E402

W, H = 4, 3


def program(code: str) -> list[str]:
    return [sys.executable, "-c", code]


def read(code: str, **kwargs):
    return vs.read_frames("unused", W, H, 5.0, command=program(code), **kwargs)


class SlowReader(unittest.TestCase):
    def test_a_reader_slower_than_the_stream_still_gets_every_picture_in_order(self) -> None:
        code = f"import sys\nfor n in range(30):\n    sys.stdout.buffer.write(bytes([n]) * {W * H})\nsys.stdout.buffer.flush()\n"
        seen = []
        for frame in read(code, idle_timeout=10):
            seen.append(frame.pixels[0])
            if len(seen) == 1:
                time.sleep(0.5)   # the queue of eight fills and the reading thread has to wait for room
        self.assertEqual(seen, list(range(30)))

    def test_a_reader_that_stops_early_lets_the_program_go(self) -> None:
        code = f"import sys, time\nwhile True:\n    sys.stdout.buffer.write(bytes(range({W * H})))\n    sys.stdout.buffer.flush()\n    time.sleep(0.01)\n"
        frames = list(read(code, max_frames=3, idle_timeout=10))
        self.assertEqual(len(frames), 3)
        self.assertEqual(len(frames[0].pixels), W * H)


class StreamsThatGiveNothing(unittest.TestCase):
    def test_a_program_that_fails_without_a_picture_says_what_it_said(self) -> None:
        code = "import sys\nsys.stderr.write('Connection refused by the camera')\nsys.exit(1)\n"
        with self.assertRaisesRegex(vs.VideoSourceError, "the stream gave no picture \\(Connection refused by the camera\\)"):
            list(read(code, idle_timeout=10))

    def test_a_program_that_fails_in_silence_gives_its_exit_status(self) -> None:
        with self.assertRaisesRegex(vs.VideoSourceError, "the stream gave no picture \\(status 3\\)"):
            list(read("import sys\nsys.exit(3)\n", idle_timeout=10))

    def test_a_program_that_ends_well_without_a_picture_is_an_empty_stream_and_not_an_error(self) -> None:
        self.assertEqual(list(read("pass\n", idle_timeout=10)), [])

    def test_a_program_that_never_gives_a_picture_is_stopped_after_the_idle_time(self) -> None:
        started = time.monotonic()
        with self.assertRaisesRegex(vs.VideoSourceError, "no picture for 0\\.5 s"):
            list(read("import time\ntime.sleep(60)\n", idle_timeout=0.5))
        self.assertLess(time.monotonic() - started, 30, "the program was stopped, not waited for")

    def test_a_program_that_closes_its_output_and_stays_alive_ends_the_stream(self) -> None:
        code = "import os, time\nos.close(1)\ntime.sleep(20)\n"
        started = time.monotonic()
        self.assertEqual(list(read(code, idle_timeout=10)), [])
        self.assertLess(time.monotonic() - started, 18)

    def test_a_program_that_cannot_be_started_is_a_clear_error(self) -> None:
        with self.assertRaisesRegex(vs.VideoSourceError, "could not be started"):
            list(vs.read_frames("unused", W, H, 5.0, command=["/nonexistent/ffmpeg-for-the-test"]))

    def test_a_picture_cut_in_the_middle_ends_the_stream_without_being_delivered(self) -> None:
        code = f"import sys\nsys.stdout.buffer.write(bytes({W * H}) + bytes({W * H // 2}))\nsys.stdout.buffer.flush()\n"
        self.assertEqual(len(list(read(code, idle_timeout=10))), 1)


class Arguments(unittest.TestCase):
    def test_a_wrong_count_or_idle_time_is_refused_before_anything_starts(self) -> None:
        for bad in (0, -1, True, 1.5, "3"):
            with self.subTest(max_frames=bad), self.assertRaises(vs.VideoSourceError):
                list(vs.read_frames("unused", W, H, 5.0, max_frames=bad, command=program("pass")))  # type: ignore[arg-type]
        for bad in (0, -1, True, "3", None):
            with self.subTest(idle_timeout=bad), self.assertRaises(vs.VideoSourceError):
                list(vs.read_frames("unused", W, H, 5.0, idle_timeout=bad, command=program("pass")))  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
