"""
routers/meal_planner.py
Endpoint:
  POST /meal-plan  – given a list of saved recipe IDs, merge shopping lists
                     and generate a natural-language meal plan with Groq.
"""

from collections import defaultdict

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from schemas import MealPlanRequest, MealPlanResponse, RecipeSummary
from services.db_service import get_recipe_by_id
from services.llm_service import generate_meal_plan

router = APIRouter(tags=["Meal Planner"])


def _merge_shopping_lists(shopping_lists: list[dict]) -> dict[str, list[str]]:
    """
    Merge multiple per-recipe shopping lists into one combined list.
    Duplicates within a category are deduplicated (case-insensitive).
    """
    merged: dict[str, set[str]] = defaultdict(set)
    for sl in shopping_lists:
        for category, items in sl.items():
            for item in items:
                merged[category.lower()].add(item.lower())

    # Convert sets back to sorted lists for a clean response
    return {cat: sorted(items) for cat, items in sorted(merged.items())}


@router.post("/meal-plan", response_model=MealPlanResponse)
async def create_meal_plan(body: MealPlanRequest, db: Session = Depends(get_db)):
    """
    Accepts a list of recipe IDs, fetches them from the DB,
    merges their shopping lists, and asks Groq to write a meal plan.
    """
    recipes = []
    for rid in body.recipe_ids:
        recipe = get_recipe_by_id(db, rid)
        if not recipe:
            raise HTTPException(status_code=404, detail=f"Recipe ID {rid} not found")
        recipes.append(recipe)

    # Merge shopping lists
    shopping_lists = [r.shopping_list or {} for r in recipes]
    combined = _merge_shopping_lists(shopping_lists)

    # Build lightweight dicts for the LLM prompt
    recipe_dicts = [
        {
            "title": r.title,
            "servings": r.servings,
            "cuisine": r.cuisine,
            "difficulty": r.difficulty,
        }
        for r in recipes
    ]

    try:
        meal_plan_text = await generate_meal_plan(recipe_dicts)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Meal plan generation failed: {exc}")

    return MealPlanResponse(
        recipes=[RecipeSummary.model_validate(r) for r in recipes],
        combined_shopping_list=combined,
        meal_plan_text=meal_plan_text,
    )