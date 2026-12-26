"""Story Engine LLM service: Gemini 2.5 Flash primary, Groq fallback, demo fallback."""
from __future__ import annotations

import json
import logging
import re
from typing import Any, Dict, List, Optional

from config import settings

logger = logging.getLogger(__name__)

STORY_SYSTEM_PROMPT = """You are a professional comic book writer. Given a user's story idea,
generate a complete comic structure. Respond ONLY with valid JSON (no markdown fences) matching this schema:
{
  "title": "string",
  "genre": "string",
  "tone": "string",
  "characters": [
    {
      "name": "string",
      "role": "protagonist|antagonist|supporting",
      "personality": "string (2-3 sentences)",
      "visual_description": "string (detailed 3-5 sentences: hair, eyes, skin tone, clothing with exact colors, build, distinguishing features, accessories)",
      "age": "string"
    }
  ],
  "chapters": [
    {
      "title": "string",
      "scenes": [
        {
          "panels": [
            {
              "description": "string (detailed visual scene: setting, action, camera angle, lighting)",
              "dialogue": "string (character speech with name prefix: 'Name: text', or empty string)",
              "narration": "string (optional caption text, or empty string)",
              "sfx": "string (optional sound effect like BOOM, WHOOSH, CRACK, or empty string)",
              "characters_present": ["name1", "name2"]
            }
          ]
        }
      ]
    }
  ]
}"""


def _extract_json(raw: str) -> Dict[str, Any]:
    """Strip markdown code fences if present and parse JSON."""
    text = raw.strip()
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if fence_match:
        text = fence_match.group(1).strip()
    # Find outermost braces if extra prose slipped in
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        text = text[start : end + 1]
    return json.loads(text)


async def _call_gemini(system_prompt: str, user_prompt: str) -> str:
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=settings.GEMINI_API_KEY)
    response = await client.aio.models.generate_content(
        model=settings.GEMINI_MODEL,
        contents=user_prompt,
        config=types.GenerateContentConfig(
            system_instruction=system_prompt,
            response_mime_type="application/json",
            temperature=0.8,
        ),
    )
    return response.text or ""


async def _call_groq(system_prompt: str, user_prompt: str) -> str:
    from groq import AsyncGroq

    client = AsyncGroq(api_key=settings.GROQ_API_KEY)
    response = await client.chat.completions.create(
        model=settings.GROQ_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.8,
        response_format={"type": "json_object"},
    )
    return response.choices[0].message.content or ""


def _build_demo_story(story_prompt: str, genre: str, style: str, title: Optional[str] = None) -> Dict[str, Any]:
    """Rich structured fallback when no LLM API key is configured."""
    clean_prompt = story_prompt.strip() or "A young explorer discovers a hidden portal beneath an old library."
    derived_title = title or (
        " ".join(clean_prompt.split()[:4]).title().strip(".,!?") + ": Issue #1"
    )
    if len(derived_title) > 48:
        derived_title = derived_title[:45].rstrip() + "..."

    return {
        "title": derived_title,
        "genre": genre or "adventure",
        "tone": "cinematic, dynamic, hopeful",
        "characters": [
            {
                "name": "Maya Voss",
                "role": "protagonist",
                "age": "22",
                "personality": "Curious, sharp-witted, and fiercely loyal. She acts before thinking when a mystery catches her eye, yet always stands up for her friends.",
                "visual_description": (
                    "A young woman in her early twenties with short electric-blue hair swept to the side, "
                    "bright emerald-green eyes, warm olive skin, and an athletic build. She wears a crimson "
                    "knitted scarf, a weathered brown leather jacket over a charcoal hoodie, dark cargo pants, "
                    "and heavy lace-up boots. A brass compass hangs from a strap on her worn canvas backpack."
                ),
            },
            {
                "name": "Kael Orin",
                "role": "supporting",
                "age": "24",
                "personality": "Calm, analytical, and quietly humorous. He is the cautious strategist who keeps track of the clues Maya rushes past.",
                "visual_description": (
                    "A tall young man with tousled dark auburn hair, amber eyes behind thin round glasses, "
                    "light freckled skin, and a lean build. He wears a deep teal field vest with brass zippers "
                    "over a cream thermal shirt, slate-grey trousers, and fingerless gloves. He carries a "
                    "glowing cyan holographic tablet strapped to his forearm."
                ),
            },
            {
                "name": "Vex Nocturne",
                "role": "antagonist",
                "age": "38",
                "personality": "Calculating, theatrical, and obsessively patient. Believes order can only be restored by locking away forgotten magic and technology.",
                "visual_description": (
                    "A commanding figure with swept-back silver hair, sharp violet eyes, pale skin, and a thin "
                    "vertical scar over the left brow. Dressed in a high-collared obsidian trench coat with gold "
                    "geometric trim, black gauntlets, and a floating bronze monocle lens."
                ),
            },
        ],
        "chapters": [
            {
                "title": "Chapter 1: The Signal Beneath",
                "scenes": [
                    {
                        "panels": [
                            {
                                "description": (
                                    f"Wide establishing shot in {style} comic style: rain-slicked twilight street leading "
                                    f"to an ancient clocktower library glowing with warm amber windows. Dramatic clouds above. "
                                    f"Story inspiration: {clean_prompt}"
                                ),
                                "dialogue": "",
                                "narration": f"Every {genre} begins with a whisper nobody else believes.",
                                "sfx": "",
                                "characters_present": [],
                            },
                            {
                                "description": (
                                    "Medium shot inside the vaulted archive: Maya Voss holds up her brass compass, "
                                    "its needle spinning rapidly toward a cracked marble floor tile glowing faintly cyan."
                                ),
                                "dialogue": "Maya: Kael, tell me your scanner is seeing this too.",
                                "narration": "",
                                "sfx": "TICK-TICK",
                                "characters_present": ["Maya Voss"],
                            },
                            {
                                "description": (
                                    "Close-up over-the-shoulder shot of Kael Orin checking his glowing holographic tablet, "
                                    "blue light reflecting off his round glasses as Maya leans in excitedly."
                                ),
                                "dialogue": "Kael: The readings are impossible—there's an entire chamber under us!",
                                "narration": "",
                                "sfx": "BEEP!",
                                "characters_present": ["Kael Orin", "Maya Voss"],
                            },
                        ]
                    },
                    {
                        "panels": [
                            {
                                "description": (
                                    "Dynamic low-angle action shot: the marble floor splits open revealing a swirling "
                                    "ring of golden glyphs and hovering stone steps descending into a luminous cavern."
                                ),
                                "dialogue": "",
                                "narration": "Beneath the floorboards slept a doorway older than the city.",
                                "sfx": "RUMBLE!",
                                "characters_present": ["Maya Voss", "Kael Orin"],
                            },
                            {
                                "description": (
                                    "Dramatic silhouette shot at the balcony above: Vex Nocturne watches through a glowing "
                                    "bronze monocle, obsidian coat billowing in the sudden updraft of arcane wind."
                                ),
                                "dialogue": "Vex: Right on schedule, little explorers.",
                                "narration": "",
                                "sfx": "WHOOSH!",
                                "characters_present": ["Vex Nocturne"],
                            },
                            {
                                "description": (
                                    "Heroic two-shot looking up from inside the glowing chamber: Maya grins with determination "
                                    "as Kael raises a light flare, energy sparks dancing across the cavernous walls."
                                ),
                                "dialogue": "Maya: Whatever waits down here, we face it together.",
                                "narration": "To be continued in Issue #2...",
                                "sfx": "KRA-KOOM!",
                                "characters_present": ["Maya Voss", "Kael Orin"],
                            },
                        ]
                    },
                ],
            }
        ],
    }


async def generate_story_json(
    story_prompt: str,
    genre: str = "adventure",
    style: str = "graphic-novel",
    title: Optional[str] = None,
    feedback: Optional[str] = None,
) -> tuple[Dict[str, Any], str]:
    """
    Generate structured comic JSON using Gemini 2.5 Flash (primary),
    retry once, then fall back to Groq, then deterministic demo story.
    Returns (story_dict, provider_used).
    """
    extra = f"\nUser revision feedback: {feedback}" if feedback else ""
    user_prompt = (
        f"Story idea: {story_prompt}\n"
        f"Genre: {genre}\n"
        f"Style: {style}\n"
        f"Target: 1 chapter, 2-3 scenes, 3 panels per scene (6-9 panels total).{extra}"
    )

    if settings.has_gemini:
        for attempt in range(2):
            try:
                raw = await _call_gemini(STORY_SYSTEM_PROMPT, user_prompt)
                data = _extract_json(raw)
                return data, "gemini"
            except Exception as exc:
                logger.warning("Gemini attempt %d failed: %s", attempt + 1, exc)

    if settings.has_groq:
        try:
            raw = await _call_groq(STORY_SYSTEM_PROMPT, user_prompt)
            data = _extract_json(raw)
            return data, "groq"
        except Exception as exc:
            logger.warning("Groq fallback failed: %s", exc)

    logger.info("Using built-in demo story generator (no LLM API key configured).")
    return _build_demo_story(story_prompt, genre, style, title=title), "demo"


async def generate_characters_json(
    story_prompt: str,
    genre: str = "adventure",
    style: str = "graphic-novel",
) -> tuple[List[Dict[str, Any]], str]:
    """Generate just the character cast profiles."""
    story, provider = await generate_story_json(story_prompt, genre=genre, style=style)
    return story.get("characters", []), provider
