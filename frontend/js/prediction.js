/**
 * prediction.js — ShopSmart Retail
 * Live prediction, top-3 display, confidence bar, example chips, polling stats.
 */

'use strict';

const EXAMPLES = [
  { title: 'Samsung Galaxy S23 Smartphone', desc: 'Latest 5G smartphone with 200MP camera and 5000mAh battery' },
  { title: 'Nike Air Max Running Shoes',    desc: 'Lightweight running shoes with air cushion sole and breathable mesh' },
  { title: 'Instant Pot 7-in-1 Pressure Cooker', desc: 'Multi-use electric pressure cooker for quick and easy meals' },
  { title: 'Atomic Habits by James Clear', desc: 'Best-selling book about building good habits and breaking bad ones' },
  { title: 'Dyson V15 Cordless Vacuum',    desc: 'Powerful cordless vacuum with laser detection and HEPA filtration' },
  { title: 'Optimum Nutrition Whey Protein', desc: 'High-protein supplement for muscle building and post-workout recovery' },
  { title: 'LEGO Technic Bugatti Chiron',  desc: 'Advanced building set with working engine and suspension system' },
  { title: 'Royal Canin Dog Food',          desc: 'Breed specific dry dog food for optimal health and nutrition' },
];

const CATEGORY_ICONS = {
  'Electronics': 'fa-microchip', 'Clothing': 'fa-tshirt', 'Home & Kitchen': 'fa-utensils',
  'Books': 'fa-book', 'Sports & Fitness': 'fa-dumbbell', 'Beauty & Personal Care': 'fa-spa',
  'Toys & Games': 'fa-gamepad', 'Automotive': 'fa-car', 'Health & Wellness': 'fa-heartbeat',
  'Office Products': 'fa-briefcase', 'Food & Grocery': 'fa-apple-alt', 'Pet Supplies': 'fa-paw',
};

function escHtml(s) { return String(s||'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;'); }

// ── Theme & Sidebar ────────────────────────────────────────────────────────────
function applyTheme() {
  const t = localStorage.getItem('ss-theme') || 'light';
  document.documentElement.setAttribute('data-theme', t);
  const icon = document.getElementById('themeIcon');
  const lbl  = document.querySelector('#themeToggle span');
  if (icon) icon.className = t === 'dark' ? 'fas fa-sun' : 'fas fa-moon';
  if (lbl) lbl.textContent = t === 'dark' ? 'Light Mode' : 'Dark Mode';
}
function initCommon() {
  applyTheme();
  document.getElementById('themeToggle')?.addEventListener('click', () => {
    const c = document.documentElement.getAttribute('data-theme');
    const n = c === 'dark' ? 'light' : 'dark';
    localStorage.setItem('ss-theme', n);
    document.documentElement.setAttribute('data-theme', n);
    applyTheme();
  });
  const sb = document.getElementById('sidebar');
  document.getElementById('sidebarToggle')?.addEventListener('click', () => sb?.classList.toggle('collapsed'));
  document.getElementById('mobileMenuBtn')?.addEventListener('click', () => sb?.classList.toggle('open'));
}

// ── Character counter ─────────────────────────────────────────────────────────
function initCharCounter() {
  const ta = document.getElementById('productDesc');
  const counter = document.getElementById('descCount');
  if (ta && counter) {
    ta.addEventListener('input', () => { counter.textContent = ta.value.length; });
  }
}

// ── Example chips ──────────────────────────────────────────────────────────────
function initExamples() {
  const container = document.getElementById('exampleChips');
  if (!container) return;
  EXAMPLES.forEach(ex => {
    const chip = document.createElement('button');
    chip.className = 'example-chip';
    chip.textContent = ex.title.split(' ').slice(0,3).join(' ') + '…';
    chip.title = ex.title;
    chip.addEventListener('click', () => {
      document.getElementById('productTitle').value = ex.title;
      document.getElementById('productDesc').value  = ex.desc;
      document.getElementById('descCount').textContent = ex.desc.length;
    });
    container.appendChild(chip);
  });
}

// ── Prediction Core ───────────────────────────────────────────────────────────
let isLoading = false;

async function runPrediction() {
  if (isLoading) return;
  const title = document.getElementById('productTitle').value.trim();
  const desc  = document.getElementById('productDesc').value.trim();

  if (!title) {
    shakeInput('productTitle');
    showInlineError('Product title is required.');
    return;
  }

  setLoadingState(true);
  hideAll();
  show('resultLoading');

  try {
    const res  = await fetch('/api/predict', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ product_title: title, description: desc })
    });
    const json = await res.json();

    if (json.success && json.data) {
      const d = json.data;
      displayResult(d);
      refreshStats();
      refreshRecentPredictions();
    } else {
      showError(json.message || 'Prediction failed. Ensure the model is trained.');
    }
  } catch (e) {
    showError('Could not connect to the server. Please ensure Flask is running.');
  } finally {
    setLoadingState(false);
  }
}

function displayResult(d) {
  hideAll();
  show('resultContent');

  // Category name + icon
  const catName = d.predicted_category || 'Unknown';
  document.getElementById('resultCategory').textContent = catName;
  const iconEl = document.getElementById('resultIcon').querySelector('i');
  const iconClass = CATEGORY_ICONS[catName] || 'fa-tag';
  iconEl.className = `fas ${iconClass}`;

  // Confidence
  const confPct = (d.confidence * 100).toFixed(2);
  document.getElementById('resultConfidence').textContent = d.confidence_pct || confPct + '%';

  // Confidence bar colour
  const fill = document.getElementById('confidenceBarFill');
  const pct  = Math.round(d.confidence * 100);
  fill.style.width = pct + '%';
  fill.style.background = d.confidence >= 0.85 ? 'linear-gradient(90deg,#2ec4b6,#06d6a0)'
    : d.confidence >= 0.65 ? 'linear-gradient(90deg,#f9a825,#f4511e)'
    : 'linear-gradient(90deg,#ef233c,#c1121f)';

  // Timestamp
  const ts = d.timestamp ? new Date(d.timestamp).toLocaleString() : new Date().toLocaleString();
  document.getElementById('predTimestamp').textContent = ts;

  // Top predictions
  renderTopPredictions(d.top_predictions || []);

  // Store for copy
  window._lastPrediction = d;
}

function renderTopPredictions(tops) {
  const container = document.getElementById('topPredList');
  if (!container) return;
  const max = tops[0]?.confidence || 1;
  container.innerHTML = tops.map((p, i) => `
    <div class="top-pred-item">
      <div class="top-pred-rank ${i === 0 ? 'rank-1' : ''}">${i+1}</div>
      <div class="top-pred-name">${escHtml(p.category)}</div>
      <div class="top-pred-bar"><div class="top-pred-bar-fill" style="width:${(p.confidence/max*100).toFixed(0)}%"></div></div>
      <div class="top-pred-pct">${(p.confidence*100).toFixed(1)}%</div>
    </div>
  `).join('');
}

// ── Stats Row ─────────────────────────────────────────────────────────────────
async function refreshStats() {
  try {
    const [statsRes, modelRes] = await Promise.all([
      fetch('/api/history/stats'),
      fetch('/api/model/info')
    ]);
    const stats = await statsRes.json();
    const model = await modelRes.json();

    if (stats.success) {
      const d = stats.data;
      document.getElementById('totalPredStat').textContent = d.total_predictions?.toLocaleString() || '0';
      document.getElementById('avgConfStat').textContent   = d.avg_confidence ? (d.avg_confidence*100).toFixed(1)+'%' : '—';
      const topCat = Object.entries(d.by_category||{}).sort((a,b)=>b[1]-a[1])[0];
      document.getElementById('topCatStat').textContent    = topCat ? topCat[0] : '—';
    }
    if (model.success) {
      const acc = model.data?.current_model?.accuracy;
      document.getElementById('modelAccStat').textContent  = acc ? (acc*100).toFixed(2)+'%' : '—';
      const ver = model.data?.current_model?.version;
      const sp  = document.getElementById('modelStatusText');
      if (sp) sp.textContent = ver ? `Model ${ver} Active` : 'No Model Trained';
    }
  } catch (e) {}
}

async function refreshRecentPredictions() {
  try {
    const res  = await fetch('/api/history?page=1&per_page=5&sort_by=created_at&sort_order=desc');
    const json = await res.json();
    if (!json.success) return;
    const tbody = document.getElementById('recentPredMini');
    if (!tbody) return;
    const rows = json.data.predictions;
    if (!rows.length) { tbody.innerHTML = '<tr><td colspan="4" class="empty-row">No predictions yet.</td></tr>'; return; }
    tbody.innerHTML = rows.map(r => {
      const conf = (r.confidence*100).toFixed(1)+'%';
      const cls  = r.confidence>=0.85?'conf-high':r.confidence>=0.65?'conf-med':'conf-low';
      const dt   = r.created_at ? new Date(r.created_at).toLocaleTimeString() : '—';
      return `<tr>
        <td><div class="cell-title">${escHtml(r.product_title)}</div></td>
        <td><span class="category-pill">${escHtml(r.predicted_category)}</span></td>
        <td><span class="conf-badge ${cls}">${conf}</span></td>
        <td class="text-muted text-sm">${dt}</td>
      </tr>`;
    }).join('');
  } catch(e) {}
}

// ── Helpers ───────────────────────────────────────────────────────────────────
function setLoadingState(loading) {
  isLoading = loading;
  const btn = document.getElementById('predictBtn');
  if (btn) {
    btn.disabled = loading;
    btn.innerHTML = loading
      ? '<i class="fas fa-spinner fa-spin"></i> Analyzing...'
      : '<i class="fas fa-magic"></i> Predict Category';
  }
}

function hideAll() {
  ['resultPlaceholder','resultContent','resultLoading','resultError'].forEach(id => hide(id));
}
function show(id) { const el = document.getElementById(id); if (el) el.style.display = ''; }
function hide(id) { const el = document.getElementById(id); if (el) el.style.display = 'none'; }

function showError(msg) {
  hideAll();
  show('resultError');
  const msgEl = document.getElementById('errorMessage');
  if (msgEl) msgEl.textContent = msg;
}

function showInlineError(msg) {
  const el = document.getElementById('productTitle');
  if (el) { el.style.borderColor = 'var(--danger)'; setTimeout(() => el.style.borderColor = '', 2000); }
}

function shakeInput(id) {
  const el = document.getElementById(id);
  if (!el) return;
  el.style.animation = 'shake .4s';
  setTimeout(() => el.style.animation = '', 420);
}

function clearForm() {
  document.getElementById('productTitle').value = '';
  document.getElementById('productDesc').value  = '';
  document.getElementById('descCount').textContent = '0';
  hideAll();
  show('resultPlaceholder');
  window._lastPrediction = null;
  const btn = document.getElementById('predictBtn');
  if (btn) { btn.disabled = false; btn.innerHTML = '<i class="fas fa-magic"></i> Predict Category'; }
}

function clearError() { hideAll(); show('resultPlaceholder'); }

function copyResult() {
  if (!window._lastPrediction) return;
  const d = window._lastPrediction;
  const text = `Product: ${d.input?.title}\nCategory: ${d.predicted_category}\nConfidence: ${d.confidence_pct}\nTimestamp: ${d.timestamp}`;
  navigator.clipboard.writeText(text).then(() => alert('Copied to clipboard!'));
}

// Allow Enter key on title to trigger prediction
document.addEventListener('DOMContentLoaded', () => {
  initCommon();
  initCharCounter();
  initExamples();
  refreshStats();
  refreshRecentPredictions();

  document.getElementById('productTitle')?.addEventListener('keydown', e => {
    if (e.key === 'Enter') runPrediction();
  });
});
