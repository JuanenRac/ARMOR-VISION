# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Grey frames from a video stream or file, read through ffmpeg.

A camera (or a recorded clip served as one) is read by `ffmpeg`, which scales every picture to a small grey frame and writes the bytes on its standard output; this module cuts
that stream into `motion.Frame`s, the form the movement model takes. It is a read-only source: it opens one stream, never writes to it and never sends a command to a camera.

Only `rtsp://` and `rtsps://` addresses and existing files are accepted, and an address that carries a user name or a password is refused: the credentials of a camera belong to
the proxy or the server that holds them, not to a command line that every process of the machine can read. ffmpeg is started without a shell and without reading its
standard input. Nothing here has been tried on a real camera: the bench plays a recorded clip through a test RTSP server.
"""
from __future__ import annotations

import os
import queue
import re
import subprocess
import threading
from collections.abc import Iterator, Sequence
from pathlib import Path
from urllib.parse import urlparse

from .motion import Frame

MAX_WIDTH, MAX_HEIGHT = 1920, 1080
MAX_FPS = 30.0
SCHEMES = ("rtsp", "rtsps")
#: The list of protocols ffmpeg may open (`-protocol_whitelist`): words of letters and digits separated by commas. A value such as "file,rtsp,rtsps,tcp,udp,tls,rtp,crypto" keeps a playlist file from sending ffmpeg to other addresses.
#: A name that carries a sign-in, as cameras write it in the path or the query ("user=..&password=..", "_password=..").
_SECRET_NAME = re.compile(r"(?i)(?<![a-z])(user(name)?|usr|pass(word|wd)?|pwd|auth|token|secret|key|credential)s?=")
_ADDRESS = re.compile(r"(?i)rtsps?://\S+")


def hide_addresses(text: str) -> str:
    """The same text with every rtsp address taken out: what ffmpeg says can carry the address, and with it whatever is inside."""
    return _ADDRESS.sub("rtsp://...", text)


_PROTOCOLS = re.compile(r"^[a-z0-9]{2,16}(,[a-z0-9]{2,16}){0,15}$")


def check_protocols(value: object) -> str:
    """The list of protocols ffmpeg may open, checked (a VideoSourceError for anything else)."""
    if not isinstance(value, str) or not _PROTOCOLS.match(value):
        raise VideoSourceError("protocols is a list of protocol names (letters and digits) separated by commas")
    return value


class VideoSourceError(ValueError):
    """The stream cannot be opened or stopped delivering pictures."""


def check_source(source: str) -> str:
    """The source as ffmpeg is given it: an rtsp(s) address without credentials, or the path of an existing file."""
    if not isinstance(source, str) or not source or any(ord(c) < 32 or ord(c) == 127 for c in source) or (" " in source and "://" in source):
        raise VideoSourceError("the source is an address with no spaces, or a file name; no control characters")
    parsed = urlparse(source)
    if parsed.scheme.lower() in SCHEMES:
        if parsed.username or parsed.password or "@" in parsed.netloc:
            raise VideoSourceError("the address carries a user name or a password: keep the credentials in the proxy or the server that holds them")
        if not parsed.hostname:
            raise VideoSourceError("the address has no host")
        if _SECRET_NAME.search(parsed.path + ";" + parsed.params + "?" + parsed.query):
            raise VideoSourceError("the address carries a user name, a password or a key in its path or query: keep the credentials in the proxy or the server that holds them")
        return source
    if parsed.scheme and len(parsed.scheme) > 1:       # a one-letter scheme is a Windows drive
        raise VideoSourceError(f"only rtsp, rtsps and files are read, not {parsed.scheme}")
    if source.startswith("-") or not Path(source).is_file():
        raise VideoSourceError("the file does not exist")
    return str(Path(source).resolve())


def ffmpeg_command(source: str, width: int, height: int, fps: float, ffmpeg: str = "ffmpeg", transport: str = "tcp", protocols: str | None = None) -> list[str]:
    """The ffmpeg command line that writes `fps` grey pictures of `width` x `height` per second on its standard output. With `protocols` (None adds nothing, as before) ffmpeg may open only those protocols."""
    for name, value, high in (("width", width, MAX_WIDTH), ("height", height, MAX_HEIGHT)):
        if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= high:
            raise VideoSourceError(f"{name} is a whole number from 1 to {high}")
    if isinstance(fps, bool) or not isinstance(fps, (int, float)) or not 0 < fps <= MAX_FPS:
        raise VideoSourceError(f"fps is a number above 0 and up to {MAX_FPS:g}")
    if transport not in ("tcp", "udp"):
        raise VideoSourceError("the RTSP transport is tcp or udp")
    if protocols is not None:
        check_protocols(protocols)
    checked = check_source(source)
    command = [ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error"]
    if urlparse(checked).scheme.lower() in SCHEMES:
        command += ["-rtsp_transport", transport]
    if protocols is not None:
        command += ["-protocol_whitelist", protocols]
    return command + ["-i", checked, "-an", "-vf", f"fps={fps:g},scale={width}:{height},format=gray", "-f", "rawvideo", "-pix_fmt", "gray", "pipe:1"]


def read_frames(source: str, width: int = 320, height: int = 180, fps: float = 5.0, max_frames: int | None = None, idle_timeout: float = 20.0,
                ffmpeg: str = "ffmpeg", transport: str = "tcp", command: Sequence[str] | None = None, protocols: str | None = None) -> Iterator[Frame]:
    """Yields grey frames until the stream ends, `max_frames` have been read or no picture arrives for `idle_timeout` seconds (then VideoSourceError).

    `command` replaces the ffmpeg command line (tests use a program that writes known pictures); it must write the same raw grey pictures."""
    if max_frames is not None and (isinstance(max_frames, bool) or not isinstance(max_frames, int) or max_frames < 1):
        raise VideoSourceError("max_frames is a whole number above 0")
    if not isinstance(idle_timeout, (int, float)) or isinstance(idle_timeout, bool) or idle_timeout <= 0:
        raise VideoSourceError("idle_timeout is a number of seconds above 0")
    line = list(command) if command is not None else ffmpeg_command(source, width, height, fps, ffmpeg, transport, protocols)
    size = width * height
    try:
        process = subprocess.Popen(line, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=dict(os.environ))  # noqa: S603
    except OSError as error:
        raise VideoSourceError(f"{line[0]} could not be started: {error}") from None
    pictures: queue.Queue = queue.Queue(maxsize=8)
    stop = threading.Event()

    def hand_over(item: bytes | None) -> None:
        while not stop.is_set():   # a reader that stopped taking pictures must not hold this thread for ever
            try:
                pictures.put(item, timeout=0.1)
                return
            except queue.Full:
                continue

    def pump() -> None:
        assert process.stdout is not None
        try:
            while not stop.is_set():
                data = process.stdout.read(size)
                if len(data) < size:
                    break
                hand_over(data)
        except (OSError, ValueError):
            pass
        hand_over(None)

    said = bytearray()   # the first words of ffmpeg, for the message of a stream that gave nothing

    def drain() -> None:
        # read all along: a stream with many decoding errors would fill the pipe and ffmpeg would stop writing pictures
        assert process.stderr is not None
        try:
            while chunk := process.stderr.read(4096):
                said.extend(chunk[: 400 - len(said)])
        except (OSError, ValueError):
            return

    reader = threading.Thread(target=pump, daemon=True)
    reader.start()
    errors = threading.Thread(target=drain, daemon=True)
    errors.start()
    count = 0
    try:
        while max_frames is None or count < max_frames:
            try:
                data = pictures.get(timeout=idle_timeout)
            except queue.Empty:
                raise VideoSourceError(f"no picture for {idle_timeout:g} s") from None
            if data is None:
                break
            count += 1
            yield Frame(width, height, data)
        if count == 0 or data is None:   # the stream ended by itself: an error is not a normal end, however many pictures came before
            try:
                status = process.wait(3)
            except subprocess.TimeoutExpired:
                status = 0
            if status != 0:
                errors.join(3)
                detail = hide_addresses(bytes(said).decode("utf-8", "replace").strip())
                what = "gave no picture" if count == 0 else f"stopped delivering pictures after {count}"
                raise VideoSourceError(f"the stream {what} ({detail or 'status ' + str(status)})")
    finally:
        stop.set()
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
        reader.join(1)
        errors.join(1)
        for thread, stream in ((reader, process.stdout), (errors, process.stderr)):
            if stream and not thread.is_alive():   # closing a stream another thread is still reading would wait for it
                stream.close()
