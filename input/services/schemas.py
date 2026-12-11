from dataclasses import dataclass

@dataclass
class Recipe:
    """
    Canonical shape every extractor (scraper or LLM) must return
    """
    title: str
    ingredients: list[str]
    instructions: str
