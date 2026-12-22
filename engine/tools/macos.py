import os
import subprocess
import datetime
from typing import Any, Dict
from engine.tools.base import Tool, ToolCategory, ToolResult, PermissionLevel
from engine.tools.registry import tool_registry


def run_osascript(applescript: str) -> subprocess.CompletedProcess:
    """Helper to run osascript securely."""
    return subprocess.run(["osascript", "-e", applescript], capture_output=True, text=True)


class SetVolumeTool(Tool):
    def __init__(self):
        super().__init__(
            name="set_volume",
            description="Sets macOS system output volume to an exact percentage (0 to 100).",
            parameters={
                "type": "object",
                "properties": {
                    "volume": {
                        "type": "integer",
                        "description": "Volume percentage from 0 (silent) to 100 (maximum)."
                    }
                },
                "required": ["volume"]
            },
            category=ToolCategory.SYSTEM,
            permission_level=PermissionLevel.MODIFY
        )

    def execute(self, volume: int, **kwargs) -> ToolResult:
        try:
            vol = max(0, min(100, int(volume)))
            res = run_osascript(f"set volume output volume {vol}")
            if res.returncode == 0:
                return ToolResult(True, self.name, data={"volume": vol}, message=f"Volume set to {vol}%")
            return ToolResult(False, self.name, error=res.stderr.strip())
        except Exception as e:
            return ToolResult(False, self.name, error=str(e))


class MuteVolumeTool(Tool):
    def __init__(self):
        super().__init__(
            name="mute_volume",
            description="Mutes system audio on macOS.",
            parameters={"type": "object", "properties": {}},
            category=ToolCategory.SYSTEM,
            permission_level=PermissionLevel.MODIFY
        )

    def execute(self, **kwargs) -> ToolResult:
        res = run_osascript("set volume output muted true")
        if res.returncode == 0:
            return ToolResult(True, self.name, message="Audio muted.")
        return ToolResult(False, self.name, error=res.stderr.strip())


class UnmuteVolumeTool(Tool):
    def __init__(self):
        super().__init__(
            name="unmute_volume",
            description="Unmutes system audio on macOS.",
            parameters={"type": "object", "properties": {}},
            category=ToolCategory.SYSTEM,
            permission_level=PermissionLevel.MODIFY
        )

    def execute(self, **kwargs) -> ToolResult:
        res = run_osascript("set volume output muted false")
        if res.returncode == 0:
            return ToolResult(True, self.name, message="Audio unmuted.")
        return ToolResult(False, self.name, error=res.stderr.strip())


class IncreaseVolumeTool(Tool):
    def __init__(self):
        super().__init__(
            name="increase_volume",
            description="Increases macOS system volume by an optional step (default 10%).",
            parameters={
                "type": "object",
                "properties": {
                    "step": {"type": "integer", "description": "Volume increase percentage (default 10)."}
                }
            },
            category=ToolCategory.SYSTEM,
            permission_level=PermissionLevel.MODIFY
        )

    def execute(self, step: int = 10, **kwargs) -> ToolResult:
        curr = run_osascript("output volume of (get volume settings)")
        try:
            current_vol = int(curr.stdout.strip())
        except Exception:
            current_vol = 50
        new_vol = min(100, current_vol + int(step))
        run_osascript(f"set volume output volume {new_vol}")
        return ToolResult(True, self.name, data={"volume": new_vol}, message=f"Volume increased to {new_vol}%")


class DecreaseVolumeTool(Tool):
    def __init__(self):
        super().__init__(
            name="decrease_volume",
            description="Decreases macOS system volume by an optional step (default 10%).",
            parameters={
                "type": "object",
                "properties": {
                    "step": {"type": "integer", "description": "Volume decrease percentage (default 10)."}
                }
            },
            category=ToolCategory.SYSTEM,
            permission_level=PermissionLevel.MODIFY
        )

    def execute(self, step: int = 10, **kwargs) -> ToolResult:
        curr = run_osascript("output volume of (get volume settings)")
        try:
            current_vol = int(curr.stdout.strip())
        except Exception:
            current_vol = 50
        new_vol = max(0, current_vol - int(step))
        run_osascript(f"set volume output volume {new_vol}")
        return ToolResult(True, self.name, data={"volume": new_vol}, message=f"Volume decreased to {new_vol}%")


class LockMacTool(Tool):
    def __init__(self):
        super().__init__(
            name="lock_mac",
            description="Locks the screen on macOS.",
            parameters={"type": "object", "properties": {}},
            category=ToolCategory.SYSTEM,
            permission_level=PermissionLevel.MODIFY
        )

    def execute(self, **kwargs) -> ToolResult:
        ret = os.system("pmset displaysleepnow")
        if ret == 0:
            return ToolResult(True, self.name, message="Screen locked.")
        return ToolResult(False, self.name, error="Failed to lock display.")


class SleepMacTool(Tool):
    def __init__(self):
        super().__init__(
            name="sleep_mac",
            description="Puts the Mac into sleep mode.",
            parameters={"type": "object", "properties": {}},
            category=ToolCategory.SYSTEM,
            permission_level=PermissionLevel.MODIFY
        )

    def execute(self, **kwargs) -> ToolResult:
        res = run_osascript('tell application "System Events" to sleep')
        return ToolResult(res.returncode == 0, self.name, message="Putting Mac to sleep.")


class GetActiveApplicationTool(Tool):
    def __init__(self):
        super().__init__(
            name="get_active_application",
            description="Returns the name of the currently focused frontmost application on macOS.",
            parameters={"type": "object", "properties": {}},
            category=ToolCategory.APPLICATION,
            permission_level=PermissionLevel.READ
        )

    def execute(self, **kwargs) -> ToolResult:
        res = run_osascript('tell application "System Events" to get name of first application process whose frontmost is true')
        if res.returncode == 0:
            app_name = res.stdout.strip()
            return ToolResult(True, self.name, data={"app_name": app_name}, message=f"Active application is {app_name}")
        return ToolResult(False, self.name, error=res.stderr.strip())


class GetRunningApplicationsTool(Tool):
    def __init__(self):
        super().__init__(
            name="get_running_applications",
            description="Returns a list of currently running visible applications on macOS.",
            parameters={"type": "object", "properties": {}},
            category=ToolCategory.APPLICATION,
            permission_level=PermissionLevel.READ
        )

    def execute(self, **kwargs) -> ToolResult:
        res = run_osascript('tell application "System Events" to get name of every process whose background only is false')
        if res.returncode == 0:
            apps = [a.strip() for a in res.stdout.strip().split(",") if a.strip()]
            return ToolResult(True, self.name, data={"applications": apps}, message=f"Running apps: {', '.join(apps[:6])}")
        return ToolResult(False, self.name, error=res.stderr.strip())


class FocusApplicationTool(Tool):
    def __init__(self):
        super().__init__(
            name="focus_application",
            description="Switches focus to an active application on macOS.",
            parameters={
                "type": "object",
                "properties": {
                    "app_name": {"type": "string", "description": "Name of the application to focus."}
                },
                "required": ["app_name"]
            },
            category=ToolCategory.APPLICATION,
            permission_level=PermissionLevel.MODIFY
        )

    def execute(self, app_name: str, **kwargs) -> ToolResult:
        res = run_osascript(f'tell application "{app_name}" to activate')
        if res.returncode == 0:
            return ToolResult(True, self.name, data={"app_name": app_name}, message=f"Focused {app_name}")
        return ToolResult(False, self.name, error=f"Could not focus '{app_name}': {res.stderr.strip()}")


class CloseApplicationTool(Tool):
    def __init__(self):
        super().__init__(
            name="close_application",
            description="Quits or closes an application on macOS.",
            parameters={
                "type": "object",
                "properties": {
                    "app_name": {"type": "string", "description": "Name of the application to quit."}
                },
                "required": ["app_name"]
            },
            category=ToolCategory.APPLICATION,
            permission_level=PermissionLevel.MODIFY
        )

    def execute(self, app_name: str, **kwargs) -> ToolResult:
        res = run_osascript(f'tell application "{app_name}" to quit')
        if res.returncode == 0:
            return ToolResult(True, self.name, data={"app_name": app_name}, message=f"Closed {app_name}")
        return ToolResult(False, self.name, error=f"Could not close '{app_name}': {res.stderr.strip()}")


class TakeScreenshotTool(Tool):
    def __init__(self):
        super().__init__(
            name="take_screenshot",
            description="Takes a full-screen screenshot and saves it to the user's Desktop.",
            parameters={"type": "object", "properties": {}},
            category=ToolCategory.SYSTEM,
            permission_level=PermissionLevel.MODIFY
        )

    def execute(self, **kwargs) -> ToolResult:
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        desktop = os.path.expanduser("~/Desktop")
        file_path = os.path.join(desktop, f"screenshot_{timestamp}.png")
        res = subprocess.run(["screencapture", "-x", file_path], capture_output=True, text=True)
        if res.returncode == 0 and os.path.exists(file_path):
            return ToolResult(True, self.name, data={"path": file_path}, message=f"Screenshot saved to Desktop: {os.path.basename(file_path)}")
        return ToolResult(False, self.name, error="Screenshot failed")


class GetBatteryStatusTool(Tool):
    def __init__(self):
        super().__init__(
            name="get_battery_status",
            description="Returns current battery percentage and charging state on macOS.",
            parameters={"type": "object", "properties": {}},
            category=ToolCategory.SYSTEM,
            permission_level=PermissionLevel.READ
        )

    def execute(self, **kwargs) -> ToolResult:
        res = subprocess.run(["pmset", "-g", "batt"], capture_output=True, text=True)
        if res.returncode == 0:
            lines = res.stdout.strip().split("\n")
            status = lines[1] if len(lines) > 1 else lines[0]
            return ToolResult(True, self.name, data={"raw": status}, message=f"Battery: {status}")
        return ToolResult(False, self.name, error="Could not read battery status")


class ReadClipboardTool(Tool):
    def __init__(self):
        super().__init__(
            name="read_clipboard",
            description="Reads the current text content from the macOS clipboard.",
            parameters={"type": "object", "properties": {}},
            category=ToolCategory.SYSTEM,
            permission_level=PermissionLevel.READ
        )

    def execute(self, **kwargs) -> ToolResult:
        res = subprocess.run(["pbpaste"], capture_output=True, text=True)
        text = res.stdout
        return ToolResult(True, self.name, data={"clipboard": text}, message="Clipboard content retrieved")


class WriteClipboardTool(Tool):
    def __init__(self):
        super().__init__(
            name="write_clipboard",
            description="Writes text into the macOS clipboard.",
            parameters={
                "type": "object",
                "properties": {
                    "text": {"type": "string", "description": "Text to copy to clipboard."}
                },
                "required": ["text"]
            },
            category=ToolCategory.SYSTEM,
            permission_level=PermissionLevel.MODIFY
        )

    def execute(self, text: str, **kwargs) -> ToolResult:
        p = subprocess.Popen(["pbcopy"], stdin=subprocess.PIPE)
        p.communicate(text.encode("utf-8"))
        return ToolResult(True, self.name, message="Text copied to clipboard")


def register_macos_tools():
    """Register all macOS native system tools."""
    tool_registry.register(SetVolumeTool())
    tool_registry.register(MuteVolumeTool())
    tool_registry.register(UnmuteVolumeTool())
    tool_registry.register(IncreaseVolumeTool())
    tool_registry.register(DecreaseVolumeTool())
    tool_registry.register(LockMacTool())
    tool_registry.register(SleepMacTool())
    tool_registry.register(GetActiveApplicationTool())
    tool_registry.register(GetRunningApplicationsTool())
    tool_registry.register(FocusApplicationTool())
    tool_registry.register(CloseApplicationTool())
    tool_registry.register(TakeScreenshotTool())
    tool_registry.register(GetBatteryStatusTool())
    tool_registry.register(ReadClipboardTool())
    tool_registry.register(WriteClipboardTool())
