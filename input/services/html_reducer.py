import json
from bs4 import BeautifulSoup


def find_recipe_jsonld(soup: BeautifulSoup) -> dict | None:
    """Find the Recipe-typed JSON-LD object on a page, if one exists.

    Args:
        soup (BeautifulSoup): Parsed HTML page.

    Returns:
        dict | None: The Recipe object (handles both a standalone object and
            one nested inside an "@graph" list), or None if no ld+json tag
            on the page is typed "Recipe".
    """
    tags = soup.find_all("script", type="application/ld+json")
    recipe = None
    for tag in tags:
        data = json.loads(tag.string)
        if isinstance(data, dict) and "@graph" in data:
            # it's @graph wrapped, extract recipe from inner list
            candidates = data["@graph"]
        else:
            # onen object
            candidates = [data]

        for item in candidates:
            if item.get("@type") == "Recipe":
                recipe = item
                break
    return recipe

def strip_to_text(soup: BeautifulSoup) -> str:
    """Fallback reduction: strip a page down to its plain visible text.

    Removes <script> and <style> tags first so their raw code doesn't get
    swept up as if it were readable content, then extracts whatever text
    remains.

    Args:
        soup (BeautifulSoup): Parsed HTML page.

    Returns:
        str: Plain text content, with script/style removed.
    """
    for tag in soup.find_all(["script", "style"]):
        tag.decompose()

    return soup.get_text(separator=" ", strip=True)

def reduce(html: str) -> str:
    """
    Reduce raw html page into shrunk text, 
    in order to save tokesn when feeding LLMs downstream.

    Args:
        html (str): Raw html

    Returns:
        str: Shrunk version
    """

    soup = BeautifulSoup(html, 'html.parser')
    recipe = find_recipe_jsonld(soup=soup)

    if recipe is None: # no ld+json tag 
        return strip_to_text(soup=soup)

    return json.dumps(recipe)
