"""
models.py
SQLAlchemy ORM models.  All JSON-shaped data (ingredients, instructions, etc.)
is stored as PostgreSQL JSON columns so no extra join tables are needed.
"""

from datetime import datetime
from sqlalchemy import String, Integer, DateTime, JSON, Text
from sqlalchemy.orm import Mapped, mapped_column

from database import Base


class Recipe(Base):
    """Stores a fully extracted recipe along with all LLM-generated enrichments."""

    __tablename__ = "recipes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    url: Mapped[str] = mapped_column(String(2048), unique=True, index=True, nullable=False)

    # Core recipe fields
    title: Mapped[str] = mapped_column(String(512), nullable=True)
    cuisine: Mapped[str] = mapped_column(String(256), nullable=True)
    prep_time: Mapped[str] = mapped_column(String(64), nullable=True)
    cook_time: Mapped[str] = mapped_column(String(64), nullable=True)
    total_time: Mapped[str] = mapped_column(String(64), nullable=True)
    servings: Mapped[int] = mapped_column(Integer, nullable=True)
    difficulty: Mapped[str] = mapped_column(String(32), nullable=True)

    # JSON columns – lists / dicts stored as-is
    ingredients: Mapped[list] = mapped_column(JSON, nullable=True)       # [{quantity, unit, item}]
    instructions: Mapped[list] = mapped_column(JSON, nullable=True)      # [str]
    nutrition_estimate: Mapped[dict] = mapped_column(JSON, nullable=True) # {calories, protein, carbs, fat}
    substitutions: Mapped[list] = mapped_column(JSON, nullable=True)     # [str]
    shopping_list: Mapped[dict] = mapped_column(JSON, nullable=True)     # {category: [items]}
    related_recipes: Mapped[list] = mapped_column(JSON, nullable=True)   # [str]

    # Raw scraped text (kept for debugging / re-processing)
    raw_text: Mapped[str] = mapped_column(Text, nullable=True)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    def __repr__(self) -> str:
        return f"<Recipe id={self.id} title={self.title!r}>"