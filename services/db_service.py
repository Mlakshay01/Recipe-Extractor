"""
services/db_service.py
Thin CRUD helpers on top of SQLAlchemy.
Keeps all DB logic out of the routers.
"""

from sqlalchemy.orm import Session

from models import Recipe


def get_recipe_by_url(db: Session, url: str) -> Recipe | None:
    """Return an existing Recipe row for *url*, or None."""
    return db.query(Recipe).filter(Recipe.url == url).first()


def get_recipe_by_id(db: Session, recipe_id: int) -> Recipe | None:
    """Return a Recipe by primary key, or None."""
    return db.query(Recipe).filter(Recipe.id == recipe_id).first()


def get_all_recipes(db: Session, skip: int = 0, limit: int = 100) -> list[Recipe]:
    """Return all recipes ordered by newest first."""
    return (
        db.query(Recipe)
        .order_by(Recipe.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


def create_recipe(db: Session, data: dict) -> Recipe:
    """Insert a new Recipe row and return it."""
    recipe = Recipe(**data)
    db.add(recipe)
    db.commit()
    db.refresh(recipe)
    return recipe


def update_recipe(db: Session, recipe: Recipe, data: dict) -> Recipe:
    """Update fields on an existing Recipe row."""
    for key, value in data.items():
        setattr(recipe, key, value)
    db.commit()
    db.refresh(recipe)
    return recipe


def delete_recipe(db: Session, recipe_id: int) -> bool:
    """Delete a recipe. Returns True if deleted, False if not found."""
    recipe = get_recipe_by_id(db, recipe_id)
    if not recipe:
        return False
    db.delete(recipe)
    db.commit()
    return True