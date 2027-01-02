# Changelog

All notable changes to this project are documented here.

## [Unreleased]

## [0.2.4] - Recording recovery, local page protection and masked detections

- The README states the tests that run now.
- ### Added
- `/health` says `degraded` with its reasons, the age of the last observation of each camera, the age and mode of the context of the server and the settings the live service does not apply.
- Settings `camera_silent_s` (3600) and `context_max_age_s` (900); 0 turns either off.
- `SegmentRecorder.supervise()` starts a recording that stopped again and keeps what ffmpeg said.
- ### Changed
- The delivery of events tries twice more by default when the server cannot be reached or fails (`retries` 2), logs the first failure of a series and sends what is waiting before stopping.
- ### Fixed
- A context of the server that nothing refreshed no longer keeps the house disarmed for the service: its mode is forgotten and every zone is watched.
- A web page open on the same machine can no longer post to the service (`Origin` and `Host` are checked).
- A camera address with a sign-in in its path or query is refused, and an error never repeats an address.
- Recorded segments are named in UTC, as they are read back; the folder is private.
- The masks of the hour also drop detections; zones left out of a context are named.
- A time nobody can mean is a 400; French, Italian and German plates with two separators are read; a file name with spaces is accepted.
- Lines taken off the end of the audit file are found; the second phase purges at start; footage of a clip still open is not listed for erasing.

## [0.2.3] - Cut streams reported, line crossings and vault erasing

### Fixed

- **A camera that was quiet for more than an hour is no longer refused for ever:** a camera that was only quiet is taken at once, because the service saw the same time go by; after a clock that jumped (also one far ahead) a second observation that follows the refused one is believed, however often the camera speaks, what was followed in that camera is forgotten and `/health` counts it in `clock_resets`.
- **A new visitor after a gap is not taken for the last one:** old tracks are dropped before the new detections are matched, so the second intruder raises its own alert.
- **The profiles by arming mode apply with the real server:** an armed house takes the profile of the `arming_mode` the server sends.
- **A stream cut in the middle is an error:** a camera that stops after some pictures, with ffmpeg failing, is no longer taken for a normal end.
- **A crossing with the feet exactly on a counting line is counted.**
- **A made-up scene is said as such:** with `simulate`, `/health` and `/counts` carry `"simulated": true` and every answer the header `X-Armor-Simulated`.
- **The context of a large house fits:** the default `max_body_bytes` of the service is 262144, what the synchronisation may send.
- **Erasing also removes the copies of an older vault** (`<vault>.legacy`), which held the same people.
- **Screenshots in the README:** pictures of this repository running on made-up sample data, with a caption in each of the eight languages.
- The test count in the READMEs matches the tests that run now.

## [0.2.2] - Retried clones and more tests of the engine edges
### Changed

- **The workflow that fetches the other repositories tries a failed clone again:** up to three attempts with a short wait, so a network hiccup no longer turns the run red.

- Tests for branches that no test reached: a length that is not a number, a busy service whose client is already gone, a place given back when a request thread cannot start, the state of the engine of the service, and a recording that ignores the polite stop.
- The name and e-mail of the author are now in the file headers and at the start of the README.

- **No workflow runs on a timer any more:** the scheduled triggers (and the notice sent to the central dashboard, where there was one) are removed, so GitHub Actions only works on the software of this repository when it changes or when a person starts it.

## [0.2.1] - Camera schedules in a named time zone and bursts of clients

- The README is made again from its shared source, with the current number of tests.
- The CI fetches the sibling repositories from the server and the owner it runs on, so it also works on a copy of the ecosystem hosted somewhere else.
- **Camera schedules in a named time zone:** `"time_zone": "Europe/Madrid"` makes the windows follow the summer and winter clock changes (a fixed `utc_offset_minutes` ran an hour off for half the year). A schedule with neither, parsed on a machine in UTC (as a container is), logs a warning. On Windows the `tzdata` package is now installed with the module.
- **A burst of clients is no longer refused:** the local service keeps up to 128 connections waiting to be taken instead of 5; the limit of requests at once does not change.
- **Tests for the reading of pictures when the program or the reader misbehaves:** a reader slower than the stream, a stream that ends without a picture with and without a word from ffmpeg, one that closes its output and stays alive, one that never gives a picture, a picture cut in the middle and wrong arguments; the module entry point and the check of the loopback address.

## [0.2.0] - Hostile input refused cleanly, steadier video stream, next clip after a full one

- **A request with a number of hundreds of digits or with thousands of nested brackets is refused** (400 from the service, a normal error from the file reader and the context sync) instead of ending the thread or the loop with an unhandled error.
- **A noisy video stream no longer stalls:** the error output of ffmpeg is read all along, so a camera with many decoding errors cannot fill the pipe and stop the pictures; the reading threads also end when the caller stops early.
- **An event that arrives after the open clip reached its maximum length opens the next clip** instead of being counted in a clip that does not contain it.
- **The shared tools read the output of processes as UTF-8:** `tools/status_lights.py`, `tools/sync_manifests.py` and `tools/universal_readme_check.py` are the current copies; on Windows a character outside the code page no longer breaks a check.

## [0.1.9] - Token files with a byte-order mark, cut answers handled and an audit log that survives a cut line

- **A token file saved with a byte-order mark is read:** some editors write one at the start of a UTF-8 file, and the service, the delivery and the context sync refused the token because of it. Only that leading mark is dropped; every other check of the token is as before.
- **A cut or garbled answer of the server or of the service is a normal delivery or synchronisation failure** instead of an unhandled error.
- **An audit log whose last line was cut no longer blocks every later record:** the chain goes on from the last line that can be read, on a line of its own, and `verify` still names the damaged one.
- **The shared project tool is the current one:** the copy follows the shared repository, which now knows the new solar panel node.
- **The copy of the shared validator is current:** `tools/armor_ci_validate.py` now also checks with `node --check` that the scripts served to a browser parse, in a repository that has them under `panel/` or `public/`.

## [0.1.8] - Safer ffmpeg protocols, retried and identified event delivery, pinned detector models and a time-jump guard

- **The structure generator can write a figure read from the code:** `tools/make_structure.py` resolves `{{fact:NAME|LAST}}` in the descriptions of `docs/structure.json` where the documentation tools are next to the repository, and writes LAST (the figure it had when last written) everywhere else, so a repository still builds on its own.
- **The test counts of the repository structure are read from the code:** the tests, test modules, JSON Schemas and conformance payloads that `docs/structure.json` states are `{{fact:...}}` markers now, so the tree and the picture follow the tests instead of a number typed by hand.
- **The Security and Updates lights of the Project status table follow the evidence ceiling:** they cannot be above what the Hardware row may show for the evidence of the manifest, and Security is never green; the rows that were higher are now orange in the eight READMEs, and `tools/status_lights.py` is the new shared copy.
- **The file tree of the README is drawn from the structure source:** the text tree in the eight READMEs is generated from `docs/structure.json`, the file that also draws the picture, so the two cannot disagree; it lists the TensorRT detector, the streams and recording, the analytics and schedule, the second phase and the delivery modules.
- **The Architecture picture rounds its coordinates to two decimals:** the legend positions no longer carry floating-point noise such as 399.9999999999999, so `make_architecture.py --check` gives the same answer on every machine; the shared tool is the one of ARMOR-COMMON.
- **The shared tools of the manifest and the status lights gain an opt-in strict check of the evidence:** `sync_manifests.py` and `status_lights.py` take `--strict-evidence` (off by default; `ARMOR_STRICT_EVIDENCE=1` switches it on for `armor_ci_validate.py`).
- **The protocols ffmpeg may open can be set in the file of a camera:** the streams of a camera take an optional `ffmpeg_protocols` (for example `file,rtsp,rtsps,tcp,udp,tls,rtp,crypto`); it limits what ffmpeg can open both for the analysis stream and for the recording. Without it nothing changes.
- **The delivery can send a stable identifier with every event:** `event_id` (true or false, false by default) in the `delivery` settings adds an `event_id` made from a hash of the event itself, so a retry of the same event carries the same one and a server that takes the field records it once. It is off by default because a server that does not know the field refuses the event. Tests.
- **The model of a detector can be pinned by its hash:** an optional `sha256` in the settings of the ONNX detector and of the TensorRT detector (64 hexadecimal digits) makes the detector refuse, before anything opens it, a model or engine file whose SHA-256 differs; an engine is code that runs when it is loaded. Without it nothing changes. Tests for the same file, another file, a missing file and the settings.
- **The protocols ffmpeg may open can be limited:** `ffmpeg_command` and `read_frames` take an optional `protocols` list (names of letters and digits separated by commas, such as `file,rtsp,rtsps,tcp,udp,tls,rtp,crypto`) that is passed to ffmpeg as `-protocol_whitelist` before the input, so a playlist file cannot make it open other addresses. Nothing is added when it is not given, which is what happens today. Tests for the command and for the values that are refused.
- **The delivery of events can try again when the server does not answer:** `retries` (0 to 5, 0 by default, which is what happens today) and `retry_backoff_s` (0 to 30 seconds, 1) in the `delivery` settings. An event is sent again, a little later each time, only when the server could not be reached or answered with a server error; a refusal (4xx) is never sent again. `GET /health` shows `retried` once retries are on. Stopping the delivery now always gets into a full queue (the oldest waiting event goes and is counted). Tests with a double for the post and for the wait.
- **An observation far ahead of the last one of its camera is refused:** `max_forward_jump_s` of the service settings (default 3600 seconds, 0 for no limit) answers `409` when an observation is more than that ahead, and does not move the camera's clock, so one producer with a wrong clock can no longer lock the camera out for the right ones.

## [0.1.7] - YOLOX detector option, sealed vault of the second phase and guards for personal data

- **The ONNX detector reads a YOLOX-nano model and has a detector file that is off by default:** the settings `output_format` (`rows` as before, or `yolox`, the raw output of the export placed on its grid with the objectness times the best class score and merged here) and `input_range` (`unit` as before, or `byte`), the label list `coco80`, a detector file with `enabled` false (`detector-example`, `check-detector-config` with `--open` to try the model) and `build_detector`, which opens nothing while it is off; a model whose anchors or values per anchor do not match is refused. The weights stay outside the repository. Tested with a doubled model session (no weights and no runtime needed); the real model on a CPU or the Jetson is the pending physical check.
- **The usage guide shows what `sync-context --help` prints:** a picture of the help of the command that carries the lines of the server to the live service (`images/sync-context-help.svg`), and a test that fails when the options change and the picture is not made again.
- **The example of the `delivery` settings points at the current port of the server:** `DELIVERY_EXAMPLE` now uses `http://127.0.0.1:18080` instead of the old 8080, so the shared port scan of the family finds no old number left.
- **The vault of the second phase is sealed with AES-256-GCM:** `seal` and `unseal` keep their shape and now use the optional `cryptography` package, imported only when a second-phase feature is on or a vault is configured (without it the second phase does not start and says how to install it). A vault written by the earlier scheme is read, copied beside the vault as `.legacy` (never over an existing copy) and sealed again. The tests use a stand-in for the AES-GCM class, so they run where the package is not installed, plus one test with the real package when it is.
- **The second phase (search by meaning, plates, faces) gets the guards that personal data needs:** enabling a feature needs an administrator and the explicit confirmation of its notice (in the eight languages); `retention_days` erases old sightings and index entries; every use, allowed or denied, goes to a hash-chained audit log that holds no plate, name or description; what the features remember is kept only in an encrypted vault (`vault_file` with the key of `key_file`, a wrong key or a changed file is refused); the list of authorised vehicles, enrolling people, export and erasure on request, and wiping the index are for the administrator only; a plate read says whether the vehicle is authorised and still authorises nothing. Nothing in the module can reach the network. Synthetic readings from a file (`scripted_readers`) replace real data in tests. The readers are still the simulated ones.

## [0.1.6] - Activity events, new simulated capabilities and TensorRT detector

- **More tests of the opening of a TensorRT engine and of the context command:** the packages of the Jetson are replaced by stand-ins so that every way the engine can fail to open is tried on a computer (no file, no packages, a file that is not an engine of this version, an error of the runtime, a good engine), and the command that hands the server's context to the service is tried with one round that fails and with the loop that the person stops.
- **The delivery of events to the server refuses a port that is not a number from 1 to 65535 and closes the answer of a refusing server:** an address such as `https://host:abc` used to pass the settings and then fail on every event; it now stops the service settings with its reason. New tests of abuse: names that only start like this machine, odd spellings of an address, a token that tries to add a header, odd bytes in the token file, a server that redirects (the token goes to nobody else), a flood of events, an event that cannot be written as JSON and a seeded fuzz of the settings.
- **The service can hand its activity events to the server:** the optional `delivery` object of the service settings (`url`, `token_file`, `kinds`, `queue_max`, `timeout_s`; off, `null`, by default) makes the live service post each event of the chosen kinds (`zone_enter`, `dwell` and `loiter` unless the settings say otherwise) to `POST /api/v1/ai/activity-events` of the server with the bearer token of the observation service. The token comes from the file or from `ARMOR_VISION_DELIVERY_TOKEN`, never from the settings file; the address must be https or this machine; the events wait in a bounded queue (the oldest is dropped and counted) and one thread sends them, so a slow or absent server never holds up a detection. The `notify: false` that a profile of the arming mode puts on the events of its zones travels untouched, so the server records the event and does not tell the people the alarms go to. `GET /health` counts what was sent, refused and dropped.
- **A TensorRT detector for the Jetson Orin NX behind the same interface:** `load_detector("tensorrt", settings)` opens a serialized engine with the Jetson packages; the engine is an interface, so `TensorrtDetector` runs on any machine with `SimulatedEngine` and says its evidence is `simulator`. The reading of a real engine has never run on a Jetson.
- **Two streams from one camera:** `parse_stream_pair` and `analysis_frames` read the small stream for the movement check and the detector, and `SegmentRecorder` copies the main stream without decoding it into segments named by their start time.
- **Clips with the seconds before and after the event, and retention by type:** `ClipPlanner` picks the recorded segments of each event from `pre_seconds` before to `post_seconds` after it (and extends the clip while the event goes on), and `plan_retention` lists what may be erased by type of event; nothing is erased unless the caller gives the function that erases.
- **Speed in a zone, objects left behind and PTZ follow:** `SpeedEstimator` works from four reference points of the picture and their place on the ground, `AbandonedObjectDetector` reports a bag-like object alone for long enough, and `PtzFollower` computes the speeds that would centre the followed object (it never sends a command to a camera).
- **Masks and sensitivity by hour, with profiles for day, night and away:** `parse_schedule` and `Pipeline(..., schedule=...)` change the masks, the grey difference and the cells needed according to the time of the frame, the weekday and the arming mode.
- **The event can say where the objects are heading:** `track_vectors` and `Pipeline(..., with_vectors=True)` add the optional `vectors` (a unit direction and a speed per followed object, at most 16) that the shared contract of the vision event now describes.
- **Search by meaning, licence plates and faces, all off by default:** each has its own switch, cannot be turned on without acknowledging its privacy notice (in the eight languages), raises `FeatureDisabled` while off, compares faces only with people who enrolled with consent, and has only simulated readers (`evidence: simulator`).
- **Detection zones and mode profiles read from the server's context:** `parse_context_detection` reads `cameras[].detection` (up to sixteen zones per camera in the shape of this configuration, and one profile per arming mode with the zones watched), `ActivityEngine.set_camera_detection` reports the zones that the profile of the context's mode watches (every zone when the mode has no profile) together with the configured ones, and `POST /context` takes them with the counting lines. A camera with invalid zones loses only its own; the sensitivity of a profile sets the lowest confidence that counts in the zones of the server (`events.sensitivity_floor` of the activity configuration: low 0.7, normal 0.5, high 0.3 by default, never lower for a lower sensitivity) and `notify: false` of a profile puts `notify: false` in the events of those zones, so the server does not tell the people; the zones of the configuration are not affected. Tests: 20 more.
- Tests: 327 (before 210).

## [0.1.5] - The CI checks the coverage floor of this repository: a workflow of its own runs `tools/coverage_check.py` on every push and fails when the lines or the branches covered by the tests fall under the numbers of `docs/coverage_threshold.json` (

- **The CI checks the coverage floor of this repository:** a workflow of its own runs `tools/coverage_check.py` on every push and fails when the lines or the branches covered by the tests fall under the numbers of `docs/coverage_threshold.json` (the shared workflow checks a floor only where there is a `package.json`).

- **The command line and the motion core have a coverage floor and tests for their edges:** `docs/coverage_threshold.json` holds the least the tests may cover (lines and branches) and `tools/coverage_check.py` runs the tests with coverage and fails under it. The new tests reach the files the heat map route and the live service cannot read, a map that cannot be answered, the service started and stopped, and in the motion core a frame of the wrong size, the mask of ignore rectangles and a mask of the wrong size. The command line has 97 % of its lines covered (it had 93 %) and the motion core 100 % (it had 75 %).

- **Tests for the edges of the context client and of the ONNX detector:** a certificate file that cannot be used, an answer of the service with a wrong status or that is not JSON, what the sync loop says when rounds fail and recover, a runtime or a model that cannot be opened, the tensor made from a grey frame and the two shapes of the model output (14 tests).

- **A source of grey frames from a video stream or file:** `armor_vision.video_source.read_frames` reads an `rtsp://` or `rtsps://` address (or a file) through ffmpeg and yields the frames the movement model takes. It starts ffmpeg without a shell or standard input, refuses addresses that carry a user name or a password and any other scheme, keeps width, height and rate inside limits and reports a stream that is not there or goes quiet instead of hanging. It only reads. Tests: 14 more.
- **A video bench:** `tools/video_bench.py` and the workflow `Video bench` serve a recorded clip (a still scene and then a block that crosses it, no person) as an RTSP stream from a test server, read it back through ffmpeg and check that the quiet seconds give no movement, that the crossing is movement that goes from the left to the right, that a room whose light goes on, with nobody in it, is no movement in any cell, and that a stream that is not there is reported. It proves the video path on a recorded clip; a real camera is still to be tried.
- **The example address in the help of sync-context uses the current port of the server** (18080, not the old 8080).

## [0.1.4] - The crossings of each counting line, as numbers: the engine keeps how many crossings each line has had to the left and to the right, and GET /counts of the live service lists them per camera and line (armor.vision.counts/v1),... (and 1 more changes)

- **The crossings of each counting line, as numbers:** the engine keeps how many crossings each line has had to the left and to the right, and `GET /counts` of the live service lists them per camera and line (`armor.vision.counts/v1`), so the server can show them. Nothing but counts is kept or handed out. Tests: 9 more.
- **The client that carries the context of the server to the service:** `python -m armor_vision sync-context` asks the server for its context (`GET /api/v1/ai/context`, with the token of the observation service) and hands it to the live service (`POST /context`), once or every few seconds, so the counting lines drawn in Studio reach the service by themselves. It never follows a redirect, limits the size of what it takes, never prints a token, and does nothing until it is started. Tests: 10 more, run against a stand-in server and a real service on this machine.

## [0.1.3] - Simulation bench: tools/simulationbench.py runs the command line of the service end to end against the simulated camera scenes it ships with (an alert for the person in the driveway while armed away and none at home,... (and 1 more changes)

- **Simulation bench:** `tools/simulation_bench.py` runs the command line of the service end to end against the simulated camera scenes it ships with (an alert for the person in the driveway while armed away and none at home, repeatable runs, the activity events, the heat map written as a valid picture, and the refusals) and the workflow `Simulation bench` runs it on every push. No camera, detector model or network is involved.
- **Counting lines per camera, read from the server's context:** `parse_context_lines` reads `cameras[].lines` of the server's context (up to sixteen per camera, the format Studio draws), `ActivityEngine.set_camera_lines` counts their crossings together with the global ones, and the live service takes the context with `POST /context` (same sign-in as `/ingest`, 503 while the pipeline is off). A camera with invalid lines loses only its own; a camera that is not configured is ignored. Tests: 9 more.

## [0.1.2] - The movement model is the one of the shared repository: motioncore.py is a byte-for-byte copy of the one in ARMOR-COMMON (the observation service of the server uses the same file); the grid, the masks of a camera and the... (and 2 more changes)

- **The movement model is the one of the shared repository:** `motion_core.py` is a byte-for-byte copy of the one in ARMOR-COMMON (the observation service of the server uses the same file); the grid, the masks of a camera and the regions of the pipeline are built on it, regions can also be read as rectangles `{x, y, w, h}`, and a test fails when the copy differs from the original.
- **The launchers find the shared repository through `ARMOR_COMMON_DIR`:** `build`, `build-test`, `test` and `run` (`.sh` and `.bat`) use the folder named by that variable when it is set and the sibling `ARMOR-COMMON` folder otherwise, so a checkout with another layout builds without changing a file.
- **The movement check decides per pixel, like the one of the server:** a pixel has changed when it differs from the previous picture by more than `motion_threshold` after the typical change of the whole picture is taken away, so a camera's automatic exposure, a cloud or the switch to infrared no longer wakes the detector; the grid is only used to say where it moved (a cell moves when a tenth of its pixels changed) and the masks are left out of the median.

## [0.1.1] - The vision event is versioned and can carry the radar tracks, a frame only looks at the visits of its own camera and a pipe inside a code span no longer splits a table cell in the README

- **The vision event is versioned and can carry the radar tracks:** `make_event(..., radar_tracks=N)` writes the second version (`armor.vision.event/v2`, the same fields plus `radar_tracks`); without it the event stays the first version. Three tests pin both versions and the refusal of a bad count. Tests: 138 (before 135).
- **A frame only looks at the visits of its own camera:** the rules keep the open visits of each camera apart, so ending the visits of an object that left no longer walks through the visits of every other camera (the events are the same).
- **A pipe inside a code span no longer splits a table cell in the README:** the command that answers one heatmap query shows its output formats escaped, in the eight languages.

## [0.1.0] - Zones and masks can be written as rectangles, a flood of detections cannot slow the tracker down and the errors of the pipeline can be told from a bug

- **A zone or a mask can be written as a rectangle:** `"rect": {"x", "y", "w", "h"}` is read as its four corners, so the zones to ignore that the server keeps and the ones Studio draws can be used as they are; a zone gives `points` or `rect`, not both.
- **A flood of detections cannot slow the tracker down:** the new `limits` of the configuration (`max_detections`, default 100, and `max_tracks`, default 200) keep the most certain detections of a frame and stop a camera from following more than that at once; what is left out is counted as a dropped detection.
- **The errors of the pipeline can be told from a bug:** `UnknownCameraError` and `NoDetectorError`, both a `VisionError` (and still a `KeyError` and a `RuntimeError`), replace the bare ones.

## [0.0.9] - Recorded detections can be run through the zone rules and an ONNX detector on the CPU that stays off unless it is built

- **Recorded detections can be run through the zone rules:** the new command `replay FILE [--config FILE] [--mode MODE]` reads a file of recorded detections (the JSON-lines format of the activity pipeline) and prints the alerts and detections each zone would have raised, with their count per zone, so the zones, the masks and the inertia can be tuned offline on what the cameras really saw. Nothing is sent anywhere. A file that cannot be used, or a camera that is not in the configuration, exits with 2 and prints nothing: a recording of another house must not look like a quiet one.
- **An ONNX detector that runs on the CPU, off unless it is built:** `OnnxDetector` (with `parse_onnx_settings`, and `load_detector("onnx", settings)`) runs a model with one image input and rows `x1, y1, x2, y2, score, class` as output, applies the confidence threshold, merges overlapping boxes of the same class and limits the count. `onnxruntime` is not a dependency: without it the detector says so. The model path, the labels and the thresholds are in a settings object that is checked whole. It has only been tested with a stand-in for the session; no real model has been run.
- Tests: 129 (before 119).

## [0.0.8] - The live service bounds what its clients can cost it, draws a map after the engine is released and keeps exact counters of accepted and refused requests under many threads

- **The live service bounds what clients can cost it:** the settings gain `request_timeout_s` (a client that goes quiet in the middle of a request is dropped instead of holding a thread), `max_connections` (at most that many requests are handled at once; the next one gets `503` with `Retry-After`) and `render_cache_entries` (the drawing of a map that has not changed is kept and handed out again; 0 turns it off). All three are checked at start-up like the other settings.
- **A map is drawn after the engine has been released:** the route is split in two halves, `heatmap_plan` (checks the query and reads the map) and `heatmap_draw`, so a large PNG or SVG no longer holds the lock that the observations need; `heatmap_route` gives the same answers as before.
- **The counters of accepted and refused requests are exact under many threads.**
- Tests: 119 (before 112), 7 of them for the service under load.

## [0.0.7] - The live service can ask for a token, and must when it is open to other machines

- **The live service can ask for a token, and must when it is open to other machines:** the settings gain `token_file`, the path of a file that holds the token (the environment variable `ARMOR_VISION_SERVICE_TOKEN` does the same; never both, and never in the settings file, so it is never in a repository). With a token every request, `GET /health` included, needs `Authorization: Bearer <token>`, compared in constant time, and anything else is an empty `401`. With `allow_remote` true the service does not start without one. A token of fewer than 24 characters or with odd characters is refused; the token is never printed, not even by `check-service-config`, which only says whether there is one.

## [0.0.6] - A live service keeps the activity engine in memory and serves the heat map, and the heat map route can be mounted by a server

- **A live service keeps the activity engine in memory and serves the heat map:** `python -m armor_vision serve --activity-config FILE [--config FILE] [--service-config FILE]` runs the same engine the command line uses, takes detections as they happen (`POST /ingest`, one observation per request, in time order for each camera) and answers `GET /heatmap?camera=&format=&scale=` from that memory instead of replaying a file for every request (`GET /health` tells what it holds). Its settings are in a file (`service-example` prints one, `check-service-config` checks one): the address (the loopback one unless `allow_remote` is true), the port, the largest request, the most detections in one observation and the longest query; an unknown field or a value out of range means it does not start. It stores nothing on disk, keeps no secret and keeps only counted positions; a scene can be simulated at start (`simulate`). The command `heatmap-route` is unchanged.
- Tests: 112 (before 97), 15 of them for the service.
- **The heat map route can be mounted by a server:** the new command `heatmap-route` answers one `GET /heatmap` query (camera, format, scale) from the activity configuration and a file of recorded detections and prints the answer as one JSON line (`status`, `content_type`, `body_base64`). The route is still `heatmap_route`, so a pipeline that is off answers 404 and a bad query 400; a wrong configuration or a file that cannot be read exits with 1 or 2 and prints nothing, so it is never taken for an empty map. Nothing else changes: the other commands and their output are the same.
- Tests: 97 (before 90), 7 of them for the new command.

## [0.0.5] - An activity pipeline with simulated cameras, events and a heat map, off by default, and a type check in the CI

- **An activity pipeline with simulated cameras and a heat map (off by default):** the new activity configuration (`enabled` is `false` unless the file says otherwise) switches on a pipeline that turns detections into activity events (`zone_enter`, `zone_exit`, `dwell`, `loiter`, `line_cross`, with `authorizes_action: false`) and keeps a heat map of activity: counts per cell of a grid over the scene, over a configurable time window with optional decay, normalised as weight divided by the maximum, exportable as JSON, PNG or SVG (standard library only) and bounded in memory. The detections come from a pluggable source: a deterministic synthetic scene (a seed gives the same objects every time) or a file of recorded detections; a malformed, backwards-in-time or oversized file is refused whole. Only aggregated positions are kept: no picture, box or identity is stored or exported. New commands `simulate --simulate-events`, `simulate --heatmap OUT`, `activity-example` and `check-activity-config`, and the handler of `GET /heatmap` for the service that will mount it (this repository has no server of its own). With the switch off, everything behaves as before; the real camera or RTSP source is for the hardware and is not written.
- Tests: 90 (before 61), including tests that pin the existing simulation output and property tests with a fixed seed.
- **The CI type-checks the source:** the project declares its mypy configuration, so the shared workflow runs ruff and mypy on it.

## [0.0.4] - The lights of Project status follow the evidence of the manifest, the universal README and the pictures of the README from shared tools

- **The lights of Project status follow the evidence of the manifest:** the manifest says how far the repository has been shown to work (`evidence`: `host-test`, `simulator`, `bench` or `field`) and the validator fails when a light is above what that evidence and the maturity allow (`tools/status_lights.py`), so a green that never ran on real hardware cannot come back.
- **The README follows the universal layout:** security, interfaces, configuration, testing, troubleshooting and roadmap sections and the architecture and repository-structure pictures, in the eight languages.
- **The layout of the README is checked in the CI:** the validator runs the shared `tools/universal_readme_check.py` and fails when the README differs from the universal layout.
- **The pictures of the README come from shared tools:** `tools/make_architecture.py` draws `images/architecture.svg` from `docs/architecture.json` and `tools/make_structure.py` draws the Repository Structure (the text tree and the animated picture) from `docs/structure.json`; both measure every text, and `--check` fails when a picture, its description or the code it points to disagree. They are vendored from ARMOR-COMMON like the shared CI checks.

## [0.0.3] - The manifest says what the project is: a library without a service of 

- The manifest says what the project is: a library without a service of its own, that produces alert and detection events.
- The repository has a security policy, a code of conduct, a contributing guide and a support file.
- The banner follows the animated style of the ecosystem banners, with the name, the kind and the technologies of the project.
- The commands of the README are also given for bash (`PYTHONPATH=src python -m armor_vision ...`), in the eight languages, and the test count reads in each language.

## [0.0.2] - Loitering that is caught, one event per visit, and a configuration that cannot lie

- **Somebody who comes into a zone and stands still now fires it** once its `min_seconds` is over (before, the "did not move" rule silenced the zone before a long inertia could pass, so loitering was never reported). An object that was already standing still when it entered still makes no event.
- **A frame the detector misses does not open a new visit:** visits end when the tracker has lost the object, not when one frame lacks it, so one person gives one event, not one per blink of the detector.
- **The tracker follows a quick walker:** a detection with no overlap still continues a track when its centre is within one box size (low frame rates, close-up walkers), ranked below any real overlap.
- **Modes:** the server's `disarmed` has an explicit meaning (alert zones are not watched, detection zones record); events carry `timestamp_ms`.
- **The configuration:** `zones` or `masks` that are not lists, NaN and Infinity (in `min_seconds` and in the JSON file), bow-tie polygons and polygons with almost no area are refused with a clear line; a detection with a confidence outside 0..1 or NaN is dropped.
- The masked cells of the motion grid are worked out once per set of masks, not on every frame.
- Tests: 42 (before 38).

## [0.0.1]

- First version: the tested core of the camera analysis service, in plain Python without dependencies.
- **Zones and masks** drawn on normalised coordinates (0 to 1), so one drawing works at any resolution. A zone has a label filter, a kind (`alert` or `detection`) and an inertia of N pictures and N seconds before it counts; a mask is where movement is ignored. The configuration is checked strictly: any error gives no configuration at all, so nothing silently watches less than was drawn.
- **Motion first:** two grey pictures are compared on a 16 x 9 grid; the detector runs only when enough cells outside the masks have changed.
- **A tracker** keeps the identity of each object between pictures and notices what stands still; a parked object is remembered for minutes and makes no new events.
- **Rules:** an object counts when its feet are inside the zone, it fires once per visit, and the arming profile (for example `away` or `home`) chooses which zones are watched; an unknown mode watches everything.
- **Events** (`armor.vision.event/v1`) report what was seen and always carry `authorizes_action: false`. The message is not part of the ARMOR-COMMON contract yet.
- `armor-vision check-config FILE` validates a configuration and `armor-vision simulate` runs a built-in scenario (a person crossing the driveway, a parked car, movement behind a masked tree).
- 38 tests. There is no real detector model yet and nothing has run on a camera or on the Jetson Orin NX.
