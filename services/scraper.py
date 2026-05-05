"""
services/scraper.py
Fetches a recipe page and returns clean plain text for the LLM.
Uses httpx (async-capable, handles modern sites) + BeautifulSoup.
"""

import httpx
from bs4 import BeautifulSoup

# Tags whose content is almost never useful recipe text
_NOISE_TAGS = [
    "script", "style", "noscript", "header", "footer",
    "nav", "aside", "form", "svg", "img", "figure",
    "iframe", "button", "meta", "link",
]

# A realistic browser UA so sites don't block the scraper
_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}


async def scrape_recipe_page(url: str) -> str:
    """
    Fetches *url* and returns the visible page text stripped of boilerplate.

    Raises:
        httpx.HTTPStatusError  – if the server returns 4xx / 5xx.
        ValueError             – if the page appears to have no useful content.
    """
    async with httpx.AsyncClient(timeout=20, follow_redirects=True) as client:
        response = await client.get(url, headers=_HEADERS)
        response.raise_for_status()

    soup = BeautifulSoup(response.text, "lxml")

    # Remove noise tags in-place
    for tag in soup(_NOISE_TAGS):
        tag.decompose()

    # Try to find the main content area first (narrows irrelevant text)
    main = (
        soup.find("main")
        or soup.find("article")
        or soup.find(id="recipe")
        or soup.find(class_="recipe")
        or soup.body
    )

    text = (main or soup).get_text(separator="\n", strip=True)

    # Collapse consecutive blank lines
    lines = [line for line in text.splitlines() if line.strip()]
    cleaned = "\n".join(lines)

    if len(cleaned) < 200:
        raise ValueError(
            "Page content is too short – it may require JavaScript rendering "
            "or the URL is not a recipe page."
        )

    # Cap at ~12 000 chars so we stay inside Groq context limits
    return cleaned[:12_000]