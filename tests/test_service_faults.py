# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""What goes wrong around the live service: silent cameras, an old context, a web page that posts, a lost server, a recording that stops."""
from __future__ import annotations

import http.client
import json
import sys
import tempfile
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from armor_vision import recording, streams, video_source  # noqa: E402
from armor_vision.activity_config import parse_activity_config  # noqa: E402
from armor_vision.config import parse_config  # noqa: E402
from armor_vision.phase2 import SERVICE, AuditLog  # noqa: E402
from armor_vision.service import LiveService, make_server, parse_service_settings  # noqa: E402

CAMERAS = {"cameras": {"drive": {"zones": [{"id": "z", "points": [[0, 0], [1, 0], [1, 1], [0, 1]], "kind": "detection", "min_frames": 3}]}}}
PERSON = {"camera_id": "drive", "timestamp": 100.0, "detections": []}


class Clock:
    now = 1000.0

    def __call__(self):
        return self.now


def service(**raw):
    vision, errors = parse_config(CAMERAS)
    assert vision is not None, errors
    activity, errors = parse_activity_config({"enabled": True})
    assert activity is not None, errors
    settings, errors = parse_service_settings({"port": 8765, **raw})
    assert settings is not None, errors
    made = LiveService(vision, activity, settings)
    made._clock = clock = Clock()
    made._started = clock.now
    return made, clock


class HealthTests(unittest.TestCase):
    def test_a_silent_camera_makes_the_service_degraded(self):
        live, clock = service(camera_silent_s=60)
        self.assertEqual(live.health()["status"], "ok")
        clock.now += 61
        self.assertEqual((live.health()["status"], live.health()["reasons"], live.health()["camera_age_s"]), ("degraded", ["camera_silent"], {"drive": None}))
        self.assertTrue(live.stale("drive"))
        live.ingest(PERSON)
        self.assertEqual((live.health()["status"], live.health()["camera_age_s"]), ("ok", {"drive": 0.0}))

    def test_an_old_context_is_forgotten_and_every_zone_is_watched_again(self):
        live, clock = service(context_max_age_s=60, camera_silent_s=0)
        zone = {"id": "s", "points": [[0, 0], [1, 0], [1, 1], [0, 1]]}
        context = {"mode": "disarmed", "cameras": [{"id": "drive", "detection": {"zones": [zone], "profiles": {"disarmed": {"watch": []}}}}]}
        self.assertEqual(live.apply_context(context)[0], 200)
        self.assertEqual(live._engine._camera_zones, {})
        clock.now += 61
        health = live.health()
        self.assertEqual((health["status"], health["context"]["mode"]), ("degraded", None))
        self.assertEqual([z.zone_id for z in live._engine._camera_zones["drive"]], ["s"])

    def test_what_is_left_out_of_a_context_is_said(self):
        live, _ = service()
        answer = live.apply_context({"cameras": [{"id": "ghost", "detection": {"zones": [{"id": "s", "points": [[0, 0], [1, 0], [1, 1], [0, 1]]}]}}]})[1]
        self.assertEqual(answer["ignored"], 1)
        self.assertIn("ghost", answer["problems"][0])
        self.assertIn("context_ignored", live.health()["reasons"])

    def test_settings_the_live_service_does_not_apply_are_told(self):
        self.assertEqual(service()[0].health()["ignored_settings"], ["zones[].kind", "zones[].min_frames"])

    def test_a_time_nobody_can_mean_is_a_bad_request(self):
        live, _ = service()
        self.assertEqual(live.ingest({**PERSON, "timestamp": 1e308})[0], 400)


class BrowserTests(unittest.TestCase):
    def test_a_page_of_another_origin_or_name_cannot_post(self):
        live, _ = service()
        object.__setattr__(live.settings, "port", 0)
        server = make_server(live)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        body = json.dumps(PERSON)
        for headers, expected in (({"Origin": "https://evil.example"}, 403), ({"Origin": "null"}, 403), ({"Host": "evil.example"}, 403), ({}, 200), ({"Origin": "http://127.0.0.1:1"}, 200)):
            with self.subTest(headers=headers):
                connection = http.client.HTTPConnection("127.0.0.1", server.server_address[1], timeout=10)
                connection.request("POST", "/ingest", body=body, headers=headers)
                self.assertEqual(connection.getresponse().status, expected)
                connection.close()


class SourceTests(unittest.TestCase):
    def test_a_sign_in_in_the_path_or_the_query_is_refused(self):
        for address in ("rtsp://cam.example/stream?user=a&password=b", "rtsp://cam.example/user=a_password=b_channel=1", "rtsp://cam.example/live?token=abc"):
            with self.subTest(address=address), self.assertRaises(video_source.VideoSourceError):
                video_source.check_source(address)
        self.assertTrue(video_source.check_source("rtsp://cam.example/cam/realmonitor?channel=1&subtype=0"))

    def test_an_error_never_carries_the_address(self):
        self.assertNotIn("cam.example", video_source.hide_addresses("rtsp://cam.example/x: 401 Unauthorized"))


class RecorderTests(unittest.TestCase):
    def test_a_recording_that_stops_is_said_and_started_again_with_a_wait(self):
        clock = Clock()
        program = "import os, sys; sys.stderr.write(os.environ['TZ'] + ' boom rtsp://cam.example/x'); sys.exit(3)"
        pair, errors = streams.parse_stream_pair({"analysis": "rtsp://cam.example/sub", "record": "rtsp://cam.example/main"})
        assert pair is not None, errors
        with tempfile.TemporaryDirectory() as folder:
            recorder = streams.SegmentRecorder(pair, folder, command=[sys.executable, "-c", program], clock=clock)
            recorder.start()
            recorder._process.wait(30)
            self.assertFalse(recorder.supervise())
            self.assertIn("status 3", recorder.last_error)
            self.assertIn("UTC0 boom rtsp://...", recorder.last_error)
            self.assertEqual(recorder.restarts, 0)
            clock.now += 2
            recorder.supervise()
            self.assertEqual(recorder.restarts, 1)
            recorder._process.wait(30)
            recorder.stop()
            self.assertFalse(recorder.supervise())

    def test_a_clip_without_footage_says_so_and_footage_of_an_open_clip_stays(self):
        planner = recording.ClipPlanner()
        planner.trigger("drive", "person", 1000.0)
        self.assertEqual(planner.open_from, 995.0)
        old, current = recording.Segment("a", 10.0, 10.0), recording.Segment("b", 996.0, 10.0)
        plan = recording.plan_retention({"default": 0}, 10_000_000.0, [], [old, current], planner.open_from)
        self.assertEqual([item.path for item in plan], ["a"])
        self.assertTrue(planner.due(2000.0, lambda _camera: [])[0].empty)


class AuditTests(unittest.TestCase):
    def test_lines_taken_off_the_end_are_found(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "audit.jsonl"
            log = AuditLog(str(path))
            for number in range(3):
                log.record(SERVICE, "search", "semantic_search", str(number))
            self.assertIsNone(AuditLog(str(path)).verify())
            path.write_text("\n".join(path.read_text(encoding="utf-8").splitlines()[:2]) + "\n", encoding="utf-8")
            self.assertEqual(AuditLog(str(path)).verify(), 3)


class TestFilesTests(unittest.TestCase):
    def test_no_test_is_written_after_the_line_that_runs_the_file(self):
        for path in sorted((ROOT / "tests").glob("test_*.py")):
            text = path.read_text(encoding="utf-8")
            if "\n    unittest.main()" in text:
                self.assertNotRegex(text.split("\n    unittest.main()")[-1], r"(?m)^class |^def test_", path.name)


if __name__ == "__main__":
    unittest.main()
