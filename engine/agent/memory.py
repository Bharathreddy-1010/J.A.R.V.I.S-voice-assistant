import datetime
import sqlite3
from typing import Any, Dict, List, Optional
from engine.tools.base import Tool, ToolCategory, ToolResult, PermissionLevel
from engine.tools.registry import tool_registry


class MemoryManager:
    """Persistent user preferences and key-value memory store in SQLite."""

    def __init__(self, db_path: str = "jarvis.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        con = sqlite3.connect(self.db_path)
        cur = con.cursor()
        cur.execute('''
            CREATE TABLE IF NOT EXISTS user_memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                key TEXT UNIQUE,
                value TEXT,
                category TEXT DEFAULT 'general',
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        con.commit()
        con.close()

    def set(self, key: str, value: str, category: str = "general") -> bool:
        try:
            con = sqlite3.connect(self.db_path)
            cur = con.cursor()
            cur.execute('''
                INSERT INTO user_memories (key, value, category, updated_at)
                VALUES (?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(key) DO UPDATE SET
                    value = excluded.value,
                    category = excluded.category,
                    updated_at = CURRENT_TIMESTAMP
            ''', (key.strip().lower(), value.strip(), category.strip().lower()))
            con.commit()
            con.close()
            return True
        except Exception:
            return False

    def get(self, key: str) -> Optional[str]:
        try:
            con = sqlite3.connect(self.db_path)
            cur = con.cursor()
            cur.execute("SELECT value FROM user_memories WHERE key = ?", (key.strip().lower(),))
            res = cur.fetchone()
            con.close()
            return res[0] if res else None
        except Exception:
            return None

    def list_all(self) -> List[Dict[str, str]]:
        try:
            con = sqlite3.connect(self.db_path)
            cur = con.cursor()
            cur.execute("SELECT key, value, category, updated_at FROM user_memories ORDER BY updated_at DESC")
            rows = cur.fetchall()
            con.close()
            return [{"key": r[0], "value": r[1], "category": r[2], "updated_at": r[3]} for r in rows]
        except Exception:
            return []

    def delete(self, key: str) -> bool:
        try:
            con = sqlite3.connect(self.db_path)
            cur = con.cursor()
            cur.execute("DELETE FROM user_memories WHERE key = ?", (key.strip().lower(),))
            con.commit()
            con.close()
            return True
        except Exception:
            return False


memory_manager = MemoryManager()


class RememberPreferenceTool(Tool):
    def __init__(self):
        super().__init__(
            name="remember_preference",
            description="Stores a long-term user preference or fact (e.g. 'preferred_browser', 'home_city', 'favorite_ide').",
            parameters={
                "type": "object",
                "properties": {
                    "key": {"type": "string", "description": "Memory key (e.g. 'browser', 'home_city')."},
                    "value": {"type": "string", "description": "Value to remember (e.g. 'Google Chrome', 'Hyderabad')."}
                },
                "required": ["key", "value"]
            },
            category=ToolCategory.SYSTEM,
            permission_level=PermissionLevel.MODIFY
        )

    def execute(self, key: str, value: str, **kwargs) -> ToolResult:
        success = memory_manager.set(key, value)
        if success:
            return ToolResult(True, self.name, data={"key": key, "value": value}, message=f"Remembered that {key} is {value}.")
        return ToolResult(False, self.name, error="Failed to save memory.")


class RecallPreferenceTool(Tool):
    def __init__(self):
        super().__init__(
            name="recall_preference",
            description="Recalls a stored long-term memory or user preference by key.",
            parameters={
                "type": "object",
                "properties": {
                    "key": {"type": "string", "description": "Key to recall."}
                },
                "required": ["key"]
            },
            category=ToolCategory.SYSTEM,
            permission_level=PermissionLevel.READ
        )

    def execute(self, key: str, **kwargs) -> ToolResult:
        val = memory_manager.get(key)
        if val:
            return ToolResult(True, self.name, data={"key": key, "value": val}, message=f"You previously set {key} to {val}.")
        return ToolResult(False, self.name, error=f"I don't have any memory stored for '{key}'.")


class ListMemoriesTool(Tool):
    def __init__(self):
        super().__init__(
            name="list_memories",
            description="Lists all stored long-term memories and preferences.",
            parameters={"type": "object", "properties": {}},
            category=ToolCategory.SYSTEM,
            permission_level=PermissionLevel.READ
        )

    def execute(self, **kwargs) -> ToolResult:
        memories = memory_manager.list_all()
        if memories:
            items = [f"• {m['key']}: {m['value']}" for m in memories]
            return ToolResult(True, self.name, data={"memories": memories}, message="Stored memories:\n" + "\n".join(items))
        return ToolResult(True, self.name, message="No memories currently stored.")


def register_memory_tools():
    """Register memory management tools."""
    tool_registry.register(RememberPreferenceTool())
    tool_registry.register(RecallPreferenceTool())
    tool_registry.register(ListMemoriesTool())
