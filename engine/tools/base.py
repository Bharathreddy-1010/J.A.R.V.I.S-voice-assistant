from abc import ABC, abstractmethod
from enum import Enum
from typing import Any, Dict, List, Optional


class PermissionLevel(str, Enum):
    READ = "read"
    MODIFY = "modify"
    EXTERNAL_ACTION = "external_action"
    HIGH_IMPACT = "high_impact"


class ToolCategory(str, Enum):
    SYSTEM = "system"
    APPLICATION = "application"
    COMMUNICATION = "communication"
    FILE = "file"
    BROWSER = "browser"
    NOTES = "notes"
    EMAIL = "email"


class ToolResult:
    def __init__(
        self,
        success: bool,
        tool_name: str,
        data: Any = None,
        error: Optional[str] = None,
        message: str = ""
    ):
        self.success = success
        self.tool_name = tool_name
        self.data = data
        self.error = error
        self.message = message or (error if not success else "Executed successfully")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "success": self.success,
            "tool_name": self.tool_name,
            "data": self.data,
            "error": self.error,
            "message": self.message
        }

    def __repr__(self) -> str:
        return f"<ToolResult {self.tool_name} success={self.success} msg='{self.message}'>"


class Tool(ABC):
    def __init__(
        self,
        name: str,
        description: str,
        parameters: Dict[str, Any],
        category: ToolCategory = ToolCategory.SYSTEM,
        permission_level: PermissionLevel = PermissionLevel.READ,
        confirmation_required: bool = False
    ):
        self.name = name
        self.description = description
        self.parameters = parameters
        self.category = category
        self.permission_level = permission_level
        self.confirmation_required = confirmation_required

    @abstractmethod
    def execute(self, **kwargs) -> ToolResult:
        """Execute the tool logic and return a ToolResult."""
        pass

    def to_schema(self) -> Dict[str, Any]:
        """Convert tool to Groq/OpenAI compatible function calling schema."""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters
            }
        }
