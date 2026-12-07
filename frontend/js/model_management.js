/**
 * model_management.js — ShopSmart Retail
 * Model info display, training trigger, SSE progress, comparison charts.
 */

'use strict';

function escHtml(s) { return String(s||'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;'); }

// Theme & Sidebar boilerplate
(function() {
  const t = localStorage.getItem('ss-theme') || 'light';
  document.documentElement.setAttribute('data-theme', t);
  function updateUI() {
    const cur = document.documentElement.getAttribute('data-theme');
    const icon = document.getElementById('themeIcon');
    const lbl  = document.querySelector('#themeToggle span');
    if (icon) icon.className = cur === 'dark' ? 'fas fa-sun' : 'fas fa-moon';
    if (lbl) lbl.textContent = cur === 'dark' ? 'Light Mode' : 'Dark Mode';
  }
  updateUI();
  document.addEventListener('DOMContentLoaded', () => {
    document.getElementById('themeToggle')?.addEventListener('click', () => {
      const c = document.documentElement.getAttribute('data-theme');
      const n = c === 'dark' ? 'light' : 'dark';
      localStorage.setItem('ss-theme', n); document.documentElement.setAttribute('data-theme', n); updateUI();
    });
    document.getElementById('sidebarToggle')?.addEventListener('click', () => document.getElementById('sidebar')?.classList.toggle('collapsed'));
    document.getElementById('mobileMenuBtn')?.addEventListener('click', () => document.getElementById('sidebar')?.classList.toggle('open'));
  });
})();

function isDark()  { return document.documentElement.getAttribute('data-theme') === 'dark'; }
function txtClr()  { return isDark() ? '#a0aec0' : '#718096'; }
function gridClr() { return isDark() ? 'rgba(255,255,255,0.06)' : 'rgba(0,0,0,0.06)'; }

let mmCharts = {};
let sseSource = null;

function showToast(msg, type='info') {
  const c = document.getElementById('toastContainer'); if (!c) return;
  const icons = { success:'fa-check-circle', error:'fa-times-circle', info:'fa-info-circle', warning:'fa-exclamation-triangle' };
  const t = document.createElement('div');
  t.className = `toast toast-${type}`;
  t.innerHTML = `<i class="fas ${icons[type]}"></i><span>${escHtml(msg)}</span>`;
  c.appendChild(t);
  setTimeout(() => { t.style.opacity='0'; t.style.transform='translateX(100%)'; t.style.transition='.3s'; setTimeout(()=>t.remove(),310); }, 4000);
}

// ── Load Model Info ───────────────────────────────────────────────────────────
async function loadModelInfo() {
  try {
    const res  = await fetch('/api/model/info');
    const json = await res.json();
    if (!json.success) return;
    const d = json.data;
    const cm = d.current_model;

    if (cm && cm.version !== 'N/A') {
      document.getElementById('modelAlgorithmName').textContent = cm.algorithm || 'N/A';
      document.getElementById('modelVersionTag').textContent    = `Version ${cm.version}`;
      document.getElementById('mm_accuracy').textContent  = cm.accuracy ? (cm.accuracy*100).toFixed(2)+'%' : '—';
      document.getElementById('mm_precision').textContent = cm.precision ? (cm.precision*100).toFixed(2)+'%' : '—';
      document.getElementById('mm_recall').textContent   = cm.recall ? (cm.recall*100).toFixed(2)+'%' : '—';
      document.getElementById('mm_f1').textContent       = cm.f1_score ? (cm.f1_score*100).toFixed(2)+'%' : '—';
      document.getElementById('mm_trainedAt').textContent  = cm.trained_at ? new Date(cm.trained_at).toLocaleString() : '—';
      document.getElementById('mm_trainSize').textContent  = cm.training_dataset_size?.toLocaleString() || '—';
      document.getElementById('mm_numCats').textContent    = cm.num_categories || '—';
      document.getElementById('mm_tfidf').textContent      = cm.tfidf_features?.toLocaleString() || '—';
      document.getElementById('modelStatusBadge').className = 'model-status-badge';
      document.getElementById('modelStatusBadge').innerHTML = '<i class="fas fa-circle"></i> Active';

      // Category tags
      renderCategoryTags(cm.categories || []);

      // Charts
      if (d.comparison) renderCompareChart(d.comparison);
      renderRadarChart(cm);
    } else {
      document.getElementById('modelAlgorithmName').textContent = 'No Model Trained';
      document.getElementById('modelVersionTag').textContent    = 'Train a model to get started';
    }

    // Version history table
    renderVersionTable(d.db_runs || []);
    document.getElementById('totalVersionsBadge').textContent = `${(d.db_runs||[]).length} versions`;
  } catch(e) { console.error('Model info error:', e); }
}

function renderCategoryTags(categories) {
  const wrap = document.getElementById('categoryTags');
  if (!wrap) return;
  if (!categories.length) { wrap.innerHTML = '<span class="loading-text">No categories yet.</span>'; return; }
  wrap.innerHTML = categories.map(c => `<span class="cat-tag"><i class="fas fa-tag"></i>${escHtml(c)}</span>`).join('');
}

function renderVersionTable(runs) {
  const tbody = document.getElementById('versionTable');
  if (!tbody) return;
  if (!runs.length) {
    tbody.innerHTML = '<tr><td colspan="9" class="empty-row">No training runs recorded. Train the first model to begin.</td></tr>';
    return;
  }
  tbody.innerHTML = runs.map(r => {
    const statusBadge = r.status === 'active'
      ? '<span class="status-badge badge-active"><i class="fas fa-circle" style="font-size:.5rem"></i> Active</span>'
      : '<span class="status-badge badge-inactive">Inactive</span>';
    return `<tr>
      <td><span class="version-pill">${escHtml(r.version)}</span></td>
      <td>${escHtml(r.algorithm)}</td>
      <td>${r.accuracy ? (r.accuracy*100).toFixed(2)+'%' : '—'}</td>
      <td>${r.precision_score ? (r.precision_score*100).toFixed(2)+'%' : '—'}</td>
      <td>${r.recall_score ? (r.recall_score*100).toFixed(2)+'%' : '—'}</td>
      <td>${r.f1_score ? (r.f1_score*100).toFixed(2)+'%' : '—'}</td>
      <td>${r.training_size?.toLocaleString() || '—'}</td>
      <td class="text-muted text-sm">${r.trained_at ? new Date(r.trained_at).toLocaleString() : '—'}</td>
      <td>${statusBadge}</td>
    </tr>`;
  }).join('');
}

// ── Charts ─────────────────────────────────────────────────────────────────────
function renderCompareChart(comparison) {
  const ctx = document.getElementById('mmCompareChart');
  if (!ctx) return;
  if (mmCharts.compare) mmCharts.compare.destroy();
  const nb = comparison.naive_bayes;
  const lr = comparison.logistic_regression;
  const metrics = ['Accuracy','Precision','Recall','F1 Score'];
  mmCharts.compare = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: metrics,
      datasets: [
        { label: 'Naive Bayes', data: [nb.accuracy, nb.precision, nb.recall, nb.f1_score], backgroundColor: 'rgba(67,97,238,0.8)', borderRadius: 7 },
        { label: 'Logistic Regression', data: [lr.accuracy, lr.precision, lr.recall, lr.f1_score], backgroundColor: 'rgba(247,37,133,0.8)', borderRadius: 7 }
      ]
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      plugins: { legend: { labels: { color: txtClr() } } },
      scales: {
        x: { ticks: { color: txtClr() }, grid: { display: false } },
        y: { min:0, max:1, ticks: { color: txtClr(), callback: v => (v*100).toFixed(0)+'%' }, grid: { color: gridClr() } }
      }
    }
  });
}

function renderRadarChart(cm) {
  const ctx = document.getElementById('radarChart');
  if (!ctx) return;
  if (mmCharts.radar) mmCharts.radar.destroy();
  mmCharts.radar = new Chart(ctx, {
    type: 'radar',
    data: {
      labels: ['Accuracy','Precision','Recall','F1 Score'],
      datasets: [{
        label: cm.algorithm, fill: true,
        data: [cm.accuracy, cm.precision, cm.recall, cm.f1_score],
        backgroundColor: 'rgba(67,97,238,0.2)',
        borderColor: '#4361ee', pointBackgroundColor: '#4361ee'
      }]
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      plugins: { legend: { labels: { color: txtClr() } } },
      scales: { r: { min:0, max:1, ticks: { stepSize:.2, color:txtClr(), font:{size:9} }, grid: { color: gridClr() }, pointLabels: { color: txtClr(), font:{size:10} } } }
    }
  });
}

// ── Training ──────────────────────────────────────────────────────────────────
async function startTraining() {
  const btn = document.getElementById('trainBtn');
  btn.disabled = true;
  btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Starting...';

  try {
    const res  = await fetch('/api/model/train', { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({}) });
    const json = await res.json();

    if (json.success) {
      document.getElementById('trainingProgressWrap').style.display = 'block';
      document.getElementById('trainingResult').style.display = 'none';
      document.getElementById('trainingStatusPill').style.display = 'flex';
      appendLog('Training started...');
      listenToProgress();
    } else {
      btn.disabled = false;
      btn.innerHTML = '<i class="fas fa-play"></i> Train New Model';
      showToast(json.message, 'warning');
    }
  } catch(e) {
    btn.disabled = false;
    btn.innerHTML = '<i class="fas fa-play"></i> Train New Model';
    showToast('Could not start training. Is the server running?', 'error');
  }
}

function listenToProgress() {
  if (sseSource) sseSource.close();
  sseSource = new EventSource('/api/model/training/progress');

  sseSource.onmessage = (e) => {
    try {
      const data = JSON.parse(e.data);
      if (data.heartbeat) return;

      updateProgress(data.stage, data.progress, data.message);
      appendLog(`[${data.stage}] ${data.message}`);

      if (data.stage === 'complete') {
        sseSource.close();
        onTrainingComplete(data.message);
      } else if (data.stage === 'error') {
        sseSource.close();
        onTrainingError(data.message);
      }
    } catch(err) {}
  };

  sseSource.onerror = () => {
    sseSource.close();
    // Poll status as fallback
    pollTrainingStatus();
  };
}

function updateProgress(stage, progress, message) {
  const fill  = document.getElementById('trainingProgressFill');
  const pct   = document.getElementById('trainingPct');
  const stageEl = document.getElementById('trainingStage');
  if (fill) fill.style.width = progress + '%';
  if (pct)  pct.textContent = progress + '%';
  if (stageEl) stageEl.textContent = message;
}

function appendLog(msg) {
  const log = document.getElementById('trainingLog');
  if (!log) return;
  const entry = document.createElement('div');
  entry.className = 'log-entry';
  entry.textContent = `[${new Date().toLocaleTimeString()}] ${msg}`;
  log.appendChild(entry);
  log.scrollTop = log.scrollHeight;
}

async function pollTrainingStatus() {
  const interval = setInterval(async () => {
    try {
      const res  = await fetch('/api/model/training/status');
      const json = await res.json();
      if (!json.success) return;
      const state = json.data;
      updateProgress(state.stage, state.progress, state.message);
      if (!state.is_training) {
        clearInterval(interval);
        if (state.result) onTrainingComplete(state.result.message);
        else if (state.error) onTrainingError(state.error);
      }
    } catch(e) { clearInterval(interval); }
  }, 2000);
}

function onTrainingComplete(message) {
  const btn = document.getElementById('trainBtn');
  btn.disabled = false;
  btn.innerHTML = '<i class="fas fa-play"></i> Train New Model';
  document.getElementById('trainingStatusPill').style.display = 'none';
  updateProgress('complete', 100, 'Training complete!');

  const result = document.getElementById('trainingResult');
  const banner = document.getElementById('resultBanner');
  result.style.display = 'block';
  banner.className = 'result-banner success';
  banner.innerHTML = `<i class="fas fa-check-circle"></i> ${escHtml(message)}`;

  showToast('Model training complete!', 'success');
  setTimeout(loadModelInfo, 1000);
}

function onTrainingError(message) {
  const btn = document.getElementById('trainBtn');
  btn.disabled = false;
  btn.innerHTML = '<i class="fas fa-play"></i> Train New Model';
  document.getElementById('trainingStatusPill').style.display = 'none';

  const result = document.getElementById('trainingResult');
  const banner = document.getElementById('resultBanner');
  result.style.display = 'block';
  banner.className = 'result-banner error';
  banner.innerHTML = `<i class="fas fa-times-circle"></i> Training failed: ${escHtml(message)}`;
  showToast('Training failed: ' + message, 'error');
}

async function evaluateModel() {
  showToast('Running evaluation... This may take a moment.', 'info');
  try {
    const res  = await fetch('/api/model/info');
    const json = await res.json();
    if (json.success) {
      showToast('Evaluation complete. Check Analytics for charts.', 'success');
      window.location.href = '/analytics';
    }
  } catch(e) { showToast('Evaluation failed', 'error'); }
}

// ── Init ───────────────────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  loadModelInfo();
});
