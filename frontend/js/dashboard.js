/**
 * dashboard.js — ShopSmart Retail
 * Dashboard KPIs, charts, real-time polling, and sidebar controls.
 */

'use strict';

// ── Theme & Sidebar ────────────────────────────────────────────────────────────
function applyTheme() {
  const t = localStorage.getItem('ss-theme') || 'light';
  document.documentElement.setAttribute('data-theme', t);
  const icon = document.getElementById('themeIcon');
  const lbl  = document.querySelector('#themeToggle span');
  if (icon) icon.className = t === 'dark' ? 'fas fa-sun' : 'fas fa-moon';
  if (lbl)  lbl.textContent = t === 'dark' ? 'Light Mode' : 'Dark Mode';
}

function initSidebar() {
  applyTheme();

  const toggle = document.getElementById('themeToggle');
  if (toggle) {
    toggle.addEventListener('click', () => {
      const cur  = document.documentElement.getAttribute('data-theme');
      const next = cur === 'dark' ? 'light' : 'dark';
      localStorage.setItem('ss-theme', next);
      document.documentElement.setAttribute('data-theme', next);
      applyTheme();
    });
  }

  const sidebarToggle = document.getElementById('sidebarToggle');
  const sidebar = document.getElementById('sidebar');
  if (sidebarToggle && sidebar) {
    const collapsed = localStorage.getItem('ss-sidebar') === 'collapsed';
    if (collapsed) sidebar.classList.add('collapsed');
    sidebarToggle.addEventListener('click', () => {
      sidebar.classList.toggle('collapsed');
      localStorage.setItem('ss-sidebar', sidebar.classList.contains('collapsed') ? 'collapsed' : 'open');
    });
  }

  const mobileBtn = document.getElementById('mobileMenuBtn');
  if (mobileBtn && sidebar) {
    mobileBtn.addEventListener('click', () => sidebar.classList.toggle('open'));
    document.addEventListener('click', (e) => {
      if (window.innerWidth <= 700 && !sidebar.contains(e.target) && !mobileBtn.contains(e.target)) {
        sidebar.classList.remove('open');
      }
    });
  }
}

// ── Toast Notifications ────────────────────────────────────────────────────────
function showToast(message, type = 'info', duration = 3500) {
  const container = document.getElementById('toastContainer');
  if (!container) return;
  const icons = { success: 'fa-check-circle', error: 'fa-times-circle', info: 'fa-info-circle', warning: 'fa-exclamation-triangle' };
  const toast = document.createElement('div');
  toast.className = `toast toast-${type}`;
  toast.innerHTML = `<i class="fas ${icons[type] || icons.info}"></i><span>${escHtml(message)}</span>`;
  container.appendChild(toast);
  setTimeout(() => { toast.style.opacity = '0'; toast.style.transform = 'translateX(100%)'; toast.style.transition = '.3s'; setTimeout(() => toast.remove(), 310); }, duration);
}

// ── Escape HTML ────────────────────────────────────────────────────────────────
function escHtml(s) {
  return String(s || '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}

// ── Chart Colors ──────────────────────────────────────────────────────────────
const CHART_COLORS = [
  '#4361ee','#7209b7','#f72585','#4cc9f0','#2ec4b6',
  '#f9a825','#ef233c','#80ffdb','#b5179e','#560bad',
  '#3a0ca3','#06d6a0'
];

function isDark() { return document.documentElement.getAttribute('data-theme') === 'dark'; }
function chartTextColor() { return isDark() ? '#a0aec0' : '#718096'; }
function chartGridColor() { return isDark() ? 'rgba(255,255,255,0.06)' : 'rgba(0,0,0,0.06)'; }

// ── Dashboard Data ─────────────────────────────────────────────────────────────
let dashCharts = {};

async function loadDashboardStats() {
  try {
    const res  = await fetch('/api/dashboard/stats');
    const json = await res.json();
    if (!json.success) return;
    const d = json.data;

    setKpi('totalProducts',   d.total_products?.toLocaleString() || '0');
    setKpi('totalCategories', d.total_categories || '0');
    setKpi('modelAccuracy',   d.model_accuracy ? (d.model_accuracy * 100).toFixed(2) + '%' : 'N/A');
    setKpi('totalPredictions',d.total_predictions?.toLocaleString() || '0');
    setKpi('avgConfidence',   d.avg_confidence ? (d.avg_confidence * 100).toFixed(1) + '%' : '—');
    setKpi('modelVersionKpi', d.model_version || 'N/A');
    setKpi('modelVersion',    d.model_version || '');

    updateModelStatusPill(d.model_version);
    renderCategoryChart(d.category_distribution || {});
    renderActivityChart(d.daily_activity || {});
    renderPredCatChart(d.prediction_by_category || {});
    renderRecentPredTable(d.recent_predictions || []);
    loadPerformanceChart();
  } catch (e) {
    console.error('Dashboard load error:', e);
  }
}

function setKpi(id, value) {
  const el = document.getElementById(id);
  if (el) el.textContent = value;
}

function updateModelStatusPill(version) {
  const pill = document.getElementById('modelStatusPill');
  const text = document.getElementById('modelStatusText');
  if (!pill || !text) return;
  if (version && version !== 'N/A') {
    text.textContent = `Model ${version} Active`;
    pill.style.borderColor = '#2ec4b6';
    pill.querySelector('.pulse-dot').style.color = '#2ec4b6';
  } else {
    text.textContent = 'No Model Trained';
    pill.style.borderColor = '#f9a825';
    pill.querySelector('.pulse-dot').style.color = '#f9a825';
  }
}

// ── Charts ─────────────────────────────────────────────────────────────────────
function renderCategoryChart(distribution) {
  const ctx = document.getElementById('categoryChart');
  if (!ctx) return;
  if (dashCharts.category) dashCharts.category.destroy();
  const labels = Object.keys(distribution);
  const values = Object.values(distribution);
  dashCharts.category = new Chart(ctx, {
    type: 'bar',
    data: {
      labels,
      datasets: [{ label: 'Products', data: values, backgroundColor: CHART_COLORS.slice(0, labels.length), borderRadius: 6, borderSkipped: false }]
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        x: { ticks: { color: chartTextColor(), font: { size: 10 } }, grid: { display: false } },
        y: { ticks: { color: chartTextColor(), font: { size: 10 } }, grid: { color: chartGridColor() }, beginAtZero: true }
      }
    }
  });
}

async function loadPerformanceChart() {
  const ctx = document.getElementById('performanceChart');
  if (!ctx) return;
  try {
    const res  = await fetch('/api/analytics/summary');
    const json = await res.json();
    if (!json.success) return;
    const { comparison } = json.data;
    if (!comparison) return;
    const nb = comparison.naive_bayes;
    const lr = comparison.logistic_regression;
    if (dashCharts.performance) dashCharts.performance.destroy();
    dashCharts.performance = new Chart(ctx, {
      type: 'radar',
      data: {
        labels: ['Accuracy','Precision','Recall','F1 Score'],
        datasets: [
          { label: 'Naive Bayes', data: [nb.accuracy, nb.precision, nb.recall, nb.f1_score], fill: true, backgroundColor: 'rgba(67,97,238,0.15)', borderColor: '#4361ee', pointBackgroundColor: '#4361ee' },
          { label: 'Log. Regression', data: [lr.accuracy, lr.precision, lr.recall, lr.f1_score], fill: true, backgroundColor: 'rgba(247,37,133,0.15)', borderColor: '#f72585', pointBackgroundColor: '#f72585' }
        ]
      },
      options: {
        responsive: true, maintainAspectRatio: false,
        plugins: { legend: { labels: { color: chartTextColor(), font: { size: 11 } } } },
        scales: { r: { min: 0, max: 1, ticks: { stepSize: .2, color: chartTextColor(), font: { size: 9 } }, grid: { color: chartGridColor() }, pointLabels: { color: chartTextColor(), font: { size: 10 } } } }
      }
    });
  } catch (e) {}
}

function renderActivityChart(dailyActivity) {
  const ctx = document.getElementById('activityChart');
  if (!ctx) return;
  if (dashCharts.activity) dashCharts.activity.destroy();
  const labels = Object.keys(dailyActivity).slice(-30);
  const values = Object.values(dailyActivity).slice(-30);
  dashCharts.activity = new Chart(ctx, {
    type: 'line',
    data: {
      labels,
      datasets: [{ label: 'Predictions', data: values, fill: true, tension: 0.4, borderColor: '#4361ee', backgroundColor: 'rgba(67,97,238,0.1)', pointRadius: 3, pointHoverRadius: 5 }]
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        x: { ticks: { color: chartTextColor(), font: { size: 9 }, maxTicksLimit: 10 }, grid: { display: false } },
        y: { ticks: { color: chartTextColor(), font: { size: 10 } }, grid: { color: chartGridColor() }, beginAtZero: true }
      }
    }
  });
}

function renderPredCatChart(byCat) {
  const ctx = document.getElementById('predCatChart');
  if (!ctx) return;
  if (dashCharts.predCat) dashCharts.predCat.destroy();
  const labels = Object.keys(byCat).slice(0, 8);
  const values = Object.values(byCat).slice(0, 8);
  if (!labels.length) return;
  dashCharts.predCat = new Chart(ctx, {
    type: 'doughnut',
    data: { labels, datasets: [{ data: values, backgroundColor: CHART_COLORS, borderWidth: 2, borderColor: isDark() ? '#1a1d2e' : '#fff' }] },
    options: {
      responsive: true, maintainAspectRatio: false,
      plugins: { legend: { position: 'bottom', labels: { color: chartTextColor(), font: { size: 10 }, boxWidth: 10, padding: 10 } } },
      cutout: '65%'
    }
  });
}

function renderRecentPredTable(rows) {
  const tbody = document.getElementById('recentPredTable');
  if (!tbody) return;
  if (!rows.length) { tbody.innerHTML = '<tr><td colspan="4" class="empty-row">No predictions yet. <a href="/prediction">Make your first prediction →</a></td></tr>'; return; }
  tbody.innerHTML = rows.map(r => {
    const conf   = r.confidence ? (r.confidence * 100).toFixed(1) + '%' : '—';
    const confClass = r.confidence >= 0.85 ? 'conf-high' : r.confidence >= 0.65 ? 'conf-med' : 'conf-low';
    const dt     = r.created_at ? new Date(r.created_at).toLocaleString() : '—';
    const title  = (r.product_title || '').length > 40 ? r.product_title.slice(0, 40) + '…' : (r.product_title || '—');
    return `<tr>
      <td><div class="cell-title" title="${escHtml(r.product_title)}">${escHtml(title)}</div></td>
      <td><span class="category-pill">${escHtml(r.predicted_category)}</span></td>
      <td><span class="conf-badge ${confClass}">${conf}</span></td>
      <td class="text-muted text-sm">${dt}</td>
    </tr>`;
  }).join('');
}

// ── Refresh ────────────────────────────────────────────────────────────────────
async function refreshDashboard() {
  const icon = document.getElementById('refreshIcon');
  if (icon) { icon.classList.add('fa-spin'); }
  await loadDashboardStats();
  setTimeout(() => { if (icon) icon.classList.remove('fa-spin'); }, 600);
}

// ── Polling (live updates every 30s) ──────────────────────────────────────────
let pollInterval;
function startPolling() {
  pollInterval = setInterval(loadDashboardStats, 30000);
}

// ── Init ───────────────────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  initSidebar();
  if (document.getElementById('kpiGrid')) {
    loadDashboardStats();
    startPolling();
  }
});
