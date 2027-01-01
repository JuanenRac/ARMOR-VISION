# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Command line: check a configuration, or run the built-in simulation."""
from __future__ import annotations

import argparse
import json
import signal
import sys
import threading
from pathlib import Path

from . import __version__
from .activity import ActivityEngine
from .activity_config import ACTIVITY_EXAMPLE, parse_activity_config
from .config import parse_config
from .detector import DetectorUnavailable
from .onnx_detector import DETECTOR_EXAMPLE, build_detector, parse_detector_config
from .context_sync import AI_TOKEN_ENV, SyncError, SyncSettings, check_url, read_token, run_forever, sync_once
from .heatmap_service import QUERY_KEYS, ServiceError, answer
from .pipeline import Pipeline
from .replay import replay
from .delivery import DeliveryConfigError, EventDeliverer, load_delivery_token
from .service import SERVICE_EXAMPLE, TOKEN_ENV, LiveService, ServiceConfigError, load_token, make_server, parse_service_settings
from .sources import FileSource, SourceError, SyntheticSource
from .tracker import Detection

EXAMPLE_CONFIG = {
    "cameras": {
        "cam-front": {
            "zones": [
                {"id": "drive", "name": "Driveway", "kind": "alert", "labels": ["person"],
                 "min_frames": 3, "min_seconds": 1.0,
                 "points": [[0.3, 0.6], [0.9, 0.6], [0.9, 1.0], [0.3, 1.0]]},
                {"id": "street", "name": "Street", "kind": "detection", "labels": ["car"],
                 "points": [[0.0, 0.3], [1.0, 0.3], [1.0, 0.55], [0.0, 0.55]]},
            ],
            "masks": [[[0.0, 0.0], [0.2, 0.0], [0.2, 0.4], [0.0, 0.4]]],
        }
    },
    "profiles": {"away": ["drive", "street"], "home": ["street"]},
}


def _no_constants(name: str):
    """json.loads accepts NaN and Infinity, which are not JSON and which no number check would stop: the file is refused."""
    raise ValueError(f"{name} is not allowed in the file")


def simulate(config, mode: str | None) -> tuple[list[dict], dict]:
    """A person crosses the driveway, a car sits in the street and something
    moves behind the masked tree, at five pictures per second for eight seconds."""
    pipeline = Pipeline(config, mode=mode)
    events: list[dict] = []
    for step in range(41):
        t = step * 0.2
        x = 0.35 + 0.5 * t / 8.0
        detections = [
            Detection("person", 0.9, (x, 0.62, x + 0.06, 0.82)),
            Detection("car", 0.95, (0.5, 0.32, 0.7, 0.5)),
            Detection("person", 0.8, (0.05, 0.1, 0.1, 0.3)),   # behind the tree mask
        ]
        events.extend(pipeline.process_detections("cam-front", t, detections))
    return events, vars(pipeline.stats)


def _run_check_detector(args) -> int:
    """Exit 0 for a good file (the detector is on or off), 1 for a bad one, 2 for a file that cannot be read, 3 when --open is asked and the model cannot be opened."""
    try:
        raw = json.loads(Path(args.file).read_text(encoding="utf-8"), parse_constant=_no_constants)
    except (OSError, ValueError) as exc:
        print(f"cannot read {args.file}: {exc}", file=sys.stderr)
        return 2
    detector, problems = parse_detector_config(raw)
    for problem in problems:
        print(f"error: {problem}", file=sys.stderr)
    if detector is None:
        return 1
    if args.open and detector.enabled:
        try:
            build_detector(detector)
        except DetectorUnavailable as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 3
    print(f"ok: detector {'on' if detector.enabled else 'off'}")
    return 0


def _read_activity(path: str):
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"), parse_constant=_no_constants)
    except (OSError, ValueError) as exc:
        return None, [f"cannot read {path}: {exc}"]
    return parse_activity_config(raw)


def _run_activity(args, config) -> int:
    """The activity pipeline: events and heat map from a synthetic scene or a file of detections. Off unless the
    activity configuration says `enabled`; exit 3 when it is off, 1 for a bad configuration, 2 for a bad source."""
    if not args.activity_config:
        print("the activity pipeline is off: give --activity-config FILE with \"enabled\": true (see activity-example)", file=sys.stderr)
        return 3
    activity, problems = _read_activity(args.activity_config)
    for problem in problems:
        print(f"error: {problem}", file=sys.stderr)
    if activity is None:
        return 2 if problems and problems[0].startswith("cannot read") else 1
    if not activity.enabled:
        print("the activity pipeline is off: \"enabled\" is false in the activity configuration", file=sys.stderr)
        return 3
    source: FileSource | SyntheticSource
    try:
        if args.detections_file:
            source = FileSource(args.detections_file)
        else:
            camera = args.camera or sorted(config.cameras)[0]
            if camera not in config.cameras:
                print(f"error: camera {camera!r} is not in the configuration", file=sys.stderr)
                return 1
            source = SyntheticSource(camera, seed=args.seed, objects=args.objects, duration=args.duration)
        engine = ActivityEngine(config, activity)
        events = engine.run(source)
    except (SourceError, KeyError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.simulate_events:
        for event in events:
            print(json.dumps(event, sort_keys=True))
        print(json.dumps({"activity": {"events": engine.events, "dropped_detections": engine.dropped_detections}}, sort_keys=True))
    if args.heatmap:
        camera = args.camera or sorted(config.cameras)[0]
        snapshot = engine.heatmap(camera).snapshot()
        out = Path(args.heatmap)
        suffix = out.suffix.lower()
        if suffix not in (".json", ".png", ".svg"):
            print("error: --heatmap file must end in .json, .png or .svg", file=sys.stderr)
            return 1
        data = (snapshot.to_json(camera) + "\n").encode() if suffix == ".json" else snapshot.to_png() if suffix == ".png" else snapshot.to_svg().encode()
        try:
            out.write_bytes(data)
        except OSError as exc:
            print(f"error: cannot write {out}: {exc}", file=sys.stderr)
            return 2
        print(f"heat map written: {out}")
    return 0


def _run_heatmap_route(args, config) -> int:
    """One query of GET /heatmap: the answer as a JSON line, exit 0 for any answer of the route (also 404 and 400), 1 for a wrong configuration, 2 for a file that cannot be read."""
    try:
        raw = json.loads(Path(args.activity_config).read_text(encoding="utf-8"), parse_constant=_no_constants)
    except (OSError, ValueError) as exc:
        print(f"cannot read {args.activity_config}: {exc}", file=sys.stderr)
        return 2
    query = {key: getattr(args, key) for key in QUERY_KEYS if getattr(args, key) is not None}
    try:
        result = answer(config, raw, args.detections_file, query)
    except ServiceError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return exc.code
    print(json.dumps(result, sort_keys=True))
    return 0


def _read_service_settings(path: str | None):
    if path is None:
        return parse_service_settings(None)
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"), parse_constant=_no_constants)
    except (OSError, ValueError) as exc:
        return None, [f"cannot read {path}: {exc}"]
    return parse_service_settings(raw)


def _stop_on_signal(signum, frame) -> None:
    raise KeyboardInterrupt   # stopped by the system: the same orderly end as Ctrl+C


def _run_serve(args, config) -> int:
    """The live service: the activity engine in memory, fed by POST /ingest, answering GET /heatmap. Runs until it is stopped."""
    activity, problems = _read_activity(args.activity_config)
    if activity is None:
        for problem in problems:
            print(f"error: {problem}", file=sys.stderr)
        return 2 if problems and problems[0].startswith("cannot read") else 1
    settings, problems = _read_service_settings(args.service_config)
    if settings is None:
        for problem in problems:
            print(f"error: {problem}", file=sys.stderr)
        return 2 if problems and problems[0].startswith("cannot read") else 1
    if not activity.enabled:
        print("error: the activity pipeline is off (enabled is false): there is nothing to serve", file=sys.stderr)
        return 1
    try:
        deliverer = EventDeliverer(settings.delivery, load_delivery_token(settings.delivery)) if settings.delivery is not None else None
        service = LiveService(config, activity, settings, load_token(settings), deliverer)
        server = make_server(service)
    except (OSError, SourceError, KeyError, ValueError, ServiceConfigError, DeliveryConfigError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if service.ignored_settings:
        print(f"warning: the live service does not apply {', '.join(service.ignored_settings)} of the configuration", file=sys.stderr)
    signal.signal(signal.SIGTERM, _stop_on_signal)
    print(f"armor-vision service on http://{settings.host}:{server.server_address[1]} ({len(service.health()['cameras'])} camera(s))", flush=True)  # type: ignore[arg-type]
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        if deliverer is not None:
            deliverer.close()   # what is still waiting is sent before the program ends
    return 0


def _run_sync_context(args) -> int:
    """Hands the context of the server (the counting lines of each camera) to a running service, once or every --interval seconds. Exit 0, 1 for a wrong option, 2 when a round cannot be done (once only)."""
    try:
        settings = SyncSettings(
            server_url=check_url(args.server, "--server"), service_url=check_url(args.service, "--service"),
            ai_token=read_token(args.ai_token_file, AI_TOKEN_ENV) or "", service_token=read_token(args.service_token_file, TOKEN_ENV),
            timeout_s=args.timeout, max_bytes=args.max_bytes, ca_file=args.ca_file)
    except SyncError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    if not settings.ai_token:
        print(f"error: the token of the server is needed (--ai-token-file or {AI_TOKEN_ENV})", file=sys.stderr)
        return 1
    if not 1 <= args.timeout <= 120 or not 1024 <= args.max_bytes <= 4_194_304 or (args.interval != 0 and not 5 <= args.interval <= 86_400):
        print("error: --timeout is 1 to 120 seconds, --max-bytes 1024 to 4194304 and --interval 0 (once) or 5 to 86400 seconds", file=sys.stderr)
        return 1
    if args.interval == 0:
        try:
            answer = sync_once(settings)
        except SyncError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        print(json.dumps(answer, sort_keys=True))
        return 0
    stop = threading.Event()
    try:
        return run_forever(settings, args.interval, stop)
    except KeyboardInterrupt:
        stop.set()
        return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="armor-vision", description="ARMOR-VISION zones and detection rules")
    parser.add_argument("--version", action="version", version=f"armor-vision {__version__}")
    sub = parser.add_subparsers(dest="action")
    check = sub.add_parser("check-config", help="validate a configuration file")
    check.add_argument("file")
    sim = sub.add_parser("simulate", help="run the built-in scenario through the rules")
    sim.add_argument("--config", help="configuration file (default: the built-in example)")
    sim.add_argument("--mode", help="arming mode, e.g. away or home")
    sim.add_argument("--simulate-events", action="store_true", help="run the activity pipeline and print its events (needs --activity-config with enabled true)")
    sim.add_argument("--heatmap", metavar="OUT", help="write the activity heat map to OUT (.json, .png or .svg; needs --activity-config with enabled true)")
    sim.add_argument("--activity-config", metavar="FILE", help="activity configuration (events and heat map); off unless it says enabled")
    sim.add_argument("--detections-file", metavar="FILE", help="recorded detections (JSON lines) instead of the synthetic scene")
    sim.add_argument("--camera", help="camera of the synthetic scene (default: the first one of the configuration)")
    sim.add_argument("--seed", type=int, default=1, help="seed of the synthetic scene")
    sim.add_argument("--objects", type=int, default=3, help="people in the synthetic scene")
    sim.add_argument("--duration", type=float, default=60.0, help="seconds of the synthetic scene")
    replay_parser = sub.add_parser("replay", help="run a file of recorded detections (JSON lines) through the zone rules and print the events each zone would have raised")
    replay_parser.add_argument("detections_file")
    replay_parser.add_argument("--config", help="configuration file (default: the built-in example)")
    replay_parser.add_argument("--mode", help="arming mode, e.g. away or home")
    check_activity = sub.add_parser("check-activity-config", help="validate an activity configuration file")
    check_activity.add_argument("file")
    sub.add_parser("activity-example", help="print an activity configuration to start from")
    route = sub.add_parser("heatmap-route", help="answer one GET /heatmap query from a file of recorded detections and print the answer as one JSON line (for the server that mounts the route)")
    route.add_argument("--config", help="configuration file (default: the built-in example)")
    route.add_argument("--activity-config", metavar="FILE", required=True, help="activity configuration; the route answers 404 unless it says enabled")
    route.add_argument("--detections-file", metavar="FILE", help="recorded detections (JSON lines); without it the map is empty")
    for key in QUERY_KEYS:
        route.add_argument(f"--{key}", help=f"the {key} parameter of the query")
    serve = sub.add_parser("serve", help="run the live service: the activity engine in memory, detections in by POST /ingest, the heat map out by GET /heatmap")
    serve.add_argument("--config", help="configuration file (default: the built-in example)")
    serve.add_argument("--activity-config", metavar="FILE", required=True, help="activity configuration; the service does not start unless it says enabled")
    serve.add_argument("--service-config", metavar="FILE", help="settings of the service (address, port, limits); the defaults listen on 127.0.0.1:8765")
    sync = sub.add_parser("sync-context", help="ask the server for its context and hand it to a running service (the counting lines of each camera), once or on an interval")
    sync.add_argument("--server", required=True, help="address of ARMOR-SERVER, for example http://127.0.0.1:18080")
    sync.add_argument("--service", default="http://127.0.0.1:8765", help="address of the live service (default: http://127.0.0.1:8765)")
    sync.add_argument("--ai-token-file", metavar="FILE", help=f"file with the token of the observation service of the server (or the variable {AI_TOKEN_ENV})")
    sync.add_argument("--service-token-file", metavar="FILE", help=f"file with the token the live service asks for, if it has one (or the variable {TOKEN_ENV})")
    sync.add_argument("--ca-file", metavar="FILE", help="certificate that signs the server when it answers over https")
    sync.add_argument("--interval", type=float, default=0, help="seconds between rounds; 0 (the default) does one round and stops")
    sync.add_argument("--timeout", type=float, default=10, help="seconds to wait for each answer")
    sync.add_argument("--max-bytes", type=int, default=262_144, help="the most bytes taken from an answer")
    check_service = sub.add_parser("check-service-config", help="validate a settings file of the live service")
    check_service.add_argument("file")
    sub.add_parser("service-example", help="print the settings of the live service to start from")
    check_detector = sub.add_parser("check-detector-config", help="validate a detector file (the ONNX model that runs when motion is seen); with --open the model is opened too")
    check_detector.add_argument("file")
    check_detector.add_argument("--open", action="store_true", help="also open the model (needs onnxruntime); only when the file says enabled")
    sub.add_parser("detector-example", help="print a detector file to start from (a YOLOX-nano model, switched off)")
    args = parser.parse_args(argv if argv is not None else sys.argv[1:] or ["simulate"])
    if args.action == "check-config":
        try:
            raw = json.loads(Path(args.file).read_text(encoding="utf-8"), parse_constant=_no_constants)
        except (OSError, ValueError) as exc:
            print(f"cannot read {args.file}: {exc}", file=sys.stderr)
            return 2
        config, errors = parse_config(raw)
        for error in errors:
            print(f"error: {error}", file=sys.stderr)
        if config is None:
            return 1
        print(f"ok: {len(config.cameras)} camera(s), {sum(len(c.zones) for c in config.cameras.values())} zone(s)")
        return 0
    if args.action == "activity-example":
        print(json.dumps(ACTIVITY_EXAMPLE, indent=2))
        return 0
    if args.action == "service-example":
        print(json.dumps(SERVICE_EXAMPLE, indent=2))
        return 0
    if args.action == "check-service-config":
        settings, problems = _read_service_settings(args.file)
        for problem in problems:
            print(f"error: {problem}", file=sys.stderr)
        if settings is None:
            return 2 if problems and problems[0].startswith("cannot read") else 1
        try:
            token = load_token(settings)
        except ServiceConfigError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        print(f"ok: service on {settings.host}:{settings.port}, {'with' if token else 'without'} a token")
        return 0
    if args.action == "detector-example":
        print(json.dumps(DETECTOR_EXAMPLE, indent=2))
        return 0
    if args.action == "check-detector-config":
        return _run_check_detector(args)
    if args.action == "sync-context":
        return _run_sync_context(args)
    if args.action == "check-activity-config":
        activity, problems = _read_activity(args.file)
        for problem in problems:
            print(f"error: {problem}", file=sys.stderr)
        if activity is None:
            return 2 if problems and problems[0].startswith("cannot read") else 1
        print(f"ok: activity pipeline {'on' if activity.enabled else 'off'}")
        return 0
    raw = EXAMPLE_CONFIG
    if getattr(args, "config", None):
        try:
            raw = json.loads(Path(args.config).read_text(encoding="utf-8"), parse_constant=_no_constants)
        except (OSError, ValueError) as exc:
            print(f"cannot read {args.config}: {exc}", file=sys.stderr)
            return 2
    config, errors = parse_config(raw)
    if config is None:
        for error in errors:
            print(f"error: {error}", file=sys.stderr)
        return 1
    if args.action == "replay":
        try:
            events, stats, per_zone = replay(config, FileSource(args.detections_file), args.mode)
        except (SourceError, KeyError) as exc:
            print(f"error: {exc.args[0] if isinstance(exc, KeyError) else exc}", file=sys.stderr)
            return 2
        for event in events:
            print(json.dumps(event, sort_keys=True))
        print(json.dumps({"stats": stats, "events_per_zone": per_zone}, sort_keys=True))
        return 0
    if args.action == "heatmap-route":
        return _run_heatmap_route(args, config)
    if args.action == "serve":
        return _run_serve(args, config)
    if args.simulate_events or args.heatmap:
        return _run_activity(args, config)
    events, stats = simulate(config, args.mode)
    for event in events:
        print(json.dumps(event, sort_keys=True))
    print(json.dumps({"stats": stats}, sort_keys=True))
    return 0
