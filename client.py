"""Gemini Interactions API client, model failover, tool execution loop, and citation formatting."""

import os
from typing import List, Optional, Tuple

from google import genai

from config import FALLBACK_MODELS, MAX_TOOL_ROUNDS, MODEL, REQUEST_TIMEOUT_MS
from tools import TOOL_FUNCTIONS, get_tools


def create_client() -> genai.Client:
    """Validate API credentials and initialize the Gemini SDK client with fast failover."""
    if not os.getenv("GEMINI_API_KEY"):
        raise RuntimeError(
            "GEMINI_API_KEY is not set. Add GEMINI_API_KEY=your_key to your .env file."
        )
    return genai.Client(
        http_options={
            "timeout": REQUEST_TIMEOUT_MS,
            "retry_options": {
                "attempts": 1,
            },
        }
    )


def extract_response_and_sources(interaction) -> Tuple[str, List[Tuple[str, str]]]:
    """Extract final assistant text and any deduplicated Google Search citation links."""
    text = getattr(interaction, "output_text", None) or ""
    fallback_parts = []
    sources: List[Tuple[str, str]] = []
    seen_urls = set()

    for step in getattr(interaction, "steps", None) or []:
        if getattr(step, "type", None) == "model_output":
            for item in getattr(step, "content", None) or []:
                if getattr(item, "type", None) == "text":
                    if getattr(item, "text", None):
                        fallback_parts.append(item.text)
                    for ann in getattr(item, "annotations", None) or []:
                        if getattr(ann, "type", None) == "url_citation":
                            url = getattr(ann, "url", None)
                            title = getattr(ann, "title", None) or url
                            if url and url not in seen_urls:
                                seen_urls.add(url)
                                sources.append((title, url))

    final_text = text.strip() or "\n".join(fallback_parts).strip()
    if not final_text:
        final_text = "My intel archives returned no readable output."
    return final_text, sources


def format_reply(reply: str, sources: List[Tuple[str, str]]) -> str:
    """Append web sources beneath Chadley's reply when Google Search was used."""
    if not sources:
        return reply
    lines = ["", "Sources:"]
    for title, url in sources[:5]:
        lines.append(f"  - {title}: {url}")
    return reply + "\n" + "\n".join(lines)


def _is_transient_error(exc: Exception) -> bool:
    """Return True for temporary server/overload errors worth trying on a fallback model."""
    msg = str(exc).lower()
    return any(
        code in msg
        for code in ("503", "500", "502", "504", "429", "unavailable", "overloaded", "timeout")
    )


def _create_with_fallback(
    client: genai.Client,
    request_kwargs: dict,
    preferred_model: str = MODEL,
):
    """Call client.interactions.create, falling back to backup models on transient errors."""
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
    enable_web_search: bool = True,
) -> Tuple[str, List[Tuple[str, str]], Optional[str]]:
    """Send a prompt to Gemini, execute local tools, and return (reply_text, sources, interaction_id)."""
    active_tools = get_tools(enable_web_search)
    request_kwargs = {
        "input": prompt,
        "system_instruction": system_prompt,
        "tools": active_tools,
    }
    if last_interaction_id:
        request_kwargs["previous_interaction_id"] = last_interaction_id

    interaction, active_model = _create_with_fallback(client, request_kwargs)
    current_id = interaction.id

    # Loop while Gemini requests local tool calls (server-side Google Search runs automatically)
    for _ in range(MAX_TOOL_ROUNDS):
        tool_calls = [
            step
            for step in (getattr(interaction, "steps", None) or [])
            if getattr(step, "type", None) == "function_call"
        ]
        if not tool_calls:
            break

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

        interaction, active_model = _create_with_fallback(
            client,
            {
                "input": tool_results,
                "system_instruction": system_prompt,
                "tools": active_tools,
                "previous_interaction_id": current_id,
            },
            preferred_model=active_model,
        )
        current_id = interaction.id

    reply_text, sources = extract_response_and_sources(interaction)
    return reply_text, sources, current_id