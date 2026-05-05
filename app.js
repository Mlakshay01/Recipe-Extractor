/* ============================================================
   Recipe Extractor & Meal Planner — app.js
   Backend: FastAPI at http://127.0.0.1:8000
   ============================================================ */

const API = 'http://127.0.0.1:8000';

/* ── Utility helpers ─────────────────────────────────────────────────────── */

const $  = (sel, ctx = document) => ctx.querySelector(sel);
const $$ = (sel, ctx = document) => [...ctx.querySelectorAll(sel)];

function show(el)  { el?.classList.remove('hidden'); }
function hide(el)  { el?.classList.add('hidden'); }

function showError(el, msg) { el.textContent = msg; show(el); }
function hideError(el)      { hide(el); }

/* ── Normalise backend snake_case → frontend camelCase ───────────────────── */

function normalizeRecipe(r) {
  return {
    ...r,
    sourceURL:   r.url,
    prepTime:    r.prep_time,
    cookTime:    r.cook_time,
    totalTime:   r.total_time,
    steps:       r.instructions,
    nutrition:   r.nutrition_estimate,
    tags:        r.related_recipes || [],
    difficulty:  r.difficulty,
  };
}

/* ── API helpers ─────────────────────────────────────────────────────────── */

async function extractRecipe(url) {
  const res = await fetch(`${API}/extract`, {
    method:  'POST',
    headers: { 'Content-Type': 'application/json' },
    body:    JSON.stringify({ url }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err?.detail || 'Backend failed to extract recipe.');
  }
  return normalizeRecipe(await res.json());
}

async function fetchRecipes() {
  const res = await fetch(`${API}/recipes`);
  if (!res.ok) throw new Error('Failed to load recipes.');
  return await res.json(); // RecipeSummary[]
}

async function fetchRecipe(id) {
  const res = await fetch(`${API}/recipes/${id}`);
  if (!res.ok) throw new Error('Failed to load recipe.');
  return normalizeRecipe(await res.json());
}

async function removeRecipe(id) {
  await fetch(`${API}/recipes/${id}`, { method: 'DELETE' });
}

async function generateMealPlan(ids) {
  // ids must be integers — they come straight from DB, already numbers
  const res = await fetch(`${API}/meal-plan`, {
    method:  'POST',
    headers: { 'Content-Type': 'application/json' },
    body:    JSON.stringify({ recipe_ids: ids.map(Number) }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    const detail = Array.isArray(err?.detail)
      ? err.detail.map(d => d.msg).join(', ')
      : err?.detail || 'Meal plan generation failed.';
    throw new Error(detail);
  }
  return await res.json(); // MealPlanResponse
}

/* ── Render helpers ──────────────────────────────────────────────────────── */

function renderMetaPill(icon, label, value) {
  if (!value) return '';
  return `<span class="meta-pill">${icon} <strong>${label}</strong> ${value}</span>`;
}

const NUTRITION_LABELS = {
  calories: 'Calories', protein: 'Protein',
  carbs: 'Carbs', fat: 'Fat',
};

function renderRecipeCard(recipe, { showSave = false } = {}) {
  const ingredients = (recipe.ingredients || [])
    .map(i => {
      if (typeof i === 'string') return `<li>${i}</li>`;
      const qty  = i.quantity ? `${i.quantity} ` : '';
      const unit = i.unit     ? `${i.unit} `     : '';
      return `<li>${qty}${unit}${i.item}</li>`;
    }).join('');

  const steps = (recipe.steps || [])
    .map(s => `<li>${s}</li>`).join('');

  const nutrition = recipe.nutrition
    ? Object.entries(recipe.nutrition)
        .filter(([, v]) => v)
        .map(([k, v]) => `
          <div class="nutrition-cell">
            <span class="val">${v}</span>
            <span class="lbl">${NUTRITION_LABELS[k] || k}</span>
          </div>`)
        .join('')
    : '';

  return `
    <div class="card" style="padding-top:2.5rem">
      <h2>${recipe.title || 'Untitled Recipe'}</h2>

      <div class="recipe-meta">
        ${renderMetaPill('⏱', 'Prep',       recipe.prepTime)}
        ${renderMetaPill('🔥', 'Cook',       recipe.cookTime)}
        ${renderMetaPill('⏰', 'Total',      recipe.totalTime)}
        ${renderMetaPill('🍽', 'Serves',     recipe.servings)}
        ${renderMetaPill('🌍', 'Cuisine',    recipe.cuisine)}
        ${renderMetaPill('⚡', 'Difficulty', recipe.difficulty)}
        ${(recipe.tags || []).map(t => `<span class="meta-pill">🏷 ${t}</span>`).join('')}
      </div>

      <div class="recipe-grid">
        <div>
          <div class="recipe-section-title">Ingredients</div>
          <ul class="ingredients-list">${ingredients}</ul>
          ${nutrition ? `
            <div class="recipe-section-title" style="margin-top:1.5rem">Nutrition</div>
            <div class="nutrition-grid">${nutrition}</div>` : ''}
        </div>
        <div>
          <div class="recipe-section-title">Instructions</div>
          <ol class="steps-list">${steps}</ol>
        </div>
      </div>

      <div class="recipe-actions">
        ${showSave ? `<button class="btn-primary" id="saveRecipeBtn">✅ Saved to History</button>` : ''}
        ${recipe.sourceURL ? `
          <a href="${recipe.sourceURL}" target="_blank" rel="noopener">
            <button class="btn-secondary">↗ View Original</button>
          </a>` : ''}
      </div>
    </div>`;
}

function renderHistoryTable(recipes) {
  if (!recipes.length) {
    return `<p class="empty-msg">No saved recipes yet. Extract one to get started!</p>`;
  }

  const rows = recipes.map(r => `
    <tr>
      <td>
        <div class="recipe-name">${r.title || '—'}</div>
        ${r.url ? `<div style="font-size:.75rem;color:var(--ink-muted);margin-top:.2rem">
          ${new URL(r.url).hostname}</div>` : ''}
      </td>
      <td>${r.cuisine || '—'}</td>
      <td>${r.difficulty || '—'}</td>
      <td>${r.total_time || '—'}</td>
      <td>${r.servings || '—'}</td>
      <td>${new Date(r.created_at).toLocaleDateString()}</td>
      <td>
        <button class="btn-secondary view-recipe-btn" data-id="${r.id}">Details</button>
        <button class="btn-icon delete-recipe-btn" data-id="${r.id}" 
                title="Delete" style="margin-left:.3rem">🗑</button>
      </td>
    </tr>`).join('');

  return `
    <table class="recipe-table">
      <thead>
        <tr>
          <th>Recipe</th>
          <th>Cuisine</th>
          <th>Difficulty</th>
          <th>Time</th>
          <th>Serves</th>
          <th>Date</th>
          <th>Actions</th>
        </tr>
      </thead>
      <tbody>${rows}</tbody>
    </table>`;
}

function renderMealPlanResult(plan) {
  const shopping = Object.entries(plan.combined_shopping_list || {})
    .map(([cat, items]) => `
      <div class="shopping-category">
        <h4>${cat}</h4>
        <ul>${items.map(i => `<li>${i}</li>`).join('')}</ul>
      </div>`).join('');

  return `
    <div class="card">
      <h2 style="margin-bottom:1.25rem">🗓 Your Weekly Meal Plan</h2>
      <div class="meal-plan-text">${plan.meal_plan_text.replace(/\n/g, '<br>')}</div>
    </div>
    <div class="card shopping-section">
      <h3>🛒 Combined Shopping List</h3>
      ${shopping || '<p class="hint">No shopping list generated.</p>'}
    </div>`;
}

/* ── Tab navigation ──────────────────────────────────────────────────────── */

function initTabs() {
  $$('.tab-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const target = btn.dataset.tab;
      $$('.tab-btn').forEach(b => b.classList.remove('active'));
      $$('.tab-content').forEach(s => { s.classList.remove('active'); hide(s); });
      btn.classList.add('active');
      const section = $(`#tab-${target}`);
      section.classList.add('active');
      show(section);
      if (target === 'history')  renderHistory();
      if (target === 'mealplan') renderMealPlanSelector();
    });
  });
}

/* ── Extract tab ─────────────────────────────────────────────────────────── */

function initExtractTab() {
  const extractBtn = $('#extractBtn');
  const urlInput   = $('#urlInput');
  const spinner    = $('#loadingSpinner');
  const resultArea = $('#recipeResult');
  const errorEl    = $('#extractError');

  extractBtn.addEventListener('click', async () => {
    const url = urlInput.value.trim();
    if (!url) { showError(errorEl, 'Please enter a URL.'); return; }
    hideError(errorEl);
    hide(resultArea);
    resultArea.innerHTML = '';
    show(spinner);
    extractBtn.disabled = true;

    try {
      const recipe = await extractRecipe(url);
      // Recipe is already saved in DB by the backend — just display it
      resultArea.innerHTML = renderRecipeCard(recipe, { showSave: false });
      show(resultArea);
    } catch (err) {
      showError(errorEl, err.message);
    } finally {
      hide(spinner);
      extractBtn.disabled = false;
    }
  });

  urlInput.addEventListener('keydown', e => {
    if (e.key === 'Enter') extractBtn.click();
  });
}

/* ── History tab ─────────────────────────────────────────────────────────── */

async function renderHistory() {
  const wrap    = $('#historyTableWrap');
  const errorEl = $('#historyError');
  hideError(errorEl);

  try {
    const recipes = await fetchRecipes();
    wrap.innerHTML = renderHistoryTable(recipes);

    $$('.view-recipe-btn', wrap).forEach(btn => {
      btn.addEventListener('click', async () => {
        try {
          const recipe = await fetchRecipe(btn.dataset.id);
          openModal(renderRecipeCard(recipe, { showSave: false }));
        } catch (err) {
          showError(errorEl, err.message);
        }
      });
    });

    $$('.delete-recipe-btn', wrap).forEach(btn => {
      btn.addEventListener('click', async () => {
        if (!confirm('Delete this recipe?')) return;
        await removeRecipe(btn.dataset.id);
        renderHistory();
      });
    });
  } catch (err) {
    showError(errorEl, err.message);
  }
}

function initHistoryTab() {
  $('#refreshHistoryBtn').addEventListener('click', renderHistory);
}

/* ── Meal Planner tab ────────────────────────────────────────────────────── */

async function renderMealPlanSelector() {
  const selectorEl = $('#mealPlanSelector');
  try {
    const recipes = await fetchRecipes();
    selectorEl.innerHTML = recipes.length
      ? `<div class="checkbox-grid">${recipes.map(r => `
          <label class="recipe-checkbox-item">
            <input type="checkbox" name="meal_recipe" value="${r.id}" />
            <span class="cb-name">${r.title || 'Untitled'}</span>
          </label>`).join('')}</div>`
      : `<p class="empty-msg">No saved recipes yet. Extract one first!</p>`;
  } catch {
    selectorEl.innerHTML = `<p class="empty-msg">Failed to load recipes.</p>`;
  }
}

function initMealPlanTab() {
  const generateBtn = $('#generateMealPlanBtn');
  const resultArea  = $('#mealPlanResult');
  const errorEl     = $('#mealPlanError');

  generateBtn.addEventListener('click', async () => {
    // Collect checked IDs directly from checkboxes — these are DB integer IDs
    const ids = $$('input[name="meal_recipe"]:checked').map(c => Number(c.value));

    if (!ids.length) {
      showError(errorEl, 'Select at least one recipe.');
      return;
    }

    hideError(errorEl);
    hide(resultArea);
    resultArea.innerHTML = '';
    generateBtn.disabled = true;
    generateBtn.textContent = '⏳ Generating…';

    try {
      const plan = await generateMealPlan(ids);
      resultArea.innerHTML = renderMealPlanResult(plan);
      show(resultArea);
    } catch (err) {
      showError(errorEl, err.message);
    } finally {
      generateBtn.disabled = false;
      generateBtn.textContent = 'Generate Meal Plan';
    }
  });
}

/* ── Modal ───────────────────────────────────────────────────────────────── */

function openModal(html) {
  const overlay = $('#modalOverlay');
  const body    = $('#modalBody');
  body.innerHTML = html;
  show(overlay);
}

function initModal() {
  const overlay  = $('#modalOverlay');
  const closeBtn = $('#modalClose');

  closeBtn.addEventListener('click',   () => hide(overlay));
  overlay.addEventListener('click', e => { if (e.target === overlay) hide(overlay); });
  document.addEventListener('keydown', e => { if (e.key === 'Escape') hide(overlay); });
}

/* ── Bootstrap ───────────────────────────────────────────────────────────── */

document.addEventListener('DOMContentLoaded', () => {
  initTabs();
  initExtractTab();
  initHistoryTab();
  initMealPlanTab();
  initModal();
});