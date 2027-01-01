# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Two streams from one camera: a small one to analyse and the main one to record.

Cameras give a main stream (full resolution, for the recording) and a sub stream (low resolution, cheap to analyse). Reading the
sub stream for the movement model and the detector and recording the main one without touching its pixels (`-c copy`, cut into
segments) is what keeps the load low. This module only builds and supervises the two ffmpeg commands: the analysis frames come from
`video_source.read_frames` and the recording is a child process of its own. Both sources follow the rules of `video_source`
(`rtsp(s)` without credentials, or a file), which makes the whole thing testable with two recorded clips; nothing here has been tried
on a real camera.
"""
from __future__ import annotations

import os
import subprocess
import threading
import time
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .motion import Frame
from .video_source import MAX_FPS, MAX_HEIGHT, MAX_WIDTH, VideoSourceError, check_protocols, check_source, hide_addresses, read_frames

PAIR_FIELDS = {"analysis", "record", "width", "height", "fps", "segment_seconds", "transport", "ffmpeg_protocols"}
MIN_SEGMENT_SECONDS, MAX_SEGMENT_SECONDS = 2, 3600
SEGMENT_NAME = "%Y%m%d-%H%M%S.mkv"
MAX_RESTART_WAIT_S = 60.0


@dataclass(frozen=True)
class StreamPair:
    analysis: str                  # the low resolution stream that the movement model and the detector read
    record: str                    # the main stream that is recorded as it comes
    width: int = 320               # size of the grey frames cut from the analysis stream
    height: int = 180
    fps: float = 5.0
    segment_seconds: int = 10      # length of each recorded file: the unit of the pre and post capture
    transport: str = "tcp"
    ffmpeg_protocols: str | None = None   # the protocols ffmpeg may open for both streams (`-protocol_whitelist`); None adds nothing


def parse_stream_pair(raw: Any) -> tuple[StreamPair | None, list[str]]:
    """Returns (pair, errors); with any error the pair is None."""
    if not isinstance(raw, dict):
        return None, ["the streams must be an object with analysis and record"]
    errors = [f"unknown field(s): {', '.join(sorted(set(raw) - PAIR_FIELDS))}"] if set(raw) - PAIR_FIELDS else []
    sources: dict[str, str] = {}
    for name in ("analysis", "record"):
        candidate: Any = raw.get(name)
        try:
            sources[name] = check_source(candidate)
        except VideoSourceError as error:
            errors.append(f"{name}: {error}")
    if len(sources) == 2 and sources["analysis"] == sources["record"]:
        errors.append("analysis and record are the same address: the point of two streams is a small one to analyse and the main one to record")
    values: dict[str, Any] = {}
    for name, default, high in (("width", 320, MAX_WIDTH), ("height", 180, MAX_HEIGHT), ("segment_seconds", 10, MAX_SEGMENT_SECONDS)):
        value = raw.get(name, default)
        low = MIN_SEGMENT_SECONDS if name == "segment_seconds" else 1
        if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
            errors.append(f"{name} must be a whole number from {low} to {high}")
        values[name] = value
    fps = raw.get("fps", 5.0)
    if isinstance(fps, bool) or not isinstance(fps, (int, float)) or not 0 < fps <= MAX_FPS:
        errors.append(f"fps must be a number above 0 and up to {MAX_FPS:g}")
    transport = raw.get("transport", "tcp")
    if transport not in ("tcp", "udp"):
        errors.append("transport is tcp or udp")
    protocols: str | None = None
    if raw.get("ffmpeg_protocols") is not None:
        try:
            protocols = check_protocols(raw["ffmpeg_protocols"])
        except VideoSourceError as error:
            errors.append(f"ffmpeg_protocols: {error}")
    if errors:
        return None, errors
    return StreamPair(sources["analysis"], sources["record"], values["width"], values["height"], float(fps), values["segment_seconds"], transport, protocols), []


def analysis_frames(pair: StreamPair, **options: Any) -> Iterator[Frame]:
    """The grey frames of the sub stream (same options as `video_source.read_frames`)."""
    options.setdefault("protocols", pair.ffmpeg_protocols)
    return read_frames(pair.analysis, pair.width, pair.height, pair.fps, transport=pair.transport, **options)


def record_command(pair: StreamPair, out_dir: str, ffmpeg: str = "ffmpeg") -> list[str]:
    """The ffmpeg command line that copies the main stream, without decoding it, into files of `segment_seconds` named by their start time."""
    folder = str(out_dir)
    if not folder or folder.startswith("-") or any(ord(c) < 32 for c in folder):
        raise VideoSourceError("the folder of the recording is a path")
    command = [ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error"]
    if pair.record.lower().startswith(("rtsp://", "rtsps://")):
        command += ["-rtsp_transport", pair.transport]
    if pair.ffmpeg_protocols is not None:
        command += ["-protocol_whitelist", pair.ffmpeg_protocols]
    return command + ["-i", pair.record, "-map", "0:v", "-c", "copy", "-f", "segment", "-segment_time", str(pair.segment_seconds), "-reset_timestamps", "1",
                      "-strftime", "1", str(Path(folder) / SEGMENT_NAME)]


class SegmentRecorder:
    """Runs the recording command as a child process: start, check, stop. It never writes anywhere but the folder it is given.

    The names of the files are times in UTC, which is what `recording.segment_from_name` reads. A recording that stops by itself is seen by `supervise`, which keeps what ffmpeg
    said (without addresses) and starts it again, waiting longer after each failure in a row."""

    def __init__(self, pair: StreamPair, out_dir: str, ffmpeg: str = "ffmpeg", command: Sequence[str] | None = None, clock: Callable[[], float] = time.monotonic) -> None:
        self._line = list(command) if command is not None else record_command(pair, out_dir, ffmpeg)
        self._folder = Path(out_dir)
        self._process: subprocess.Popen | None = None
        self._clock = clock
        self._said = bytearray()
        self._reader: threading.Thread | None = None
        self._wanted = False
        self._failures = 0
        self._retry_at = 0.0
        self._began = 0.0
        self.last_error = ""
        self.restarts = 0

    @property
    def running(self) -> bool:
        return self._process is not None and self._process.poll() is None

    def start(self) -> None:
        self._wanted = True
        if self.running:
            return
        self._folder.mkdir(parents=True, exist_ok=True, mode=0o700)   # pictures of people: nobody else of the machine reads them
        if os.name == "posix":
            os.chmod(self._folder, 0o700)
        said = self._said = bytearray()
        try:
            self._process = subprocess.Popen(self._line, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, env={**os.environ, "TZ": "UTC0"})  # noqa: S603
        except OSError as error:
            self.last_error = f"{self._line[0]} could not be started: {error}"
            raise VideoSourceError(self.last_error) from None
        self._began = self._clock()
        stream = self._process.stderr

        def drain() -> None:
            # read all along, or a pipe that fills would stop ffmpeg; only the last words are kept
            assert stream is not None
            try:
                while chunk := stream.read(512):
                    said.extend(chunk)
                    del said[:-400]
            except (OSError, ValueError):
                return
            finally:
                stream.close()

        self._reader = threading.Thread(target=drain, daemon=True)
        self._reader.start()

    def supervise(self) -> bool:
        """Call it now and then: True while the recording runs. One that ended by itself is noted in `last_error` and started again when its wait is over."""
        if not self._wanted:
            return False
        now = self._clock()
        if self.running:
            if now - self._began > MAX_RESTART_WAIT_S:
                self._failures = 0
            return True
        if self._process is not None:
            if self._reader is not None:
                self._reader.join(1)
            said = hide_addresses(bytes(self._said).decode("utf-8", "replace").strip())
            self.last_error = f"the recording stopped (status {self._process.returncode}){': ' + said if said else ''}"
            self._process = None
            self._failures += 1
            self._retry_at = now + min(MAX_RESTART_WAIT_S, 2.0 ** (self._failures - 1))
        if now >= self._retry_at:
            try:
                self.start()
                self.restarts += 1
            except VideoSourceError:
                self._failures += 1
                self._retry_at = now + min(MAX_RESTART_WAIT_S, 2.0 ** (self._failures - 1))
        return self.running

    def stop(self, timeout: float = 5.0) -> int | None:
        """Ends the recording (a polite stop first, then a kill) and returns the exit status."""
        self._wanted = False
        process = self._process
        if process is None:
            return None
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
        self._process = None
        return process.returncode
