# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Add an [MP4-only mode](TYPE_ENCODING.md#mp4_only) for Encoding tasks that
  generates a single MP4 rendition using the 1080p profile by default.

## [1.12.2] - 2026-12-09

### Added

- Add `update-stack.sh --skip-email-when-up-to-date` to suppress email after a
  successful run with no updates.

### Fixed

- Recover completed Encoding tasks when their encoding process finishes after
  a Runner restart.
- Fix an `answer: unbound variable` error when answering the CPU transcription
  or Live prompts in `install-stack.sh`.
- Generate video outputs for Motion JPEG (MJPEG) sources, including AVI files,
  while continuing to treat embedded JPEG cover art as a thumbnail.
- Validate each selected component with `check_config.py` before any restart
  in `update-stack.sh`. A failed check blocks all restarts and is reported in
  the update log and configured email. After fixing the errors, rerun with
  `--always-restart`. See the [upgrade guide](UPGRADE.md#11-automated-stack-update-script).

## [1.12.1] - 2026-11-26

### Security

- Apply the [download host policy](CONFIGURATION.md#outbound-downloads) to task
  sources, Studio metadata and tracks, and encoding dressing assets, checking
  each redirect. Use signed URLs when downloads require URL-based authorization.
- Keep `magicyuv` in `MEDIA_CODEC_DENYLIST` to mitigate CVE-2026-8461 during stack
  updates when the Runner's FFmpeg is older than 8.1.2 or its version cannot be
  verified. The update report indicates when `magicyuv` can be removed. See the
  [upgrade guide](UPGRADE.md#11-automated-stack-update-script).
- Bound API request bodies, reject example Runner tokens,
  and restrict proxy trust for HLS viewer counts.
- Verify SMTP server certificates.
- Pin CI and Docker build dependencies.
- Normalize Encoding source filenames to prevent FFmpeg argument injection.

### Fixed

- Normalize Encoding output filenames so punctuation in source names cannot
  make generated files unavailable through the result API.
- Keep file-task status responses compact so the Manager can reconcile finished
  tasks when a completion callback fails.
- Reject malformed [`cut` configurations](TYPE_ENCODING.md#cut) before
  encoding starts in Encoding and Studio tasks, and preserve fractional seconds
  when calculating the cut duration.

## [1.12.0] - 2026-11-20

### Security

- Keep the stack installer's Live relay password on a dedicated pipe, separate
  from standard output and diagnostics.

### Added

- Send branded MediaMTX installer email reports, including unchanged versions
  and failures, using existing SMTP settings; support `--skip-email`.
- Add a [guided stack installer](../../INSTALLATION.md) for Runner, Manager, or
  both, with optional CPU transcription and Live setup.
- Add an explicit MediaMTX `update --version` command with existing configuration,
  backups and rollback on detected activation failures. See the shared
  [update procedure](../../manager/docs/MEDIAMTX_SETUP.md#native-update-command).
  Reused `PATH` executable links are upgraded locally without changing their targets.

### Changed

- Default native MediaMTX installations to the latest stable release and support `update --version latest`, keeping 1.21.1 as the minimum compatible version.
- Adjust `check_runner_resources.py` estimates: lower the host RAM budget per
  [Live session](OPERATIONS.md#live-resource-estimates) from 2 GB to 1 GB and the
  NVIDIA L40S maximum from 14 to 12 concurrent encodings.
- Use a per-account uv cache (`/tmp/esup-runner-uv-cache-<user>`) in the
  `Makefile` fallback and documented commands, so accounts sharing a host no
  longer block each other's cache.
- Report HLS output access errors with the path, owner, permissions and effective
  Runner account during startup, configuration checks and output creation;
  return a safe HTTP 503 diagnostic when dispatch is rejected for storage access.
- Complete incomplete encodings with persistent `warnings` and downloadable results;
  missing outputs, missing streams and unrecovered encoding errors remain blocking.
- Write MediaMTX logs to `LOG_DIR/mediamtx_<instance>.log` alongside stdout,
  including `mediamtx_runner.log` for the shared Runner service, and document
  targeted logrotate rotation.
- Document [disk space maintenance](OPERATIONS.md#disk-space-maintenance),
  including uv/model cache cleanup and storage retention limits for Live and
  mixed task groups.

### Fixed

- Explicitly report unchanged Git sources in `update-stack.sh` emails instead
  of marking checked components as updated.
- Stop monitored Runner instances gracefully on termination signals.
- Preserve CUDA 12 transcription profiles during stack updates and document
  dependency profiles for rollback and service restarts.

## [1.11.2] - 2026-11-06

### Added

- Add diagrams for encoding, studio, transcription and Live workflows, with
  README links to task workflows, architecture and repository structure.

### Fixed

- Complete Debian GPU installation prerequisites with kernel/header metapackages
  and DKMS so future kernel upgrades also install matching headers.

## [1.11.1] - 2026-10-29

### Added

- Accept configured public HLS prefixes such as `/runner-0/hls/` without proxy URL rewriting.

## [1.11.0] - 2026-10-26

### Security

- Require torch 2.13.0 or newer to fix CVE-2025-3000. Move the CUDA 12
  transcription profile to `torch==2.13.0+cu126`; run
  `make sync-transcription-gpu-cuda12` to update existing installations.
- Require Pillow 13.0.0 or newer to fix image parsing, TIFF encoding, and
  Ghostscript argument injection vulnerabilities.

### Changed

- Separate native Live installation into Manager and Runner quickstarts, with
  an explicit handoff before the first broadcast.
- Document and recommend `FORWARDED_ALLOW_IPS` for HAProxy deployments.

### Fixed

- Treat unavailable runners during `update-stack.sh` smoke tests as a warning,
  reporting `skipped (No runners available)` in the console and update email.
- Preserve MP4 video duration on sparse variable-frame-rate sources during CPU
  and GPU encoding.
- Remove duplicate CORS headers from the documented Nginx HLS proxy examples.
- Assign the service account's `.cache` directory and new parent directories to
  `SERVICE_USER` during `make init`, including an existing root-owned `.cache`.
- Warn instead of failing resource and storage checks when Live setup is incomplete.
- Retry truncated single-pass Whisper output once with overlapping chunks, keeping
  final coverage validation and confirmed trailing-silence handling.

### Added

- Monitor the Runner MediaMTX at startup and every 12 hours when Live is enabled,
  with administrator email alerts and `LIVE_MEDIAMTX_HEALTH_CHECK_INTERVAL_HOURS`.
- Accept `.m4a` source files for encoding and transcription tasks.
- Add `scripts/install_mediamtx.py start --instance NAME` to validate and start
  MediaMTX without replacing custom units or restarting active services.

## [1.10.0] - 2026-10-14

### Security

- Normalize and confine Live output paths before filesystem access. Reject
  session, playlist, rendition and segment symlinks, and recheck session
  directories before creation or cleanup to prevent redirected HLS access.

### Changed

- Include `parameters.video_id`, when available, in task failure emails.
- Accept stable MediaMTX versions >= 1.21.1, keeping 1.21.1 as the default
  download and allowing an explicit newer release for new installations.
  Preserve installed binaries and document manual upgrades, Live interruptions
  and rollback for native services and Docker.
- Report Live outgoing bandwidth per viewer and for `--live-viewers`, using the
  configured rendition video/audio bitrates independently of the transcoder.
- Include Live CPU/NVENC, CPU fallback, rendition count and optional total viewer
  delivery budgets in `check_runner_resources.py`; retain configured Live task
  groups in sizing suggestions and check the targeted GPU device.
- Updated runtime and development dependencies in `uv.lock` to their latest compatible versions,
  including the transcription CPU/GPU stack.
- Select Live encoding explicitly with `LIVE_TRANSCODER=cpu` (default) or `nvenc`, independently of `ENCODING_TYPE`. Remove the former `auto` value; deployments that relied on `ENCODING_TYPE=GPU` must now set `LIVE_TRANSCODER=nvenc`. Keep optional `LIVE_NVDEC` and CPU fallback.
- Default to the installed Runner MediaMTX API on port 10997, `/dev/shm/hls` output and HLS URLs derived from each worker address/port.
- Remove former Live tuning environment overrides. Codecs, presets, frame rate, HLS timing, timeouts and retry count now use fixed internal defaults; remove obsolete assignments when upgrading. See [Live parameters](PARAMETERS.md#internal-live-defaults).

### Fixed

- Skip startup recovery for task incidents acknowledged in the Manager, clearing
  local recovery state without rerunning the task or sending failure emails.
- Validate recovery outputs for the current execution, rebuild missing manifests
  from successful metadata and skip startup retries for replaced attempts.
  Update both components to reject stale callbacks and polling results.
- Accept either advertised private or public Manager completion endpoint when
  it matches the Runner's configured `MANAGER_URL`.
  Canonicalize the callback before persistence and reject mismatches before
  execution with a redacted diagnostic visible in the Manager and CLI test.
- Persist failed Pod broadcaster updates and retry them outside media cleanup,
  including after Runner restarts. Reconcile deferred updates with the latest
  Manager session to avoid replaying an old stop over a replacement publication.
- Defer termination-signal logging and worker cleanup until the signal handler
  has unwound; ignore repeated signals during shutdown to prevent recursive
  cleanup and reentrant log writes.
- Match optional Pod Live synchronization against the broadcaster's `source_id`
  through its REST filter (Pod 4.5.0), allowing a different Pod slug. Update only
  a unique exact match, with no slug fallback and a bounded lookup/PATCH timeout.
- Retain Live as an alternative task in a resource-checked mixed instance when
  sizing recommendations cannot fit a dedicated Live instance.
- Ignore confirmed trailing silence when comparing final VTT coverage with the source duration, preventing complete transcriptions from being incorrectly rejected as truncated.
- Make reused MediaMTX installations available at the default user service executable path without reinstalling the binary.

### Added

- Add periodic checks for abandoned file-based tasks, preserving active work
  and notifying the Manager of terminal outcomes. Configure each instance with
  `TASK_PROCESS_CHECK_INTERVAL_SECONDS` (default `3600`; `0` disables checks).
- Add optional `MANAGER_PUBLIC_URL` for administration links in failure and GPU
  warning emails, falling back to `MANAGER_URL` when unset or blank.
- Report configuration changes after `git pull` in the `update-stack.sh` console
  output and update emails, without exposing values or modifying local `.env`
  files.
- Monitor `nvidia-smi` at startup and every 12 hours in GPU mode, independently
  of running tasks. Send administrator warnings through the existing SMTP
  settings on command failures, missing executable or timeout. Run the shared
  host check on instance 0 only; configure daily checks or disable monitoring
  with `GPU_HEALTH_CHECK_INTERVAL_HOURS`.
- Use `/dev/shm/hls` in Linux Live examples and deployment configuration to keep HLS playlists and TS segments in memory; document capacity and restart behavior.

- Add the `live` task type: pull Manager RTMP sources through a native MediaMTX relay and always transcode them to adaptive HLS with FFmpeg. Support CPU and NVENC encoding, optional NVDEC and CPU fallback, durable stop/recovery, and dedicated or mixed Runner instances.
- Support multiple Live instances in mixed or grouped `RUNNER_TASK_TYPES`, sharing one MediaMTX and common encoding settings, with per-instance HLS URL/directory templates and isolated reservation, cancellation and recovery.
- MediaMTX and Live Runner systemd user units with home-local configuration, private file permissions and writable data/log examples.
- Add `scripts/install_mediamtx.py` for native Runner Live deployments, with versioned downloads, checksum verification, reusable installations, instance configuration, generated credentials and dry-run support.
- Add `scripts/configure_live.py` to connect the application to MediaMTX without copying credentials manually. The helper uses the component's Python environment and locked dependencies, preserves unrelated `.env` settings and creates private backups without restarting services.

## [1.9.1] - 2026-09-25

### Fixed

- Report incomplete HLS/MP4 outputs with the affected file/stream, expected and
  produced durations, and estimated missing duration. Keep the task failed and
  prepend a warning summary to the logs sent to the Manager, including recovery;
  retain chronological details in `encoding.log` and the five-second tolerance.
- Check the Manager before recovering failed tasks with a completion callback,
  preventing deleted tasks from being automatically rerun and sending failure
  emails after a Runner restart. Keep recovery state without rerunning the task
  when the Manager cannot confirm its existence.

## [1.9.0] - 2026-09-24

### Security

- Apply the media codec denylist to dressing credits and watermarks, including
  cached assets, before passing them to media processing.
- Enforce `MAX_VIDEO_SIZE_GB` against received bytes, including Studio and dressing
  downloads; stream media in bounded chunks and discard oversized partial files.
- Validate task identifiers and workspaces before scheduling or executing tasks;
  reject traversal and symbolic task/output directories.
- Require HTTP(S) media track URLs in remote Studio mediapackages, preventing
  XML documents from selecting local server files.
- Validate Studio audio bitrates and preserve FFmpeg argument boundaries for
  media paths and encoding options, preventing injected command arguments.

### Changed

- Improved the Debian 13/CUDA 13.3 GPU guide with DKMS recovery and service configuration guidance.
- Updated the Debian 13/CUDA 13.3 FFmpeg guide to stay on the latest stable FFmpeg 8 release
  (pinned `n8.1.3`) and document the `n9.0.1` stream-truncation regression. FFmpeg `n9.0.2`
  appears to fix it but remains unvalidated with ESUP-Runner; deployment and validation steps
  are documented.
- Refreshed the dependency lockfile, including the transcription CPU/GPU stack and development tools.
- Added a targeted pytest warning filter for the deprecated AnyIO `BlockingPortal` alias used by
  Starlette's `TestClient`.

### Fixed

- Fixed Docker cache defaults so Whisper, Hugging Face, and uv use writable directories under
  `/home/<SERVICE_USER>/.cache/esup-runner` without cache overrides in `.env`.
- Cleared persisted process group IDs together with process IDs when tasks reach a terminal status,
  preventing recovery or stop flows from reusing stale operating-system process identifiers.
- Added post-encoding `ffprobe` validation of HLS and MP4 outputs so missing or empty files,
  missing streams, and audio/video stream truncation beyond a five-second tolerance fail the task
  even when FFmpeg exits successfully. Expected durations account for individual source stream
  lengths and the requested cut window.

## [1.8.0] - 2026-08-25

### Added

- Added the Debian 13 and CUDA 13.3 GPU installation guide.
- Added separate FFmpeg source-build procedures for Debian 11/CUDA 12.4, Debian 12/CUDA 13.2 and
  Debian 13/CUDA 13.3.

### Changed

- Reworked the common FFmpeg source-build page into a navigation and validation reference, and made
  each platform-specific procedure expose its actual validation status and source-revision limits.
- Validated the NVIDIA driver and CUDA 13.3 installation procedure on a Debian 13 target host,
  including the runner NVENC and `scale_cuda` GPU preflight checks.
- Validated the Debian 13/CUDA 13.3 FFmpeg source-build procedure with FFmpeg `n9.0.1` and
  `nv-codec-headers` `n13.1.15.0`, including NVENC, CUVID and the required CUDA filters.
- Added optional `SERVICE_USER` configuration (default `esup-runner`) for cache paths, directory ownership, Docker builds, stack updates, and systemd user-service installation.
- Removed the external `time` wrapper from FFmpeg encoding, audio extraction and thumbnail commands, and dropped the corresponding system package from Runner installation and container requirements.
- Updated Manager health checks to use the stable private `/api/health` endpoint and clarified that `MANAGER_URL` must target the private Manager API rather than the public administration proxy.
- Updated `make init` to load the optional `.env` file before invoking uv, so initialization honors the configured `UV_CACHE_DIR`.
- Refreshed the dependency lockfile.

### Fixed

- Fixed FFmpeg 9 filter capability parsing so two-character flags such as `T.` no longer report
  compiled CUDA filters like `overlay_cuda` as missing, while preserving older FFmpeg formats.
- Improved encoding source probing so missing or inaccessible `ffprobe`, execution failures and invalid JSON return bounded actionable diagnostics and abort encoding with the concrete probe error instead of a generic invalid-video message.

## [1.7.1] - 2026-07-17

### Fixed

- Added an explicit transcription input validation error when a readable media file contains no audio stream, instead of reporting only a generic FFmpeg extraction failure.

## [1.7.0] - 2026-07-16

### Added

- Added explicit, aggregated Runner configuration validation for scalar types, URLs, supported task types, port ranges, runtime modes, Studio defaults, and required paths, including validation before replacing a reloaded configuration.
- Added `scripts/check_config.py` as a non-sensitive preflight command that validates the effective `.env` configuration, reports all detected errors with standard check-script output, and exits with code `2` when invalid.

### Changed

- Refactored task recovery, process cleanup, and task-result path resolution/deletion into dedicated services while preserving the existing API route contracts.
- Simplified encoding, Studio, and transcription entry points and transcription runtime imports to use package-qualified modules, preserving direct CLI execution while removing shared `core` module eviction and per-module path manipulation.
- Modernized Python package licensing metadata to PEP 639 with the `GPL-3.0-only` SPDX expression and explicit license-file inclusion.

### Security

- Prevented filesystem and operating-system error details from leaking through `GET /runner/status` disk-usage diagnostics while retaining full exception details in server logs.

### Fixed

- Fixed encoding of recent iPhone videos containing an unsupported secondary audio track by preserving all ffprobe-recognized audio streams, ignoring unknown tracks, falling back to the primary audio stream when needed, propagating partial FFmpeg failures as failed tasks, and attaching `encoding.log` diagnostics to failed script results.
- Fixed Runner-to-Manager completion notifications so every request phase has a finite timeout and every successful `2xx` response is accepted, avoiding indefinitely blocked task completion notifications.
- Fixed multi-instance lifecycle handling to reserve distinct TCP ports, reject invalid instance and port ranges, stop cleanly when no port remains, propagate child startup failures, reject invalid restart identifiers, and force-stop stubborn children before replacement.
- Made persisted task-status reads and Runner state snapshots thread-safe, returned isolated snapshots, and logged status-file resolution, loading, and persistence failures.
- Fixed production wheel and Docker packaging to include all nested `app` packages, the project README, and bundled static assets, with static files resolved from the installed package.
- Fixed Runner OpenAPI metadata and authentication declarations so contact and license information is emitted under `info`, GPLv3 is advertised, and generated API-key and Bearer schemes are preserved.

## [1.6.0] - 2026-07-10

### Added

- Added a manager-authenticated `POST /task/stop/{task_id}` endpoint that requests termination of running task processes by persisted PGID/PID, with a workspace process scan fallback.
- Added branded multipart HTML task failure emails, with plain-text fallback and embedded ESUP-Runner logo.
- Added `update-stack.sh --send-test-email` to send a preview of the update notification email without running update, restart, or smoke-test steps.
- Added df-like runtime disk-usage diagnostics to `GET /runner/status` for configured storage, cache, Whisper/Hugging Face model, uv cache, and log directories, including total, used, free, usage percentage, and 75%/90% status thresholds.

### Changed

- User-stopped tasks now finish through the existing completion flow as `failed` with the normalized `Cancelled by user.` message, clear stale stop markers on new runs, and skip automatic recovery restarts.
- Improved `update-stack.sh` update emails with the branded HTML template.

### Fixed

- Fixed encoding audio derivatives for cut videos so generated MP3/M4A files use the same `-ss`/`-to` window as video renditions, keeping downstream transcription subtitles aligned with the trimmed media.

## [1.5.0] - 2026-07-02

### Added

- Added optional transcription `source_language` support so callers can force the spoken source language independently from the requested final subtitle `language`, preventing accidental translation after a bad Whisper auto-detection.

### Fixed

- Fixed `make lock-upgrade-gpu-latest` with recent `uv` versions by keeping configured package sources active in the full-lock fallback, so the legacy CUDA12 split no longer blocks latest GPU lock refreshes.
- Fixed transcription VTT post-processing and gap-repair rendering so overlong cues are split into display-safe, time-sliced cues that respect the configured line width and line count while preserving WebVTT cue settings.

## [1.4.0] - 2026-06-29

### Security

- Added a configurable runner-level `MEDIA_CODEC_DENYLIST` defaulting to `magicyuv`, with lightweight MagicYUV binary-signature rejection before FFmpeg, ffprobe, or Whisper process downloaded media.

### Changed

- Encoding GPU runs now warn on H.264 4:2:2/4:4:4 source profiles/pixel formats instead of forcing a CPU fallback.
- Refreshed the runner lockfile dependencies for the 1.4.0 release.

### Fixed

- Fixed the CUDA 12 GPU lock/sync profile by adding a persistent `transcription-gpu-cuda12` extra pinned to `torch==2.10.0+cu128` from the PyTorch `cu128` index, and by making `update-stack.sh --gpu-lock-profile cuda12` sync that extra instead of relocking back to the default CUDA 13-capable `transcription-gpu` stack.
- Fixed encoding task failure reporting so informational probe lines such as `stream fps estimate: 50.000` are no longer surfaced as the final task error.
- Fixed recovered or automatically restarted tasks leaving duplicate stale FFmpeg processes behind by persisting process group IDs and terminating the previous task process group before relaunch.
- Fixed runner API test instability in sandboxed environments by replacing FastAPI/Starlette `TestClient` with a thread-free ASGI test client in the runner test configuration.

## [1.3.2] - 2026-06-19

### Security

- Upgraded and constrained `starlette` to `>=1.3.1,<2.0.0`, `python-multipart` to `>=0.0.32`, and transcription `torch` to `>=2.12.1` (including the CPU lock profile), resolving Dependabot alerts for Starlette request URL/form parsing issues, python-multipart query/form parsing vulnerabilities, and the PyTorch `torch.jit.script` memory-corruption issue.

### Added

- Heartbeat payload now supports runner availability (`available`/`busy`).

### Changed

- Runner heartbeat now sends availability at each heartbeat so manager state stays aligned.
- Added `httpx2` to dev dependencies so Starlette `TestClient` no longer emits the `httpx` deprecation warning during pytest.

### Fixed

- Fixed stale `busy` status after restart/recovery.

## [1.3.1] - 2026-05-27

### Added

- Added `video_duration` in encoding metadata (`get_info_video()`), extracted from the first non-image video stream to preserve sub-second precision for thumbnail scheduling.
- Added focused regression tests for primary-video duration probing, thumbnail fallback/validation behavior, and studio overlay EOF handling.
- Added focused Studio core regression tests for duration normalization/runtime wiring, including probe-duration edge cases and orchestration fallback paths.

### Changed

- Source download retries now keep the default retry budget for regular failures, but automatically extend the retry budget when the endpoint returns an empty HTML placeholder response (`Content-Type` HTML with `Content-Length` absent/0 and zero bytes received).
- Runner logs now include an explicit informational message (with attempt context and retry budget values) when this temporary-source condition is detected and the retry budget is extended.
- Thumbnail scheduling now prefers `video_duration` (float) over container-level duration when available, improving timestamp selection on short-video/long-audio inputs.
- Thumbnail job payloads now include expected output path and an optional timestamp-0 fallback command used when a first seek produces no image.
- Studio PiP filtergraphs now use `eof_action=pass:shortest=0:repeatlast=0` (CPU `overlay` and GPU `overlay_cuda`) to avoid frozen trailing PiP frames and premature truncation.
- Studio core pipeline builders now propagate a computed `target_duration` end-to-end and normalize output duration with `tpad+trim` guards in mixed and single-source paths.

### Fixed

- Improved empty-download diagnostics with response context (`Content-Length`, `Content-Type`, `Last-Modified`) and normalized the final error punctuation.
- Thumbnail extraction no longer reports success when FFmpeg does not produce a non-empty PNG: stale outputs are removed before execution, missing outputs trigger explicit failure, and extraction retries at timestamp `0` when needed.
- Fixed Studio static typing/wiring regressions by aligning injected callback signatures and explicit runtime builder kwargs (mypy clean on `app`).

## [1.3.0] - 2026-05-27

### Added

- Added `source_fps` in encoding metadata (`get_info_video()`), estimated from ffprobe and refined for WebM when needed.
- Added a flattened internal `core/` package under each task handler (`encoding`, `studio`, `transcription`) with stable wrapper entrypoints (`encoding.py`, `studio.py`, `transcription.py`) re-exporting `main` / `parse_args`.
- Added targeted core-coverage tests for encoding/transcription and expanded regression coverage around the new modular runtime paths.

### Changed

- `base_handler.py`: on successful script execution, non-error `stderr` lines are moved to `stdout` for cleaner logs.
- `encoding.py` and `studio.py`: improved WebM handling (CFR output + safer NVENC/quality settings), and `studio.py` now hardens SMIL time parsing (reject invalid/unbounded values, cap timestamps to 5 days).
- `encoding.py`, `studio.py`, and `transcription.py` now delegate to sibling `core/` packages and evict mismatched preloaded `core` modules before import, preventing cross-handler collisions in shared interpreters.
- `transcription_handler.py` now explicitly accepts manager compatibility fields (`model_type`, `duration`) while continuing to ignore them for runtime argument building.
- `app/main.py` now includes API routers idempotently so repeated startup/test lifecycles do not duplicate route registration.
- `app/services/task_dispatcher.py` now runs handler execution in a dedicated single-worker `ThreadPoolExecutor` for deterministic offloading.
- `Makefile` now falls back to `/tmp/esup-runner-uv-cache` when the default `UV_CACHE_DIR` is not writable.
- Added `pytest-timeout` to dev dependencies and configured a default pytest timeout (`30s`, `thread` method) to reduce hanging test jobs.
- `.coveragerc` no longer relies on broad function-level exclusions; coverage now depends on targeted tests.
- Added/standardized module headers and function pydoc strings across encoding/transcription core modules, and refreshed runner docs to match the refactored task-handler layout and transcription pipeline.

### Removed

- Removed legacy compatibility wrappers under `app/task_handlers/*/scripts/`, removed `scripts/*_core` import bridges, and removed legacy studio runtime compatibility module (`app/task_handlers/studio/core/legacy_runtime_api.py`).

### Fixed

- Fixed FFmpeg progress lines being reported as errors in successful tasks.
- Fixed unstable/too-low bitrate risk on WebM sources in encoding/studio NVENC flows.

## [1.2.1] - 2026-04-30

### Changed

- Updated `scripts/generate_tree_diagram.py` default ignore patterns to exclude cache/build artifacts and local data directories from rendered trees (`.uv-cache`, `data`, `*.egg-info`, `htmlcov`).
- Hardened source media download in `app/task_handlers/base_handler.py`: downloads now stream to a temporary `.part` file and are atomically moved to the final path only after full validation.
- Added defensive download checks in the shared handler: reject empty payloads, verify byte count against `Content-Length` when present, and retry transient failures with exponential backoff.
- Added a transcription input pre-check in `app/task_handlers/transcription/transcription_handler.py` using `ffprobe` before launching Whisper, with explicit failure messages when media is unreadable.
- Updated encoding input validation in `app/task_handlers/encoding/scripts/encoding.py` to raise `EncodingValidationError` as soon as the source media is missing or empty, aligning failure handling with CLI exit behavior.
- Expanded runner test coverage for streamed download retries, transcription `ffprobe` pre-check branches, and invalid-input encoding CLI paths.

### Fixed

- Fixed intermittent transcription failures caused by partially downloaded or zero-byte source files being treated as successful downloads.
- Fixed encoding failure reporting so missing or empty input media now produces an explicit non-zero error path instead of a silent early return.
- Fixed studio base generation failure when one mediapackage source is audio-only: mapping now follows the effective pipeline and no longer references `[vout]` when no mixed-video filter graph is built.

## [1.2.0] - 2026-04-22

### Added

- Added `GET /task/status/{task_id}` in `app/api/routes/task.py` so the manager can reconcile task state after outages.
- Added runner-side in-memory task-status tracking in `app/core/state.py` (`running`, `completed`, `failed`, `timeout`) keyed by `task_id`.
- Added an internal shared check-output helper in `app/core/_check_output.py` for consistent runner script status rendering.
- Added rendition bitrate fields (`video_bitrate`, `audio_bitrate`) with input validation in `encoding.py`.
- Added dynamic rendition heights (e.g. `2160`) for CPU/GPU FFmpeg commands and `info_video.json`.
- Added bitrate auto-inference when `video_bitrate`/`audio_bitrate` are omitted, including custom renditions.
- Added targeted encoding tests for validation/inference, dynamic selection, and thumbnail size limits.
- Added a download link for manager statistics CSV (`task_stats.csv`) with a date-stamped filename (`task_stats_YYYYMMDD.csv`) to avoid ambiguity.
- Added a dedicated runner operations runbook (`docs/OPERATIONS.md`) covering service runbook, health/readiness checks, multi-instance validation, storage/cache maintenance, and documentation cross-links.

### Changed

- Updated `STORAGE_DIR` to always default to `/tmp/esup-runner` when not explicitly set.
- Updated task execution flow to record status transitions during `run`/`process_task`, normalize `script_output` payloads, and expose optional `error_message`/`script_output` in status responses.
- Standardized `script_output` rendering across task types to the log-style sections `[info_script.log]` and `[error_script.log]` (including contextual labels for nested payloads such as studio/encoding stages).
- Updated encoding/studio task handlers to preserve meaningful `script_output.stdout` when external script stdout is empty by falling back to `encoding.log` content.
- Updated transcription `script_output` classification so non-error Whisper progress lines (`Loading weights:`) are moved from `stderr` to `stdout` and appear under `[info_script.log]`.
- Startup recovery now reconciles in-flight tasks after runner restart.
- Startup recovery now requalifies initially failed tasks as `completed` when workspace evidence confirms completion (manifest or final artifacts).
- Startup recovery now automatically restarts tasks that are genuinely failed.
- Runner availability is now preserved as `busy` during startup reconciliation/restart, including at manager registration.
- Unified runner check-script text output (`check_ffmpeg.py`, `check_gpu.py`, `check_runner_resources.py`, `check_runner_storage.py`, `check_version.py`) to the shared `✓ INFO` / `⚠ WARNING` / `✗ ERROR` format and aligned final conclusions.
- Moved check output formatting logic out of `scripts/` into the internal application module (`app/core/_check_output.py`).
- Updated runner metadata license reference from `LGPL 3.0` to `GPL 3.0` in `app/__version__.py`.
- Updated monorepo `update-stack.sh` with clearer step-based CLI output, concrete usage examples, and automatic `check_pipeline_tasks.py --with-transcription-translation` execution when runner sync mode targets transcription (`transcription-cpu`/`transcription-gpu`).
- Capped thumbnail extraction at `1280x720` (no upscale), including 1080p/4K sources.
- Updated `docs/TYPE_ENCODING.md` and `docs/TYPE_STUDIO.md` with bitrate fields and optional auto-inference.

### Fixed

- Improved recovery after manager unavailability by enabling post-restart status reconciliation from runner state.
- Adjusted `scripts/check_gpu.py` severity/exit behavior for CPU deployments: CUDA runtime unavailability is now non-blocking (`warning`, exit code `0`) when `ENCODING_TYPE=CPU`, while remaining blocking for `ENCODING_TYPE=GPU` (exit code `1`).
- Fixed 1080p HLS profile to use 1080 bitrate values (not 720).
- Improved transcription dependency failure reporting in `app/task_handlers/transcription/scripts/transcription.py`: missing `torch`/`whisper` now prints actionable remediation steps (`make sync-transcription-cpu|gpu`, service restart, runtime checks) instead of exposing a raw traceback.
- Added focused regression tests for the new transcription dependency-resolution messages and fallback branches, closing remaining coverage gaps in that script section.

## [1.1.1] - 2026-04-15

### Changed

- Renamed documentation pages `docs/RUNNER_CONFIGURATION.md` -> `docs/CONFIGURATION.md` and `docs/RUNNER_PARAMETERS.md` -> `docs/PARAMETERS.md`.
- Updated runner documentation links (`README.md`, `INSTALLATION.md`, `UPGRADE.md`, `PARAMETERS.md`) to follow the new naming.
- Created `scripts/check_gpu.py` to replace the former `make check-gpu` command.
- Added focused transcription-script regression tests for HF Hub warning filtering and CUDA runtime environment alignment (`_apply_runtime_cuda_environment`).

### Fixed

- Closed remaining coverage gaps in `app/task_handlers/transcription/scripts/transcription.py` for warning-filter fallback and CUDA env-application branches.

## [1.1.0] - 2026-04-13

### Added

- Added a shared cache-root configuration (`CACHE_DIR`) with explicit `UV_CACHE_DIR` support for uv package cache handling.
- Added aggregated cache checks in `scripts/check_runner_storage.py` when Whisper/Hugging Face/uv caches are grouped under `CACHE_DIR`.
- Added `UV_CACHE_DIR` storage validation behavior for missing-on-disk uv cache directories (validated against writable parent + free space).
- Added explicit `uv` extra conflicts between `transcription-cpu` and `transcription-gpu` in `pyproject.toml`.
- Documented the monorepo `update-stack.sh` automation workflow in the upgrade guide.

### Changed

- Introduced `LOG_DIR` as the preferred logging variable while keeping `LOG_DIRECTORY` as a backward-compatible alias.
- Updated runner configuration defaults so Whisper and Hugging Face model cache directories derive from `CACHE_DIR` unless explicitly overridden.
- Updated transcription CLI defaults to follow `CACHE_DIR` for cache subdirectories when specific cache env vars are not set.
- Updated `scripts/init.py` to provision `CACHE_DIR` and derived subdirectories (`whisper-models`, `huggingface`, `uv`) with de-duplicated directory creation.
- Consolidated Docker cache mounts from separate Whisper/Hugging Face volumes to a single cache volume/path model.
- Updated `Makefile` to export `UV_CACHE_DIR`, support `UV_LINK_MODE` during `uv sync`, and align Docker permission helpers with `CACHE_DIR`.
- Switched `create-service` and the shipped unit to `systemd --user` scope (`~/.config/systemd/user/esup-runner-runner.service`).
- Updated documentation for new env naming and current transcription platform support notes.
- Refreshed dependency locks in `runner/uv.lock`.

## [1.0.1] - 2026-04-10

### Security

- Upgraded `transformers` to a non-vulnerable range for transcription extras: `>=5.0.0rc3,<6.0.0` (for both `transcription-cpu` and `transcription-gpu`).
- Resolved Dependabot alert related to arbitrary code execution risk in `Trainer._load_rng_state()` when loading malicious checkpoint RNG files (e.g. `rng_state.pth`) in affected versions.
- Regenerated `runner/uv.lock` and updated resolved dependencies, including `transformers` to `5.5.1` and compatible transitive packages.
- Hardened task result filesystem access in `runner/app/api/routes/task.py` by validating `task_id` and result relative paths before file resolution.
- Added strict path boundary checks for manifest/result retrieval and deletion flows to prevent traversal/symlink escape patterns from user-controlled inputs.
- Refactored task result path resolution to traverse filesystem entries from trusted base directories (instead of composing paths from user input), improving robustness against `Uncontrolled data used in path expression` CodeQL alerts.
- Extended storage route security coverage with targeted regression tests in `runner/tests/test_storage_routes_coverage.py`.

## [1.0.0] - 2026-04-09

### Added

- Initial release of the ESUP Runner.
