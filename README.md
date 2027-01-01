# ChadleyRevival

An interactive **Final Fantasy lore assistant** powered by the Google Gemini Interactions API (`google-genai`), themed after **Chadley**—the polite, analytical research cyborg from *Final Fantasy VII*.

Ask Chadley about characters, worlds, timelines, and lore across the entire Final Fantasy franchise (*FFI–FFXVI*, *FFVII Compilation*, *Remake/Rebirth*, and spin-offs), either in a multi-turn interactive session or as a one-shot CLI query.

## Features

- **Franchise-Wide Lore Scholar:** Explains Final Fantasy world-building, characters, themes, and original vs. *Remake/Rebirth* continuity nuances.
- **Full Mainline Archive (`FF1`–`FF16`):** Indexed metadata for all 16 mainline Final Fantasy titles in numerical order, viewable anytime with `/games`.
- **Multi-Turn Conversation Memory:** Chains turns with Gemini's Interactions API (`previous_interaction_id`) so you can ask natural follow-up questions.
- **Google Search Grounding & Citations:** Optional live web search (`/web`) to verify stats, mechanics, and recent releases, appending source links beneath replies. *(Note: Google Search grounding requires a Paid Tier Gemini API project.)*
- **Automatic Local Tool Calling:** Chadley can automatically invoke local Python tools when needed:
  - `lookup_ff_game_lore` — Quick archive lookup for all 16 mainline titles (`FF1`–`FF16`).
  - `search_local_notes` — Searches optional `.txt`, `.md`, and `.json` files in a local `lore_notes/` folder for custom guides or personal notes.
  - `record_lore_topic` — Logs researched Final Fantasy lore topics during your session.
  - `get_session_stats` — Reports how many questions you've asked, active modes, and which lore topics you've explored.
  - `calculate` — Performs basic arithmetic (`add`, `subtract`, `multiply`, `divide`).
- **Spoiler-Free Mode:** Toggle `/spoilers` on or off to avoid major late-game plot twists.
- **Automatic Model Failover:** Uses `gemini-helium` by default and automatically falls back to `gemini-4-hydrogen` or `gemini-3.5-flash-lite` if the primary model returns a transient error.
- **IDE & Terminal Friendly:** Clean flushed output and resilient stdin handling for PyCharm's Run Console, PowerShell, and standard terminals.

## Prerequisites

- Python 3.10+
- A [Google Gemini API key](https://aistudio.google.com/apikey)

## Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/CarlOsei06/ChadleyRevival.git
   cd ChadleyRevival
   ```

2. **Create and activate a virtual environment:**

   *Windows (PowerShell):*
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   *macOS / Linux:*
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure your API key:**
   Create a `.env` file in the project root (ignored by Git):
   ```env
   GEMINI_API_KEY=your_api_key_here
   ```

## Usage

### Interactive Mode
Run the script with no arguments to start an interactive session:
```bash
python main.py
```
Chadley will ask for your name (defaulting to `Cloud`) and open a multi-turn Final Fantasy lore Q&A loop. Type any question directly, or use `/games` and `/help` to explore commands.

### One-Shot CLI Mode
Pass a question directly as a command-line argument to get a single lore response:
```bash
python main.py "Who is Cloud?"
python main.py "Tell me about Y'shtola in FFXIV"
```

### Interactive Commands

| Command | Description |
| --- | --- |
| `/games` | List all 16 mainline Final Fantasy titles in order (`FF1`–`FF16`) |
| `/lore <topic>` | Request a structured Final Fantasy lore briefing |
| `/deep <topic>` | Request an in-depth analysis with themes and continuity details |
| `/web` | Toggle live Google Search grounding on/off |
| `/spoilers` | Toggle Spoiler-Free mode on/off |
| `/stats` | Display questions asked, active modes, and lore topics researched this session |
| `/reset` | Clear conversation context and start a fresh thread |
| `/help` | Show available commands |
| `quit` / `exit` | End the session |

### Example Questions to Try
- *"What is the difference between Jenova, Sephiroth, and the Cetra?"*
- *"Explain Sin and Dream Zanarkand in Final Fantasy X."*
- *"/deep The Sundering in Final Fantasy XIV"*
- *"If I deal 4250 damage 6 times, how much total damage is that?"*

## Project Structure

The application is split into focused modules:

```text
ChadleyRevival/
├── main.py            # CLI entrypoint, console I/O helpers, and interactive chat loop
├── client.py          # Gemini Interactions API client, model failover, tool loop, and citations
├── config.py          # Model settings, timeouts, session memory, and Chadley's system prompt
├── lore_data.py       # Indexed Final Fantasy lore archive (FF1–FF16) and title aliases
├── tools.py           # Local Python tools (math, stats, lore lookup, local notes search) & schemas
├── requirements.txt   # Python dependencies
├── .gitignore         # Excludes .env, virtualenvs, IDE files, and Python caches
└── README.md          # Project documentation
```
