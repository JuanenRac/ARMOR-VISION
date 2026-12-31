# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Faults of a real installation: a camera that is cut in the middle of a stream, feet exactly on a counting line, a made-up scene shown as real and an erasure that left copies behind."""
import copy
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from armor_vision import phase2 as p2  # noqa: E402
from armor_vision import video_source as vs  # noqa: E402
from armor_vision.activity import ActivityEngine  # noqa: E402
from armor_vision.tracker import Detection  # noqa: E402
from armor_vision.activity_config import ACTIVITY_EXAMPLE, parse_activity_config  # noqa: E402
from armor_vision.cli import EXAMPLE_CONFIG  # noqa: E402
from armor_vision.config import parse_config  # noqa: E402
from armor_vision.service import SimulateSettings, ServiceSettings  # noqa: E402
from test_analytics_schedule_phase2 import ADMIN, WithFakeAes  # noqa: E402
import test_analytics_schedule_phase2 as phase2_tests  # noqa: E402
from test_service import Running  # noqa: E402


class CutStream(unittest.TestCase):
    def test_a_stream_that_fails_after_some_pictures_is_not_a_normal_end(self) -> None:
        code = "import sys\nsys.stdout.buffer.write(bytes(12) * 2)\nsys.stdout.buffer.flush()\nsys.stderr.write('Connection reset')\nsys.exit(1)\n"
        seen = []
        with self.assertRaisesRegex(vs.VideoSourceError, "stopped delivering pictures after 2.*Connection reset"):
            for frame in vs.read_frames("unused", 4, 3, 5.0, command=[sys.executable, "-c", code], idle_timeout=10):
                seen.append(frame)
        self.assertEqual(len(seen), 2)


class FeetOnTheLine(unittest.TestCase):
    def cross(self, heights):
        vision, _ = parse_config(copy.deepcopy(EXAMPLE_CONFIG))
        raw = copy.deepcopy(ACTIVITY_EXAMPLE)
        raw["enabled"] = True
        raw["events"]["lines"] = [{"id": "gate", "a": [0.0, 0.5], "b": [1.0, 0.5]}]
        config, errors = parse_activity_config(raw)
        self.assertEqual(errors, [])
        engine = ActivityEngine(vision, config)
        events = []
        for n, foot in enumerate(heights):
            events += engine.process("cam-front", float(n), [Detection("person", 0.9, (0.4, foot - 0.25, 0.6, foot))])
        return [e["direction"] for e in events if e["type"] == "line_cross"]

    def test_a_crossing_through_a_position_exactly_on_the_line_is_counted_once(self) -> None:
        self.assertEqual(len(self.cross([0.4375, 0.5, 0.5625])), 1)

    def test_touching_the_line_and_going_back_is_no_crossing(self) -> None:
        self.assertEqual(self.cross([0.4375, 0.5, 0.4375]), [])


class MadeUpScene(unittest.TestCase):
    def test_a_service_with_the_simulated_scene_says_so_and_a_real_one_does_not(self) -> None:
        for simulate, expected in ((SimulateSettings("cam-front"), True), (None, None)):
            with Running(ServiceSettings(port=0, simulate=simulate)) as running:
                self.assertEqual(running.service.health().get("simulated"), expected)
                self.assertEqual(running.service.counts()[1].get("simulated"), expected)


class Erasure(WithFakeAes):
    stored, settings, clock, BOX = (phase2_tests.Phase2PrivacyTests.stored, phase2_tests.Phase2PrivacyTests.settings, phase2_tests.Phase2PrivacyTests.clock,
                                     phase2_tests.Phase2PrivacyTests.BOX)

    def setUp(self) -> None:
        super().setUp()
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir, self.now = Path(folder.name), 1_000_000.0

    def test_erasing_a_person_leaves_no_copy_of_the_old_vault(self) -> None:
        for erase in ("subject", "everything"):
            phase = self.stored()
            phase.enrol("ana", [0.5], True, ADMIN)
            vault = self.dir / "vault.bin"
            vault.write_bytes(p2.seal_legacy((self.dir / "vault.key").read_bytes(), p2.json.dumps(phase._state()).encode()))
            again = self.stored()
            self.assertTrue((self.dir / "vault.bin.legacy").exists())
            again.erase_subject(ADMIN, "ana") if erase == "subject" else again.erase_everything(ADMIN)
            self.assertEqual(list(self.dir.glob("vault.bin.legacy*")), [], erase)


if __name__ == "__main__":
    unittest.main()
