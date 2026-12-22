# J.A.R.V.I.S. — Agentic AI Voice & Desktop Assistant for macOS

A macOS-native personal AI desktop assistant inspired by J.A.R.V.I.S., featuring an interactive web HUD, dual-path voice/text command orchestration, Groq LLM function calling, persistent SQLite memory, and 44 built-in system and productivity tools.

---

## Key Features

### Dual-Path Orchestration (`engine/agent/orchestrator.py`)
- **Fast Path**: Zero-LLM deterministic execution for instant commands—volume control (`set volume`, `mute`, `unmute`, `volume up/down`), screen lock/sleep, time & date, battery status, screenshots, single-app launches, and direct YouTube playback.
- **Automation Routines (`engine/agent/automation.py`)**: Multi-step trigger workflows including `morning_briefing` (date, time, weather, recent inbox summary) and `end_of_day` (volume wrap-up).
- **Agent Path (`engine/agent/planner.py`)**: Multi-step Groq LLM planner (up to 5 reasoning/tool steps per goal) with automatic context & pronoun resolution (`"him"`, `"that note"`, `"the first one"`), permission checks, and post-execution validation.

### 44 Built-In Tools (`engine/tools/` & `engine/agent/memory.py`)
| Category | Capabilities | Source |
| --- | --- | --- |
| **macOS System & Windows (15)** | System volume (`0–100%`, mute/unmute, step up/down), display sleep/lock, active/running app inspection, app focus/quit, Desktop screenshots (`screencapture`), battery status (`pmset`), clipboard read/write (`pbpaste`/`pbcopy`) | `engine/tools/macos.py` |
| **Apps, Media, Weather & Contacts (8)** | Open macOS apps & saved URLs, play YouTube via `pywhatkit`, current weather (OpenWeatherMap + IP city fallback), time/date, SQLite contact search, WhatsApp Web messaging | `engine/tools/existing_tools.py` |
| **File Management (6)** | Spotlight file search (`mdfind` with home-directory fallback), read, create, move/rename, delete, and open files | `engine/tools/files.py` |
| **Apple Notes (5)** | Create, open, search, read, and append to notes via AppleScript | `engine/tools/notes.py` |
| **Apple Mail (3)** | List recent inbox messages, read emails by index or subject, and compose outgoing drafts | `engine/tools/email.py` |
| **Phone & iMessage (2)** | Initiate FaceTime/iPhone Continuity calls (`tel://`) and send messages via macOS `Messages.app` | `engine/tools/communication.py` |
| **Web Search & Reading (2)** | Search the web (DuckDuckGo Lite) and extract clean text from web pages | `engine/tools/browser.py` |
| **Persistent Memory (3)** | Remember, recall, and list user preferences/facts in SQLite (`user_memories`) | `engine/agent/memory.py` |

### Security, Validation & Interactive HUD
- **Security Modes (`engine/agent/permissions.py`)**: Configurable via `SECURITY_MODE` (`SAFE`, `CONFIRMATION` default, `TRUSTED`) to gate `MODIFY`, `EXTERNAL_ACTION` (WhatsApp, phone calls, iMessage), and `HIGH_IMPACT` (`delete_file`) tools.
- **Post-Execution Verification (`engine/agent/validator.py`)**: Confirms launched apps are running (`pgrep`) and created files exist on disk.
- **Web HUD (`www/`)**: Served locally via Eel on `http://localhost:8000` with a particle sphere canvas, SiriWave audio animation, `⌘ + J` / `Ctrl + J` voice trigger, and an offcanvas drawer with **Chats** and live **Agent Activity** tool logs.

---

## Prerequisites

- **macOS** (uses `pyttsx3` `nsss` TTS, `osascript` for System Events/Notes/Mail/Messages, `pmset`, `screencapture`, `mdfind`, and `pbcopy`/`pbpaste`)
- **Python 3.12+**
- **Google Chrome** (used by Eel as the UI window)
- **PortAudio** (required by `pyaudio` on macOS):
  ```bash
  brew install portaudio
  ```
- **macOS Privacy Permissions**: Grant your terminal/Python runtime access to **Microphone**, **Accessibility** (for hotkeys and WhatsApp Enter automation), and **Automation** (System Events, Notes, Mail, Messages) when prompted.

---

## Installation

1. **Clone the repository:**
   ```bash
   git clone https://github.com/Bharathreddy-1010/J.A.R.V.I.S-voice-assistant.git
   cd J.A.R.V.I.S-voice-assistant
   ```

2. **Create and activate a virtual environment:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

---

## Configuration

1. **Create your `.env` file from `.env.example`:**
   ```bash
   cp .env.example .env
   ```

2. **Update `.env` with your configuration:**
   ```env
   # Assistant Configuration
   ASSISTANT_NAME=JARVIS
   PICOVOICE_ACCESS_KEY=

   # LLM Configuration
   LLM_PROVIDER=groq
   GROQ_API_KEY=your_groq_api_key_here
   GROQ_MODEL=qwen/qwen3.8-27b

   # API Integrations
   OPENWEATHER_API_KEY=your_openweather_api_key_here
   GEMINI_API_KEY=your_gemini_api_key_here

   # Security Mode: SAFE | CONFIRMATION | TRUSTED
   SECURITY_MODE=CONFIRMATION
   ```

   - `GROQ_API_KEY`: Required for the LLM agent planner (`engine/agent/llm_provider.py`).
   - `OPENWEATHER_API_KEY`: Required for the `get_weather` tool.
   - `PICOVOICE_ACCESS_KEY`: Optional. If omitted or invalid, hotword detection automatically falls back to Google Speech Recognition listening for `"jarvis"` or `"alexa"`.
   - `SECURITY_MODE`: Defaults to `CONFIRMATION` (prompts before external actions and high-impact operations).

3. **Local SQLite Database (`jarvis.db`):**
   - `user_memories` is created automatically on startup by `MemoryManager`.
   - `sys_commands`, `web_commands`, and `contacts_1` tables can be initialized/populated locally (see `engine/db.py`). Keep `jarvis.db` and any personal contact CSVs local and untracked.

---

## Usage

Start the full assistant (Eel Chrome HUD + background hotword listener):
```bash
python run.py
```

Once launched:
- Click the **Mic** button or press **`⌘ + J`** (`Cmd + J` on macOS / `Ctrl + J`) to trigger voice input.
- Or type commands directly in the bottom prompt bar and press **Enter** / **Send**.
- Click the **Chat** button to open the drawer for conversation history and live **Agent Activity** tool logs.

> Note: `main.py` defines `start()` for the UI process and is invoked by `run.py`. To launch only the UI without the background hotword listener, run:
> ```bash
> python -c "from main import start; start()"
> ```

---

## Running Tests

Run the core unit tests (no live Mail/Notes calls):
```bash
PYTHONPATH=. python tests/test_phase2_core.py
```

Run the full integration test suite (interacts with live macOS Notes, Apple Mail, local filesystem, and web search):
```bash
PYTHONPATH=. python tests/test_full_agent.py
```

---

## Project Structure

```text
├── main.py                     # Eel UI server & exposed frontend hooks
├── run.py                      # Multiprocessing entry point (UI + hotword listener)
├── requirements.txt            # Python dependencies
├── .env.example                # Environment variable template
├── engine/
│   ├── config.py               # Environment config loader
│   ├── command.py              # Speech synthesis, voice capture, command dispatch
│   ├── features.py             # Hotword detection, sound playback, legacy helpers
│   ├── db.py                   # SQLite setup/import helper script
│   ├── cleanup.py              # SQLite cleanup helper script
│   ├── helper.py               # String parsing helpers
│   ├── agent/
│   │   ├── orchestrator.py     # Fast Path / Routine / Agent Path router
│   │   ├── planner.py          # Iterative LLM tool-calling planner
│   │   ├── llm_provider.py     # Groq LLM provider & system prompt
│   │   ├── context.py          # Conversation history, entity tracking, HUD logging
│   │   ├── memory.py           # SQLite long-term preference memory & tools
│   │   ├── permissions.py      # SAFE / CONFIRMATION / TRUSTED security gates
│   │   ├── validator.py        # Post-execution process/file verification
│   │   └── automation.py       # Built-in routine engine (morning/end-of-day)
│   └── tools/
│       ├── base.py             # Tool, ToolCategory, ToolResult, PermissionLevel
│       ├── registry.py         # Global tool registry & schema generator
│       ├── macos.py            # Native macOS system & window tools
│       ├── existing_tools.py   # Apps, YouTube, weather, time/date, contacts, WhatsApp
│       ├── files.py            # Spotlight & filesystem tools
│       ├── notes.py            # Apple Notes AppleScript tools
│       ├── email.py            # Apple Mail AppleScript tools
│       ├── communication.py    # FaceTime Continuity calls & iMessage tools
│       └── browser.py          # Web search & page text extraction
├── www/
│   ├── index.html              # HUD layout & Chats / Agent Activity drawer
│   ├── main.js                 # UI interactions & Cmd/Ctrl+J shortcut
│   ├── controller.js           # Eel Python-to-JS callbacks
│   ├── script.js               # Particle sphere canvas animation
│   ├── style.css               # HUD styling
│   └── assets/                 # Frontend audio & static assets
└── tests/
    ├── test_phase2_core.py     # Core unit tests
    └── test_full_agent.py      # End-to-end tool & agent integration tests
```
