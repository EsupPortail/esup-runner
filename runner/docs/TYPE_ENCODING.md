# Runner task type: `encoding`

This page documents the **`encoding`** runner task type: what it does and which **JSON parameters** the Manager must send.

> Send `cut`, `rendition`, and `dressing` as JSON strings. MP4-only mode also accepts `rendition` as a JSON object.

## Quick navigation
- [What it does](#what-it-does)
- [Input](#input)
- [Manager parameters](#manager-parameters-json-strings)
  - [mp4_only](#mp4_only)
  - [rendition](#rendition)
  - [cut](#cut)
  - [dressing](#dressing)
  - [video identification metadata](#video-identification-metadata)
- [Example Manager payload](#example-manager-payload)
- [Full TaskRequest example](#full-taskrequest-example)
- [Error handling](#error-handling)
- [Common pitfalls](#common-pitfalls)

## What it does

[![Encoding workflow: source download, optional preparation, FFmpeg processing and result files](encoding-workflow.png)](encoding-workflow.png)

The `encoding` task downloads a media file from `source_url` into a per-task workspace and runs the FFmpeg pipeline implemented in:
- [app/task_handlers/encoding/encoding_handler.py](../app/task_handlers/encoding/encoding_handler.py)
- [app/task_handlers/encoding/encoding.py](../app/task_handlers/encoding/encoding.py)
- [app/task_handlers/encoding/core](../app/task_handlers/encoding/core) (modular runtime package used by `encoding.py`)

Outputs typically include:
- HLS playlists (`*.m3u8`) and/or MP4 renditions
- Audio derivatives (`.mp3`, `.m4a` depending on input)
- Thumbnails (`*_0.png`, `*_1.png`, `*_2.png`)
- Overview sprite (`overview.png`) + VTT (`overview.vtt`)
- Metadata (`info_video.json`) and logs (`encoding.log`)

Output filenames derived from the source drop accents and replace spaces and
characters disallowed by the result API, such as parentheses, with underscores.

## Input
- `source_url`: must point to a downloadable media file (mp4, mkv, webm, …). The runner validates the filename extension and replaces whitespace, quotes, backslashes and control characters in the local filename with underscores.

## Manager parameters (JSON strings)
All parameters are optional.

`rendition`, `cut`, and `dressing` are JSON strings.
`video_id`, `video_slug`, and `video_title` are plain scalar values (typically strings).

### `mp4_only`

Set `"mp4_only": true` in `parameters` to generate one MP4 without HLS, audio derivatives, thumbnails, or overview files. The source must have a video stream. Metadata and logs are still written. The default is `false`.

Provide a single valid `rendition` with `encode_mp4` set to `true`, as a JSON object or a JSON string. If `rendition` is missing, invalid, or contains multiple entries, the Runner uses the 1080p profile (`1920x1080`, `3000k` video, `192k` audio). Scaling preserves the source aspect ratio.

### `rendition`
Rendition configuration used to define the output ladder (resolution + bitrates) and whether MP4 is produced for each rendition.

**Format** (JSON string):
```json
{
  "360": {"resolution": "640x360", "video_bitrate": "750k", "audio_bitrate": "96k", "encode_mp4": true},
  "720": {"resolution": "1280x720", "video_bitrate": "2000k", "audio_bitrate": "128k", "encode_mp4": true},
  "1080": {"resolution": "1920x1080", "video_bitrate": "3000k", "audio_bitrate": "192k", "encode_mp4": false}
}
```

**Fields**
- Keys: numeric heights like `"360"`, `"720"`, `"1080"`, `"2160"`.
- `resolution` (string): required format `WIDTHxHEIGHT`; height must match the key (`"2160"` => `"3840x2160"`).
- `video_bitrate` (string): optional, validated format like `"750k"`, `"3M"`, `"1.5M"`. Auto-inferred if omitted.
- `audio_bitrate` (string): optional, validated format like `"96k"`, `"192k"`. Auto-inferred if omitted.
- `encode_mp4` (bool): whether MP4 is produced for that rendition.

Notes:
- 2160p (4K) is **not** in the default ladder. It is encoded only if explicitly provided in `rendition`.
- The script deep-merges existing defaults for known renditions, so partial updates remain possible (for example updating only `encode_mp4` on `720`).
- New renditions (for example `2160`) can omit bitrates; the script infers values from the default ladder.

### `cut`
Trim a segment of the input before encoding.

**Format** (JSON string):
```json
{
  "start": "00:00:07",
  "end": "00:00:17",
  "initial_duration": "00:17:00"
}
```

**Fields**
- `start` (required): segment start time.
- `end` (required): segment end time.
- `initial_duration` (optional): if provided and `end` exceeds it, the script clamps the end time.

Each timestamp must be a string with one or two hour digits, two minute digits,
and two second digits separated by colons. Fractional seconds are optional, as
in `00:00:07.250`. Invalid cut configurations cause the encoding step to fail.

**Behavior notes**
- When valid, the script sets a global `SUBTIME` to `-ss <start> -to <end>`.
- Effective duration (after cut) is used for thumbnails/overview timestamps.

More details: see the `cut` section on this page.

### `dressing`
Apply “dressing” transformations **before** the final encoding:
- watermark overlay
- opening/ending credits concatenation

**Format** (JSON string):
```json
{
  "watermark": "https://example.org/assets/watermark.png",
  "watermark_position_orig": "top_right",
  "watermark_opacity": "80",
  "opening_credits_video": "https://example.org/assets/opening.mp4",
  "opening_credits_video_duration": "00:00:05",
  "ending_credits_video": "https://example.org/assets/ending.mp4",
  "ending_credits_video_duration": "00:00:08"
}
```

**Fields**
- `watermark` (optional): URL of an image (downloaded by the script).
- `watermark_position_orig` (optional): one of `top_left|top_right|bottom_left|bottom_right`.
  - `watermark_position` is also accepted for backward compatibility (can be French labels).
- `watermark_opacity` (optional): string percentage `"0"`..`"100"`.
- `opening_credits_video` / `ending_credits_video` (optional): URLs of videos to prepend/append.
- `opening_credits_video_duration` / `ending_credits_video_duration` (optional): duration hint (seconds or `HH:MM:SS`).

**Execution order**
1) If opening/ending credits are used *and* `cut` is present, the script first applies the cut to the **main video only**, then disables `SUBTIME` for the final encode.
2) Watermarking is applied to the (possibly cut) main video.
3) Credits are concatenated around the main video.
4) Final encoding runs on the resulting intermediate file.

### Video identification metadata
Optional parameters used for identification/tracking only:

- `video_id`
- `video_slug`
- `video_title`

These values are:
- accepted by the encoding handler,
- forwarded to the encoding script,
- written to `info_video.json` when present,
- not used to alter encoding behavior.

## Example Manager payload
Example of a task request (showing the important parts):

```json
{
  "task_id": "<uuid>",
  "etab_name": "example",
  "app_name": "manager",
  "task_type": "encoding",
  "source_url": "https://example.org/media/video.webm",
  "notify_url": "https://manager.example.org/callback",
  "parameters": {
    "cut": "{\"start\":\"00:00:10\",\"end\":\"00:00:40\",\"initial_duration\":\"00:17:00\"}",
    "rendition": "{\"360\":{\"resolution\":\"640x360\",\"video_bitrate\":\"750k\",\"audio_bitrate\":\"96k\",\"encode_mp4\":true},\"720\":{\"resolution\":\"1280x720\",\"video_bitrate\":\"2000k\",\"audio_bitrate\":\"128k\",\"encode_mp4\":true},\"1080\":{\"resolution\":\"1920x1080\",\"video_bitrate\":\"3000k\",\"audio_bitrate\":\"192k\",\"encode_mp4\":false},\"2160\":{\"resolution\":\"3840x2160\",\"video_bitrate\":\"12000k\",\"audio_bitrate\":\"192k\",\"encode_mp4\":false}}",
    "dressing": "{\"watermark\":\"https://example.org/wm.png\",\"watermark_position_orig\":\"top_right\",\"watermark_opacity\":\"80\"}",
    "video_id": "12345",
    "video_slug": "intro-to-python-2026",
    "video_title": "Intro to Python (2026)"
  }
}
```

## Full TaskRequest example
This example includes optional fields (`app_version`, `affiliation`, `completion_callback`).

```json
{
  "task_id": "2ddc2c0e-9a8e-4aa1-8b4a-2f2c2f2c2f2c",
  "etab_name": "example-university",
  "app_name": "esup-runner-manager",
  "app_version": "1.0.0",
  "task_type": "encoding",
  "source_url": "https://example.org/media/video.webm",
  "affiliation": "employee",
  "parameters": {
    "cut": "{\"start\":\"00:00:10\",\"end\":\"00:00:40\",\"initial_duration\":\"00:10:00\"}",
    "rendition": "{\"360\":{\"resolution\":\"640x360\",\"video_bitrate\":\"750k\",\"audio_bitrate\":\"96k\",\"encode_mp4\":true},\"720\":{\"resolution\":\"1280x720\",\"video_bitrate\":\"2000k\",\"audio_bitrate\":\"128k\",\"encode_mp4\":true},\"1080\":{\"resolution\":\"1920x1080\",\"video_bitrate\":\"3000k\",\"audio_bitrate\":\"192k\",\"encode_mp4\":false}}",
    "dressing": "{\"watermark\":\"https://example.org/assets/watermark.png\",\"watermark_position_orig\":\"top_right\",\"watermark_opacity\":\"80\"}",
    "video_id": "12345",
    "video_slug": "intro-to-python-2026",
    "video_title": "Intro to Python (2026)"
  },
  "notify_url": "https://manager.example.org/api/tasks/callback",
  "completion_callback": "https://manager.example.org/api/tasks/completion-callback"
}
```

## Error handling
- MP4 outputs that preserve the source frame cadence use a 1/90000-second video
  encoder time base on CPU and GPU to prevent timestamp overflow on sparse
  variable-frame-rate sources. HLS and WebM constant-frame-rate handling are unchanged.
- HLS/MP4 streams that stop more than five seconds before their expected duration
  produce non-blocking `warnings`. Each message identifies the file/stream, produced
  and expected durations, and estimated missing duration. Expected durations account
  for source stream lengths and the requested cut; the diagnostic alone does not
  establish the cause or recover missing content.
- If all required outputs are generated, incomplete encodings finish as `completed`
  and their files remain downloadable. Warnings are saved in `info_video.json` and
  task metadata, sent to the Manager and client callbacks, and displayed in task
  details. They survive restart recovery. Only incomplete encodings populate
  `warnings`; other log warnings do not. `encoding.log` retains chronological details.
- Missing or empty outputs, missing required streams, probe failures and unrecovered
  FFmpeg errors still fail the task.
- Invalid JSON in `rendition`, `cut`, or `dressing` logs a warning and the feature is ignored.
- Invalid rendition fields (bad key format, invalid `resolution`, invalid bitrate format, non-boolean `encode_mp4`) log a warning and fallback to default rendition configuration.
- Missing `start`/`end` logs a warning and cut is not applied.
- Missing external tools (FFmpeg, ImageMagick `convert` for some fallbacks) may degrade outputs and is logged.

## Common pitfalls

### 1) Sending nested JSON objects instead of JSON strings
The runner converts `parameters[…]` to CLI args with `str(…)`, and the encoding script does `json.loads(…)`.

If you send `parameters.cut` as an object, it may become a Python-style string with single quotes (invalid JSON) and will fail parsing.

Send `cut`, `rendition`, and `dressing` as **JSON strings**. When `mp4_only` is `true`, `rendition` also accepts a JSON object.

`video_id`, `video_slug`, and `video_title` should remain plain values (no nested JSON needed).

### 2) Escaping JSON correctly in a JSON payload
Because the outer request is JSON and inner values are JSON strings, you must escape double-quotes inside.

Example:
```json
{
  "parameters": {
    "cut": "{\"start\":\"00:00:10\",\"end\":\"00:00:40\"}"
  }
}
```

### 3) `watermark_opacity` is treated as a percentage string
The script accepts any string and attempts `float(value)/100`. Keep it simple:
- good: `"80"` (80%)
- good: `"100"` (opaque)
- avoid: `80` (may still work depending on serialization, but keep it as a string for consistency)

### 4) `cut.initial_duration` vs `cut.duration`
Current implementation uses `initial_duration` to clamp the end timestamp. `duration` is not used.

### 5) Encoding-stage tool availability
Some features depend on external binaries:
- FFmpeg is required.
- ImageMagick `convert` is used only for some fallbacks (sprite creation / conversions).

When a tool is missing, the script logs a warning and may skip a fallback.
