"""
services/llm_service.py
All LLM interactions go through this module.
Uses LangChain's ChatGroq wrapper so the prompt templates are cleanly separated.
"""

import json
import re
from pathlib import Path

from langchain_groq import ChatGroq
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser

from config import settings

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_PROMPTS_DIR = Path(__file__).parent.parent / "prompts"


def _load_prompt(filename: str) -> str:
    """Load a prompt template string from the prompts/ folder."""
    return (_PROMPTS_DIR / filename).read_text(encoding="utf-8")


def _build_llm() -> ChatGroq:
    """Return a configured ChatGroq instance."""
    return ChatGroq(
        groq_api_key=settings.groq_api_key,
        model_name=settings.groq_model,
        temperature=0.2,        # low temp = more deterministic / factual
        max_tokens=2048,
    )


def _extract_json(text: str) -> dict | list:
    """
    Pull the first JSON object or array out of an LLM response.
    Handles cases where the model wraps JSON in markdown code fences.
    """
    # Strip ```json … ``` fences
    text = re.sub(r"```(?:json)?", "", text).replace("```", "").strip()

    # Find outermost { } or [ ]
    match = re.search(r"(\{[\s\S]*\}|\[[\s\S]*\])", text)
    if not match:
        raise ValueError(f"No JSON found in LLM response:\n{text[:500]}")
    return json.loads(match.group(1))


# ---------------------------------------------------------------------------
# Public extraction functions (one per concern)
# ---------------------------------------------------------------------------

async def extract_recipe(page_text: str) -> dict:
    """
    Parse title, cuisine, timings, servings, difficulty,
    ingredients, and instructions from raw page text.
    Returns a dict matching the RecipeResponse schema.
    """
    llm = _build_llm()
    template = _load_prompt("extract_recipe.txt")
    prompt = PromptTemplate.from_template(template)
    chain = prompt | llm | StrOutputParser()

    raw = await chain.ainvoke({"page_text": page_text})
    return _extract_json(raw)


async def estimate_nutrition(title: str, ingredients: list[dict]) -> dict:
    """
    Estimate calories, protein, carbs, fat per serving.
    ingredients is a list of {quantity, unit, item} dicts.
    """
    llm = _build_llm()
    template = _load_prompt("nutrition.txt")
    prompt = PromptTemplate.from_template(template)
    chain = prompt | llm | StrOutputParser()

    ingredients_str = "\n".join(
        f"- {i.get('quantity','')} {i.get('unit','')} {i.get('item','')}".strip()
        for i in ingredients
    )
    raw = await chain.ainvoke({"title": title, "ingredients": ingredients_str})
    return _extract_json(raw)


async def generate_substitutions(title: str, ingredients: list[dict]) -> list[str]:
    """Return 3 ingredient substitution suggestions as a list of strings."""
    llm = _build_llm()
    template = _load_prompt("substitutions.txt")
    prompt = PromptTemplate.from_template(template)
    chain = prompt | llm | StrOutputParser()

    ingredients_str = "\n".join(
        f"- {i.get('quantity','')} {i.get('unit','')} {i.get('item','')}".strip()
        for i in ingredients
    )
    raw = await chain.ainvoke({"title": title, "ingredients": ingredients_str})
    result = _extract_json(raw)
    # Normalise: accept {"substitutions": [...]} or bare [...]
    if isinstance(result, dict):
        return result.get("substitutions", [])
    return result


async def generate_shopping_list(ingredients: list[dict]) -> dict:
    """Return a dict of {category: [items]} grouped by grocery category."""
    llm = _build_llm()
    template = _load_prompt("shopping_list.txt")
    prompt = PromptTemplate.from_template(template)
    chain = prompt | llm | StrOutputParser()

    ingredients_str = "\n".join(
        f"- {i.get('quantity','')} {i.get('unit','')} {i.get('item','')}".strip()
        for i in ingredients
    )
    raw = await chain.ainvoke({"ingredients": ingredients_str})
    result = _extract_json(raw)
    if isinstance(result, dict):
        # If wrapped: {"shopping_list": {...}}
        return result.get("shopping_list", result)
    return {}


async def suggest_related_recipes(title: str, cuisine: str, ingredients: list[dict]) -> list[str]:
    """Suggest 3 related recipe names that pair well with this dish."""
    llm = _build_llm()
    template = _load_prompt("related_recipes.txt")
    prompt = PromptTemplate.from_template(template)
    chain = prompt | llm | StrOutputParser()

    ingredients_str = ", ".join(i.get("item", "") for i in ingredients[:10])
    raw = await chain.ainvoke({
        "title": title,
        "cuisine": cuisine or "unknown",
        "ingredients": ingredients_str,
    })
    result = _extract_json(raw)
    if isinstance(result, dict):
        return result.get("related_recipes", [])
    return result


async def generate_meal_plan(recipes: list[dict]) -> str:
    """
    Given a list of recipe dicts (title + ingredients), produce a natural-language
    weekly meal plan and a merged shopping summary.
    Returns plain text.
    """
    llm = _build_llm()
    template = _load_prompt("meal_plan.txt")
    prompt = PromptTemplate.from_template(template)
    chain = prompt | llm | StrOutputParser()

    recipes_summary = "\n".join(
        f"- {r['title']} (servings: {r.get('servings', '?')})" for r in recipes
    )
    return await chain.ainvoke({"recipes": recipes_summary})