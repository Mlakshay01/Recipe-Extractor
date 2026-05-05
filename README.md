# Recipe Extractor & Meal Planner

A full-stack web application that accepts a recipe blog URL, scrapes the page, extracts structured recipe data using an LLM,  stores results in PostgreSQL, creates weekly meals from stored recipes and generates a shopping list.

---

## Tech Stack

| Component | Technology |
|-----------|------------|
| Backend   | FastAPI (Python) |
| Database  | PostgreSQL + SQLAlchemy |
| LLM       | Groq API (Llama 3.3 70B) via LangChain |
| Scraping  | httpx + BeautifulSoup |
| Frontend  | Vanilla HTML/CSS/JavaScript |



## Setup

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/recipe-extractor.git
cd recipe-extractor
```

### 2. Create and activate a virtual environment

```bash
python -m venv venv
source venv/bin/activate        # Mac/Linux
venv\Scripts\activate           # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Copy `.env.example` to `.env` and fill in your values:

```bash
cp .env.example .env
```

```env
DATABASE_URL=postgresql://postgres:yourpassword@localhost:5432/recipe_db
GROQ_API_KEY=your_groq_api_key_here

```

Get a free Groq API key at: https://console.groq.com

### 5. Create the PostgreSQL database

```bash
psql -U postgres -c "CREATE DATABASE recipe_db;"
```

### 6. Run the backend

```bash
uvicorn main:app --reload --port 8000
```

The API will be available at `http://127.0.0.1:8000`  
Interactive docs at `http://127.0.0.1:8000/docs`

### 7. Open the frontend

Open `frontend/index.html` with VS Code Live Server (port 5500), or any static file server.

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/extract` | Scrape URL, extract recipe via LLM, store in DB |
| `GET` | `/recipes` | List all saved recipes (summary) |
| `GET` | `/recipes/{id}` | Get full recipe by ID |
| `DELETE` | `/recipes/{id}` | Delete a recipe |
| `POST` | `/meal-plan` | Generate meal plan from saved recipe IDs |

### POST /extract


**Response:** Full `RecipeResponse` JSON (see `SAMPLE DATA/sample_data.txt`)

### POST /meal-plan

**Request:**
```json
{ "recipe_ids": [1, 2, 3] }
```

**Response:**
```json
{
  "recipes": [...],
  "combined_shopping_list": { "Dairy": ["butter", "cheese"], ... },
  "meal_plan_text": "WEEKLY MEAL PLAN\n..."
}
```

---

## Testing

Paste any of the URLs from `SAMPLE DATA/sample_data.txt` into Tab 1 and click **Extract Recipe**.

Tested recipe sites:
- allrecipes.com
- pinchofyum.com
- loveandlemons.com
- budgetbytes.com

---

## Prompt Design

All LLM prompts live in the `prompts/` folder as plain `.txt` files with LangChain `{variable}` placeholders.

| File | Purpose |
|------|---------|
| `extract_recipe.txt` | Extracts title, cuisine, timings, ingredients (quantity/unit/item), instructions, difficulty |
| `nutrition.txt` | Estimates calories, protein, carbs, fat per serving |
| `substitutions.txt` | Suggests 3 ingredient substitutions with reasons |
| `shopping_list.txt` | Groups ingredients into supermarket categories |
| `related_recipes.txt` | Suggests 3 complementary recipes |
| `meal_plan.txt` | Generates a 7-day meal plan from selected recipes |

Low temperature (0.2) is used across all calls to minimise hallucination and keep outputs grounded in the scraped content.