import re
from typing import Any, Dict, List, Optional


class ContextManager:
    """Manages short-term conversation context, recent entities, active state, and reference resolution."""

    def __init__(self, max_history: int = 20):
        self.max_history = max_history
        self.messages: List[Dict[str, str]] = []
        self.active_goal: Optional[str] = None
        self.active_application: Optional[str] = None
        self.recent_entities: Dict[str, Any] = {
            "last_contact": None,
            "last_note": None,
            "last_file": None,
            "last_url": None,
            "last_email": None,
            "last_search_results": []
        }
        self.activity_log: List[Dict[str, Any]] = []

    def add_message(self, role: str, content: str) -> None:
        """Add user or assistant message to history."""
        self.messages.append({"role": role, "content": content})
        if len(self.messages) > self.max_history:
            self.messages.pop(0)

    def get_history(self) -> List[Dict[str, str]]:
        return list(self.messages)

    def set_entity(self, key: str, value: Any) -> None:
        """Store a recent entity for pronoun/reference resolution."""
        self.recent_entities[key] = value

    def get_entity(self, key: str) -> Any:
        return self.recent_entities.get(key)

    def log_activity(self, tool_name: str, action: str, success: bool, details: Any = None) -> None:
        """Record an action in the agent activity history and update HUD."""
        import datetime
        now_str = datetime.datetime.now().strftime("%H:%M:%S")
        entry = {
            "time": now_str,
            "tool": tool_name,
            "action": action,
            "success": success,
            "details": details
        }
        self.activity_log.append(entry)
        if len(self.activity_log) > 50:
            self.activity_log.pop(0)

        # Push to Eel HUD drawer if connected
        try:
            import eel
            if hasattr(eel, "logAgentActivity"):
                eel.logAgentActivity(now_str, tool_name.replace("_", " ").title(), str(action)[:80], success)
        except Exception:
            pass

    def resolve_reference(self, text: str) -> str:
        """
        Resolves pronouns like 'it', 'that', 'him', 'her', or 'the first one'
        based on the active context.
        """
        resolved = text
        lower = text.lower()

        # Resolve "him" / "her" / "that contact"
        if ("him" in lower or "her" in lower or "that contact" in lower) and self.recent_entities.get("last_contact"):
            contact = self.recent_entities["last_contact"]
            contact_name = contact.get("name") if isinstance(contact, dict) else str(contact)
            resolved = re.sub(r'\b(him|her|that contact)\b', contact_name, resolved, flags=re.IGNORECASE)

        # Resolve "it" / "that note" when a note was recently active
        if ("it" in lower or "that note" in lower or "this note" in lower) and self.recent_entities.get("last_note"):
            note = self.recent_entities["last_note"]
            note_title = note.get("title") if isinstance(note, dict) else str(note)
            resolved = re.sub(r'\b(that note|this note)\b', f"note '{note_title}'", resolved, flags=re.IGNORECASE)

        # Resolve "it" / "that file" when a file was recently active
        elif ("it" in lower or "that file" in lower or "this file" in lower) and self.recent_entities.get("last_file"):
            file_path = self.recent_entities["last_file"]
            resolved = re.sub(r'\b(that file|this file)\b', f"file '{file_path}'", resolved, flags=re.IGNORECASE)

        # Resolve "the first one" / "the second one" if search results exist
        results = self.recent_entities.get("last_search_results") or []
        if results:
            if "first result" in lower or "the first one" in lower:
                resolved = re.sub(r'\b(the first one|first result)\b', str(results[0]), resolved, flags=re.IGNORECASE)
            elif ("second result" in lower or "the second one" in lower) and len(results) > 1:
                resolved = re.sub(r'\b(the second one|second result)\b', str(results[1]), resolved, flags=re.IGNORECASE)

        return resolved


# Global singleton context manager
context_manager = ContextManager()
