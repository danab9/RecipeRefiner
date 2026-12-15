import os
from functools import partial

from google import genai
from google.genai import types

from .schemas import Recipe

DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"
EXTRACTION_PROMPT = (
    "Extract the recipe title, ingredients list, and instructions from the "
    "following page text. Return only the structured recipe data."
)


class ExtractionError(Exception):
    """Raised when an LLM extractor fails to produce a usable Recipe."""


def fake_extract(text: str) -> Recipe:
    return Recipe(title="Fake Title", ingredients=["fake ingredient"], instructions="fake instructions")


def gemini_extract(text: str, prompt: str, api_key: str, model: str) -> Recipe:
    try:
        with genai.Client(api_key=api_key) as client:
            response = client.models.generate_content(
                model=model,
                contents=f"{prompt}\n\n{text}",
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=Recipe,
                ),
            )
    except Exception as exc:
        raise ExtractionError(f"Gemini request failed: {exc}") from exc

    if not isinstance(response.parsed, Recipe):
        raise ExtractionError("Gemini did not return a valid Recipe")

    return response.parsed


def get_extractor():
    provider = os.environ.get("LLM_PROVIDER", "fake")
    if provider == "fake":
        return fake_extract
    if provider == "gemini":
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY is not set")
        model = os.environ.get("GEMINI_MODEL", DEFAULT_GEMINI_MODEL)
        return partial(gemini_extract, prompt=EXTRACTION_PROMPT, api_key=api_key, model=model)
    raise ValueError(f"Unknown LLM_PROVIDER: {provider}")
