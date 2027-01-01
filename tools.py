"""Local Python tools and Gemini tool declarations for Chadley."""

import re

from config import LORE_NOTES_DIR, memory
from lore_data import FF_LORE_INDEX, GAME_ALIAS_PREFIXES


def calculate(num1: float, num2: float, operation: str) -> str:
    """Perform basic arithmetic on two numbers."""
    op = operation.lower().strip()
    if op in ("add", "+"):
        return f"{num1} + {num2} = {num1 + num2}"
    if op in ("subtract", "-"):
        return f"{num1} - {num2} = {num1 - num2}"
    if op in ("multiply", "*"):
        return f"{num1} * {num2} = {num1 * num2}"
    if op in ("divide", "/"):
        if num2 == 0:
            return "Error: Division by zero."
        return f"{num1} / {num2} = {num1 / num2}"
    return f"Unsupported operation: {operation}"


def get_session_stats() -> str:
    """Return the user's name, question count, and explored Final Fantasy lore topics."""
    topics = ", ".join(memory["topics_explored"]) if memory["topics_explored"] else "None yet"
    spoiler_mode = "Spoiler-Free" if memory["spoiler_free"] else "Full Spoilers Allowed"
    web_mode = "ON" if memory["web_search"] else "OFF"
    return (
        f"User {memory['user_name']} has asked {memory['questions_asked']} questions "
        f"this session. Lore topics researched: {topics}. "
        f"Mode: {spoiler_mode}. Web Search: {web_mode}."
    )


def lookup_ff_game_lore(game: str) -> str:
    """Look up quick metadata for a mainline Final Fantasy title (FF1–FF16) from Chadley's archive."""
    cleaned = re.sub(r"[^a-z0-9]", "", game.lower().replace("final fantasy", "ff"))
    if cleaned and not cleaned.startswith("ff"):
        cleaned = f"ff{cleaned}"

    key = cleaned
    for prefix, canonical in GAME_ALIAS_PREFIXES:
        if cleaned == prefix or cleaned.startswith(prefix):
            key = canonical
            break

    entry = FF_LORE_INDEX.get(key)
    if not entry:
        available = ", ".join(FF_LORE_INDEX.keys())
        return (
            f"No local archive summary for '{game}'. "
            f"Indexed mainline games: {available}. "
            "Use your own Final Fantasy knowledge or Google Search to answer."
        )
    return (
        f"{entry['title']} | World: {entry['world']} | "
        f"Protagonists: {entry['protagonists']} | Core Lore: {entry['core_lore']}"
    )


def search_local_notes(query: str) -> str:
    """Search the user's local lore_notes/ folder (.txt, .md, .json) for specific details."""
    if not LORE_NOTES_DIR.exists():
        return (
            f"No local notes directory found at '{LORE_NOTES_DIR}'. "
            "Answer using your own knowledge or Google Search."
        )

    terms = [t for t in re.findall(r"[a-z0-9]+", query.lower()) if len(t) > 2]
    if not terms:
        return "Query was too short to search local notes."

    matches = []
    for path in sorted(LORE_NOTES_DIR.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in (".txt", ".md", ".json"):
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue

        chunks = [c.strip() for c in re.split(r"\n\s*\n", text) if c.strip()]
        for chunk in chunks:
            lower_chunk = chunk.lower()
            score = sum(1 for term in terms if term in lower_chunk)
            if score > 0:
                snippet = chunk[:500] + ("..." if len(chunk) > 500 else "")
                matches.append((score, path.name, snippet))

    if not matches:
        return f"No matches found for '{query}' in local lore_notes/."

    matches.sort(key=lambda item: item[0], reverse=True)
    top_results = [f"[{filename}]\n{snippet}" for _, filename, snippet in matches[:4]]
    return "\n\n---\n\n".join(top_results)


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
    "search_local_notes": search_local_notes,
    "record_lore_topic": record_lore_topic,
}

# Custom function declarations passed to the Gemini Interactions API
CUSTOM_TOOLS = [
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
        "description": "Retrieve a quick archive entry (world, protagonists, core lore pillars) for any mainline Final Fantasy game from FF1 through FF16.",
        "parameters": {
            "type": "object",
            "properties": {
                "game": {
                    "type": "string",
                    "description": "Mainline Final Fantasy game identifier (e.g. 'FF1', 'FF7', 'FF7 Rebirth', 'FFX', 'FF14', 'FFXVI')",
                },
            },
            "required": ["game"],
        },
    },
    {
        "type": "function",
        "name": "search_local_notes",
        "description": "Search the user's local lore_notes folder for custom notes, walkthroughs, builds, or reference documents.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Keywords to search for in local notes (e.g. 'Sephiroth Nibelheim' or 'Y'shtola')",
                },
            },
            "required": ["query"],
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
                    "description": "Short name of the lore subject (e.g. 'The Lifestream', 'Jenova', 'Y'shtola Rhul')",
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


def get_tools(enable_web_search: bool) -> list:
    """Return active tools, combining built-in Google Search with custom functions when enabled."""
    if enable_web_search:
        return [{"type": "google_search"}, *CUSTOM_TOOLS]
    return CUSTOM_TOOLS