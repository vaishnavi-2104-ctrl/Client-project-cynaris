/**
 * analytics.js — ShopSmart Retail
 * Model comparison charts, per-category table, confusion matrix, version history.
 */

'use strict';

function escHtml(s) { return String(s||'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;'); }
function isDark()  { return document.documentElement.getAttribute('data-theme') === 'dark'; }
function txtClr()  { return isDark() ? '#a0aec0' : '#718096'; }
function gridClr() { return isDark() ? 'rgba(255,255,255,0.06)' : 'rgba(0,0,0,0.06)'; }

const COLORS = ['#4361ee','#7209b7','#f72585','#4cc9f0','#2ec4b6','#f9a825','#ef233c','#80ffdb','#b5179e','#560bad','#3a0ca3','#06d6a0'];

function applyTheme() {
  const t = localStorage.getItem('ss-theme') || 'light';
  document.documentElement.setAttribute('data-theme', t);
  const icon = document.getElementById('themeIcon');
  const lbl  = document.querySelector('#themeToggle span');
  if (icon) icon.className = t === 'dark' ? 'fas fa-sun' : 'fas fa-moon';
  if (lbl) lbl.textContent = t === 'dark' ? 'Light Mode' : 'Dark Mode';
}

let charts = {};

async function loadAnalyticsSummary() {
  try {
    const res  = await fetch('/api/analytics/summary');
    const json = await res.json();
    if (!json.success) return;
    const d = json.data;
    const cm = d.current_model;

    // KPIs
    el('aAccuracy', cm.accuracy ? (cm.accuracy*100).toFixed(2)+'%' : 'N/A');
    el('aPrecision', cm.precision ? (cm.precision*100).toFixed(2)+'%' : 'N/A');
    el('aRecall',   cm.recall ? (cm.recall*100).toFixed(2)+'%' : 'N/A');
    el('aF1',       cm.f1_score ? (cm.f1_score*100).toFixed(2)+'%' : 'N/A');

    // Charts
    renderModelCompareChart(d.model_comparison);
    renderPRChart(d.per_category);
    renderF1Chart(d.per_category);
    renderPredDistChart(d.prediction_stats?.by_category || {});

    // Tables
    renderPerCatTable(d.per_category);
    renderVersionHistory(d.version_history);
  } catch(e) { console.error('Analytics load error:', e); }
}

function el(id, val) {
  const e = document.getElementById(id);
  if (e) e.textContent = val;
}

function renderModelCompareChart(comparison) {
  const ctx = document.getElementById('modelCompareChart');
  if (!ctx || !comparison) return;
  if (charts.compare) charts.compare.destroy();
  const nb = comparison.naive_bayes;
  const lr = comparison.logistic_regression;
  const metrics = ['Accuracy','Precision','Recall','F1 Score'];
  const nbVals  = [nb.accuracy, nb.precision, nb.recall, nb.f1_score];
  const lrVals  = [lr.accuracy, lr.precision, lr.recall, lr.f1_score];

  charts.compare = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: metrics,
      datasets: [
        { label: 'Naive Bayes', data: nbVals, backgroundColor: 'rgba(67,97,238,0.8)', borderRadius: 6 },
        { label: 'Logistic Regression', data: lrVals, backgroundColor: 'rgba(247,37,133,0.8)', borderRadius: 6 }
      ]
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      plugins: { legend: { labels: { color: txtClr() } } },
      scales: {
        x: { ticks: { color: txtClr() }, grid: { display: false } },
        y: { min: 0, max: 1, ticks: { color: txtClr(), callback: v => (v*100).toFixed(0)+'%' }, grid: { color: gridClr() } }
      }
    }
  });
}

function renderPRChart(perCat) {
  const ctx = document.getElementById('prChart');
  if (!ctx || !perCat || !Object.keys(perCat).length) return;
  if (charts.pr) charts.pr.destroy();
  const cats = Object.keys(perCat).slice(0, 10);
  const prec = cats.map(c => perCat[c].precision);
  const rec  = cats.map(c => perCat[c].recall);
  charts.pr = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: cats,
      datasets: [
        { label: 'Precision', data: prec, backgroundColor: 'rgba(67,97,238,0.75)', borderRadius: 4 },
        { label: 'Recall',    data: rec,  backgroundColor: 'rgba(46,196,182,0.75)', borderRadius: 4 }
      ]
    },
    options: {
      responsive: true, maintainAspectRatio: false, indexAxis: 'y',
      plugins: { legend: { labels: { color: txtClr(), font:{size:10} } } },
      scales: {
        x: { min:0, max:1, ticks: { color:txtClr(), callback: v=>(v*100).toFixed(0)+'%', font:{size:9} }, grid: { color:gridClr() } },
        y: { ticks: { color:txtClr(), font:{size:9} }, grid: { display:false } }
      }
    }
  });
}

function renderF1Chart(perCat) {
  const ctx = document.getElementById('f1Chart');
  if (!ctx || !perCat || !Object.keys(perCat).length) return;
  if (charts.f1) charts.f1.destroy();
  const sorted  = Object.entries(perCat).sort((a,b) => a[1].f1_score - b[1].f1_score);
  const cats    = sorted.map(x => x[0]);
  const f1Vals  = sorted.map(x => x[1].f1_score);
  const bgColors = f1Vals.map(v => v >= 0.88 ? 'rgba(46,196,182,0.8)' : v >= 0.75 ? 'rgba(67,97,238,0.75)' : 'rgba(239,35,60,0.75)');

  charts.f1 = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: cats,
      datasets: [{ label: 'F1 Score', data: f1Vals, backgroundColor: bgColors, borderRadius: 5 }]
    },
    options: {
      responsive: true, maintainAspectRatio: false, indexAxis: 'y',
      plugins: { legend: { display: false },
        annotation: { annotations: { line1: { type:'line', xMin:0.80, xMax:0.80, borderColor:'red', borderWidth:1.5, borderDash:[5,5] } } }
      },
      scales: {
        x: { min:0, max:1, ticks: { color:txtClr(), callback: v=>(v*100).toFixed(0)+'%', font:{size:10} }, grid: { color:gridClr() } },
        y: { ticks: { color:txtClr(), font:{size:10} }, grid: { display:false } }
      }
    }
  });
}

function renderPredDistChart(byCat) {
  const ctx = document.getElementById('predDistChart');
  if (!ctx) return;
  if (charts.predDist) charts.predDist.destroy();
  if (!Object.keys(byCat).length) {
    ctx.parentElement.innerHTML = '<div class="conf-matrix-placeholder" style="min-height:200px"><i class="fas fa-bolt" style="font-size:2rem;opacity:.2"></i><p>No predictions yet.</p></div>';
    return;
  }
  const labels = Object.keys(byCat);
  const values = Object.values(byCat);
  charts.predDist = new Chart(ctx, {
    type: 'doughnut',
    data: { labels, datasets: [{ data: values, backgroundColor: COLORS.slice(0, labels.length), borderWidth: 2, borderColor: isDark() ? '#1a1d2e' : '#fff' }] },
    options: {
      responsive: true, maintainAspectRatio: false,
      plugins: { legend: { position:'bottom', labels: { color: txtClr(), font:{size:10}, boxWidth:10, padding:8 } } },
      cutout: '60%'
    }
  });
}

function renderPerCatTable(perCat) {
  const tbody = document.getElementById('perCatTable');
  if (!tbody || !perCat) return;
  if (!Object.keys(perCat).length) {
    tbody.innerHTML = '<tr><td colspan="6" class="empty-row">Train the model first to see per-category metrics.</td></tr>';
    return;
  }
  tbody.innerHTML = Object.entries(perCat)
    .sort((a,b) => b[1].f1_score - a[1].f1_score)
    .map(([cat, m]) => {
      const f1Pct = (m.f1_score*100).toFixed(1);
      const grade = m.f1_score >= 0.90 ? 'A' : m.f1_score >= 0.80 ? 'B' : m.f1_score >= 0.65 ? 'C' : 'D';
      return `<tr>
        <td><span class="category-pill">${escHtml(cat)}</span></td>
        <td>${(m.precision*100).toFixed(1)}%</td>
        <td>${(m.recall*100).toFixed(1)}%</td>
        <td><strong>${f1Pct}%</strong></td>
        <td class="text-muted">${m.support}</td>
        <td><span class="grade grade-${grade}">${grade}</span></td>
      </tr>`;
    }).join('');
}

function renderVersionHistory(history) {
  const tbody = document.getElementById('versionHistoryTable');
  if (!tbody) return;
  if (!history || !history.length) {
    tbody.innerHTML = '<tr><td colspan="5" class="empty-row">No training history yet.</td></tr>';
    return;
  }
  tbody.innerHTML = [...history].reverse().map(h => `<tr>
    <td><span class="version-pill">${escHtml(h.version)}</span></td>
    <td>${escHtml(h.algorithm)}</td>
    <td>${h.accuracy ? (h.accuracy*100).toFixed(2)+'%' : '—'}</td>
    <td>${h.f1_score ? (h.f1_score*100).toFixed(2)+'%' : '—'}</td>
    <td class="text-muted text-sm">${h.trained_at ? new Date(h.trained_at).toLocaleString() : '—'}</td>
  </tr>`).join('');
}

async function loadConfusionMatrix() {
  const img = document.getElementById('confMatrixImg');
  const placeholder = document.getElementById('confMatrixPlaceholder');
  try {
    const res = await fetch('/api/analytics/charts/confusion_matrix');
    if (res.ok) {
      img.src = '/api/analytics/charts/confusion_matrix?t=' + Date.now();
      img.style.display = 'block';
      if (placeholder) placeholder.style.display = 'none';
    } else {
      if (placeholder) placeholder.style.display = 'flex';
    }
  } catch(e) {}
}

async function refreshAnalytics() {
  await loadAnalyticsSummary();
  await loadConfusionMatrix();
}

document.addEventListener('DOMContentLoaded', () => {
  // Theme & sidebar
  const t = localStorage.getItem('ss-theme') || 'light';
  document.documentElement.setAttribute('data-theme', t);
  const icon = document.getElementById('themeIcon');
  const lbl  = document.querySelector('#themeToggle span');
  if (icon) icon.className = t === 'dark' ? 'fas fa-sun' : 'fas fa-moon';
  if (lbl) lbl.textContent = t === 'dark' ? 'Light Mode' : 'Dark Mode';
  document.getElementById('themeToggle')?.addEventListener('click', () => {
    const c = document.documentElement.getAttribute('data-theme');
    const n = c === 'dark' ? 'light' : 'dark';
    localStorage.setItem('ss-theme', n);
    document.documentElement.setAttribute('data-theme', n);
    const ic = document.getElementById('themeIcon');
    const lb = document.querySelector('#themeToggle span');
    if (ic) ic.className = n === 'dark' ? 'fas fa-sun' : 'fas fa-moon';
    if (lb) lb.textContent = n === 'dark' ? 'Light Mode' : 'Dark Mode';
  });
  document.getElementById('sidebarToggle')?.addEventListener('click', () => document.getElementById('sidebar')?.classList.toggle('collapsed'));
  document.getElementById('mobileMenuBtn')?.addEventListener('click', () => document.getElementById('sidebar')?.classList.toggle('open'));

  loadAnalyticsSummary();
  loadConfusionMatrix();
});
