from typing import Any, Callable, Dict, List, Optional
from engine.tools.registry import tool_registry


class AutomationEngine:
    """Manages scheduled routines, trigger workflows, and multi-step agent actions."""

    def __init__(self):
        self.routines: Dict[str, Dict[str, Any]] = {}
        self._register_default_routines()

    def _register_default_routines(self):
        self.routines["morning_briefing"] = {
            "name": "morning_briefing",
            "description": "Gives date, time, weather, and summarizes recent emails.",
            "triggers": ["morning routine", "morning briefing", "good morning", "start my day"],
            "steps": ["get_date", "get_time", "get_weather", "list_recent_emails"]
        }

        self.routines["end_of_day"] = {
            "name": "end_of_day",
            "description": "Wraps up the workday: reduces volume to 20%, closes common work apps.",
            "triggers": ["end of day", "wrap up", "done for today", "good night"],
            "steps": ["set_volume(20)"]
        }

    def match_routine(self, query: str) -> Optional[Dict[str, Any]]:
        q = query.lower().strip()
        for routine in self.routines.values():
            if any(t in q for t in routine["triggers"]):
                return routine
        return None

    def execute_routine(self, routine_name: str, status_callback: Optional[Callable[[str], None]] = None) -> str:
        routine = self.routines.get(routine_name)
        if not routine:
            return f"Routine '{routine_name}' not found."

        if status_callback:
            status_callback(f"Starting {routine['name'].replace('_', ' ')}...")

        outputs = []
        if routine_name == "morning_briefing":
            date_res = tool_registry.execute("get_date")
            time_res = tool_registry.execute("get_time")
            weather_res = tool_registry.execute("get_weather")
            email_res = tool_registry.execute("list_recent_emails", limit=3)

            outputs.append(f"Good morning, sir. {date_res.message}. {time_res.message}.")
            if weather_res.success:
                outputs.append(weather_res.message)
            if email_res.success:
                outputs.append(f"Here is a quick overview of your latest inbox messages:\n{email_res.message}")

            return "\n\n".join(outputs)

        elif routine_name == "end_of_day":
            tool_registry.execute("set_volume", volume=20)
            return "Workday concluded, sir. Volume set to 20%. Have a restful evening."

        return "Routine executed."


automation_engine = AutomationEngine()
