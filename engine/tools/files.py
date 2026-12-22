import os
import shutil
import subprocess
from typing import Any, Dict, List, Optional
from engine.tools.base import Tool, ToolCategory, ToolResult, PermissionLevel
from engine.tools.registry import tool_registry


class SearchFilesTool(Tool):
    def __init__(self):
        super().__init__(
            name="search_files",
            description="Searches for files on the Mac using macOS Spotlight (mdfind) for instant results.",
            parameters={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "File name, extension, or content to search for (e.g. 'resume', 'report.pdf', 'AI Projects')."
                    },
                    "directory": {
                        "type": "string",
                        "description": "Optional directory to limit the search (e.g. '~/Downloads', '~/Documents')."
                    },
                    "max_results": {
                        "type": "integer",
                        "description": "Maximum number of file paths to return (default 5)."
                    }
                },
                "required": ["query"]
            },
            category=ToolCategory.FILE,
            permission_level=PermissionLevel.READ
        )

    def execute(self, query: str, directory: Optional[str] = None, max_results: int = 5, **kwargs) -> ToolResult:
        try:
            cmd = ["mdfind"]
            if directory:
                cmd.extend(["-onlyin", os.path.expanduser(directory)])
            cmd.append(query)

            res = subprocess.run(cmd, capture_output=True, text=True)
            if res.returncode == 0 and res.stdout.strip():
                lines = [p.strip() for p in res.stdout.strip().split("\n") if p.strip()]
                results = lines[:max_results]
                names = [os.path.basename(p) for p in results]
                return ToolResult(
                    True,
                    self.name,
                    data={"files": results, "count": len(results)},
                    message=f"Found {len(results)} file(s): {', '.join(names)}"
                )

            # Fallback to home directory search
            home = os.path.expanduser("~")
            fallback_matches = []
            for root, _, files in os.walk(home):
                # Skip hidden/heavy directories
                if any(part.startswith(".") or part in ["Library", "node_modules"] for part in root.split(os.sep)):
                    continue
                for f in files:
                    if query.lower() in f.lower():
                        fallback_matches.append(os.path.join(root, f))
                        if len(fallback_matches) >= max_results:
                            break
                if len(fallback_matches) >= max_results:
                    break

            if fallback_matches:
                names = [os.path.basename(p) for p in fallback_matches]
                return ToolResult(
                    True,
                    self.name,
                    data={"files": fallback_matches, "count": len(fallback_matches)},
                    message=f"Found {len(fallback_matches)} file(s): {', '.join(names)}"
                )

            return ToolResult(False, self.name, error=f"No files matching '{query}' were found.")
        except Exception as e:
            return ToolResult(False, self.name, error=str(e))


class ReadFileTool(Tool):
    def __init__(self):
        super().__init__(
            name="read_file",
            description="Reads the text contents of a file on the computer.",
            parameters={
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Absolute or home-relative path to the file."}
                },
                "required": ["path"]
            },
            category=ToolCategory.FILE,
            permission_level=PermissionLevel.READ
        )

    def execute(self, path: str, **kwargs) -> ToolResult:
        try:
            full_path = os.path.expanduser(path)
            if not os.path.exists(full_path):
                return ToolResult(False, self.name, error=f"File not found: {path}")

            with open(full_path, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read(4000)  # limit to first 4000 chars

            return ToolResult(
                True,
                self.name,
                data={"path": full_path, "content": content},
                message=f"Read {len(content)} characters from {os.path.basename(full_path)}"
            )
        except Exception as e:
            return ToolResult(False, self.name, error=str(e))


class CreateFileTool(Tool):
    def __init__(self):
        super().__init__(
            name="create_file",
            description="Creates a new text file with specified content.",
            parameters={
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Destination file path."},
                    "content": {"type": "string", "description": "Text content to write into the file."}
                },
                "required": ["path", "content"]
            },
            category=ToolCategory.FILE,
            permission_level=PermissionLevel.MODIFY
        )

    def execute(self, path: str, content: str, **kwargs) -> ToolResult:
        try:
            full_path = os.path.expanduser(path)
            dir_name = os.path.dirname(full_path)
            if dir_name:
                os.makedirs(dir_name, exist_ok=True)
            with open(full_path, "w", encoding="utf-8") as f:
                f.write(content)
            return ToolResult(True, self.name, data={"path": full_path}, message=f"Created file: {os.path.basename(full_path)}")
        except Exception as e:
            return ToolResult(False, self.name, error=str(e))


class MoveFileTool(Tool):
    def __init__(self):
        super().__init__(
            name="move_file",
            description="Moves or renames a file or folder from source to destination.",
            parameters={
                "type": "object",
                "properties": {
                    "source": {"type": "string", "description": "Source path."},
                    "destination": {"type": "string", "description": "Destination path."}
                },
                "required": ["source", "destination"]
            },
            category=ToolCategory.FILE,
            permission_level=PermissionLevel.MODIFY
        )

    def execute(self, source: str, destination: str, **kwargs) -> ToolResult:
        try:
            src = os.path.expanduser(source)
            dst = os.path.expanduser(destination)
            if not os.path.exists(src):
                return ToolResult(False, self.name, error=f"Source file not found: {source}")
            shutil.move(src, dst)
            return ToolResult(True, self.name, data={"source": src, "destination": dst}, message=f"Moved {os.path.basename(src)} to {dst}")
        except Exception as e:
            return ToolResult(False, self.name, error=str(e))


class DeleteFileTool(Tool):
    def __init__(self):
        super().__init__(
            name="delete_file",
            description="Permanently deletes a file or directory. HIGH IMPACT action requiring explicit confirmation.",
            parameters={
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Path to the file to delete."}
                },
                "required": ["path"]
            },
            category=ToolCategory.FILE,
            permission_level=PermissionLevel.HIGH_IMPACT,
            confirmation_required=True
        )

    def execute(self, path: str, **kwargs) -> ToolResult:
        try:
            full_path = os.path.expanduser(path)
            if not os.path.exists(full_path):
                return ToolResult(False, self.name, error=f"File not found: {path}")
            if os.path.isdir(full_path):
                shutil.rmtree(full_path)
            else:
                os.remove(full_path)
            return ToolResult(True, self.name, message=f"Deleted {os.path.basename(full_path)}")
        except Exception as e:
            return ToolResult(False, self.name, error=str(e))


class OpenFileTool(Tool):
    def __init__(self):
        super().__init__(
            name="open_file",
            description="Opens a document, PDF, image, or folder in its default macOS viewer.",
            parameters={
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Path to file or folder."}
                },
                "required": ["path"]
            },
            category=ToolCategory.FILE,
            permission_level=PermissionLevel.MODIFY
        )

    def execute(self, path: str, **kwargs) -> ToolResult:
        try:
            full_path = os.path.expanduser(path)
            if not os.path.exists(full_path):
                return ToolResult(False, self.name, error=f"File not found: {path}")
            res = subprocess.run(["open", full_path], capture_output=True, text=True)
            if res.returncode == 0:
                return ToolResult(True, self.name, data={"path": full_path}, message=f"Opened {os.path.basename(full_path)}")
            return ToolResult(False, self.name, error=res.stderr.strip())
        except Exception as e:
            return ToolResult(False, self.name, error=str(e))


def register_file_tools():
    """Register all filesystem tools."""
    tool_registry.register(SearchFilesTool())
    tool_registry.register(ReadFileTool())
    tool_registry.register(CreateFileTool())
    tool_registry.register(MoveFileTool())
    tool_registry.register(DeleteFileTool())
    tool_registry.register(OpenFileTool())
