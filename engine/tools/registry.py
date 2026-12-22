from typing import Any, Dict, List, Optional
from engine.tools.base import Tool, ToolCategory, ToolResult


class ToolRegistry:
    def __init__(self):
        self._tools: Dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        """Register a tool instance."""
        self._tools[tool.name] = tool

    def unregister(self, name: str) -> None:
        """Unregister a tool by name."""
        if name in self._tools:
            del self._tools[name]

    def get(self, name: str) -> Optional[Tool]:
        """Get a registered tool by name."""
        return self._tools.get(name)

    def list_tools(self, category: Optional[ToolCategory] = None) -> List[Tool]:
        """List all tools, optionally filtered by category."""
        if category is None:
            return list(self._tools.values())
        return [t for t in self._tools.values() if t.category == category]

    def get_schemas(self, categories: Optional[List[ToolCategory]] = None) -> List[Dict[str, Any]]:
        """Return function calling schemas for LLM providers."""
        schemas = []
        for tool in self._tools.values():
            if categories and tool.category not in categories:
                continue
            schemas.append(tool.to_schema())
        return schemas

    def execute(self, name: str, **kwargs) -> ToolResult:
        """Safely execute a tool by name."""
        tool = self.get(name)
        if not tool:
            return ToolResult(
                success=False,
                tool_name=name,
                error=f"Tool '{name}' not found in registry."
            )
        try:
            return tool.execute(**kwargs)
        except Exception as e:
            return ToolResult(
                success=False,
                tool_name=name,
                error=f"Execution error in '{name}': {str(e)}"
            )


# Global singleton registry
tool_registry = ToolRegistry()
