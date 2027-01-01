"""CLI entrypoint and interactive chat loop for the Chadley Final Fantasy chatbot."""

import sys
from typing import Optional

from dotenv import load_dotenv

from client import ask_chadley, create_client, format_reply
from config import build_system_prompt, memory
from lore_data import FF_LORE_INDEX
from tools import get_session_stats

# Load environment variables (including GEMINI_API_KEY) from the local .env file
load_dotenv()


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


def print_help() -> None:
    """Display available interactive commands."""
    print(
        "\nChadley: Available research commands:\n"
        "  /games          - List all 16 mainline Final Fantasy titles in order (FF1–FF16)\n"
        "  /lore <topic>   - Ask for a structured Final Fantasy lore briefing\n"
        "  /deep <topic>   - Request an in-depth lore analysis with timeline/thematic details\n"
        "  /web            - Toggle live Google Search grounding on/off\n"
        "  /spoilers       - Toggle Spoiler-Free mode on/off\n"
        "  /stats          - Show session questions asked and lore topics researched\n"
        "  /reset          - Start a fresh conversation thread\n"
        "  /help           - Show this command list\n"
        "  quit / exit     - Disconnect from the Chadley interface"
    )


def print_games() -> None:
    """Display all 16 mainline Final Fantasy games in order."""
    print("\nChadley: Indexed Mainline Final Fantasy Titles (I–XVI):")
    for key, info in FF_LORE_INDEX.items():
        print(f"  {key.upper():<4} - {info['title']} ({info['world']})")


def run_one_shot(client, query: str) -> None:
    """Answer a single question passed via CLI arguments."""
    memory["user_name"] = "Cloud"
    memory["questions_asked"] += 1
    system_prompt = build_system_prompt("Cloud", memory["spoiler_free"])

    print("Chadley: Analyzing World Intel...", flush=True)
    try:
        reply, sources, _ = ask_chadley(
            client, query, system_prompt, enable_web_search=memory["web_search"]
        )
        print(f"Chadley: {format_reply(reply, sources)}", flush=True)
    except KeyboardInterrupt:
        print("Chadley: Request cancelled. Until we meet again.", flush=True)
    except Exception as exc:
        print(f"Chadley: Shinra servers seem temporarily overloaded ({exc}).", flush=True)


def main() -> None:
    configure_console_io()

    try:
        client = create_client()
    except RuntimeError as exc:
        print(f"Chadley: Initialization failed — {exc}")
        return

    # One-shot CLI mode: `python main.py "Tell me about Y'shtola in FFXIV"`
    if len(sys.argv) > 1:
        run_one_shot(client, " ".join(sys.argv[1:]).strip())
        return

    # Interactive mode
    raw_name = safe_input("Please identify yourself, test subject: ")
    if raw_name is None:
        print("\nChadley: Until we meet again then.")
        return
    user_name = raw_name or "Cloud"

    memory["user_name"] = user_name
    print(f"Welcome, {user_name}. Initializing Chadley's Final Fantasy Lore Archive (FF1–FF16)...")
    print("Google Search grounding is ON (/web to toggle). Type /games or /help for commands.")

    last_interaction_id = None
    system_prompt = build_system_prompt(user_name, memory["spoiler_free"])

    while True:
        user_input = safe_input(f"\n{user_name}: ")
        if user_input is None:
            print("\nChadley: Until we meet again then.")
            break

        if not user_input:
            print("Chadley: Silent input detected. Ask a question or type /help.")
            continue

        parts = user_input.split(maxsplit=1)
        cmd = parts[0].lower()
        arg = parts[1].strip() if len(parts) > 1 else ""

        if cmd in ("quit", "exit"):
            print("Chadley: Until we meet again then.")
            break
        if cmd == "/help":
            print_help()
            continue
        if cmd == "/games":
            print_games()
            continue
        if cmd == "/stats":
            print(f"Chadley: {get_session_stats()}")
            continue
        if cmd == "/web":
            memory["web_search"] = not memory["web_search"]
            status = "ENABLED" if memory["web_search"] else "DISABLED"
            print(f"Chadley: Google Search grounding is now {status}.")
            continue
        if cmd == "/spoilers":
            memory["spoiler_free"] = not memory["spoiler_free"]
            system_prompt = build_system_prompt(user_name, memory["spoiler_free"])
            status = "ENABLED" if memory["spoiler_free"] else "DISABLED"
            print(f"Chadley: Spoiler-Free mode is now {status}.")
            continue
        if cmd == "/reset":
            last_interaction_id = None
            print("Chadley: Conversation context cleared. Ready for new lore research.")
            continue

        if cmd == "/lore":
            if not arg:
                print("Chadley: Please specify a topic, e.g. `/lore Y'shtola Rhul`.")
                continue
            prompt = (
                f"Provide a clear, structured Final Fantasy lore briefing about: {arg}. "
                f"Include its origins, key figures, why it matters in the story, "
                f"and suggest 1-2 related topics to explore next."
            )
        elif cmd == "/deep":
            if not arg:
                print("Chadley: Please specify a topic, e.g. `/deep Jenova`.")
                continue
            prompt = (
                f"Provide a deep-dive Final Fantasy lore analysis about: {arg}. "
                f"Cover historical background, key characters, symbolism/themes, "
                f"continuity nuances across titles or remakes, and suggest 1-2 related topics next."
            )
        else:
            prompt = user_input

        memory["questions_asked"] += 1
        print("Chadley: Analyzing World Intel...", flush=True)
        try:
            reply, sources, last_interaction_id = ask_chadley(
                client,
                prompt,
                system_prompt,
                last_interaction_id,
                enable_web_search=memory["web_search"],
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

        print(f"Chadley: {format_reply(reply, sources)}", flush=True)


if __name__ == "__main__":
    main()