import datetime
import os
import sqlite3
import webbrowser
import requests
import pywhatkit as kit

from engine.config import OPENWEATHER_API_KEY, ASSISTANT_NAME
from engine.tools.base import Tool, ToolCategory, ToolResult, PermissionLevel
from engine.tools.registry import tool_registry
from engine.helper import remove_words


class OpenApplicationTool(Tool):
    def __init__(self):
        super().__init__(
            name="open_application",
            description="Opens a desktop application on macOS by name (e.g. Safari, Calculator, Notes, Chrome, Terminal, VS Code).",
            parameters={
                "type": "object",
                "properties": {
                    "app_name": {
                        "type": "string",
                        "description": "Name of the application to open."
                    }
                },
                "required": ["app_name"]
            },
            category=ToolCategory.APPLICATION,
            permission_level=PermissionLevel.MODIFY
        )

    def execute(self, app_name: str, **kwargs) -> ToolResult:
        app_name = app_name.strip()
        try:
            # Check SQLite sys_commands first
            con = sqlite3.connect("jarvis.db")
            cur = con.cursor()
            cur.execute("SELECT path FROM sys_commands WHERE LOWER(name) = LOWER(?)", (app_name,))
            res = cur.fetchone()
            con.close()

            if res:
                path = res[0]
                os.system(f"open '{path}'")
                return ToolResult(True, self.name, data={"app_name": app_name, "path": path}, message=f"Opened {app_name}")

            # Fallback to macOS open -a
            ret = os.system(f"open -a '{app_name}'")
            if ret == 0:
                return ToolResult(True, self.name, data={"app_name": app_name}, message=f"Opened {app_name}")

            # Check web_commands or open in browser (e.g. Canva, Figma, ChatGPT)
            con = sqlite3.connect("jarvis.db")
            cur = con.cursor()
            cur.execute("SELECT url FROM web_commands WHERE LOWER(name) = LOWER(?)", (app_name,))
            web_res = cur.fetchone()
            con.close()

            url = web_res[0] if web_res else f"https://www.{app_name}.com"
            webbrowser.open(url)
            return ToolResult(True, self.name, data={"url": url}, message=f"Opened {app_name} in your browser.")
        except Exception as e:
            return ToolResult(False, self.name, error=str(e))


class OpenWebsiteTool(Tool):
    def __init__(self):
        super().__init__(
            name="open_website",
            description="Opens a website URL or known website by name in the default browser.",
            parameters={
                "type": "object",
                "properties": {
                    "url_or_name": {
                        "type": "string",
                        "description": "Website URL (e.g. 'https://github.com') or website name (e.g. 'youtube', 'google')."
                    }
                },
                "required": ["url_or_name"]
            },
            category=ToolCategory.APPLICATION,
            permission_level=PermissionLevel.MODIFY
        )

    def execute(self, url_or_name: str, **kwargs) -> ToolResult:
        target = url_or_name.strip().lower()
        url = target
        try:
            # Check web_commands table
            con = sqlite3.connect("jarvis.db")
            cur = con.cursor()
            cur.execute("SELECT url FROM web_commands WHERE LOWER(name) = LOWER(?)", (target,))
            res = cur.fetchone()
            con.close()

            if res:
                url = res[0]
            elif not target.startswith("http://") and not target.startswith("https://"):
                url = f"https://www.{target}.com" if "." not in target else f"https://{target}"

            webbrowser.open(url)
            return ToolResult(True, self.name, data={"url": url}, message=f"Opened {url}")
        except Exception as e:
            return ToolResult(False, self.name, error=str(e))


class PlayYouTubeTool(Tool):
    def __init__(self):
        super().__init__(
            name="play_youtube",
            description="Searches for and automatically plays a song or video on YouTube.",
            parameters={
                "type": "object",
                "properties": {
                    "search_term": {
                        "type": "string",
                        "description": "Song, artist, or video title to play on YouTube."
                    }
                },
                "required": ["search_term"]
            },
            category=ToolCategory.APPLICATION,
            permission_level=PermissionLevel.MODIFY
        )

    def execute(self, search_term: str, **kwargs) -> ToolResult:
        try:
            kit.playonyt(search_term)
            return ToolResult(True, self.name, data={"search_term": search_term}, message=f"Playing {search_term} on YouTube")
        except Exception as e:
            return ToolResult(False, self.name, error=str(e))


class GetWeatherTool(Tool):
    def __init__(self):
        super().__init__(
            name="get_weather",
            description="Gets the current weather and temperature for a given city or the user's current location.",
            parameters={
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "City name (e.g. 'Bangalore', 'New York'). If empty or 'current', detects current city via IP."
                    }
                },
                "required": []
            },
            category=ToolCategory.SYSTEM,
            permission_level=PermissionLevel.READ
        )

    def execute(self, city: str = "", **kwargs) -> ToolResult:
        api_key = OPENWEATHER_API_KEY
        if not api_key:
            return ToolResult(False, self.name, error="OpenWeatherMap API key not configured in .env")

        try:
            target_city = city.strip()
            if not target_city or target_city.lower() in ["current", "now", "here", "my location"]:
                loc_res = requests.get("http://ip-api.com/json/", timeout=5).json()
                target_city = loc_res.get("city", "Bangalore")

            url = f"http://api.openweathermap.org/data/2.5/weather?q={target_city}&appid={api_key}&units=metric"
            res = requests.get(url, timeout=5).json()

            if res.get("cod") == 200:
                temp = res["main"]["temp"]
                desc = res["weather"][0]["description"]
                humidity = res["main"].get("humidity", 0)
                msg = f"The temperature in {target_city} is {temp}°C with {desc} (humidity: {humidity}%)."
                return ToolResult(
                    True,
                    self.name,
                    data={"city": target_city, "temperature": temp, "description": desc, "humidity": humidity},
                    message=msg
                )
            else:
                return ToolResult(False, self.name, error=f"Could not fetch weather for '{target_city}': {res.get('message', 'Unknown error')}")
        except Exception as e:
            return ToolResult(False, self.name, error=str(e))


class GetTimeTool(Tool):
    def __init__(self):
        super().__init__(
            name="get_time",
            description="Returns the current local time.",
            parameters={"type": "object", "properties": {}},
            category=ToolCategory.SYSTEM,
            permission_level=PermissionLevel.READ
        )

    def execute(self, **kwargs) -> ToolResult:
        now = datetime.datetime.now()
        current_time = now.strftime("%I:%M %p")
        return ToolResult(True, self.name, data={"time": current_time}, message=f"The current time is {current_time}")


class GetDateTool(Tool):
    def __init__(self):
        super().__init__(
            name="get_date",
            description="Returns the current local date and day of the week.",
            parameters={"type": "object", "properties": {}},
            category=ToolCategory.SYSTEM,
            permission_level=PermissionLevel.READ
        )

    def execute(self, **kwargs) -> ToolResult:
        now = datetime.datetime.now()
        current_date = now.strftime("%A, %B %d, %Y")
        return ToolResult(True, self.name, data={"date": current_date}, message=f"Today is {current_date}")


class SearchContactTool(Tool):
    def __init__(self):
        super().__init__(
            name="search_contact",
            description="Searches for a contact's phone number in the SQLite contacts database.",
            parameters={
                "type": "object",
                "properties": {
                    "name_query": {
                        "type": "string",
                        "description": "Name or part of the name of the contact to search."
                    }
                },
                "required": ["name_query"]
            },
            category=ToolCategory.COMMUNICATION,
            permission_level=PermissionLevel.READ
        )

    def execute(self, name_query: str, **kwargs) -> ToolResult:
        query = name_query.strip().lower()
        words_to_remove = [ASSISTANT_NAME.lower(), 'make', 'a', 'to', 'phone', 'call', 'send', 'message', 'whatsapp', 'video']
        cleaned_query = remove_words(query, words_to_remove).strip().lower()
        if not cleaned_query:
            cleaned_query = query

        try:
            con = sqlite3.connect("jarvis.db")
            cur = con.cursor()
            # Exact match
            cur.execute("SELECT name, mobile_no FROM contacts_1 WHERE LOWER(name) = ?", (cleaned_query,))
            results = cur.fetchall()

            # Startswith match
            if not results:
                cur.execute("SELECT name, mobile_no FROM contacts_1 WHERE LOWER(name) LIKE ?", (cleaned_query + '%',))
                results = cur.fetchall()

            # Anywhere match
            if not results:
                cur.execute("SELECT name, mobile_no FROM contacts_1 WHERE LOWER(name) LIKE ?", ('%' + cleaned_query + '%',))
                results = cur.fetchall()

            con.close()

            if not results:
                return ToolResult(False, self.name, error=f"No contact found matching '{name_query}'")

            matches = []
            for name, mobile in results:
                m_str = str(mobile).strip()
                if not m_str.startswith("+"):
                    m_str = "+91" + m_str
                matches.append({"name": name, "phone": m_str})

            return ToolResult(
                True,
                self.name,
                data={"matches": matches, "primary": matches[0]},
                message=f"Found contact {matches[0]['name']}: {matches[0]['phone']}"
            )
        except Exception as e:
            return ToolResult(False, self.name, error=str(e))


class SendWhatsAppTool(Tool):
    def __init__(self):
        super().__init__(
            name="send_whatsapp_message",
            description="Sends a WhatsApp message to a phone number or contact via WhatsApp Web.",
            parameters={
                "type": "object",
                "properties": {
                    "phone_number": {
                        "type": "string",
                        "description": "Phone number with country code (e.g. '+919876543210')."
                    },
                    "message": {
                        "type": "string",
                        "description": "Message content to send."
                    }
                },
                "required": ["phone_number", "message"]
            },
            category=ToolCategory.COMMUNICATION,
            permission_level=PermissionLevel.EXTERNAL_ACTION,
            confirmation_required=True
        )

    def execute(self, phone_number: str, message: str, **kwargs) -> ToolResult:
        import time
        import pyautogui
        import urllib.parse
        try:
            encoded_msg = urllib.parse.quote(message)
            url = f"https://web.whatsapp.com/send?phone={phone_number}&text={encoded_msg}"
            webbrowser.open(url)
            time.sleep(10)
            pyautogui.press("enter")
            time.sleep(2)
            return ToolResult(
                True,
                self.name,
                data={"phone_number": phone_number, "message": message},
                message=f"Sent WhatsApp message to {phone_number}"
            )
        except Exception as e:
            return ToolResult(False, self.name, error=str(e))


def register_existing_tools():
    """Register all existing converted tools into the global registry."""
    tool_registry.register(OpenApplicationTool())
    tool_registry.register(OpenWebsiteTool())
    tool_registry.register(PlayYouTubeTool())
    tool_registry.register(GetWeatherTool())
    tool_registry.register(GetTimeTool())
    tool_registry.register(GetDateTool())
    tool_registry.register(SearchContactTool())
    tool_registry.register(SendWhatsAppTool())
