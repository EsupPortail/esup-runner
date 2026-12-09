# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]


## [1.12.2] - 2026-12-09

### Added

- Add `update-stack.sh --skip-email-when-up-to-date` to suppress email after a
  successful run with no updates.
- Copy the full script output to the clipboard from task details, including
  output shown under Error Details.

### Fixed

- Fix an `answer: unbound variable` error when answering the CPU transcription
  or Live prompts in `install-stack.sh`.
- Validate each selected component with `check_config.py` before any restart
  in `update-stack.sh`. A failed check blocks all restarts and is reported in
  the update log and configured email. After fixing the errors, rerun with
  `--always-restart`. See the [upgrade guide](UPGRADE.md#10-automated-stack-update-script).

## [1.12.1] - 2026-11-26

### Security

- Separate Runner and application API tokens by the `runners` and `app` label
  prefixes, scope tasks to their submitting application, and retain Runner
  identity after inactivity. Existing default labels remain valid. See the
  [upgrade guide](UPGRADE.md#check-api-token-labels) for custom labels.
- Persist and deduplicate task completions before sending `notify_url` callbacks,
  so the Manager can accept other completions from the same Runner during
  delivery. Limit each attempt to 20 seconds, connect only to validated IPs,
  and record the HTTP status without the response body.
- Default API documentation to private, reject example credentials, and write
  the administration configuration with owner-only permissions.
- Limit API request bodies and task metadata, validate Runner and Live IDs,
  bound log parsing, and neutralize formulas in statistics exports.
- Verify SMTP server certificates.
- Pin CI dependencies and check formatting with read-only permissions.
- Apply deadlines to Runner ping and status requests and reject bodies over
  2 MiB before parsing JSON.
- Bound file-task dispatch time and limit how much of a Runner rejection is read.

### Fixed

- Skip Runners with invalid ping responses when dispatching a task.

## [1.12.0] - 2026-11-20

### Security

- Keep the stack installer's Live relay password on a dedicated pipe, separate
  from standard output and diagnostics.

### Added

- Send branded MediaMTX installer email reports, including unchanged versions
  and failures, using existing SMTP settings; support `--skip-email`.
- Add a [guided stack installer](../../INSTALLATION.md) for Manager, Runner, or
  both, with generated credentials and systemd startup on Debian/Ubuntu.
- Preserve incomplete-encoding `warnings` in task history and client callbacks,
  display them in task details and flag completed tasks on the main dashboard.
- Add an explicit MediaMTX `update --version` command that preserves existing
  configuration, validates and backs up native installations, restarts active
  services and rolls back detected activation failures. See the
  [update procedure](MEDIAMTX_SETUP.md#native-update-command). Reused `PATH`
  executable links are upgraded locally without changing their targets.
- Add `ADMIN_TITLE` to customize the administration dashboard heading and browser
  tab title, defaulting to `Runners Monitoring`.
- Document [passwordless RTMP publishing](MEDIAMTX_SETUP.md#passwordless-publishing-from-trusted-encoder-ips)
  for trusted encoder IPs, with per-stream permission examples and API verification
  and recovery after YAML changes.

### Changed

- Default native MediaMTX installations to the latest stable release and support `update --version latest`, keeping 1.21.1 as the minimum compatible version.
- Show Runner control connection failures, timeouts, HTTP operations/statuses and
  safe HLS storage rejection details in Live sessions while retaining reservations.
- Explain recognized RTMP connection failures in Live diagnostics while keeping
  credentials and ingest paths hidden; direct unknown failures to the original log.
- Allow nested Live publication paths in the default Manager MediaMTX template,
  with the final segment matching the Manager's broadcaster name constraints.
- Write MediaMTX logs to `LOG_DIR/mediamtx_<instance>.log` alongside stdout,
  with targeted logrotate instructions. Manager diagnostics read
  `mediamtx_manager.log` automatically unless a journal unit is selected; remove
  the separate `LIVE_MEDIAMTX_LOG_FILE` setting.
- Clarify [MediaMTX listener overrides](MEDIAMTX_SETUP.md#listener-addresses-and-environment-overrides),
  their precedence over YAML and how to apply address changes.
- Correct the RTMP publication query parameter to `establishment`. Update existing
  encoder URLs to use this name; see [automatic Live publishing](LIVE.md#automatic-rtmp-to-hls-operation).
- Use matching pie sizes and side legends for task type and establishment
  statistics, stacking the legends below the pies on small screens.
- Document [disk space maintenance](OPERATIONS.md#disk-space-maintenance),
  including uv/Docker cleanup, log retention and the distinction between
  Manager history and Runner output retention.
- Use a per-account uv cache (`/tmp/esup-runner-uv-cache-<user>`) in documented
  MediaMTX, Live and upgrade commands, so accounts sharing a host no longer
  block each other's cache.

### Fixed

- Reuse inactive Live broadcaster names on new RTMP paths after session cleanup,
  and report name conflicts without blocking discovery of other broadcasters.
- Explicitly report unchanged Git sources in `update-stack.sh` emails instead
  of marking checked components as updated.
- Require persisted VOD tasks before dispatch, reserve Runner capacity during
  restarts, and deduplicate processed completion callbacks across workers and restarts.
- Correct the Docker uv cache path and clarify service restart and release procedures.
- Ignore stale Runner heartbeats when allocating Live sessions, including before
  the first activity scan after a Manager restart.
- Keep Live establishment and equipment metadata when encoders such as the SMP
  351 repeat identical query parameters; conflicting values are still ignored.
- Keep all establishments visible in the statistics chart legend, with wrapping
  labels beside the pie on wider screens and below it on small screens.

## [1.11.2] - 2026-11-06

### Added

- Support an optional Manager MediaMTX system service running as the service
  account with `CAP_NET_BIND_SERVICE` for direct RTMPS on port 443. Select its
  diagnostic scope with `LIVE_MEDIAMTX_SERVICE_MODE`; existing installations
  keep user mode. See [setup and migration](MEDIAMTX_SETUP.md#system-service-for-port-443).
- Allow the Manager connection helper to configure optional RTMPS while retaining
  its internal RTMP relay and HTTP Control API.
- Reference the shared Runner workflow diagrams from the Live guide and README,
  and link the architecture and repository structure diagrams.

### Fixed

- Reconcile running tasks at Manager startup and mark confirmed unknown Runner
  tasks as failed, so orphaned executions can be restarted from the task interface.
- Keep newer task updates when persisted timestamps use different UTC offsets.
- Hide Live diagnostics on the logs page and the Live session summary and
  monitoring link on the statistics page when `LIVE_ENABLED=false`.
- Use shared blue information dialogs for task stop and restart confirmations.

## [1.11.1] - 2026-10-29

### Fixed

- Remove configuration reload from the dashboard and clarify that the access
  page reloads tokens and administrators; other configuration changes require
  a Manager restart.
- Show a "Task acknowledged" confirmation after acknowledging an incident from
  the dashboard or task details.
- Allow incident acknowledgment in the Nginx reverse-proxy example. Existing
  deployments must [update the proxy allowlist](INSTALLATION.md#publish-the-manager-below-a-url-prefix).
- Remove four-byte Unicode characters from callback `script_output` to avoid
  MySQL encoding errors in Pod, preserving accents and the Manager's full logs.

## [1.11.0] - 2026-10-26

### Security

- Require Pillow 13.0.0 or newer to fix image parsing, TIFF encoding, and
  Ghostscript argument injection vulnerabilities.

### Changed

- Distribute new Live, encoding, transcription and studio tasks across hosts by
  their occupied/online Runner ratio, randomizing ties instead of using registry
  order. Count all task types and each mixed instance once.
- Separate native Live installation into Manager and Runner quickstarts, with
  an explicit handoff before the first broadcast.
- Document and recommend `FORWARDED_ALLOW_IPS` for HAProxy deployments.

### Added

- Monitor the Manager MediaMTX at startup and every 12 hours when Live is enabled,
  with administrator email alerts and `LIVE_MEDIAMTX_HEALTH_CHECK_INTERVAL_HOURS`.
- Add `scripts/install_mediamtx.py start --instance NAME` to validate and start
  MediaMTX without replacing custom units or restarting active services.

### Fixed

- Treat unavailable runners during `update-stack.sh` smoke tests as a warning,
  reporting `skipped (No runners available)` in the console and update email.

## [1.10.0] - 2026-10-14

### Changed

- Reduce default `CLEANUP_TASK_FILES_DAYS` from 60 to 30 days, shortening task
  history when unset.
- Replace the Live dashboard tile with a Runners shortcut when Live is disabled.
- Accept stable MediaMTX versions >= 1.21.1, keeping 1.21.1 as the default
  download and allowing an explicit newer release for new installations.
  Preserve installed binaries and document manual upgrades, Live interruptions
  and rollback for native services and Docker.
- Place compact task log and Live monitoring buttons below the task title and dates, wrapping them on smaller screens. Filter both links by task ID, with log access for every task type and Live monitoring for Live tasks.
- Use the RTMP broadcaster name as the Live source ID in discovery, explicit declarations, Pod dispatch and administration. Require declared IDs to match the final path component and display one source row with the latest session. The Manager MediaMTX template now lets a second authenticated publisher replace the first on the same path; existing installations must apply `overridePublisher: true`.
- Updated runtime and development dependencies in `uv.lock` to their latest compatible versions.
- Include Broadcaster names in Live session search, with the existing partial, case-insensitive matching and lifecycle filters.
- Add a Start / end column after Runner in Live session monitoring, using the administration's datetime format and exposing an end time only for terminal sessions.
- Display Live session report ages using the task list's compact duration labels, retaining seconds for reports less than one minute old.
- Identify Live sessions by Broadcaster while keeping source/event identifiers in their details without a duplicate Broadcaster field, combine codecs and resolutions on one line, and show Broadcaster in the active/recent source table without a separate full source ID panel.
- Show source origin, current RTMP signal and latest retained session separately in Live administration, with source ID copying and links to filtered sessions. Label historical, missing and unconfirmed information explicitly.
- Limit the Live administration source list to current RTMP publishers, retained-session sources and declared broadcasters. Keep private bindings and publication checkpoints across retention; show known sources with a notice when publication observation is unavailable.
- Use fixed internal defaults for Manager Live polling and request timeouts; the former `LIVE_MEDIAMTX_TIMEOUT`, `LIVE_POLL_INTERVAL` and `LIVE_RUNNER_TIMEOUT` environment settings are no longer read. See [Manager Live parameters](PARAMETERS.md#internal-live-defaults).

### Fixed

- Protect relaunched file-based tasks and Runner availability from stale
  callbacks and polling results using `run_id`. Update both components.
- Advertise private and public Manager completion endpoints for VOD and Live
  tasks so Runners configured with either address can report completion.
  Mismatches are rejected before execution with a configuration diagnostic.
- Separate writable Manager logs from the read-only MediaMTX diagnostic mount
  in Live Compose, and initialize owned Manager data storage in the image.
  Document quiet Compose validation and avoid printing secrets during placeholder checks.
- Automatically replace an interrupted automatic Live session after forced
  Runner restart recovery, once cleanup is confirmed and the same RTMP
  publication is still active. Preserve explicit stops and allocation deduplication.
- Stream runner result files and manifests without first buffering their entire
  HTTP response in Manager memory, preventing large downloads from causing
  file-sized memory spikes. Close upstream resources on download completion,
  cancellation, client disconnect, and response-construction failure.
- Include the runner ID and resource URL in result-fetch HTTP error logs, with
  URL credentials, query parameters, and fragments removed.
- Keep the last known codecs and resolution for each Live session when a later Runner report contains empty track lists, including source loss and terminal cleanup. Continue updating signal and counters from current reports.
- Isolate Manager test persistence from installed application data, including state initialization and shutdown hooks.
- Link an existing MediaMTX executable from PATH into the user unit's default location, and stop the documented startup procedure if installation or configuration validation fails.

### Added

- Show active tasks on busy Runner detail pages, with task type, status, optional
  video ID and a direct link to task details.
- Add persistent acknowledgment for failed, warning and timed-out tasks from
  the dashboard and task details. Hide handled incidents from Needs attention
  while preserving history and statistics; clear acknowledgment on task restart.
  Updated Runners also skip automatic recovery of acknowledged task incidents.
- Report configuration changes after `git pull` in the `update-stack.sh` console
  output and update emails, without exposing values or modifying local `.env`
  files.
- Show each task's establishment as an accessible, color-coded initials badge in the admin dashboard and task list, with normalized matching and stable fallback colors for unknown establishments.
- With Live enabled and `LIVE_AUTO_START=true` (the default when enabled), discover accepted RTMP publications without requiring a `LIVE_SOURCES` declaration. Persist private source bindings and broadcaster identifiers across restarts, expose authenticated source discovery, and support optional declarations before publication.
- For each detected publication, start HLS, retry when Runner capacity becomes available, stop its automatic session when the encoder disconnects, and deduplicate handling across Manager workers and restarts. Keep API-driven starts available when automatic startup is disabled.
- Show the latest automatic session and its playback status through source discovery; add automatic-session badges in administration.
- Provide identifiable Live diagnostics in administration, including sanitized MediaMTX authentication failures from a user journal or mounted log file.
- Support idempotent restart of a stopped session while its RTMP publication continues, and use shared Bootstrap confirmation dialogs for Live actions.
- Add a Live administration page with session states, freshness, source and media measurements, Runner capacity and CSRF-protected stops.
- Add Live icons throughout administration and deduplicate terminal Live statistics.
- Document multiple Live workers declared in one Runner `.env`, with shared MediaMTX and dynamic HLS routes; add an isolated grouped media/recovery validation procedure.
- Live allocation, metrics and heartbeat recovery for mixed Runners advertising Live alongside VOD task types.
- MediaMTX installation in the service account's home and systemd user services, allowing routine Live operations without sudo.
- Add `scripts/install_mediamtx.py` for native Manager Live deployments, with versioned downloads, checksum verification, reusable installations, instance configuration, generated credentials and dry-run support.
- Add `scripts/configure_live.py` to connect the application to MediaMTX without copying credentials manually. The helper uses the component's Python environment and locked dependencies, preserves unrelated `.env` settings and creates private backups without restarting services.
- Live session API with exclusive runner reservations, persistent dynamic HLS URLs for Esup-Pod, MediaMTX source monitoring, reconciliation and multi-instance deployment documentation.

## [1.9.1] - 2026-09-25

### Fixed

- Explain `Invalid request origin` errors in administration actions with
  `MANAGER_PUBLIC_URL` configuration guidance and a suggested browser-facing URL
  when available, while preserving existing CSRF checks.

## [1.9.0] - 2026-09-24

### Security

- Reject shared-storage manifest symlinks, including concurrent replacements,
  and validate manifest responses before returning them.
- Protect administration forms and task actions against CSRF with signed tokens
  and origin checks against `MANAGER_PUBLIC_URL`, including reverse-proxy prefixes.
- Reject runner re-registration with a different authorized token, checking
  ownership and persisting the update under the same RunnerStore lock across
  Manager workers. Preserve same-token restart registration.

### Changed

- Refreshed the dependency lockfile and aligned task-route test imports with the updated
  formatting tools.
- Added a targeted pytest warning filter for the deprecated AnyIO `BlockingPortal` alias used by
  Starlette's `TestClient`.

### Fixed

- Restored `/manager/health` as a backward-compatible alias of the authenticated `/api/health` endpoint for Esup-Pod integrations.

## [1.8.0] - 2026-08-25

### Added

- Added optional `SERVICE_USER` configuration (default `esup-runner`) for cache paths, directory ownership, Docker builds, stack updates, and systemd user-service installation.
- Added validated `MANAGER_PUBLIC_URL` for the public administration interface. Its optional path is automatically used as FastAPI's `root_path` for root-path-aware administration pages, static assets, redirects, cookies, forms, JavaScript requests and protected OpenAPI documentation, while the Manager API and Runner callbacks keep using the private `MANAGER_PROTOCOL://MANAGER_HOST:MANAGER_PORT` address. If the new variable is absent, it falls back to that private URL for compatibility with existing installations.

### Changed

- Separated the Manager's network identities: `MANAGER_HOST` now advertises the private API (defaulting to `127.0.0.1`), `MANAGER_BIND_HOST` controls the listening interface (defaulting to `0.0.0.0`), and launch/configuration/runtime checks now display and validate the effective private and public URLs independently.
- Updated `update-stack.sh` to use `MANAGER_PUBLIC_URL` for administration links in update emails, with fallbacks to the computed private Manager URL and the Runner configuration.
- Moved the authenticated Manager health endpoint from `/manager/health` to `/api/health` and updated runtime checks and deployment documentation accordingly.
- Updated `make init` to load the optional `.env` file before invoking uv, so initialization honors the configured `UV_CACHE_DIR`.
- Refreshed the dependency lockfile.

### Fixed

- Fixed favicon, logo, and other bundled static assets returning `404` when `MANAGER_PUBLIC_URL` defines a path prefix and the reverse proxy strips that prefix, while preserving support for proxies that forward it unchanged.
- Fixed `scripts/check_pipeline_tasks.py` result downloads to store verification copies under `<RUNNERS_STORAGE_DIR>/<task_id>/downloads/` instead of creating files in the Manager source directory.

## [1.7.1] - 2026-07-17

### Fixed

- Prevented duplicate processing by not retrying `notify_url` callbacks after an ambiguous HTTP read timeout, while preserving retries for connection failures and non-success HTTP responses.

## [1.7.0] - 2026-07-16

### Security

- Hardened daily JSON task persistence by rejecting unsafe task IDs and preventing path traversal or symlink escapes outside the configured persistence directory for task records, tombstones, temporary files, and corrupted-file backups.

### Added

- Added explicit, aggregated Manager configuration validation for scalar types, URL components, ports, supported modes, numeric limits, credentials, required paths, CORS, and priority settings, including validation before replacing a hot-reloaded configuration.
- Added `scripts/check_config.py` as a non-sensitive preflight command that validates the effective `.env` configuration, reports all detected errors with standard check-script output, and exits with code `2` when invalid.
- Added a shared styled confirmation dialog for destructive admin actions, with explicit target and irreversible-impact warnings for task, administrator, and authorized-token deletion, including bulk task deletion.

### Changed

- Changed the admin dashboard `Needs attention` task list to order incidents by creation date, newest first, and display their creation timestamp instead of their last update timestamp.
- Made the admin dashboard shortcut cards fully clickable and keyboard-focusable, with explicit accessible labels and clearer hover/focus states.
- Refactored task callback delivery/retries, Runner reservation and deduplicated dispatch, and local/remote task-result access into dedicated services while preserving the existing API route contracts.
- Updated the Bootstrap JavaScript bundle to `5.3.3` across the manager administration, credentials, documentation, statistics, and task pages.
- Restricted runner completion notifications to terminal statuses (`completed`, `failed`, `timeout`) and aligned the manager API documentation.
- Modernized Python package licensing metadata to PEP 639 with the `GPL-3.0-only` SPDX expression and explicit license-file inclusion.

### Fixed

- Increased the admin dashboard page rate limit so the built-in auto-refresh no longer trips the `10/minute` threshold during normal use.
- Fixed the generated OpenAPI contract so authentication schemes match each route (`Bearer`, `X-API-Token`, or Basic), public endpoints remain unsecured, and `X-Runner-Version` is documented as required while preserving the explicit missing-header `400` response.
- Fixed manager wheel and container packaging so all `app` subpackages, templates, static assets, and package metadata work when the manager is launched outside the source directory.
- Fixed manager-side `notify_url` callbacks to accept every successful HTTP `2xx` response and use bounded connection, read, write, and pool timeouts.
- Fixed local task-result manifest retrieval blocking concurrent async requests by moving shared-storage reads to a worker thread.
- Improved `scripts/check_pipeline_tasks.py` status polling to retry transient transport failures within the task deadline, bound in-flight requests and sleeps, and treat runner `timeout` as terminal.

## [1.6.0] - 2026-07-10

### Added

- Added a `Needs attention` panel to the admin dashboard highlighting offline runners, task incidents (`failed`, `warning`, `timeout`), and `running` tasks without updates for at least 300 minutes, with direct links, compact labels, and video IDs when available.
- Added copy-to-clipboard controls for task IDs on the admin dashboard task lists.
- Added an admin dashboard auto-refresh control with countdown, pause/resume action, and browser-local preference persistence.
- Added compact task age labels to the admin dashboard task list, with a stronger visual cue when pending/running tasks approach the attention threshold.
- Added quick filters to the admin dashboard `Needs attention` panel to isolate offline runners, task incidents, and stale running tasks.
- Added delete and restart actions to the admin task detail page, reusing the existing task action constraints for protected statuses.
- Added a protected `POST /task/stop/{task_id}` endpoint that proxies running-task stop requests to the assigned runner without changing manager-side task status before the completion callback.
- Added admin stop controls for running tasks on the task detail page and task list, including bulk stop requests and action availability messages.
- Added branded multipart HTML email notifications, with plain-text fallback and embedded ESUP-Runner logo, for manager-side notify callback warnings.
- Added `update-stack.sh --send-test-email` to send a preview of the update notification email without running update, restart, or smoke-test steps.
- Added live runner disk-usage monitoring on the admin runner detail page, showing df-like total, used, free, usage percentage, and status icons for runner storage/cache directories.
- Added date-filter-aware downloads for `task_stats.csv` from the statistics dashboard.
- Added full credentials self-service on `/admin/credentials` for both `AUTHORIZED_TOKENS__*` and `ADMIN_USERS__*`: create (secure token generation / bcrypt password hashing), delete, and copy-to-clipboard actions, with `.env` persistence and immediate config reload.
- Added a `Reload config` action to the credentials page header, aligned with admin reload behavior.

### Changed

- Changed admin dashboard task age labels to use day-based durations for long-running tasks and keep task list items to two visual lines.
- Improved admin dashboard runner/task list items so each row is fully clickable, visually aligned with incident links, and clearer for keyboard and screen-reader users.
- Improved `update-stack.sh` update emails with the branded HTML template.
- Masked runner tokens on the admin runner detail page and tightened small dashboard/statistics labels.
- Removed unused duplicate runner-token helpers (`verify_runner_token`) and kept token checks on active route paths only.
- Unified `Reload config` button presentation across admin dashboard and credentials page using a shared visual style that stays distinct from the primary `Refresh` button.
- Tightened light/dark contrast for subtle UI text and reload button states, and improved dark-theme log timestamp readability for better WCAG AA legibility.

### Fixed

- Fixed manager CI stability in sandboxed environments by using a thread-free ASGI test client and removing real DNS/email dependencies from task route unit tests.
- Fixed manager cleanup handling for `CLEANUP_TASK_FILES_DAYS=0` so zero disables cleanup instead of deleting nearly all historical task records.
- Fixed the admin runner detail page to derive runner online/offline status from heartbeat age, matching the main dashboard.
- Improved credentials-page accessibility for screen readers by exposing reload/copy feedback as explicit live status regions (`role="status"`, `aria-live="polite"`, `aria-atomic="true"`).

## [1.5.0] - 2026-07-02

### Changed

- Refreshed the manager lockfile dependencies for the 1.5.0 release.

## [1.4.0] - 2026-06-29

### Changed

- Improved `scripts/check_pipeline_tasks.py` failure output by printing bounded runner `script_output` diagnostics while keeping the Montpellier media source as the first default candidate.
- Refreshed the manager lockfile dependencies for the 1.4.0 release.

### Fixed

- Fixed `scripts/check_pipeline_tasks.py` smoke checks to leave `notify_url` empty by default, avoiding false warnings from flaky public callback test services while still allowing explicit callback tests with `RUNNER_NOTIFY_URL`.

## [1.3.2] - 2026-06-19

### Security

- Upgraded and constrained `starlette` to `>=1.3.1,<2.0.0` and `python-multipart` to `>=0.0.32`, resolving Dependabot alerts for Starlette request URL/form parsing issues and python-multipart query/form parsing vulnerabilities.

### Added

- Heartbeat payload now supports runner availability (`available`/`busy`).
- Added `RunnerStore.try_reserve()` for atomic runner reservation.

### Changed

- Runner state is now updated from heartbeat availability when provided.
- `/task/execute` now reuses an equivalent in-flight task ID (deduplication).
- Dispatch fingerprint now includes `task_type`, `source_url`, `parameters`, `notify_url`, `app_name`, and `etab_name`.
- `/tasks/restart-selected` keeps in-place restart behavior (`preferred_task_id` bypasses execute-time dedup/reservation).
- Added `httpx2` to manager dev dependencies so Starlette `TestClient` no longer emits the `httpx` deprecation warning during pytest.

### Fixed

- Fixed stale `busy` status after runner restart/recovery.
- Fixed race on near-simultaneous `/task/execute` calls causing `Runner is busy`.
- Fixed runner availability rollback on manager -> runner dispatch exceptions.

## [1.3.1] - 2026-05-27

### Changed

- Release created to stay synchronized with the runner.

## [1.3.0] - 2026-05-27

### Changed

- Refactored `scripts/check_pipeline_tasks.py` orchestration into dedicated helpers (mode/timeout/source resolution and step execution) to keep behavior explicit and easier to maintain.
- Added a short pacing delay before the `language=en` transcription translation check when `--with-transcription-translation` is enabled, reducing transient runner contention on single-transcription-runner deployments.
- `scripts/check_pipeline_tasks.py` now retries with the next configured/default source URL candidate when a source download fails, instead of failing immediately on the first unreachable media URL.
- Updated manager documentation (`docs/INSTALLATION.md`, `docs/DOCKER.md`, `docs/OPERATIONS.md`) to reflect `check_pipeline_tasks.py` auto-loading of `MANAGER_URL` / token from `.env` and the optional transcription+translation smoke mode.
- Added `pytest-timeout` to dev dependencies and configured a default pytest timeout (`30s`, `thread` method) to avoid hanging test jobs.
- Expanded manager regression coverage across API/auth/OpenAPI/persistence/runner flows and refreshed `manager/uv.lock` accordingly.

## [1.2.1] - 2026-04-30

### Changed

- Updated OpenAPI documentation references (`docs/CONFIGURATION.md`, `docs/PARAMETERS.md`) with detailed `OPENAPI_COOKIE_SECRET` behavior: signature purpose (integrity), non-encryption note, empty-value fallback, multi-instance recommendation, and secure secret generation example.
- Updated `scripts/generate_tree_diagram.py` default ignore patterns to exclude cache/build artifacts and local data directories from rendered trees (`.uv-cache`, `data`, `*.egg-info`, `htmlcov`).

### Fixed

- Fixed `scripts/check_pipeline_tasks.py` encoding smoke-test payload so `rendition` is sent as a valid JSON string (not a Python dict string), preventing runner warnings (`Failed to parse rendition parameter`) and unintended fallback to default rendition configuration.
- Fixed admin/runtime config reload propagation across Gunicorn workers: `/admin/reload-config` now publishes a shared reload marker so updated `.env` `ADMIN_USERS__*` / `AUTHORIZED_TOKENS__*` are picked up without restarting the manager service.
- Fixed private OpenAPI admin access flow to avoid clear-text token leakage in `/admin/docs` links and to authenticate docs via secure HttpOnly cookie (while keeping `?token=...` as optional fallback when `OPENAPI_ALLOW_QUERY_TOKEN=true`).
- Fixed private OpenAPI cookie hardening: auth cookie is now signed/opaque (no raw token value), with configurable TTL (`OPENAPI_COOKIE_MAX_AGE_SECONDS`) and optional per-request rotation (`OPENAPI_COOKIE_ROTATE_EACH_REQUEST`).
- Fixed `test_task_service_unit.py` persistence side effects by mocking `save_tasks()` in that test module, preventing orphan `run` tasks from being written to `data/YYYY-MM-DD/run.json` during test runs.

## [1.2.0] - 2026-04-22

### Added

- Added an hourly running-task reconciliation background service that polls each assigned runner via `GET /task/status/{task_id}`.
- Added an internal shared check-output helper in `app/core/_check_output.py` for consistent manager script status rendering.
- Added date-range filtering on the statistics dashboard so usage data can be analyzed over a selected period (`app/api/routes/statistics.py`, `app/web/templates/statistics.html`).
- Added a dedicated manager operations runbook (`docs/OPERATIONS.md`) and moved statistics maintenance guidance there (backup/edit/reset of `data/task_stats.csv`, period-based pruning examples), with README navigation updated accordingly.

### Changed

- Changed task-retention defaults from `30` to `60` days for `CLEANUP_TASK_FILES_DAYS` (`app/core/config.py`, `.env.example`, docs).
- Changed task cleanup semantics to apply retention to all task statuses (including `running`, `pending`, `warning`, `timeout`), not only `completed`/`failed` (`app/services/task_service.py`).
- Changed cleanup persistence behavior so expired tasks are deleted through persistence tombstones across day directories instead of memory-only removal (`app/core/state.py`, `app/services/task_service.py`).
- Re-enabled the admin config reload control in `app/web/templates/admin.html` and updated its status text to report the number of authorized tokens after reload.
- Updated task lifecycle handling so manager-side `running` tasks are reconciled from runner-reported statuses (`running`, `completed`, `failed`, `timeout`) and persisted automatically.
- Unified manager check-script text output (`check_runtime.py`, `check_version.py`, `check_pipeline_tasks.py`) to the shared `✓ INFO` / `⚠ WARNING` / `✗ ERROR` format and aligned final conclusions where applicable.
- Updated manager metadata/documentation license references from `LGPL 3.0` to `GPL 3.0` (`app/__version__.py`, `docs/README.md`, `docs/VERSION_MANAGEMENT.md`).
- Updated monorepo `update-stack.sh` with clearer step-based CLI output, concrete usage examples, and automatic `check_pipeline_tasks.py --with-transcription-translation` execution when runner sync mode targets transcription (`transcription-cpu`/`transcription-gpu`).
- Updated task-route test fixtures for completion/CSV scenarios to use explicit `test-task-*` identifiers instead of ambiguous `t1` IDs.
- Refreshed dependency lockfile in `manager/uv.lock`.

### Fixed

- Fixed stale historical tasks reappearing in admin/task snapshots by filtering production local-only entries using `CLEANUP_TASK_FILES_DAYS` retention on task age (`app/core/state.py`).
- Fixed recurring re-persistence of expired tasks into current-day directories by deleting expired task IDs from persistence (tombstone + file deletion) during retention cleanup (`app/services/task_service.py`, `app/core/persistence.py` integration via state helpers).
- Prevented stale `running` tasks after manager downtime by adding periodic reconciliation against runner task status.
- Improved `scripts/check_version.py` portability by gracefully skipping the OpenAPI assertion with a warning when `fastapi` is unavailable in minimal environments.
- Prevented `pytest`/`make ci` test runs from polluting `data/task_stats.csv` by skipping CSV appends in test execution context (`app/api/routes/task.py`).
- Excluded update smoke-test tasks (`etab_name = Quick manual test`) from `data/task_stats.csv` statistics so manual validation traffic is not counted as production usage (`app/api/routes/task.py`).
- Fixed PyLance typing error in persistence lock helpers by annotating returned/stored locks as `BaseFileLock` (instead of `FileLock`) to match `filelock` runtime aliasing on current platforms (`app/core/persistence.py`).

## [1.1.1] - 2026-04-15

### Security

- Hardened `scripts/check_runtime.py` report output to avoid clear-text logging findings from CodeQL (`Clear-text logging of sensitive information`) by hiding runtime configuration values and token content.

### Added

- Added a dedicated manager runtime configuration guide in `docs/CONFIGURATION.md`, including `.env` variable behavior, security hardening options, and a full copy/paste configuration example.
- Added a dedicated manager parameter reference in `docs/PARAMETERS.md`, aligned with the runner documentation style.

### Changed

- Updated documentation navigation to reference `docs/CONFIGURATION.md` and `docs/PARAMETERS.md` from manager README/installation/upgrade docs and the repository root `README.md`.
- Updated `scripts/generate_password.py` to accept admin labels containing `.`, `-`, and `@` (email-compatible), and aligned the installation guide example accordingly.
- Kept runtime report diagnostics useful by showing minimal non-sensitive status (`configured`/`missing`) while preserving hidden values.
- Preserved compatibility for existing runtime-check tests and helper contracts (`_mask_secret`, context keys) while applying the logging hardening.

## [1.1.0] - 2026-04-13

### Added

- Added support for `CACHE_DIR` and `UV_CACHE_DIR` in configuration/bootstrap flows so cache directories can be managed explicitly.
- Documented the monorepo `update-stack.sh` automation workflow in the upgrade guide.

### Changed

- Introduced `LOG_DIR` and `RUNNERS_STORAGE_DIR` as the preferred environment variable names while keeping `LOG_DIRECTORY` and `RUNNERS_STORAGE_PATH` as backward-compatible aliases.
- Updated shared storage path resolution in task result routes to accept both legacy/new names and emit clearer configuration errors.
- Updated `scripts/init.py` to create directories from the new env naming (`LOG_DIR`, `RUNNERS_STORAGE_DIR`, `CACHE_DIR`, `UV_CACHE_DIR`) with legacy alias support.
- Updated Docker/installation documentation and examples to use the new env variable names and compatibility notes.
- Updated `Makefile` to export `UV_CACHE_DIR` and support `UV_LINK_MODE` during `uv sync`.
- Switched `create-service` and the shipped unit to `systemd --user` scope (`~/.config/systemd/user/esup-runner-manager.service`), including manager service helper scripts.
- Refreshed dependency locks in `manager/uv.lock`.

## [1.0.1] - 2026-04-10

### Security

- Removed token content from unauthorized authentication logs in `manager/app/core/auth.py` to avoid clear-text exposure of sensitive API/Bearer token values.
- Kept existing authentication behavior (constant-time token comparison and HTTP 401 responses) while hardening log hygiene.

## [1.0.0] - 2026-04-09

### Added

- Initial release of the ESUP Runner Manager.
