"""
schemas.py
Pydantic v2 schemas used for request validation and response serialisation.
"""

from datetime import datetime
from typing import Any
from pydantic import BaseModel, field_validator


# ---------------------------------------------------------------------------
# Request schemas
# ---------------------------------------------------------------------------

class ExtractRequest(BaseModel):
    """Body for POST /extract"""
    url: str  # kept as plain str so we can return clean error messages

    @field_validator("url")
    @classmethod
    def must_be_http(cls, v: str) -> str:
        if not v.startswith(("http://", "https://")):
            raise ValueError("URL must start with http:// or https://")
        return v.strip()


class MealPlanRequest(BaseModel):
    """Body for POST /meal-plan"""
    recipe_ids: list[int]

    @field_validator("recipe_ids")
    @classmethod
    def at_least_one(cls, v: list[int]) -> list[int]:
        if len(v) < 1:
            raise ValueError("Provide at least one recipe_id")
        return v


# ---------------------------------------------------------------------------
# Sub-schemas (nested inside RecipeResponse)
# ---------------------------------------------------------------------------

class Ingredient(BaseModel):
    quantity: str | None = None
    unit: str | None = None
    item: str


class NutritionEstimate(BaseModel):
    calories: int | None = None
    protein: str | None = None
    carbs: str | None = None
    fat: str | None = None


# ---------------------------------------------------------------------------
# Response schemas
# ---------------------------------------------------------------------------

class RecipeResponse(BaseModel):
    """Full recipe returned by /extract and /recipes/{id}"""

    model_config = {"from_attributes": True}  # allow ORM objects

    id: int
    url: str
    title: str | None
    cuisine: str | None
    prep_time: str | None
    cook_time: str | None
    total_time: str | None
    servings: int | None
    difficulty: str | None
    ingredients: list[Ingredient] | None
    instructions: list[str] | None
    nutrition_estimate: NutritionEstimate | None
    substitutions: list[str] | None
    shopping_list: dict | None
    related_recipes: list[str] | None
    created_at: datetime


class RecipeSummary(BaseModel):
    """Lightweight row used in the history table (Tab 2)."""

    model_config = {"from_attributes": True}

    id: int
    url: str
    title: str | None
    cuisine: str | None
    difficulty: str | None
    total_time: str | None  
    servings: int | None  
    created_at: datetime


class MealPlanResponse(BaseModel):
    """Response for POST /meal-plan"""
    recipes: list[RecipeSummary]
    combined_shopping_list: dict[str, list[str]]
    meal_plan_text: str