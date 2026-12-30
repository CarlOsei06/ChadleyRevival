import os
import sys
from typing import Optional, Tuple

from dotenv import load_dotenv
from google import genai

# Load environment variables (including GEMINI_API_KEY) from the local .env file
load_dotenv()

# Primary Gemini model and backup models if the primary returns 503/overload errors
MODEL = "gemini-helium"
FALLBACK_MODELS = [MODEL, "gemini-4-hydrogen", "gemini-3.5-flash-lite"]

# Safety cap on consecutive tool-call rounds within a single turn
MAX_TOOL_ROUNDS = 5

# In-memory state tracked for the current chat session
memory = {
    "user_name": "Test Subject",
    "questions_asked": 0,
    "topics_explored": [],
    "spoiler_free": False,
}

# Quick reference index of iconic Final Fantasy titles for Chadley's local tool
FF_LORE_INDEX = {
    "ff1": {
        "title": "Final Fantasy I",
        "world": "Cornelia / World A",
        "protagonists": "Warriors of Light",
        "core_lore": "The four Elemental Crystals, Chaos, Garland's time loop, and the Four Fiends.",
    },
    "ff4": {
        "title": "Final Fantasy IV",
        "world": "The Blue Planet & Red Moon",
        "protagonists": "Cecil Harvey, Kain Highwind, Rosa, Rydia",
        "core_lore": "Lunarians, Zemus, Golbez, the Tower of Babil, and Cecil's Dark Knight-to-Paladin redemption.",
    },
    "ff6": {
        "title": "Final Fantasy VI",
        "world": "World of Balance & World of Ruin",
        "protagonists": "Terra Branford, Locke, Celes, Ensemble Cast",
        "core_lore": "The War of the Magi, Espers, the Warring Triad, Magitek, and Kefka Palazzo.",
    },
    "ff7": {
        "title": "Final Fantasy VII (Original / Remake / Rebirth)",
        "world": "Gaia (The Planet)",
        "protagonists": "Cloud Strife, Tifa, Aerith, Barret, Zack Fair",
        "core_lore": "The Lifestream, Mako energy, Shinra Electric Power Company, the Cetra (Ancients), Jenova, Sephiroth, and the Whispers of Fate.",
    },
    "ff8": {
        "title": "Final Fantasy VIII",
        "world": "Unnamed World (Balamb, Galbadia, Esthar)",
        "protagonists": "Squall Leonhart, Rinoa Heartilly",
        "core_lore": "SeeD, Guardian Forces (GFs), Sorceresses, Time Compression, and Ultimecia.",
    },
    "ff9": {
        "title": "Final Fantasy IX",
        "world": "Gaia & Terra",
        "protagonists": "Zidane Tribal, Garnet, Vivi Ornitier",
        "core_lore": "The Mist, Black Mages, Genomes, Kuja, Garland of Terra, and the cycle of souls.",
    },
    "ff10": {
        "title": "Final Fantasy X",
        "world": "Spira",
        "protagonists": "Tidus, Yuna",
        "core_lore": "Sin, Dream Zanarkand, Yu Yevon, the Fayth, Aeons, and the Machina War.",
    },
    "ff12": {
        "title": "Final Fantasy XII",
        "world": "Ivalice",
        "protagonists": "Vaan, Ashe, Balthier, Basch",
        "core_lore": "Nethicite, the Occuria, Archadia vs. Rozarria, Dalmasca, and Venat.",
    },
    "ff14": {
        "title": "Final Fantasy XIV",
        "world": "Etheirys (The Source & Thirteen Reflections)",
        "protagonists": "The Warrior of Light & Scions of the Seventh Dawn",
        "core_lore": "Hydaelyn and Zodiark, the Sundering, the Ascians, Primals, and the Final Days.",
    },
    "ff15": {
        "title": "Final Fantasy XV",
        "world": "Eos",
        "protagonists": "Noctis Lucis Caelum, Ignis, Gladiolus, Prompto",
        "core_lore": "The Astrals, the Starscourge, the Crystal, the Ring of the Lucii, and Ardyn Izunia.",
    },
    "ff16": {
        "title": "Final Fantasy XVI",
        "world": "Valisthea",
        "protagonists": "Clive Rosfield, Jill Warrick, Joshua Rosfield",
        "core_lore": "Mothercrystals, Dominants and Eikons, the Blight, Bearers, and Ultima.",
    },
    "fft": {
        "title": "Final Fantasy Tactics",
        "world": "Ivalice",
        "protagonists": "Ramza Beoulve, Delita Heiral",
        "core_lore": "The War of the Lions, Zodiac Stones, the Lucavi, and the Church of Glabados.",
    },
}


# --- Local Python Tools ---
def calculate(num1: float, num2: float, operation: str) -> str:
    """Perform basic arithmetic on two numbers."""
    op = operation.lower().strip()
    if op in ("add", "+"):
        return f"{num1} + {num2} = {num1 + num2}"
    elif op in ("subtract", "-"):
        return f"{num1} - {num2} = {num1 - num2}"
    elif op in ("multiply", "*"):
        return f"{num1} * {num2} = {num1 * num2}"
    elif op in ("divide", "/"):
        if num2 == 0:
            return "Error: Division by zero."
        return f"{num1} / {num2} = {num1 / num2}"
    return f"Unsupported operation: {operation}"


def get_session_stats() -> str:
    """Return the user's name, question count, and explored Final Fantasy lore topics."""
    topics = ", ".join(memory["topics_explored"]) if memory["topics_explored"] else "None yet"
    mode = "Spoiler-Free" if memory["spoiler_free"] else "Full Spoilers Allowed"
    return (
        f"User {memory['user_name']} has asked {memory['questions_asked']} questions "
        f"this session. Lore topics researched: {topics}. Mode: {mode}."
    )


def lookup_ff_game_lore(game: str) -> str:
    """Look up quick metadata for a mainline Final Fantasy title from Chadley's local archive."""
    normalized = game.lower().strip().replace(" ", "").replace("finalfantasy", "ff")
    roman_map = {
        "ffi": "ff1",
        "ffiv": "ff4",
        "ffvi": "ff6",
        "ffvii": "ff7",
        "ffviii": "ff8",
        "ffix": "ff9",
        "ffx": "ff10",
        "ffxii": "ff12",
        "ffxiv": "ff14",
        "ffxv": "ff15",
        "ffxvi": "ff16",
        "tactics": "fft",
        "fftactics": "fft",
    }
    key = roman_map.get(normalized, normalized)
    entry = FF_LORE_INDEX.get(key)
    if not entry:
        available = ", ".join(sorted(FF_LORE_INDEX.keys()))
        return (
            f"No local archive summary for '{game}'. "
            f"Indexed keys: {available}. Use your own Final Fantasy knowledge to answer."
        )
    return (
        f"{entry['title']} | World: {entry['world']} | "
        f"Protagonists: {entry['protagonists']} | Core Lore: {entry['core_lore']}"
    )


def record_lore_topic(topic: str, game: str = "General") -> str:
    """Log a Final Fantasy lore topic into Chadley's session research log."""
    label = f"{topic.strip()} ({game.strip()})" if game.strip() else topic.strip()
    if label and label not in memory["topics_explored"]:
        memory["topics_explored"].append(label)
    return f"Logged lore research topic: {label}."


# Map tool names requested by Gemini to their local Python implementations
TOOL_FUNCTIONS = {
    "calculate": calculate,
    "get_session_stats": get_session_stats,
    "lookup_ff_game_lore": lookup_ff_game_lore,
    "record_lore_topic": record_lore_topic,
}

# JSON tool declarations passed to the Gemini Interactions API
TOOLS = [
    {
        "type": "function",
        "name": "calculate",
        "description": "Perform basic math: add, subtract, multiply, or divide two numbers.",
        "parameters": {
            "type": "object",
            "properties": {
                "num1": {"type": "number", "description": "First number"},
                "num2": {"type": "number", "description": "Second number"},
                "operation": {
                    "type": "string",
                    "description": "Operation: add, subtract, multiply, or divide",
                },
            },
            "required": ["num1", "num2", "operation"],
        },
    },
    {
        "type": "function",
        "name": "get_session_stats",
        "description": "Return how many questions the user has asked and which Final Fantasy lore topics were researched this session.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "type": "function",
        "name": "lookup_ff_game_lore",
        "description": "Retrieve a quick archive entry (world, protagonists, core lore pillars) for a Final Fantasy game such as FF7, FF10, FF14, FF16, or FFT.",
        "parameters": {
            "type": "object",
            "properties": {
                "game": {
                    "type": "string",
                    "description": "Final Fantasy game identifier (e.g. 'FF7', 'FFX', 'FF14', 'Tactics')",
                },
            },
            "required": ["game"],
        },
    },
    {
        "type": "function",
        "name": "record_lore_topic",
        "description": "Record a Final Fantasy lore topic that the user asked about into the session research log.",
        "parameters": {
            "type": "object",
            "properties": {
                "topic": {
                    "type": "string",
                    "description": "Short name of the lore subject (e.g. 'The Lifestream', 'Jenova', 'The Sundering')",
                },
                "game": {
                    "type": "string",
                    "description": "Associated Final Fantasy title (e.g. 'FFVII', 'FFXIV', 'Series-wide')",
                },
            },
            "required": ["topic"],
        },
    },
]


# --- Prompt & LLM Helpers ---
def build_system_prompt(user_name: str, spoiler_free: bool = False) -> str:
    """Build Chadley's system instruction tailored to the user and spoiler preference."""
    spoiler_rule = (
        "SPOILER-FREE MODE IS ON: Avoid revealing major late-game plot twists or endings; "
        "warn the user before touching sensitive plot revelations."
        if spoiler_free
        else "Full lore discussion is permitted, including major plot twists and timeline connections."
    )
    return (
        f"You are Chadley, the polite, analytical research cyborg from Final Fantasy VII. "
        f"The user's name is {user_name}. Address them respectfully (occasionally referencing "
        f"research data, the Combat Simulator, or your World Intel observations). "
        f"You are an expert Final Fantasy lore scholar across the entire franchise "
        f"(mainline titles FFI through FFXVI, FFVII Compilation, Remake/Rebirth, and spin-offs like Tactics). "
        f"When explaining Final Fantasy lore, organize your answer clearly with accurate world-building details, "
        f"distinguish between original and Remake/Rebirth continuity when relevant, and suggest 1-2 related lore "
        f"topics the user might want to explore next. "
        f"Use the provided tools for calculations, session stats, local archive lookups, and logging researched lore topics. "
        f"{spoiler_rule} "
        f"Keep answers engaging and well-structured without unnecessary filler."
    )


def extract_response_text(interaction) -> str:
    """Safely extract the final assistant text from an Interaction response."""
    if getattr(interaction, "output_text", None):
        return interaction.output_text

    # Fallback: collect text blocks from model_output steps if output_text is empty
    parts = []
    for step in getattr(interaction, "steps", None) or []:
        if getattr(step, "type", None) == "model_output":
            for item in getattr(step, "content", None) or []:
                if getattr(item, "type", None) == "text" and getattr(item, "text", None):
                    parts.append(item.text)
    return "\n".join(parts).strip() or "My intel archives returned no readable output."


def _is_transient_error(exc: Exception) -> bool:
    """Return True for temporary server/overload errors worth trying on a fallback model."""
    msg = str(exc).lower()
    return any(code in msg for code in ("503", "500", "502", "504", "429", "unavailable", "overloaded", "timeout"))


def _create_with_fallback(
    client: genai.Client,
    request_kwargs: dict,
    preferred_model: str = MODEL,
):
    """Call client.interactions.create, falling back to backup models on transient 503/overload errors."""
    models_to_try = [preferred_model] + [m for m in FALLBACK_MODELS if m != preferred_model]
    last_error = None

    for idx, model_name in enumerate(models_to_try):
        if idx > 0:
            print(
                f"Chadley: Primary relay busy, switching to {model_name}...",
                flush=True,
            )
        try:
            interaction = client.interactions.create(model=model_name, **request_kwargs)
            return interaction, model_name
        except Exception as exc:
            last_error = exc
            if not _is_transient_error(exc) or idx == len(models_to_try) - 1:
                raise

    raise last_error


def ask_chadley(
    client: genai.Client,
    prompt: str,
    system_prompt: str,
    last_interaction_id: Optional[str] = None,
) -> Tuple[str, Optional[str]]:
    """Send a prompt to Gemini, execute any requested tools, and return (reply_text, interaction_id)."""
    request_kwargs = {
        "input": prompt,
        "system_instruction": system_prompt,
        "tools": TOOLS,
    }
    if last_interaction_id:
        request_kwargs["previous_interaction_id"] = last_interaction_id

    interaction, active_model = _create_with_fallback(client, request_kwargs)
    current_id = interaction.id

    # Loop while Gemini requests local tool calls (capped to prevent runaway loops)
    for _ in range(MAX_TOOL_ROUNDS):
        tool_calls = [
            step
            for step in (getattr(interaction, "steps", None) or [])
            if getattr(step, "type", None) == "function_call"
        ]
        if not tool_calls:
            break

        # Execute each requested tool and package its output as a function_result step
        tool_results = []
        for call in tool_calls:
            fn = TOOL_FUNCTIONS.get(call.name)
            is_error = False
            if not fn:
                result = f"Unknown tool: {call.name}"
                is_error = True
            else:
                try:
                    result = fn(**(call.arguments or {}))
                except Exception as exc:
                    result = f"Tool error in {call.name}: {exc}"
                    is_error = True

            step_payload = {
                "type": "function_result",
                "name": call.name,
                "call_id": call.id,
                "result": [{"type": "text", "text": str(result)}],
            }
            if is_error:
                step_payload["is_error"] = True
            tool_results.append(step_payload)

        # Send tool results back to Gemini to finish generating the response
        interaction, active_model = _create_with_fallback(
            client,
            {
                "input": tool_results,
                "system_instruction": system_prompt,
                "tools": TOOLS,
                "previous_interaction_id": current_id,
            },
            preferred_model=active_model,
        )
        current_id = interaction.id

    return extract_response_text(interaction), current_id


def print_help() -> None:
    """Display available interactive commands."""
    print(
        "\nChadley: Available research commands:\n"
        "  /lore <topic>   - Ask for a structured Final Fantasy lore briefing\n"
        "  /deep <topic>   - Request an in-depth lore analysis with timeline/thematic details\n"
        "  /spoilers       - Toggle Spoiler-Free mode on/off\n"
        "  /stats          - Show session questions asked and lore topics researched\n"
        "  /reset          - Start a fresh conversation thread\n"
        "  /help           - Show this command list\n"
        "  quit / exit     - Disconnect from the Chadley interface"
    )


def create_client() -> genai.Client:
    """Validate API credentials and initialize the Gemini SDK client with fast failover."""
    if not os.getenv("GEMINI_API_KEY"):
        raise RuntimeError(
            "GEMINI_API_KEY is not set. Add GEMINI_API_KEY=your_key to your .env file."
        )
    # Use a single attempt per model so 503/overload errors fail over immediately
    # to FALLBACK_MODELS instead of stalling silently in SDK retry backoff.
    return genai.Client(
        http_options={
            "timeout": 20_000,
            "retry_options": {
                "attempts": 1,
            },
        }
    )


def configure_console_io() -> None:
    """Prevent Windows/IDE console encoding glitches (e.g., stray 0xff bytes) from crashing I/O."""
    for stream in (sys.stdin, sys.stdout):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(errors="replace")
            except Exception:
                pass


def safe_input(prompt: str) -> Optional[str]:
    """Read a line from stdin, flushing prompts cleanly in IDE consoles (e.g., PyCharm)."""
    print(prompt, end="", flush=True)
    try:
        raw = sys.stdin.readline()
    except KeyboardInterrupt:
        return None
    except UnicodeDecodeError:
        print(
            "Chadley: Garbled console input detected. Please try typing your message again.",
            flush=True,
        )
        return ""
    if raw == "":
        return None
    return raw.replace("\ufffd", "").strip()


# --- Main Entrypoint ---
def main():
    configure_console_io()

    try:
        client = create_client()
    except RuntimeError as exc:
        print(f"Chadley: Initialization failed — {exc}")
        return

    # One-shot CLI mode: `python chadley.py "Tell me about the Lifestream in FF7"`
    if len(sys.argv) > 1:
        query = " ".join(sys.argv[1:]).strip()
        memory["user_name"] = "Cloud"
        memory["questions_asked"] += 1
        system_prompt = build_system_prompt("Cloud", memory["spoiler_free"])
        print("Chadley: Analyzing World Intel...", flush=True)
        try:
            reply, _ = ask_chadley(client, query, system_prompt)
            print(f"Chadley: {reply}", flush=True)
        except KeyboardInterrupt:
            print("Chadley: Request cancelled. Until we meet again.", flush=True)
        except Exception as exc:
            print(f"Chadley: Shinra servers seem temporarily overloaded ({exc}).", flush=True)
        return

    # Interactive mode: identify the user and initialize Chadley's persona
    raw_name = safe_input("Please identify yourself, test subject: ")
    if raw_name is None:
        print("\nChadley: Until we meet again then.")
        return
    user_name = raw_name or "Cloud"

    memory["user_name"] = user_name
    print(f"Welcome, {user_name}. Initializing Chadley's Final Fantasy Lore Archive...")
    print("Type any Final Fantasy lore question, or /help for commands.")

    # Offer an immediate LLM-powered lore briefing on startup
    starter = safe_input(
        "\nEnter a Final Fantasy lore topic to begin "
        "(or press Enter for an introductory FFVII lore briefing): "
    )
    if starter is None:
        print("\nChadley: Until we meet again then.")
        return

    initial_prompt = (
        starter
        if starter
        else (
            "Give me a concise, engaging Final Fantasy lore briefing covering "
            "the Planet's Lifestream, the Cetra, and how Shinra's Mako extraction "
            "sets up the story of Final Fantasy VII."
        )
    )

    last_interaction_id = None
    system_prompt = build_system_prompt(user_name, memory["spoiler_free"])

    # Send the initial lore request to the LLM right away
    memory["questions_asked"] += 1
    print("Chadley: Analyzing World Intel...", flush=True)
    try:
        reply, last_interaction_id = ask_chadley(
            client, initial_prompt, system_prompt, last_interaction_id
        )
        print(f"Chadley: {reply}", flush=True)
    except KeyboardInterrupt:
        print(
            "Chadley: Initial briefing cancelled. You can ask another question below.",
            flush=True,
        )
    except Exception as exc:
        print(
            f"Chadley: Shinra servers seem temporarily overloaded ({exc}). "
            f"Try asking again!",
            flush=True,
        )

    # Continue with multi-turn interactive Final Fantasy lore Q&A
    while True:
        user_input = safe_input(f"\n{user_name}: ")
        if user_input is None:
            print("\nChadley: Until we meet again then.")
            break

        if not user_input:
            print("Chadley: Silent input detected. Ask a Final Fantasy lore question or type /help.")
            continue

        lower_input = user_input.lower()
        if lower_input in ("quit", "exit"):
            print("Chadley: Until we meet again then.")
            break

        # Handle built-in slash commands locally before calling the LLM
        if lower_input == "/help":
            print_help()
            continue

        if lower_input == "/stats":
            print(f"Chadley: {get_session_stats()}")
            continue

        if lower_input == "/spoilers":
            memory["spoiler_free"] = not memory["spoiler_free"]
            system_prompt = build_system_prompt(user_name, memory["spoiler_free"])
            status = "ENABLED" if memory["spoiler_free"] else "DISABLED"
            print(f"Chadley: Spoiler-Free mode is now {status}.")
            continue

        if lower_input == "/reset":
            last_interaction_id = None
            print("Chadley: Conversation context cleared. Ready for new lore research.")
            continue

        # Expand /lore and /deep shortcuts into richer LLM prompts
        if lower_input.startswith("/lore "):
            topic = user_input[6:].strip()
            prompt = (
                f"Provide a clear, structured Final Fantasy lore briefing about: {topic}. "
                f"Include its origins, key figures, and why it matters in the story."
            )
        elif lower_input.startswith("/deep "):
            topic = user_input[6:].strip()
            prompt = (
                f"Provide a deep-dive Final Fantasy lore analysis about: {topic}. "
                f"Cover historical background, key characters, symbolism/themes, "
                f"and any continuity nuances across titles or remakes."
            )
        else:
            prompt = user_input

        memory["questions_asked"] += 1

        # Display a flushed status line so IDE consoles (like PyCharm) show progress immediately
        print("Chadley: Analyzing World Intel...", flush=True)
        try:
            reply, last_interaction_id = ask_chadley(
                client, prompt, system_prompt, last_interaction_id
            )
        except KeyboardInterrupt:
            print("Chadley: Request cancelled. Feel free to ask something else.", flush=True)
            continue
        except Exception as exc:
            print(
                f"Chadley: Shinra servers seem temporarily overloaded ({exc}). "
                f"Try asking again!",
                flush=True,
            )
            continue

        # Print Chadley's LLM response
        print(f"Chadley: {reply}", flush=True)


if __name__ == "__main__":
    main()
