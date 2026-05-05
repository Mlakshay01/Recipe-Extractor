"""
main.py
FastAPI application entry point.
- Registers routers
- Creates DB tables on startup
- Configures CORS
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from database import Base, engine
from models import Recipe  # noqa: F401 – import so metadata is populated
from routers import recipes as recipe_router
from routers import meal_planner as meal_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Create all DB tables before the app starts accepting requests."""
    Base.metadata.create_all(bind=engine)
    print("✅  Database tables ready.")
    yield
    print("🛑  Shutting down.")


app = FastAPI(
    title="Recipe Extractor & Meal Planner API",
    description=(
        "Scrapes recipe blog URLs, extracts structured data via Groq LLM, "
        "and stores results in PostgreSQL."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# ── CORS ────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        settings.frontend_origin,
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5500",       # ← add this
        "http://127.0.0.1:5500",       # ← and this
        "null",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# ── Routers ──────────────────────────────────────────────────────────────────
app.include_router(recipe_router.router)
app.include_router(meal_router.router)


@app.get("/", tags=["Health"])
def health_check():
    return {"status": "ok", "message": "Recipe Extractor API is running 🍽️"}