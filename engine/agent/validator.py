import os
import subprocess
from typing import Any, Dict, Optional
from engine.tools.base import ToolResult


class ActionValidator:
    """Verifies that tool execution achieved the intended physical state on the system."""

    @staticmethod
    def verify_application_running(app_name: str) -> bool:
        """Verify if a macOS application process is active."""
        try:
            cmd = f"pgrep -fi '{app_name}'"
            res = subprocess.run(cmd, shell=True, capture_output=True, text=True)
            return res.returncode == 0
        except Exception:
            return False

    @staticmethod
    def verify_file_exists(file_path: str, min_size_bytes: int = 0) -> bool:
        """Verify if a file exists on disk and meets minimum size."""
        try:
            expanded = os.path.expanduser(file_path)
            return os.path.exists(expanded) and os.path.getsize(expanded) >= min_size_bytes
        except Exception:
            return False

    @staticmethod
    def validate_result(tool_name: str, result: ToolResult, params: Dict[str, Any]) -> ToolResult:
        """Run post-execution verification checks."""
        if not result.success:
            return result

        # Verify application launch
        if tool_name in ["open_application", "focus_application"]:
            app_name = params.get("app_name", "")
            if app_name:
                import time
                time.sleep(0.5)  # Allow process spin-up
                is_running = ActionValidator.verify_application_running(app_name)
                if not is_running:
                    return ToolResult(
                        success=False,
                        tool_name=tool_name,
                        data=result.data,
                        error=f"Command executed, but application '{app_name}' was not detected in active processes.",
                        message=f"Could not verify that {app_name} opened."
                    )

        # Verify file creation
        elif tool_name in ["create_file", "write_file"]:
            file_path = params.get("path") or params.get("file_path", "")
            if file_path and not ActionValidator.verify_file_exists(file_path):
                return ToolResult(
                    success=False,
                    tool_name=tool_name,
                    error=f"File '{file_path}' was not found on disk after write operation.",
                    message="File creation verification failed."
                )

        return result


validator = ActionValidator()
