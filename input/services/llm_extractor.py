import os
from .schemas import Recipe

def fake_extract(text: str) -> Recipe:
    return Recipe(title="Fake Title", ingredients=["fake ingredient"], instructions="fake instructions")

def get_extractor():
    provider = os.environ.get("LLM_PROVIDER", "fake")
    if provider == "fake":
        return fake_extract
    raise ValueError(f"Unknown LLM_PROVIDER: {provider}")
