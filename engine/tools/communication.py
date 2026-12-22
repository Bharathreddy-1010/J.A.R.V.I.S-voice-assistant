import os
import subprocess
import time
import urllib.parse
from typing import Any, Dict, List, Optional
from engine.tools.base import Tool, ToolCategory, ToolResult, PermissionLevel
from engine.tools.registry import tool_registry
from engine.tools.existing_tools import SearchContactTool


class MakePhoneCallTool(Tool):
    def __init__(self):
        super().__init__(
            name="make_phone_call",
            description="Initiates a phone call to a phone number or contact via macOS FaceTime / iPhone Continuity.",
            parameters={
                "type": "object",
                "properties": {
                    "phone_or_name": {
                        "type": "string",
                        "description": "Phone number (e.g. '+919876543210') or contact name to call."
                    }
                },
                "required": ["phone_or_name"]
            },
            category=ToolCategory.COMMUNICATION,
            permission_level=PermissionLevel.EXTERNAL_ACTION,
            confirmation_required=True
        )

    def execute(self, phone_or_name: str, **kwargs) -> ToolResult:
        try:
            target = phone_or_name.strip()
            phone = target

            # If not already formatted as a number, resolve contact
            if not target.startswith("+") and not target.replace(" ", "").isdigit():
                contact_res = SearchContactTool().execute(name_query=target)
                if not contact_res.success:
                    return ToolResult(False, self.name, error=f"Could not find contact '{target}' to call.")
                matches = contact_res.data.get("matches", [])
                if len(matches) > 1:
                    opts = [f"{m['name']} ({m['phone']})" for m in matches]
                    return ToolResult(
                        False,
                        self.name,
                        error=f"Multiple contacts found: {', '.join(opts)}. Please specify."
                    )
                phone = matches[0]["phone"]

            clean_phone = phone.replace(" ", "").replace("-", "")
            # macOS native Continuity call URL
            call_url = f"tel://{clean_phone}"
            subprocess.run(["open", call_url], check=True)
            return ToolResult(
                True,
                self.name,
                data={"phone": clean_phone},
                message=f"Initiated call to {phone} via FaceTime Continuity."
            )
        except Exception as e:
            return ToolResult(False, self.name, error=f"Failed to place call: {str(e)}")


class SendIMessageTool(Tool):
    def __init__(self):
        super().__init__(
            name="send_imessage",
            description="Sends an iMessage or SMS using native macOS Messages.app.",
            parameters={
                "type": "object",
                "properties": {
                    "recipient": {
                        "type": "string",
                        "description": "Recipient phone number (with country code) or Apple ID email."
                    },
                    "message": {
                        "type": "string",
                        "description": "Text message content."
                    }
                },
                "required": ["recipient", "message"]
            },
            category=ToolCategory.COMMUNICATION,
            permission_level=PermissionLevel.EXTERNAL_ACTION,
            confirmation_required=True
        )

    def execute(self, recipient: str, message: str, **kwargs) -> ToolResult:
        try:
            safe_msg = message.replace('\\', '\\\\').replace('"', '\\"')
            safe_rec = recipient.strip().replace('\\', '\\\\').replace('"', '\\"')
            script = f'''
            tell application "Messages"
                set targetService to 1st account whose service type = iMessage
                set targetBuddy to participant "{safe_rec}" of targetService
                send "{safe_msg}" to targetBuddy
            end tell
            '''
            res = subprocess.run(["osascript", "-e", script], capture_output=True, text=True)
            if res.returncode == 0:
                return ToolResult(True, self.name, data={"recipient": recipient}, message=f"Sent iMessage to {recipient}.")
            return ToolResult(False, self.name, error=f"iMessage error: {res.stderr.strip()}")
        except Exception as e:
            return ToolResult(False, self.name, error=str(e))


def register_communication_tools():
    """Register phone call and messaging tools."""
    tool_registry.register(MakePhoneCallTool())
    tool_registry.register(SendIMessageTool())
