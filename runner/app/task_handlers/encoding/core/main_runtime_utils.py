"""Default runtime wiring for the top-level encoding flow.

Builds the concrete dependency graph consumed by `run_main_flow`.
Binds orchestration hooks to runtime implementations from sibling modules.
Keeps entrypoint startup minimal by moving wiring concerns into one place.
"""

from __future__ import annotations

from pathlib import Path
from typing import cast

from app.core.encoding_diagnostics import read_encoding_warnings
from app.services.result_manifest import collect_manifest_output_files
from app.services.task_monitor import write_result_document

from . import main_orchestration_utils, runtime_flow_utils
from .runtime_args_utils import parse_args


def build_main_flow_context() -> main_orchestration_utils.MainFlowContext:
    """Build default dependencies for the end-to-end encoding flow."""
    return main_orchestration_utils.MainFlowContext(
        apply_cli_config_fn=runtime_flow_utils._apply_cli_config,
        process_encoding_fn=runtime_flow_utils._process_encoding,
        add_info_video_fn=runtime_flow_utils.add_info_video,
        encode_log_fn=runtime_flow_utils.encode_log,
        encoding_validation_error_type=runtime_flow_utils.EncodingValidationError,
    )


def _record_completed_encoding(workspace: Path, output_dir: Path, execution_id: str) -> None:
    """Persist successful results before the subprocess exits so recovery can use them."""
    write_result_document(
        output_dir / "task_metadata.json",
        {
            "task_id": workspace.name,
            "task_type": "encoding",
            "execution_id": execution_id,
            "results": {"success": True, "warnings": read_encoding_warnings(output_dir)},
            "output_files": collect_manifest_output_files(
                output_dir, ignored_names={"task_metadata.json"}
            ),
        },
    )


def main() -> int:
    """Run encoding and record successful Runner executions before returning."""
    args = parse_args()
    exit_code = cast(
        int,
        main_orchestration_utils.run_main_flow(
            args,
            context=build_main_flow_context(),
        ),
    )
    if exit_code == 0 and args.execution_id:
        workspace = Path(args.base_dir)
        _record_completed_encoding(workspace, workspace / args.work_dir, args.execution_id)
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
