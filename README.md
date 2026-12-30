# ChadleyRevival

An interactive **Final Fantasy lore assistant** powered by the Google Gemini Interactions API (`google-genai`), themed after **Chadley**—the polite, analytical research cyborg from *Final Fantasy VII*.

Ask Chadley about characters, worlds, timelines, and lore across the entire Final Fantasy franchise (*FFI–FFXVI*, *FFVII Compilation*, *Remake/Rebirth*, and *Final Fantasy Tactics*), either in a multi-turn interactive session or as a one-shot CLI query.

## Features

- **Franchise-Wide Lore Scholar:** Explains Final Fantasy world-building, characters, themes, and original vs. *Remake/Rebirth* continuity nuances.
- **Multi-Turn Conversation Memory:** Chains turns with Gemini's Interactions API (`previous_interaction_id`) so you can ask natural follow-up questions.
- **Automatic Local Tool Calling:** Chadley can automatically invoke local Python tools when needed:
  - `lookup_ff_game_lore` — Quick archive lookup for mainline titles (`FF1`, `FF4`, `FF6`, `FF7`, `FF8`, `FF9`, `FF10`, `FF12`, `FF14`, `FF15`, `FF16`, `FFT`).
  - `record_lore_topic` — Logs researched Final Fantasy lore topics during your session.
  - `get_session_stats` — Reports how many questions you've asked and which lore topics you've explored.
  - `calculate` — Performs basic arithmetic (`add`, `subtract`, `multiply`, `divide`).
- **Spoiler-Free Mode:** Toggle `/spoilers` on or off to avoid major late-game plot twists.
- **Automatic Model Failover:** Uses `gemini-helium` by default and automatically falls back to `gemini-4-hydrogen` or `gemini-3.5-flash-lite` if the primary model returns a temporary `503`/overload error.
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
python chadley.py
```
Chadley will ask for your name (defaulting to `Cloud`), offer an immediate Final Fantasy lore briefing (press Enter for an introductory *FFVII* Lifestream/Cetra/Shinra briefing, or type your own topic), and then open a multi-turn Q&A loop.

### One-Shot CLI Mode
Pass a question directly as a command-line argument to get a single lore response:
```bash
python chadley.py "Who is Cloud?"
python chadley.py "Explain the Lifestream and Jenova in Final Fantasy VII"
```

### Interactive Commands

| Command | Description |
| --- | --- |
| `/lore <topic>` | Request a structured Final Fantasy lore briefing |
| `/deep <topic>` | Request an in-depth analysis with themes and continuity details |
| `/spoilers` | Toggle Spoiler-Free mode on/off |
| `/stats` | Display questions asked and lore topics researched this session |
| `/reset` | Clear conversation context and start a fresh thread |
| `/help` | Show available commands |
| `quit` / `exit` | End the session |

### Example Questions to Try
- *"What is the difference between Jenova, Sephiroth, and the Cetra?"*
- *"Explain Sin and Dream Zanarkand in Final Fantasy X."*
- *"/deep The Sundering in Final Fantasy XIV"*
- *"Give me an overview of Final Fantasy Tactics."*
- *"If I deal 4250 damage 6 times, how much total damage is that?"*

## Project Structure

```text
ChadleyRevival/
├── chadley.py         # Main CLI application, tools, and Gemini Interactions API client
├── requirements.txt   # Python dependencies
├── .gitignore         # Excludes .env, virtualenvs, IDE files, and Python caches
└── README.md          # Project documentation
```
