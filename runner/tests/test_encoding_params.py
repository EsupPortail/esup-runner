"""Validates encoding script argument building and parameter validation with metadata support."""

import importlib
import importlib.util
import json
import shlex
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest

from app.services.task_results import resolve_task_result_file_path
from app.task_handlers.encoding.encoding_handler import VideoEncodingHandler
from app.task_handlers.studio.studio_handler import StudioEncodingHandler


def _load_encoding_script_module():
    """Load the encoding runtime implementation module."""
    module = importlib.import_module("app.task_handlers.encoding.core.runtime_flow_utils")
    return importlib.reload(module)


def _load_encoding_main_runtime_module():
    """Load the thin main runtime wiring module."""
    module = importlib.import_module("app.task_handlers.encoding.core.main_runtime_utils")
    return importlib.reload(module)


def _load_encoding_args_module():
    """Load encoding runtime argument parsing helpers."""
    repo_root = Path(__file__).resolve().parents[1]
    script_path = (
        repo_root / "app" / "task_handlers" / "encoding" / "core" / "runtime_args_utils.py"
    )
    spec = importlib.util.spec_from_file_location("encoding_core_runtime_args_utils", script_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load module spec from {script_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _load_encoding_entrypoint_module():
    """Load the stable encoding.py wrapper."""
    repo_root = Path(__file__).resolve().parents[1]
    script_path = repo_root / "app" / "task_handlers" / "encoding" / "encoding.py"
    spec = importlib.util.spec_from_file_location("encoding_entrypoint", script_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load module spec from {script_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_encoding_entrypoint_reexports_stable_core_entrypoints():
    """Validate Encoding entrypoint reexports stable core entrypoints."""
    enc = _load_encoding_entrypoint_module()

    assert callable(enc.main)
    assert callable(enc.parse_args)
    assert enc.__all__ == ["main", "parse_args"]


def test_build_script_arguments_includes_cut_dressing_and_video_identification():
    """Validate Build script arguments includes cut dressing and video identification."""
    handler = VideoEncodingHandler()

    params = {
        "rendition": '{"360": {"resolution": "640x360", "encode_mp4": true}}',
        "mp4_only": False,
        "cut": '{"start": "00:00:05", "end": "00:00:10", "initial_duration": "00:01:00"}',
        "dressing": '{"watermark": "https://example.org/wm.png", "watermark_position_orig": "top_right", "watermark_opacity": "100"}',
        "video_id": "12345",
        "video_slug": "intro-python",
        "video_title": "Introduction to Python",
    }

    args = handler._build_script_arguments(
        parameters=params,
        base_dir="/tmp/base",
        input_file="input.mp4",
        work_dir="output",
    )

    assert "--mp4-only" not in args
    assert "--cut" in args
    assert "--dressing" in args
    assert "--video-id" in args
    assert "--video-slug" in args
    assert "--video-title" in args
    assert args[args.index("--cut") + 1] == params["cut"]
    assert args[args.index("--dressing") + 1] == params["dressing"]
    assert args[args.index("--video-id") + 1] == params["video_id"]
    assert args[args.index("--video-slug") + 1] == params["video_slug"]
    assert args[args.index("--video-title") + 1] == params["video_title"]


def test_validate_parameters_accepts_video_identification_fields():
    """Validate Validate parameters accepts video identification fields."""
    handler = VideoEncodingHandler()

    assert (
        handler.validate_parameters(
            {
                "rendition": "{}",
                "cut": "{}",
                "dressing": "{}",
                "video_id": "abc123",
                "video_slug": "my-video",
                "video_title": "My Video",
            }
        )
        is True
    )
    assert handler.validate_parameters({"unknown": "value"}) is False
    assert handler.get_invalid_parameters({"unknown": "value"}) == ["unknown"]


def test_encoding_script_parser_accepts_video_identification_flags():
    """Validate Encoding script parser accepts video identification flags."""
    args_utils = _load_encoding_args_module()
    parser = args_utils._build_arg_parser()

    args = parser.parse_args(
        [
            "--encoding-type",
            "CPU",
            "--base-dir",
            "/tmp/base",
            "--input-file",
            "input.mp4",
            "--work-dir",
            "output",
            "--video-id",
            "vid-001",
            "--video-slug",
            "sample-video",
            "--video-title",
            "Sample Video",
        ]
    )

    assert args.video_id == "vid-001"
    assert args.video_slug == "sample-video"
    assert args.video_title == "Sample Video"


@pytest.mark.parametrize(
    ("rendition", "height", "video_bitrate", "audio_bitrate"),
    [
        (None, 1080, "3000k", "192k"),
        ({"720": {"resolution": "1280x720", "encode_mp4": True}}, 720, "1333k", "128k"),
        (
            '{"720":{"resolution":"1280x720","video_bitrate":"2500k","encode_mp4":true}}',
            720,
            "2500k",
            "128k",
        ),
        ('{"720":{"resolution":"1280x720","encode_mp4":false}}', 1080, "3000k", "192k"),
        (
            '{"360":{"encode_mp4":true,"resolution":"640x360"},'
            '"720":{"encode_mp4":true,"resolution":"1280x720"}}',
            1080,
            "3000k",
            "192k",
        ),
        ("--invalid", 1080, "3000k", "192k"),
    ],
)
def test_mp4_only_encodes_and_validates_one_rendition(
    tmp_path, monkeypatch, rendition, height, video_bitrate, audio_bitrate
):
    """Use exactly one MP4 rendition even when the source is smaller or the profile is invalid."""
    enc = _load_encoding_script_module()
    monkeypatch.setattr(enc, "_MP4_ONLY", False)
    monkeypatch.setattr(enc, "_RENDITION_CONFIG", enc._RENDITION_CONFIG)
    handler = VideoEncodingHandler()
    parameters = {"mp4_only": True}
    if rendition is not None:
        parameters["rendition"] = rendition
    assert handler.validate_parameters(parameters)
    args = _load_encoding_args_module().parse_args(
        handler._build_script_arguments(parameters, str(tmp_path), "input.mp4", "output")
    )
    args.encoding_type = "CPU"
    enc._apply_cli_config(args)
    output = tmp_path / "output" / f"{height}p_input.mp4"

    def fake_launch(command, encoder, output_format):
        assert (encoder, output_format) == ("cpu", "mp4")
        tokens = shlex.split(command)
        assert tokens[-1] == str(output)
        assert tokens[tokens.index("-b:v") + 1] == video_bitrate
        assert tokens[tokens.index("-b:a") + 1] == audio_bitrate
        output.write_bytes(b"mp4")
        return True, ""

    probe = Mock(return_value=({"video": [2.0], "audio": [2.0]}, ""))
    launch = Mock(side_effect=fake_launch)
    monkeypatch.setattr(enc, "launch_cmd", launch)
    monkeypatch.setattr(enc, "_choose_h264_encoder", lambda: ("libx264", ""))
    monkeypatch.setattr(enc.ffmpeg_runtime_utils, "probe_stream_durations", probe)
    monkeypatch.setattr(enc, "generate_overview", Mock(side_effect=AssertionError))

    info = {
        "height": 360,
        "duration": 2.0,
        "has_stream_video": True,
        "has_stream_audio": True,
        "has_stream_thumbnail": True,
    }
    assert enc.launch_encode(info, "input.mp4")
    assert launch.call_count == probe.call_count == 1
    assert probe.call_args.args == (str(output),)
    metadata = json.loads((output.parent / "info_video.json").read_text())
    assert len(metadata["encode_video"]) == 1
    assert metadata["encode_video"][0]["filename"] == output.name

    info["has_stream_video"] = False
    with pytest.raises(enc.EncodingValidationError, match="requires a video stream"):
        enc._validate_source_media_info(info)
    assert not enc.launch_encode(info, "input.mp4")
    assert launch.call_count == 1


def test_apply_dressing_watermark_only_switches_input(tmp_path):
    """Validate Apply dressing watermark only switches input."""
    enc = _load_encoding_script_module()

    # Arrange workspace
    enc._VIDEOS_DIR = str(tmp_path)
    (tmp_path / "input.mp4").write_bytes(b"fake")
    (tmp_path / "wm.png").write_bytes(b"fake")

    enc._download_url_to_dir = Mock(return_value=str(tmp_path / "wm.png"))
    enc._create_watermarked_intermediate = Mock(return_value=True)
    enc._create_credits_concat_intermediate = Mock(return_value=False)

    dressing = {
        "watermark": "https://example.org/wm.png",
        "watermark_position_orig": "top_right",
        "watermark_opacity": "100",
    }

    new_file, msg = enc.apply_dressing_if_needed("input.mp4", dressing)

    assert new_file.endswith("_dressing_wm.mp4")
    assert "Applying watermark" in msg
    enc._create_watermarked_intermediate.assert_called_once()
    enc._create_credits_concat_intermediate.assert_not_called()


def test_apply_dressing_with_opening_and_cut_resets_global_cut(tmp_path):
    """Validate Apply dressing with opening and cut resets global cut."""
    enc = _load_encoding_script_module()

    # Arrange workspace
    enc._VIDEOS_DIR = str(tmp_path)
    (tmp_path / "input.mp4").write_bytes(b"fake")
    (tmp_path / "opening.mp4").write_bytes(b"fake")

    # Simulate a global cut already configured by CLI parsing
    enc.SUBTIME = " -ss 00:00:05 -to 00:00:10 "
    enc.EFFECTIVE_DURATION = 5
    enc._CUT_CONFIG = {"start": "00:00:05", "end": "00:00:10"}

    enc._download_url_to_dir = Mock(return_value=str(tmp_path / "opening.mp4"))
    enc._create_cut_intermediate = Mock(return_value=True)
    enc._create_credits_concat_intermediate = Mock(return_value=True)
    enc._probe_duration_seconds = Mock(return_value=8.0)
    enc._probe_has_audio = Mock(return_value=False)

    dressing = {
        "opening_credits_video": "https://example.org/opening.mp4",
        "opening_credits_video_duration": "8",
    }

    new_file, msg = enc.apply_dressing_if_needed("input.mp4", dressing)

    assert new_file.endswith("_dressing.mp4")
    assert "Applying cut to main video only" in msg
    assert "disabling SUBTIME cut" in msg

    # Cut must be disabled for the final encode so credits aren't truncated
    assert enc.SUBTIME == " "
    assert enc.EFFECTIVE_DURATION == 0

    enc._create_cut_intermediate.assert_called_once()
    enc._create_credits_concat_intermediate.assert_called_once()


def test_apply_dressing_with_opening_and_ending_calls_concat(tmp_path):
    """Validate Apply dressing with opening and ending calls concat."""
    enc = _load_encoding_script_module()

    enc._VIDEOS_DIR = str(tmp_path)
    (tmp_path / "input.mp4").write_bytes(b"fake")
    (tmp_path / "opening.mp4").write_bytes(b"fake")
    (tmp_path / "ending.mp4").write_bytes(b"fake")

    def download_side_effect(url, target_dir, prefix):
        if prefix == "opening":
            return str(tmp_path / "opening.mp4")
        if prefix == "ending":
            return str(tmp_path / "ending.mp4")
        raise AssertionError("unexpected prefix")

    enc._download_url_to_dir = Mock(side_effect=download_side_effect)
    enc._create_credits_concat_intermediate = Mock(return_value=True)
    enc._probe_duration_seconds = Mock(return_value=5.0)
    enc._probe_has_audio = Mock(return_value=True)

    dressing = {
        "opening_credits_video": "https://example.org/opening.mp4",
        "opening_credits_video_duration": "5",
        "ending_credits_video": "https://example.org/ending.mp4",
        "ending_credits_video_duration": "5",
    }

    new_file, msg = enc.apply_dressing_if_needed("input.mp4", dressing)

    assert new_file.endswith("_dressing.mp4")
    assert "opening=True" in msg and "ending=True" in msg
    enc._create_credits_concat_intermediate.assert_called_once()


def test_apply_dressing_watermark_plus_credits_watermark_only_on_main(tmp_path):
    """Validate Apply dressing watermark plus credits watermark only on main."""
    enc = _load_encoding_script_module()

    enc._VIDEOS_DIR = str(tmp_path)
    (tmp_path / "input.mp4").write_bytes(b"fake")
    (tmp_path / "wm.png").write_bytes(b"fake")
    (tmp_path / "opening.mp4").write_bytes(b"fake")
    (tmp_path / "ending.mp4").write_bytes(b"fake")

    def download_side_effect(url, target_dir, prefix):
        if prefix == "watermark":
            return str(tmp_path / "wm.png")
        if prefix == "opening":
            return str(tmp_path / "opening.mp4")
        if prefix == "ending":
            return str(tmp_path / "ending.mp4")
        raise AssertionError(f"unexpected prefix: {prefix}")

    enc._download_url_to_dir = Mock(side_effect=download_side_effect)
    enc._create_watermarked_intermediate = Mock(return_value=True)
    enc._create_credits_concat_intermediate = Mock(return_value=True)
    enc._probe_duration_seconds = Mock(return_value=5.0)
    enc._probe_has_audio = Mock(return_value=True)

    dressing = {
        "watermark": "https://example.org/wm.png",
        "watermark_position_orig": "top_right",
        "watermark_opacity": "100",
        "opening_credits_video": "https://example.org/opening.mp4",
        "opening_credits_video_duration": "5",
        "ending_credits_video": "https://example.org/ending.mp4",
        "ending_credits_video_duration": "5",
    }

    new_file, msg = enc.apply_dressing_if_needed("input.mp4", dressing)

    assert new_file.endswith("_dressing.mp4")
    assert "Applying watermark" in msg
    assert "Applying credits concat" in msg

    # Watermark is applied first to the main input (not to credits)
    enc._create_watermarked_intermediate.assert_called_once()
    wm_call = enc._create_watermarked_intermediate.call_args
    assert wm_call.args[0].endswith("input.mp4")
    assert wm_call.args[1].endswith("wm.png")
    assert wm_call.args[2].endswith("_dressing_wm.mp4")

    # Concat must use the watermarked main as the 'main_path'
    enc._create_credits_concat_intermediate.assert_called_once()
    cc_kwargs = enc._create_credits_concat_intermediate.call_args.kwargs
    assert cc_kwargs["main_path"].endswith("_dressing_wm.mp4")
    assert cc_kwargs["opening_path"].endswith("opening.mp4")
    assert cc_kwargs["ending_path"].endswith("ending.mp4")


def test_generate_overview_thumbnails_returns_actual_generated_count(tmp_path):
    """Validate Generate overview thumbnails returns actual generated count."""
    enc = _load_encoding_script_module()

    video_dir = tmp_path / "videos"
    output_dir = tmp_path / "out"
    video_dir.mkdir()
    output_dir.mkdir()
    (video_dir / "input.mp4").write_bytes(b"fake")

    enc._VIDEOS_DIR = str(video_dir)

    def fake_run_and_collect(_cmd):
        temp_dir = output_dir / "overview_temp"
        for idx in range(3):
            (temp_dir / f"thumb_{idx + 1:04d}.png").write_bytes(b"png")
        return 0, ""

    enc._run_and_collect_text = fake_run_and_collect

    success, msg, count = enc.generate_overview_thumbnails(
        file="input.mp4",
        duration=10,
        output_dir=str(output_dir),
    )

    assert success is True
    assert count == 3
    assert "requested 10" in msg


def test_generate_overview_thumbnails_adjusts_interval_for_single_row_capacity(tmp_path):
    """Validate Generate overview thumbnails adjusts interval for single row capacity."""
    enc = _load_encoding_script_module()

    video_dir = tmp_path / "videos"
    output_dir = tmp_path / "out"
    video_dir.mkdir()
    output_dir.mkdir()
    (video_dir / "input.mp4").write_bytes(b"fake")

    enc._VIDEOS_DIR = str(video_dir)
    enc._OVERVIEW_CONFIG["interval"] = 1
    enc._OVERVIEW_CONFIG["thumbnail_width"] = 160
    enc._OVERVIEW_CONFIG["thumbnail_height"] = 90
    enc._OVERVIEW_CONFIG["max_sprite_width"] = 320
    enc._OVERVIEW_CONFIG["max_sprite_height"] = 900

    def fake_run_and_collect(_cmd):
        temp_dir = output_dir / "overview_temp"
        for idx in range(2):
            (temp_dir / f"thumb_{idx + 1:04d}.png").write_bytes(b"png")
        return 0, ""

    enc._run_and_collect_text = fake_run_and_collect

    success, msg, count = enc.generate_overview_thumbnails(
        file="input.mp4",
        duration=10,
        output_dir=str(output_dir),
    )

    assert success is True
    assert count == 2
    assert "requested 10, max 2" in msg
    assert "interval=4s" in msg
    assert "fps=1/4" in msg


def test_create_overview_sprite_uses_single_row_layout(tmp_path):
    """Validate Create overview sprite uses single row layout."""
    enc = _load_encoding_script_module()

    output_dir = tmp_path / "out"
    temp_dir = output_dir / "overview_temp"
    temp_dir.mkdir(parents=True)
    for idx in range(5):
        (temp_dir / f"thumb_{idx + 1:04d}.png").write_bytes(b"png")

    captured = {}

    def fake_run_shell_bytes(cmd):
        captured["cmd"] = cmd
        return 0, b""

    enc._run_shell_bytes = fake_run_shell_bytes
    enc._OVERVIEW_CONFIG["thumbnail_width"] = 160
    enc._OVERVIEW_CONFIG["thumbnail_height"] = 90
    enc._OVERVIEW_CONFIG["max_sprite_width"] = 1600
    enc._OVERVIEW_CONFIG["max_sprite_height"] = 900

    success, msg = enc.create_overview_sprite(str(output_dir), num_thumbnails=5)

    assert success is True
    assert "1 horizontal row" in msg
    assert "tile=5x1" in captured["cmd"]


def test_generate_overview_vtt_uses_single_row_coordinates(tmp_path):
    """Validate Generate overview vtt uses single row coordinates."""
    enc = _load_encoding_script_module()

    output_dir = tmp_path / "out"
    output_dir.mkdir()

    enc._OVERVIEW_CONFIG["thumbnail_width"] = 160
    enc._OVERVIEW_CONFIG["thumbnail_height"] = 90

    success, _ = enc.generate_overview_vtt(str(output_dir), duration=5, num_thumbnails=5)

    assert success is True
    vtt_content = (output_dir / "overview.vtt").read_text()
    assert "overview.png#xywh=0,0,160,90" in vtt_content
    assert "overview.png#xywh=160,0,160,90" in vtt_content
    assert "overview.png#xywh=320,0,160,90" in vtt_content


def test_get_info_video_handles_missing_format_duration(tmp_path):
    """Validate Get info video handles missing format duration."""
    enc = _load_encoding_script_module()

    enc._DEBUG = False
    enc._VIDEOS_DIR = str(tmp_path)
    enc._VIDEOS_OUTPUT_DIR = str(tmp_path)
    (tmp_path / "encoding.log").write_text("")

    probe_info = {
        "format": {"tags": {"major_brand": "isom"}},
        "streams": [
            {"index": 1, "codec_type": "audio", "codec_name": "aac"},
            {
                "codec_type": "video",
                "codec_name": "h264",
                "height": 720,
                "tags": {"DURATION": "00:00:12.500"},
            },
        ],
    }
    enc.get_info_from_video = Mock(return_value=(probe_info, ""))

    info = enc.get_info_video("input.mp4")

    assert info["duration"] == 12
    assert info["video_duration"] == 12.5
    assert info["audio_durations"] == [12.0]
    assert info["codec"] == "h264"
    assert info["height"] == 720
    assert info["has_stream_video"] is True
    assert info["has_stream_audio"] is True
    assert info["audio_stream_indices"] == [1]


def test_get_cmd_gpu_uses_primary_stream_mapping_and_probe_options(tmp_path):
    """Validate Get cmd gpu uses primary stream mapping and probe options."""
    enc = _load_encoding_script_module()

    enc._VIDEOS_DIR = str(tmp_path)
    enc._VIDEOS_OUTPUT_DIR = str(tmp_path)

    cmd = enc.get_cmd_gpu("m3u8", "h264", 720, "input.mp4")

    assert "-probesize 100M -analyzeduration 100M -c:v:0 h264_cuvid -i" in cmd
    assert cmd.count("-map 0:v:0? -map 0:a:0?") >= 2
    assert " -c:v h264_cuvid " not in cmd


def test_get_cmd_gpu_uses_webm_specific_cfr_and_nvenc_rate_control(tmp_path):
    """Validate Get cmd gpu uses webm specific cfr and nvenc rate control."""
    enc = _load_encoding_script_module()

    enc._VIDEOS_DIR = str(tmp_path)
    enc._VIDEOS_OUTPUT_DIR = str(tmp_path)

    cmd = enc.get_cmd_gpu("m3u8", "vp8", 720, "input.webm")

    assert "-fps_mode cfr -r 30 " in cmd
    assert "-rc cbr -cbr 1 " in cmd
    assert "-spatial-aq 1 -aq-strength 8 -temporal-aq 1 " in cmd
    assert "-qmin 0 -qmax 35 " in cmd


def test_get_cmd_gpu_keeps_passthrough_for_non_webm_sources(tmp_path):
    """Validate Get cmd gpu keeps passthrough for non webm sources."""
    enc = _load_encoding_script_module()

    enc._VIDEOS_DIR = str(tmp_path)
    enc._VIDEOS_OUTPUT_DIR = str(tmp_path)

    cmd = enc.get_cmd_gpu("m3u8", "h264", 720, "input.mp4")

    assert "-fps_mode passthrough " in cmd
    assert "-rc cbr -cbr 1 " not in cmd


@pytest.mark.parametrize("encoding_type", ["cpu", "gpu"])
@pytest.mark.parametrize("output_format", ["mp4", "m3u8"])
@pytest.mark.parametrize(
    "filename,codec,is_webm",
    [
        ("input.mp4", "h264", False),
        ("input.mov", "hevc", False),
        ("input.webm", "vp8", True),
        ("input.mkv", "vp9", True),
    ],
)
def test_video_time_base_is_scoped_to_each_passthrough_mp4_output(
    tmp_path, monkeypatch, encoding_type, output_format, filename, codec, is_webm
):
    """Protect every MP4 rendition without changing HLS, CFR, input or cut options."""
    enc = _load_encoding_script_module()
    monkeypatch.setattr(enc, "_VIDEOS_DIR", str(tmp_path))
    monkeypatch.setattr(enc, "_VIDEOS_OUTPUT_DIR", str(tmp_path))
    monkeypatch.setattr(enc, "_SOURCE_VIDEO_FPS", 29.97)
    monkeypatch.setattr(enc, "SUBTIME", " -ss 2 -to 12 ")
    monkeypatch.setattr(enc, "_choose_h264_encoder", lambda: ("libx264", ""))

    builder = enc.get_cmd_cpu if encoding_type == "cpu" else enc.get_cmd_gpu
    args = shlex.split(builder(output_format, codec, 720, filename))
    input_index = args.index("-i")
    assert "-enc_time_base:v" not in args[: input_index + 2]
    assert args[input_index + 1] == str(tmp_path / filename)

    output_paths = {str(tmp_path / f"{height}p_input.{output_format}") for height in (360, 720)}
    output_indices = [index for index, value in enumerate(args) if value in output_paths]
    assert len(output_indices) == 2
    start = input_index + 2
    for output_index in output_indices:
        output_args = args[start:output_index]
        if output_format == "mp4" and not is_webm:
            assert output_args.count("-enc_time_base:v") == 1
            assert output_args[output_args.index("-enc_time_base:v") + 1] == "1:90000"
        else:
            assert "-enc_time_base:v" not in output_args
        assert output_args[output_args.index("-fps_mode") + 1] == (
            "cfr" if is_webm else "passthrough"
        )
        if is_webm:
            assert output_args[output_args.index("-r") + 1] == "30"
        else:
            assert "-r" not in output_args
        assert output_args[output_args.index("-ss") + 1] == "2"
        assert output_args[output_args.index("-to") + 1] == "12"
        start = output_index + 1


def test_bitrate_helpers_cover_error_and_kilobit_formatting():
    """Validate Bitrate helpers cover error and kilobit formatting."""
    enc = _load_encoding_script_module()

    with pytest.raises(ValueError, match="Bitrate must be a string"):
        enc._parse_bitrate_to_bps(123)

    assert enc._format_bitrate_from_bps(875000) == "875k"


def test_infer_video_bitrate_falls_back_on_invalid_default_resolution():
    """Validate Infer video bitrate falls back on invalid default resolution."""
    enc = _load_encoding_script_module()

    enc._DEFAULT_RENDITION_CONFIG = {
        "1080": {
            "resolution": "not-a-resolution",
            "video_bitrate": "3000k",
            "audio_bitrate": "192k",
            "encode_mp4": False,
        }
    }

    assert enc._infer_video_bitrate(1920, 1080) == "3M"


def test_infer_audio_bitrate_covers_invalid_and_matching_tiers():
    """Validate Infer audio bitrate covers invalid and matching tiers."""
    enc = _load_encoding_script_module()

    enc._DEFAULT_RENDITION_CONFIG = {
        "bad-key": {"audio_bitrate": "96k"},
    }
    assert enc._infer_audio_bitrate(720) == "128k"

    enc._DEFAULT_RENDITION_CONFIG = {
        "360": {"audio_bitrate": "96k"},
        "720": {"audio_bitrate": "128k"},
        "1080": {"audio_bitrate": "192k"},
    }
    assert enc._infer_audio_bitrate(500) == "128k"


def test_merge_rendition_config_covers_validation_and_null_removal():
    """Validate Merge rendition config covers validation and null removal."""
    enc = _load_encoding_script_module()

    with pytest.raises(ValueError, match="must be a JSON object"):
        enc._merge_rendition_config([])

    with pytest.raises(ValueError, match="key cannot be empty"):
        enc._merge_rendition_config({" ": {"encode_mp4": True}})

    enc._RENDITION_CONFIG = {"720": {"resolution": "1280x720", "encode_mp4": True}}
    merged = enc._merge_rendition_config({"720": None})
    assert "720" not in merged

    with pytest.raises(ValueError, match="must be an object"):
        enc._merge_rendition_config({"720": "invalid"})

    enc._RENDITION_CONFIG = {"720": "legacy-non-dict"}
    merged_non_dict = enc._merge_rendition_config({"720": {"encode_mp4": False}})
    assert merged_non_dict["720"] == {"encode_mp4": False}


def test_rendition_validation_helpers_cover_error_branches():
    """Validate Rendition validation helpers cover error branches."""
    enc = _load_encoding_script_module()

    with pytest.raises(ValueError, match="Invalid rendition key"):
        enc._validate_rendition_key_and_cfg("hd", {})

    with pytest.raises(ValueError, match="must be an object"):
        enc._validate_rendition_key_and_cfg("720", "invalid")

    with pytest.raises(ValueError, match="missing required string field 'resolution'"):
        enc._parse_rendition_resolution("720", {})

    with pytest.raises(ValueError, match="Expected 'WIDTHxHEIGHT'"):
        enc._parse_rendition_resolution("720", {"resolution": "1280-720"})

    with pytest.raises(ValueError, match="must contain positive integers"):
        enc._parse_rendition_resolution("720", {"resolution": "0x720"})

    with pytest.raises(ValueError, match="must match resolution height"):
        enc._parse_rendition_resolution("720", {"resolution": "1280x721"})

    with pytest.raises(ValueError, match="video_bitrate' must be a string"):
        enc._normalize_video_bitrate("720", {"video_bitrate": 42}, 1280, 720)

    with pytest.raises(ValueError, match="audio_bitrate' must be a string"):
        enc._normalize_audio_bitrate("720", {"audio_bitrate": 42}, 720)

    with pytest.raises(ValueError, match="encode_mp4' must be a boolean"):
        enc._normalize_encode_mp4("720", {"encode_mp4": "true"})


def test_validate_and_normalize_config_rejects_invalid_containers():
    """Validate Validate and normalize config rejects invalid containers."""
    enc = _load_encoding_script_module()

    with pytest.raises(ValueError, match="must be an object"):
        enc._validate_and_normalize_rendition_config(["not", "a", "dict"])

    with pytest.raises(ValueError, match="cannot be empty"):
        enc._validate_and_normalize_rendition_config({})


def test_rendition_selection_and_output_helpers_cover_mp4_and_metadata_paths():
    """Validate Rendition selection and output helpers cover mp4 and metadata paths."""
    enc = _load_encoding_script_module()

    enc._RENDITION_CONFIG = enc._validate_and_normalize_rendition_config(
        {
            "360": {
                "resolution": "640x360",
                "video_bitrate": "750k",
                "audio_bitrate": "96k",
                "encode_mp4": True,
            },
            "720": {
                "resolution": "1280x720",
                "video_bitrate": "2000k",
                "audio_bitrate": "128k",
                "encode_mp4": True,
            },
            "1080": {
                "resolution": "1920x1080",
                "video_bitrate": "3000k",
                "audio_bitrate": "192k",
                "encode_mp4": False,
            },
        }
    )

    selected_mp4 = enc._select_renditions_for_encode(source_height=1080, output_format="mp4")
    selected_keys = [key for key, _, _ in selected_mp4]
    assert selected_keys == ["360", "720"]

    segment_mp4 = enc._build_video_output_segment(
        output_format="mp4",
        rendition_key="360",
        rendition_cfg=enc._RENDITION_CONFIG["360"],
        output_basename="sample",
    )
    assert '"/tmp/esup-runner/task01/output/360p_sample.mp4"' in segment_mp4
    assert "-movflags faststart" in segment_mp4

    metadata_entries = enc._build_video_metadata_entries(
        output_format="mp4", source_height=1080, output_basename="sample"
    )
    assert metadata_entries == [
        {
            "encoding_format": "video/mp4",
            "rendition": "640x360",
            "filename": "360p_sample.mp4",
        },
        {
            "encoding_format": "video/mp4",
            "rendition": "1280x720",
            "filename": "720p_sample.mp4",
        },
    ]


def test_build_encode_thumbnail_job_limits_size_to_1280x720(tmp_path):
    """Validate Build encode thumbnail job limits size to 1280x720."""
    enc = _load_encoding_script_module()

    enc._VIDEOS_DIR = str(tmp_path)
    enc._VIDEOS_OUTPUT_DIR = str(tmp_path)

    ffmpeg_cmd, title, content, append, extra = enc._build_encode_thumbnail_job(
        file="input.mp4",
        filename="input",
        duration=120,
        thumbnail_index=0,
    )

    assert title == "encode_thumbnail"
    assert append is True
    assert content["filename"] == "input_0.png"
    assert "scale='min(1280,iw)':'min(720,ih)':force_original_aspect_ratio=decrease" in ffmpeg_cmd
    assert "-vframes 1" in ffmpeg_cmd
    assert extra["output_path"] == str(tmp_path / "input_0.png")


def test_build_encode_thumbnail_job_uses_video_stream_duration_for_short_video(tmp_path):
    """Validate thumbnail timestamps use sub-second video duration safely."""
    enc = _load_encoding_script_module()

    enc._VIDEOS_DIR = str(tmp_path)
    enc._VIDEOS_OUTPUT_DIR = str(tmp_path)

    ffmpeg_cmd, _, content, _, extra = enc._build_encode_thumbnail_job(
        file="input.mp4",
        filename="input",
        duration=0.533333,
        thumbnail_index=2,
    )

    assert "-ss 0 " in ffmpeg_cmd
    assert content["timestamp"] == 0
    assert extra["fallback_cmd"] == ""


def test_parse_rendition_config_deep_merges_existing_entries_and_adds_2160():
    """Validate Parse rendition config deep merges existing entries and adds 2160."""
    enc = _load_encoding_script_module()

    args = Mock(
        rendition=(
            '{"720":{"encode_mp4":false,"video_bitrate":"2500k"},'
            '"2160":{"resolution":"3840x2160","video_bitrate":"12000k","audio_bitrate":"192k","encode_mp4":true}}'
        )
    )
    msg = enc._parse_rendition_config(args, "")

    assert "Rendition configuration updated" in msg
    assert enc._RENDITION_CONFIG["720"]["resolution"] == "1280x720"
    assert enc._RENDITION_CONFIG["720"]["video_bitrate"] == "2500k"
    assert enc._RENDITION_CONFIG["720"]["audio_bitrate"] == "128k"
    assert enc._RENDITION_CONFIG["720"]["encode_mp4"] is False
    assert enc._RENDITION_CONFIG["2160"]["resolution"] == "3840x2160"
    assert enc._RENDITION_CONFIG["2160"]["video_bitrate"] == "12000k"
    assert enc._RENDITION_CONFIG["2160"]["audio_bitrate"] == "192k"
    assert enc._RENDITION_CONFIG["2160"]["encode_mp4"] is True


def test_parse_rendition_config_allows_missing_bitrates_for_new_rendition():
    """Validate Parse rendition config allows missing bitrates for new rendition."""
    enc = _load_encoding_script_module()

    args = Mock(rendition=('{"2160":{"resolution":"3840x2160","encode_mp4":false}}'))
    msg = enc._parse_rendition_config(args, "")

    assert "Rendition configuration updated" in msg
    assert enc._RENDITION_CONFIG["2160"]["resolution"] == "3840x2160"
    # Auto-inferred defaults for missing bitrates on new renditions.
    assert enc._RENDITION_CONFIG["2160"]["video_bitrate"] == "12M"
    assert enc._RENDITION_CONFIG["2160"]["audio_bitrate"] == "192k"
    assert enc._RENDITION_CONFIG["2160"]["encode_mp4"] is False


def test_parse_rendition_config_rejects_invalid_bitrate_and_restores_defaults():
    """Validate Parse rendition config rejects invalid bitrate and restores defaults."""
    enc = _load_encoding_script_module()

    args = Mock(
        rendition=(
            '{"2160":{"resolution":"3840x2160","video_bitrate":"12000","audio_bitrate":"192k","encode_mp4":true}}'
        )
    )
    msg = enc._parse_rendition_config(args, "")

    assert "Warning: Failed to parse rendition parameter" in msg
    assert "Using default rendition configuration" in msg
    assert enc._RENDITION_CONFIG == enc._DEFAULT_RENDITION_CONFIG


def test_get_cmd_cpu_uses_primary_stream_mapping_and_probe_options(tmp_path):
    """Validate Get cmd cpu uses primary stream mapping and probe options."""
    enc = _load_encoding_script_module()

    enc._VIDEOS_DIR = str(tmp_path)
    enc._VIDEOS_OUTPUT_DIR = str(tmp_path)
    enc._choose_h264_encoder = Mock(return_value=("libx264", ""))

    enc._AUDIO_STREAM_MAP = enc._build_audio_stream_map([1, 2])
    cmd = enc.get_cmd_cpu("m3u8", "h264", 360, "input.mp4")

    assert " -probesize 100M -analyzeduration 100M -i " in cmd
    assert "-map 0:v:0? -map 0:1? -map 0:2?" in cmd


def test_build_audio_stream_map_uses_valid_indices_and_safe_fallback():
    """Validate recognized audio mappings and malformed-metadata fallback."""
    enc = _load_encoding_script_module()

    assert enc._build_audio_stream_map([1, 3, 3]) == "-map 0:1? -map 0:3?"
    assert enc._build_audio_stream_map([]) == "-map 0:a:0?"
    assert enc._build_audio_stream_map(None) == "-map 0:a:0?"
    assert enc._build_audio_stream_map([1, "bad"]) == "-map 0:a:0?"
    assert enc._build_audio_stream_map([True]) == "-map 0:a:0?"


def test_get_cmd_cpu_uses_cfr_for_webm_sources_only(tmp_path):
    """Validate Get cmd cpu uses cfr for webm sources only."""
    enc = _load_encoding_script_module()

    enc._VIDEOS_DIR = str(tmp_path)
    enc._VIDEOS_OUTPUT_DIR = str(tmp_path)
    enc._choose_h264_encoder = Mock(return_value=("libx264", ""))

    webm_cmd = enc.get_cmd_cpu("m3u8", "vp8", 360, "input.webm")
    mp4_cmd = enc.get_cmd_cpu("m3u8", "h264", 360, "input.mp4")

    assert "-fps_mode cfr -r 30 " in webm_cmd
    assert "-qmin 0 -qmax 35 " in webm_cmd
    assert "-fps_mode passthrough " in mp4_cmd
    assert "-qmin 0 -qmax 35 " not in mp4_cmd


def test_get_cmd_cpu_webm_cfr_uses_estimated_source_fps_when_available(tmp_path):
    """Validate Get cmd cpu webm cfr uses estimated source fps when available."""
    enc = _load_encoding_script_module()

    enc._VIDEOS_DIR = str(tmp_path)
    enc._VIDEOS_OUTPUT_DIR = str(tmp_path)
    enc._choose_h264_encoder = Mock(return_value=("libx264", ""))
    enc._SOURCE_VIDEO_FPS = 12.4

    webm_cmd = enc.get_cmd_cpu("m3u8", "vp8", 360, "input.webm")

    assert "-fps_mode cfr -r 12 " in webm_cmd


def test_get_cmd_cpu_uses_1080_rate_ladder_for_hls(tmp_path):
    """Validate Get cmd cpu uses 1080 rate ladder for hls."""
    enc = _load_encoding_script_module()

    enc._VIDEOS_DIR = str(tmp_path)
    enc._VIDEOS_OUTPUT_DIR = str(tmp_path)
    enc._choose_h264_encoder = Mock(return_value=("libx264", ""))

    cmd = enc.get_cmd_cpu("m3u8", "h264", 1080, "input.mp4")

    assert "1080p_input.m3u8" in cmd
    assert "-b:v 3000k -maxrate 4500k -bufsize 6M" in cmd


def test_get_cmd_cpu_includes_2160_only_when_explicitly_configured(tmp_path):
    """Validate Get cmd cpu includes 2160 only when explicitly configured."""
    enc = _load_encoding_script_module()

    enc._VIDEOS_DIR = str(tmp_path)
    enc._VIDEOS_OUTPUT_DIR = str(tmp_path)
    enc._choose_h264_encoder = Mock(return_value=("libx264", ""))

    default_cmd = enc.get_cmd_cpu("m3u8", "h264", 2160, "input.mp4")
    assert "2160p_input.m3u8" not in default_cmd

    enc._RENDITION_CONFIG = enc._validate_and_normalize_rendition_config(
        {
            **enc._RENDITION_CONFIG,
            "2160": {
                "resolution": "3840x2160",
                "video_bitrate": "12000k",
                "audio_bitrate": "192k",
                "encode_mp4": True,
            },
        }
    )
    cmd_4k = enc.get_cmd_cpu("m3u8", "h264", 2160, "input.mp4")

    assert "2160p_input.m3u8" in cmd_4k
    assert "-b:v 12000k" in cmd_4k
    assert "-b:a 192k" in cmd_4k


def test_get_info_video_keeps_first_non_image_video_stream_as_primary(tmp_path):
    """Validate Get info video keeps first non image video stream as primary."""
    enc = _load_encoding_script_module()

    enc._DEBUG = False
    enc._VIDEOS_DIR = str(tmp_path)
    enc._VIDEOS_OUTPUT_DIR = str(tmp_path)
    (tmp_path / "encoding.log").write_text("")

    probe_info = {
        "format": {"duration": "12.0"},
        "streams": [
            {"codec_type": "video", "codec_name": "h264", "height": 1080},
            # Secondary video stream should not override the primary one.
            {"codec_type": "video", "codec_name": "h264", "height": 720},
            {"index": 2, "codec_type": "audio", "codec_name": "aac"},
            {"index": 3, "codec_type": "audio", "codec_tag_string": "apac"},
            {"index": 4, "codec_type": "audio", "codec_name": "opus"},
        ],
    }
    enc.get_info_from_video = Mock(return_value=(probe_info, ""))

    info = enc.get_info_video("input.mp4")

    assert info["codec"] == "h264"
    assert info["height"] == 1080
    assert info["has_stream_video"] is True
    assert info["has_stream_audio"] is True
    assert info["audio_stream_indices"] == [2, 4]


@pytest.mark.parametrize(
    ("disposition", "has_video"),
    [
        ({"attached_pic": 0, "still_image": 0}, True),
        (None, True),
        ({"attached_pic": 1}, False),
        ({"still_image": 1}, False),
    ],
)
def test_get_info_video_distinguishes_mjpeg_video_from_still_images(
    monkeypatch, disposition, has_video
):
    """Keep Motion JPEG video metadata and classify attached JPEGs as thumbnails."""
    enc = _load_encoding_script_module()
    monkeypatch.setattr(enc, "_DEBUG", False)
    video_stream = {
        "codec_type": "video",
        "codec_name": "mjpeg",
        "height": 1080,
        "avg_frame_rate": "16/1",
        "duration": "1866.365191",
        "profile": "Baseline",
        "pix_fmt": "yuvj420p",
    }
    if disposition is not None:
        video_stream["disposition"] = disposition
    probe_info = {
        "format": {"duration": "1866.365191"},
        "streams": [
            video_stream,
            {"index": 1, "codec_type": "audio", "codec_name": "mp3", "duration": "1866.36"},
        ],
    }
    monkeypatch.setattr(enc, "get_info_from_video", Mock(return_value=(probe_info, "")))
    monkeypatch.setattr(enc, "encode_log", Mock())

    info = enc.get_info_video("input.avi" if has_video else "input.mp3")

    assert info["has_stream_video"] is has_video
    assert info["has_stream_thumbnail"] is True
    assert info["has_stream_audio"] is True
    assert info["audio_stream_indices"] == [1]
    assert info["codec"] == ("mjpeg" if has_video else "")
    assert info["height"] == (1080 if has_video else 0)
    assert info["video_duration"] == (1866.365191 if has_video else 0.0)
    assert info["source_fps"] == (16.0 if has_video else 0.0)
    assert info["profile"] == ("Baseline" if has_video else "")
    assert info["pix_fmt"] == ("yuvj420p" if has_video else "")


def test_parse_fps_value_covers_valid_and_invalid_inputs():
    """Validate Parse fps value covers valid and invalid inputs."""
    enc = _load_encoding_script_module()

    assert enc._parse_fps_value(None) == 0.0
    assert enc._parse_fps_value("") == 0.0
    assert enc._parse_fps_value("0/0") == 0.0
    assert enc._parse_fps_value("30000/1001") == pytest.approx(29.97003, rel=1e-5)
    assert enc._parse_fps_value("30/0") == 0.0
    assert enc._parse_fps_value("a/b") == 0.0
    assert enc._parse_fps_value("25") == 25.0
    assert enc._parse_fps_value("-3") == 0.0
    assert enc._parse_fps_value("not-a-number") == 0.0


def test_probe_packet_based_fps_covers_zero_duration_success_and_failure():
    """Validate Probe packet based fps covers zero duration success and failure."""
    enc = _load_encoding_script_module()

    assert enc._probe_packet_based_fps("/tmp/input.webm", 0) == 0.0

    original_check_output = enc.subprocess.check_output
    try:
        enc.subprocess.check_output = lambda *_args, **_kwargs: b"735\n"
        assert enc._probe_packet_based_fps("/tmp/input.webm", 105) == 7.0

        enc.subprocess.check_output = lambda *_args, **_kwargs: b""
        assert enc._probe_packet_based_fps("/tmp/input.webm", 100) == 0.0

        def _raise(*_args, **_kwargs):
            raise RuntimeError("ffprobe failed")

        enc.subprocess.check_output = _raise
        assert enc._probe_packet_based_fps("/tmp/input.webm", 100) == 0.0
    finally:
        enc.subprocess.check_output = original_check_output


def test_analyze_streams_covers_non_list_non_dict_and_image_video_cases():
    """Validate Analyze streams covers non list non dict and image video cases."""
    enc = _load_encoding_script_module()

    flags = enc._analyze_streams(streams=None)
    assert flags == (False, False, False, "", 0, 0.0, "")

    analyzed = enc._analyze_streams(
        streams=[
            "not-a-dict",
            {"codec_type": "subtitle", "codec_name": "mov_text"},
            {"codec_type": "video", "codec_name": "png"},
            {"codec_type": "audio", "codec_name": "aac"},
        ]
    )
    assert analyzed[0] is False
    assert analyzed[1] is True
    assert analyzed[2] is True
    assert analyzed[3] == ""
    assert analyzed[4] == 0
    assert analyzed[5] == 0.0
    assert "subtitle: mov_text" in analyzed[6]
    assert "video: png" in analyzed[6]
    assert "audio: aac" in analyzed[6]


def test_refine_source_fps_covers_no_codec_webm_and_non_webm_paths(tmp_path):
    """Validate Refine source fps covers no codec webm and non webm paths."""
    enc = _load_encoding_script_module()
    enc._VIDEOS_DIR = str(tmp_path)

    fps, log = enc._refine_source_fps(file="input.webm", codec="", duration=100, source_fps=0.0)
    assert fps == 0.0
    assert log == ""

    original_probe_packet = enc._probe_packet_based_fps
    try:
        enc._probe_packet_based_fps = lambda _path, _duration: 8.5
        fps, log = enc._refine_source_fps(
            file="input.webm", codec="vp8", duration=100, source_fps=0.0
        )
        assert fps == 8.5
        assert "webm packet-based fps estimate: 8.500" in log

        enc._probe_packet_based_fps = lambda _path, _duration: 0.0
        fps, log = enc._refine_source_fps(
            file="input.webm", codec="vp8", duration=100, source_fps=0.0
        )
        assert fps == 0.0
        assert log == ""

        fps, log = enc._refine_source_fps(
            file="input.webm", codec="vp8", duration=100, source_fps=7.25
        )
        assert fps == 7.25
        assert "webm stream fps estimate: 7.250" in log

        fps, log = enc._refine_source_fps(
            file="input.mp4", codec="h264", duration=100, source_fps=29.97
        )
        assert fps == 29.97
        assert "stream fps estimate: 29.970" in log
    finally:
        enc._probe_packet_based_fps = original_probe_packet


def test_process_encoding_rejects_zero_second_input(tmp_path):
    """Validate Process encoding rejects zero second input."""
    enc = _load_encoding_script_module()

    output_dir = tmp_path / "out"
    output_dir.mkdir()
    (output_dir / "encoding.log").write_text("")

    enc._VIDEOS_OUTPUT_DIR = str(output_dir)
    enc._CUT_CONFIG = {}
    enc.EFFECTIVE_DURATION = 0
    enc._prepare_input_file = Mock(return_value=("input.mp4", "input prepared\n"))
    enc.get_info_video = Mock(
        return_value={
            "duration": 0,
            "codec": "h264",
            "height": 720,
            "has_stream_video": True,
            "has_stream_thumbnail": True,
            "has_stream_audio": False,
        }
    )
    enc.launch_encode = Mock()

    with pytest.raises(enc.EncodingValidationError, match="input video duration is 0 seconds"):
        enc._process_encoding(args=Mock())

    enc.launch_encode.assert_not_called()


def test_prepare_input_file_rejects_missing_or_empty_input(tmp_path):
    """Validate Prepare input file rejects missing or empty input."""
    enc = _load_encoding_script_module()
    enc._VIDEOS_DIR = str(tmp_path)

    args = Mock(input_file="missing.mp4")

    with pytest.raises(enc.EncodingValidationError, match="Invalid file or path:"):
        enc._prepare_input_file(args)


@pytest.mark.parametrize(
    ("source_name", "output_name"),
    [
        ("L_amphi_A_(séance_1).mp4", "360p_L_amphi_A__seance_1_.mp4"),
        ("course-1.v2.mp4", "360p_course-1.v2.mp4"),
    ],
)
def test_encoding_output_path_is_downloadable(tmp_path, monkeypatch, source_name, output_name):
    """Use the same downloadable path in the FFmpeg command and output validation."""
    enc = _load_encoding_script_module()
    task_id = "downloadable-encoding"
    workspace = tmp_path / task_id
    output_dir = workspace / "output"
    output_dir.mkdir(parents=True)
    (workspace / source_name).write_bytes(b"test media")
    monkeypatch.setattr(enc, "_VIDEOS_DIR", str(workspace))
    monkeypatch.setattr(enc, "_VIDEOS_OUTPUT_DIR", str(output_dir))
    monkeypatch.setattr(enc, "_choose_h264_encoder", lambda: ("libx264", ""))

    input_name, _ = enc._prepare_input_file(Mock(input_file=source_name))
    command = enc.get_cmd_cpu("mp4", "h264", 360, input_name)
    output_path = output_dir / output_name
    assert str(output_path) in shlex.split(command)
    assert (str(output_path), str(output_path)) in enc._video_output_validation_targets(
        {"height": 360}, input_name
    )

    output_path.write_bytes(b"encoded media")
    assert resolve_task_result_file_path(task_id, output_name, tmp_path) == output_path


def test_process_encoding_rejects_invalid_source_video_file(tmp_path):
    """Validate Process encoding rejects invalid source video file."""
    enc = _load_encoding_script_module()

    output_dir = tmp_path / "out"
    output_dir.mkdir()
    (output_dir / "encoding.log").write_text("")

    enc._VIDEOS_OUTPUT_DIR = str(output_dir)
    enc._prepare_input_file = Mock(return_value=("fake-video.mp4", "input prepared\n"))
    enc.get_info_video = Mock(return_value={})
    enc.launch_encode = Mock()

    with pytest.raises(
        enc.EncodingValidationError,
        match="source file does not appear to be a valid video file",
    ):
        enc._process_encoding(args=Mock())

    enc.launch_encode.assert_not_called()


def test_process_encoding_reports_ffprobe_execution_error(tmp_path):
    """Expose a concrete ffprobe failure instead of an invalid-video fallback."""
    enc = _load_encoding_script_module()

    output_dir = tmp_path / "out"
    output_dir.mkdir()
    (output_dir / "encoding.log").write_text("")

    enc._VIDEOS_OUTPUT_DIR = str(output_dir)
    enc._prepare_input_file = Mock(return_value=("input.mp4", "input prepared\n"))
    enc.get_info_video = Mock(
        return_value={
            "_probe_error": (
                "ffprobe executable was not found in the runner service PATH "
                "(current PATH: /usr/bin:/bin)."
            )
        }
    )
    enc.launch_encode = Mock()

    with pytest.raises(
        enc.EncodingValidationError,
        match="ffprobe executable was not found in the runner service PATH",
    ):
        enc._process_encoding(args=Mock())

    enc.launch_encode.assert_not_called()


def test_process_encoding_rejects_zero_second_effective_duration_after_cut(tmp_path):
    """Validate Process encoding rejects zero second effective duration after cut."""
    enc = _load_encoding_script_module()

    output_dir = tmp_path / "out"
    output_dir.mkdir()
    (output_dir / "encoding.log").write_text("")

    enc._VIDEOS_OUTPUT_DIR = str(output_dir)
    enc._CUT_CONFIG = {"start": "00:00:05", "end": "00:00:05"}
    enc.EFFECTIVE_DURATION = 0
    enc._prepare_input_file = Mock(return_value=("input.mp4", "input prepared\n"))
    enc.get_info_video = Mock(
        return_value={
            "duration": 12,
            "codec": "h264",
            "height": 720,
            "has_stream_video": True,
            "has_stream_thumbnail": True,
            "has_stream_audio": False,
        }
    )
    enc.launch_encode = Mock()

    with pytest.raises(
        enc.EncodingValidationError,
        match="effective video duration is 0 seconds after applying cut",
    ):
        enc._process_encoding(args=Mock())

    enc.launch_encode.assert_not_called()


def test_main_writes_invalid_input_error_to_stderr_and_exits_non_zero(capsys):
    """Validate Main writes invalid input error to stderr and exits non zero."""
    enc = _load_encoding_main_runtime_module()

    enc.parse_args = Mock(return_value=Mock())
    enc.runtime_flow_utils._apply_cli_config = Mock(return_value="")
    enc.runtime_flow_utils._process_encoding = Mock(
        side_effect=enc.runtime_flow_utils.EncodingValidationError(
            "Invalid file or path: /tmp/input.mp4"
        )
    )
    enc.runtime_flow_utils.encode_log = Mock()
    enc.runtime_flow_utils.add_info_video = Mock()

    with pytest.raises(SystemExit) as exc:
        enc.main()

    captured = capsys.readouterr()
    assert exc.value.code == 1
    assert "Invalid file or path: /tmp/input.mp4" in captured.err
    enc.runtime_flow_utils.add_info_video.assert_called_once_with(
        "error", "Invalid file or path: /tmp/input.mp4"
    )


@pytest.mark.parametrize(
    ("handler_class", "build_args_name"),
    [
        pytest.param(VideoEncodingHandler, "_build_script_arguments", id="encoding"),
        pytest.param(StudioEncodingHandler, "_build_encoding_args", id="studio"),
    ],
)
def test_main_rejects_invalid_cut_before_processing(
    monkeypatch, capsys, tmp_path, handler_class, build_args_name
):
    """Both handlers pass cut to the shared encoding entrypoint for validation."""
    runtime = _load_encoding_script_module()
    enc = _load_encoding_main_runtime_module()
    build_args = getattr(handler_class(), build_args_name)
    args = build_args(
        parameters={"cut": '{"start": "-i", "end": "00:01:00"}'},
        base_dir=str(tmp_path),
        input_file="input.mp4",
        work_dir="output",
    )
    process_encoding = Mock()
    monkeypatch.setattr(sys, "argv", ["encoding.py", *args])
    monkeypatch.setattr(runtime, "_process_encoding", process_encoding)

    with pytest.raises(SystemExit) as exc:
        enc.main()

    assert exc.value.code == 1
    assert capsys.readouterr().err.startswith("Invalid cut.start timestamp.")
    process_encoding.assert_not_called()
