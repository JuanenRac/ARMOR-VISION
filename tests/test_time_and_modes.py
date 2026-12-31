# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""A camera whose time jumps comes back by itself, a new visitor after a gap is new, and the profile of an armed house follows its arming mode."""
import unittest

from armor_vision.context_detection import parse_context_detection
from armor_vision.service import ServiceSettings
from armor_vision.tracker import Detection, Tracker
from test_service import Running, record


class CameraTimeTests(unittest.TestCase):
    def statuses(self, running, times):
        return [running.call("POST", "/ingest", record(t))[0] for t in times]

    def test_a_camera_that_was_off_for_a_while_is_taken_again(self):
        with Running(ServiceSettings(port=0)) as running:
            self.assertEqual(self.statuses(running, [1000, 1001, 4701, 4702, 4703]), [200, 200, 409, 200, 200])
            self.assertEqual(running.service.health()["clock_resets"], 1)

    def test_a_first_observation_from_a_clock_far_ahead_does_not_lock_the_camera_out(self):
        with Running(ServiceSettings(port=0)) as running:
            self.assertEqual(self.statuses(running, [5_000_000_000, 100_000, 100_001, 100_002]), [200, 409, 200, 200])

    def seen(self, running, sent):
        """Each observation is (its time, the time of the service when it arrives)."""
        codes = []
        for stamp, arrived in sent:
            running.service._clock = lambda at=arrived: at
            codes.append(running.call("POST", "/ingest", record(stamp))[0])
        return codes

    def test_a_camera_that_only_speaks_every_two_minutes_comes_back_after_a_quiet_hour(self):
        with Running(ServiceSettings(port=0)) as running:
            self.assertEqual(self.seen(running, [(1000, 0), (4700, 3700), (4820, 3820), (8540, 7540)]), [200, 200, 200, 200])
            self.assertEqual(running.service.health()["clock_resets"], 0)

    def test_a_clock_that_jumped_is_believed_however_far_apart_the_next_one_comes(self):
        with Running(ServiceSettings(port=0)) as running:
            self.assertEqual(self.seen(running, [(5_000_000_000, 0), (100_000, 10), (100_120, 130), (100_240, 250)]), [200, 409, 200, 200])
            self.assertEqual(running.service.health()["clock_resets"], 1)

    def test_one_stray_time_is_still_refused(self):
        with Running(ServiceSettings(port=0)) as running:
            self.assertEqual(self.statuses(running, [1000, 90_000, 1001, 90_001]), [200, 409, 200, 409])


class NewVisitorTests(unittest.TestCase):
    def test_a_visitor_after_a_long_gap_is_a_new_track(self):
        tracker = Tracker()
        person = Detection("person", 0.9, (0.4, 0.5, 0.45, 0.7))
        first = tracker.update(0.0, [person])[0].track_id
        self.assertEqual(tracker.update(1.0, [person])[0].track_id, first)
        self.assertNotEqual(tracker.update(7200.0, [person])[0].track_id, first)


class ArmingModeTests(unittest.TestCase):
    def test_the_arming_mode_chooses_the_profile_of_an_armed_house(self):
        self.assertEqual(parse_context_detection({"mode": "armed", "arming_mode": "home", "cameras": []})[1], "home")
        self.assertEqual(parse_context_detection({"mode": "disarmed", "arming_mode": "away", "cameras": []})[1], "disarmed")
        self.assertEqual(parse_context_detection({"mode": "armed", "cameras": []})[1], "armed")


if __name__ == "__main__":
    unittest.main()
