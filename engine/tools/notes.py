import subprocess
from typing import Any, Dict, List, Optional
from engine.tools.base import Tool, ToolCategory, ToolResult, PermissionLevel
from engine.tools.registry import tool_registry


def escape_applescript_string(s: str) -> str:
    """Escapes quotes and backslashes for AppleScript."""
    return s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '<br>')


class CreateNoteTool(Tool):
    def __init__(self):
        super().__init__(
            name="create_note",
            description="Creates a new note in Apple Notes with a title and body.",
            parameters={
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "Title of the note."},
                    "body": {"type": "string", "description": "Body/content of the note."}
                },
                "required": ["title", "body"]
            },
            category=ToolCategory.NOTES,
            permission_level=PermissionLevel.MODIFY
        )

    def execute(self, title: str, body: str, **kwargs) -> ToolResult:
        try:
            safe_title = escape_applescript_string(title)
            safe_body = escape_applescript_string(f"<h1>{title}</h1><p>{body}</p>")
            script = f'''
            tell application "Notes"
                activate
                make new note with properties {{name:"{safe_title}", body:"{safe_body}"}}
            end tell
            '''
            res = subprocess.run(["osascript", "-e", script], capture_output=True, text=True)
            if res.returncode == 0:
                return ToolResult(
                    True,
                    self.name,
                    data={"title": title, "body": body},
                    message=f"Created note '{title}' in Apple Notes."
                )
            return ToolResult(False, self.name, error=res.stderr.strip())
        except Exception as e:
            return ToolResult(False, self.name, error=str(e))


class OpenNotesTool(Tool):
    def __init__(self):
        super().__init__(
            name="open_notes",
            description="Brings Apple Notes to the foreground.",
            parameters={"type": "object", "properties": {}},
            category=ToolCategory.NOTES,
            permission_level=PermissionLevel.MODIFY
        )

    def execute(self, **kwargs) -> ToolResult:
        res = subprocess.run(["osascript", "-e", 'tell application "Notes" to activate'], capture_output=True, text=True)
        return ToolResult(res.returncode == 0, self.name, message="Opened Apple Notes.")


class SearchNotesTool(Tool):
    def __init__(self):
        super().__init__(
            name="search_notes",
            description="Searches for notes in Apple Notes matching a title or keyword.",
            parameters={
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search keyword or note title."}
                },
                "required": ["query"]
            },
            category=ToolCategory.NOTES,
            permission_level=PermissionLevel.READ
        )

    def execute(self, query: str, **kwargs) -> ToolResult:
        try:
            safe_query = query.lower()
            script = '''
            tell application "Notes"
                set noteList to {}
                repeat with n in notes
                    copy (name of n as string) to end of noteList
                end repeat
                return noteList
            end tell
            '''
            res = subprocess.run(["osascript", "-e", script], capture_output=True, text=True)
            if res.returncode == 0:
                all_notes = [n.strip() for n in res.stdout.strip().split(",") if n.strip()]
                matches = [n for n in all_notes if safe_query in n.lower()]
                if matches:
                    return ToolResult(
                        True,
                        self.name,
                        data={"matches": matches, "count": len(matches)},
                        message=f"Found {len(matches)} note(s): {', '.join(matches[:4])}"
                    )
                return ToolResult(False, self.name, error=f"No notes found matching '{query}'.")
            return ToolResult(False, self.name, error=res.stderr.strip())
        except Exception as e:
            return ToolResult(False, self.name, error=str(e))


class ReadNoteTool(Tool):
    def __init__(self):
        super().__init__(
            name="read_note",
            description="Reads the text content of a specific note in Apple Notes by title.",
            parameters={
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "Title of the note to read."}
                },
                "required": ["title"]
            },
            category=ToolCategory.NOTES,
            permission_level=PermissionLevel.READ
        )

    def execute(self, title: str, **kwargs) -> ToolResult:
        try:
            safe_title = escape_applescript_string(title)
            script = f'''
            tell application "Notes"
                set matchingNotes to (notes whose name contains "{safe_title}")
                if (count of matchingNotes) > 0 then
                    return plaintext of first item of matchingNotes
                else
                    return ""
                end if
            end tell
            '''
            res = subprocess.run(["osascript", "-e", script], capture_output=True, text=True)
            if res.returncode == 0 and res.stdout.strip():
                content = res.stdout.strip()
                return ToolResult(
                    True,
                    self.name,
                    data={"title": title, "content": content},
                    message=f"Read note '{title}':\n{content[:200]}..."
                )
            return ToolResult(False, self.name, error=f"Note '{title}' not found or empty.")
        except Exception as e:
            return ToolResult(False, self.name, error=str(e))


class AppendNoteTool(Tool):
    def __init__(self):
        super().__init__(
            name="append_to_note",
            description="Appends new text content to an existing note in Apple Notes.",
            parameters={
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "Title of the note to append to."},
                    "content": {"type": "string", "description": "Content to append."}
                },
                "required": ["title", "content"]
            },
            category=ToolCategory.NOTES,
            permission_level=PermissionLevel.MODIFY
        )

    def execute(self, title: str, content: str, **kwargs) -> ToolResult:
        try:
            safe_title = escape_applescript_string(title)
            safe_content = escape_applescript_string(f"<br><p>{content}</p>")
            script = f'''
            tell application "Notes"
                set matchingNotes to (notes whose name contains "{safe_title}")
                if (count of matchingNotes) > 0 then
                    set targetNote to first item of matchingNotes
                    set body of targetNote to (body of targetNote & "{safe_content}")
                    return "OK"
                else
                    return "NOT_FOUND"
                end if
            end tell
            '''
            res = subprocess.run(["osascript", "-e", script], capture_output=True, text=True)
            if res.returncode == 0 and "OK" in res.stdout:
                return ToolResult(
                    True,
                    self.name,
                    data={"title": title, "appended": content},
                    message=f"Appended text to note '{title}'."
                )
            return ToolResult(False, self.name, error=f"Could not find note '{title}' to append.")
        except Exception as e:
            return ToolResult(False, self.name, error=str(e))


def register_notes_tools():
    """Register Apple Notes tools."""
    tool_registry.register(CreateNoteTool())
    tool_registry.register(OpenNotesTool())
    tool_registry.register(SearchNotesTool())
    tool_registry.register(ReadNoteTool())
    tool_registry.register(AppendNoteTool())
