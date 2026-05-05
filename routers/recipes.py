"""
routers/recipes.py
Endpoints:
  POST /extract          – scrape URL, call LLM, persist, return full recipe
  GET  /recipes          – list all saved recipes (summary)
  GET  /recipes/{id}     – full recipe by id
  DELETE /recipes/{id}   – remove a recipe
"""

import asyncio
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from schemas import ExtractRequest, RecipeResponse, RecipeSummary
from services.scraper import scrape_recipe_page
from services.llm_service import (
    extract_recipe,
    estimate_nutrition,
    generate_substitutions,
    generate_shopping_list,
    suggest_related_recipes,
)
from services.db_service import (
    get_recipe_by_url,
    get_recipe_by_id,
    get_all_recipes,
    create_recipe,
    delete_recipe,
)

router = APIRouter(tags=["Recipes"])


@router.post("/extract", response_model=RecipeResponse, status_code=201)
async def extract_recipe_endpoint(body: ExtractRequest, db: Session = Depends(get_db)):
    """
    1. Scrape the page
    2. Extract structured data via Groq LLM
    3. Run enrichment calls (nutrition, substitutions, shopping list, related) in parallel
    4. Persist and return
    """
    # ── Check if URL was already processed ──────────────────────────────────
    existing = get_recipe_by_url(db, body.url)
    if existing:
        # Return cached result instead of re-scraping
        return existing

    # ── Step 1: Scrape ───────────────────────────────────────────────────────
    try:
        page_text = await scrape_recipe_page(body.url)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Scraping failed: {exc}")

    # ── Step 2: Core extraction ──────────────────────────────────────────────
    try:
        core = await extract_recipe(page_text)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"LLM extraction failed: {exc}")

    ingredients = core.get("ingredients", [])
    title = core.get("title", "Unknown Recipe")
    cuisine = core.get("cuisine", "")

    # ── Step 3: Parallel enrichment ──────────────────────────────────────────
    try:
        nutrition, substitutions, shopping_list, related = await asyncio.gather(
            estimate_nutrition(title, ingredients),
            generate_substitutions(title, ingredients),
            generate_shopping_list(ingredients),
            suggest_related_recipes(title, cuisine, ingredients),
        )
    except Exception as exc:
        # Enrichment is best-effort; log and use empty defaults
        nutrition, substitutions, shopping_list, related = {}, [], {}, []
        print(f"[WARN] Enrichment partial failure: {exc}")

    # ── Step 4: Persist ──────────────────────────────────────────────────────
    recipe_data = {
        "url": body.url,
        "title": title,
        "cuisine": cuisine,
        "prep_time": core.get("prep_time"),
        "cook_time": core.get("cook_time"),
        "total_time": core.get("total_time"),
        "servings": core.get("servings"),
        "difficulty": core.get("difficulty"),
        "ingredients": ingredients,
        "instructions": core.get("instructions", []),
        "nutrition_estimate": nutrition,
        "substitutions": substitutions,
        "shopping_list": shopping_list,
        "related_recipes": related,
        "raw_text": page_text[:5000],  # store first 5 k chars for debug
    }

    recipe = create_recipe(db, recipe_data)
    return recipe


@router.get("/recipes", response_model=list[RecipeSummary])
def list_recipes(skip: int = 0, limit: int = 50, db: Session = Depends(get_db)):
    """Return all saved recipes as lightweight summaries (Tab 2 table)."""
    return get_all_recipes(db, skip=skip, limit=limit)


@router.get("/recipes/{recipe_id}", response_model=RecipeResponse)
def get_recipe(recipe_id: int, db: Session = Depends(get_db)):
    """Return a single full recipe by ID (for Details modal)."""
    recipe = get_recipe_by_id(db, recipe_id)
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
    return recipe


@router.delete("/recipes/{recipe_id}", status_code=204)
def remove_recipe(recipe_id: int, db: Session = Depends(get_db)):
    """Permanently delete a recipe from history."""
    deleted = delete_recipe(db, recipe_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Recipe not found")