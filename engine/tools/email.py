import subprocess
from typing import Any, Dict, List, Optional
from engine.tools.base import Tool, ToolCategory, ToolResult, PermissionLevel
from engine.tools.registry import tool_registry


def escape_applescript_string(s: str) -> str:
    return s.replace('\\', '\\\\').replace('"', '\\"')


class ListRecentEmailsTool(Tool):
    def __init__(self):
        super().__init__(
            name="list_recent_emails",
            description="Lists recent emails from the inbox with sender, subject, and date.",
            parameters={
                "type": "object",
                "properties": {
                    "limit": {
                        "type": "integer",
                        "description": "Number of recent emails to retrieve (default 5, max 10)."
                    }
                }
            },
            category=ToolCategory.EMAIL,
            permission_level=PermissionLevel.READ
        )

    def execute(self, limit: int = 5, **kwargs) -> ToolResult:
        try:
            n = max(1, min(10, int(limit)))
            script = f'''
            tell application "Mail"
                set msgList to {{}}
                set recentMsgs to (messages 1 thru {n} of inbox)
                repeat with m in recentMsgs
                    set s to subject of m
                    set sndr to sender of m
                    set dt to (date received of m as string)
                    copy (sndr & " | " & s & " | " & dt) to end of msgList
                end repeat
                set AppleScript's text item delimiters to linefeed
                return msgList as text
            end tell
            '''
            res = subprocess.run(["osascript", "-e", script], capture_output=True, text=True)
            if res.returncode == 0:
                lines = [l.strip() for l in res.stdout.strip().split("\n") if l.strip()]
                emails = []
                for line in lines:
                    parts = line.split(" | ")
                    if len(parts) >= 2:
                        emails.append({"sender": parts[0], "subject": parts[1], "date": parts[2] if len(parts) > 2 else ""})
                summary_lines = [f"• {e['sender'][:30]}: {e['subject'][:40]}" for e in emails]
                return ToolResult(
                    True,
                    self.name,
                    data={"emails": emails, "count": len(emails)},
                    message=f"Retrieved {len(emails)} email(s):\n" + "\n".join(summary_lines)
                )
            return ToolResult(False, self.name, error=res.stderr.strip())
        except Exception as e:
            return ToolResult(False, self.name, error=str(e))


class ReadEmailTool(Tool):
    def __init__(self):
        super().__init__(
            name="read_email",
            description="Reads the content of an email from the inbox by 1-based index (e.g. 1 for latest) or subject keyword.",
            parameters={
                "type": "object",
                "properties": {
                    "identifier": {
                        "type": "string",
                        "description": "Either an index like '1' for latest email, or keyword in the subject."
                    }
                },
                "required": ["identifier"]
            },
            category=ToolCategory.EMAIL,
            permission_level=PermissionLevel.READ
        )

    def execute(self, identifier: str, **kwargs) -> ToolResult:
        try:
            target = identifier.strip()
            if target.isdigit():
                idx = int(target)
                script = f'''
                tell application "Mail"
                    set targetMsg to message {idx} of inbox
                    set s to subject of targetMsg
                    set sndr to sender of targetMsg
                    set c to content of targetMsg
                    return sndr & "|||" & s & "|||" & c
                end tell
                '''
            else:
                safe_subj = escape_applescript_string(target.lower())
                script = f'''
                tell application "Mail"
                    repeat with m in (messages 1 thru 20 of inbox)
                        if (subject of m as string) contains "{safe_subj}" then
                            set s to subject of m
                            set sndr to sender of m
                            set c to content of m
                            return sndr & "|||" & s & "|||" & c
                        end if
                    end repeat
                    return "NOT_FOUND"
                end tell
                '''

            res = subprocess.run(["osascript", "-e", script], capture_output=True, text=True)
            if res.returncode == 0 and "|||" in res.stdout:
                parts = res.stdout.split("|||")
                sender, subject, content = parts[0].strip(), parts[1].strip(), parts[2].strip()
                preview = content[:800]
                return ToolResult(
                    True,
                    self.name,
                    data={"sender": sender, "subject": subject, "content": content},
                    message=f"From: {sender}\nSubject: {subject}\n\n{preview}..."
                )
            return ToolResult(False, self.name, error=f"Email '{identifier}' not found in inbox.")
        except Exception as e:
            return ToolResult(False, self.name, error=str(e))


class DraftEmailTool(Tool):
    def __init__(self):
        super().__init__(
            name="draft_email",
            description="Creates an email draft in Apple Mail without sending it.",
            parameters={
                "type": "object",
                "properties": {
                    "to": {"type": "string", "description": "Recipient email address."},
                    "subject": {"type": "string", "description": "Subject of the email."},
                    "body": {"type": "string", "description": "Email body content."}
                },
                "required": ["to", "subject", "body"]
            },
            category=ToolCategory.EMAIL,
            permission_level=PermissionLevel.MODIFY
        )

    def execute(self, to: str, subject: str, body: str, **kwargs) -> ToolResult:
        try:
            safe_to = escape_applescript_string(to)
            safe_sub = escape_applescript_string(subject)
            safe_body = escape_applescript_string(body)
            script = f'''
            tell application "Mail"
                set newMsg to make new outgoing message with properties {{subject:"{safe_sub}", content:"{safe_body}", visible:true}}
                tell newMsg
                    make new to recipient at end of to recipients with properties {{address:"{safe_to}"}}
                end tell
                activate
            end tell
            '''
            res = subprocess.run(["osascript", "-e", script], capture_output=True, text=True)
            if res.returncode == 0:
                return ToolResult(True, self.name, data={"to": to, "subject": subject}, message=f"Created draft email to {to} with subject '{subject}'.")
            return ToolResult(False, self.name, error=res.stderr.strip())
        except Exception as e:
            return ToolResult(False, self.name, error=str(e))


def register_email_tools():
    """Register Apple Mail tools."""
    tool_registry.register(ListRecentEmailsTool())
    tool_registry.register(ReadEmailTool())
    tool_registry.register(DraftEmailTool())
