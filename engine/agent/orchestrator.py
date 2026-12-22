import re
from typing import Callable, Optional
from engine.tools.registry import tool_registry
from engine.tools.existing_tools import register_existing_tools
from engine.tools.macos import register_macos_tools
from engine.tools.files import register_file_tools
from engine.tools.notes import register_notes_tools
from engine.tools.email import register_email_tools
from engine.tools.communication import register_communication_tools
from engine.tools.browser import register_browser_tools
from engine.agent.memory import register_memory_tools
from engine.agent.planner import agent_planner


# Initialize all core tool modules into registry
register_existing_tools()
register_macos_tools()
register_file_tools()
register_notes_tools()
register_email_tools()
register_communication_tools()
register_browser_tools()
register_memory_tools()


class Orchestrator:
    """Dispatches user input through Fast Path (instant deterministic) or Agent Path (LLM planner)."""

    def process_fast_path(self, query: str) -> Optional[str]:
        q = query.strip().lower()

        # Volume control
        vol_match = re.search(r'\b(set volume to|set volume|volume to|volume)\s+(\d{1,3})\b', q)
        if vol_match:
            vol = int(vol_match.group(2))
            res = tool_registry.execute("set_volume", volume=vol)
            return res.message

        if q in ["mute", "mute volume", "mute audio", "silence"]:
            return tool_registry.execute("mute_volume").message

        if q in ["unmute", "unmute volume", "unmute audio"]:
            return tool_registry.execute("unmute_volume").message

        if any(w in q for w in ["increase volume", "volume up", "louder"]):
            return tool_registry.execute("increase_volume").message

        if any(w in q for w in ["decrease volume", "volume down", "lower volume", "reduce volume", "softer"]):
            return tool_registry.execute("decrease_volume").message

        # Greetings & Intro Fast Path
        if q in ["hi", "hello", "hey", "hey jarvis", "hi jarvis", "hello jarvis"]:
            return "Hello sir! How can I assist you today?"

        if any(w in q for w in ["give me a intro", "give me an intro", "give me intro", "who are you", "introduce yourself"]):
            return "Hello, I am Jarvis, your personal AI desktop assistant created by Bharath Kumar Reddy. I can control your Mac, manage your notes, emails, files, and automate your tasks."

        # Creator / Boss Fast Path
        if any(w in q for w in ["who is the boss for you", "who is your boss", "who is your master", "who controls you", "who's your boss"]):
            return "Bharath Kumar Reddy is my creator and my boss."

        if any(w in q for w in ["who created you", "who made you", "who built you"]):
            return "I was created by Bharath Kumar Reddy."

        # Screen Lock / Sleep
        if any(w in q for w in ["lock mac", "lock screen", "lock the mac", "lock the screen"]):
            return tool_registry.execute("lock_mac").message

        if any(w in q for w in ["sleep mac", "put mac to sleep", "sleep system"]):
            return tool_registry.execute("sleep_mac").message

        # Time & Date
        if q in ["time", "what time is it", "current time", "tell me the time", "what's the time"]:
            return tool_registry.execute("get_time").message

        if q in ["date", "what is the date", "today's date", "what's today's date"]:
            return tool_registry.execute("get_date").message

        # Screenshot
        if any(w in q for w in ["take screenshot", "capture screen", "screenshot"]):
            return tool_registry.execute("take_screenshot").message

        # Battery
        if any(w in q for w in ["battery", "battery status", "battery percentage"]):
            return tool_registry.execute("get_battery_status").message

        # Single app launch fast path
        open_match = re.match(r'^open\s+([a-zA-Z0-9\s]+)$', q)
        if open_match:
            target = open_match.group(1).strip()
            # If not complex multi-step instructions
            if not any(k in target for k in ["and", "with", "then", "search", "write", "find", "message"]):
                res = tool_registry.execute("open_application", app_name=target)
                if res.success:
                    return res.message

        # YouTube direct play
        yt_match = re.search(r'play\s+(.+?)\s+on\s+youtube', q)
        if yt_match:
            term = yt_match.group(1).strip()
            return tool_registry.execute("play_youtube", search_term=term).message

        return None

    def execute(self, query: str, status_callback: Optional[Callable[[str], None]] = None) -> str:
        """Process user command via Fast Path or Agent Path."""
        query = query.strip()
        if not query:
            return "How can I help you, sir?"

        # 1. Fast Path Check
        fast_result = self.process_fast_path(query)
        if fast_result is not None:
            if status_callback:
                status_callback("Done.")
            return fast_result

        # 2. Automation Routine Check
        from engine.agent.automation import automation_engine
        routine = automation_engine.match_routine(query)
        if routine:
            return automation_engine.execute_routine(routine["name"], status_callback=status_callback)

        # 3. Agent Path: LLM Tool Planner
        return agent_planner.execute_goal(query, status_callback=status_callback)


orchestrator = Orchestrator()
