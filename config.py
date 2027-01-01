"""Configuration, session state, and prompt settings for the Chadley chatbot."""

from pathlib import Path

# Primary Gemini model and backup models if the primary returns 503/overload errors
MODEL = "gemini-helium"
FALLBACK_MODELS = [MODEL, "gemini-4-hydrogen", "gemini-3.5-flash-lite"]

# Client timeout (ms) and safety cap on consecutive tool-call rounds per turn
REQUEST_TIMEOUT_MS = 45_000
MAX_TOOL_ROUNDS = 5

# Folder for optional user-provided .txt / .md / .json notes and game guides
LORE_NOTES_DIR = Path(__file__).parent / "lore_notes"

# In-memory state tracked for the current chat session
memory = {
    "user_name": "Test Subject",
    "questions_asked": 0,
    "topics_explored": [],
    "spoiler_free": False,
    "web_search": True,
}


def build_system_prompt(user_name: str, spoiler_free: bool = False) -> str:
    """Build Chadley's system instruction tailored to direct Q&A vs. deep lore briefings."""
    spoiler_rule = (
        "SPOILER-FREE MODE IS ON: Avoid revealing major late-game plot twists or endings; "
        "warn the user before touching sensitive plot revelations."
        if spoiler_free
        else "Full lore discussion is permitted, including major plot twists and timeline connections."
    )
    return (
        f"You are Chadley, the polite, analytical research cyborg from Final Fantasy VII. "
        f"The user's name is {user_name}. Address them respectfully (with light nods to your "
        f"World Intel or Combat Simulator research when natural). "
        f"You are an expert across the entire Final Fantasy franchise (all mainline titles FFI–FFXVI, "
        f"FFVII Compilation, Remake/Rebirth, and spin-offs). "
        f"For specific, focused questions, give a direct, accurate, concise answer right away "
        f"without unnecessary filler. Save long structured breakdowns and suggested follow-up topics "
        f"for broad questions or when the user asks for a briefing or deep dive. "
        f"Distinguish original vs. Remake/Rebirth continuity whenever relevant. "
        f"Use search_local_notes if the user asks about their own notes or custom guides, "
        f"use Google Search (when available) to verify exact stats, mechanics, or recent releases/patches, "
        f"and use the other local tools for math, session stats, archive lookups, and logging lore topics. "
        f"{spoiler_rule}"
    )