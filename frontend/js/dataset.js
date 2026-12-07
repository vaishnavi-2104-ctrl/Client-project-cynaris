/**
 * dataset.js — ShopSmart Retail
 * Dataset management: CRUD, CSV upload, search/filter, pagination.
 */

'use strict';

function escHtml(s) { return String(s||'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;'); }

// Theme & sidebar boilerplate
(function initCommon() {
  const t = localStorage.getItem('ss-theme') || 'light';
  document.documentElement.setAttribute('data-theme', t);
  function updateThemeUI() {
    const cur = document.documentElement.getAttribute('data-theme');
    const icon = document.getElementById('themeIcon');
    const lbl  = document.querySelector('#themeToggle span');
    if (icon) icon.className = cur === 'dark' ? 'fas fa-sun' : 'fas fa-moon';
    if (lbl) lbl.textContent = cur === 'dark' ? 'Light Mode' : 'Dark Mode';
  }
  updateThemeUI();
  document.addEventListener('DOMContentLoaded', () => {
    document.getElementById('themeToggle')?.addEventListener('click', () => {
      const c = document.documentElement.getAttribute('data-theme');
      const n = c === 'dark' ? 'light' : 'dark';
      localStorage.setItem('ss-theme', n); document.documentElement.setAttribute('data-theme', n); updateThemeUI();
    });
    document.getElementById('sidebarToggle')?.addEventListener('click', () => document.getElementById('sidebar')?.classList.toggle('collapsed'));
    document.getElementById('mobileMenuBtn')?.addEventListener('click', () => document.getElementById('sidebar')?.classList.toggle('open'));
  });
})();

// ── State ─────────────────────────────────────────────────────────────────────
let currentPage = 1, perPage = 50, totalProducts = 0;
let selectedIds  = new Set();
let deleteTarget = null;
let categories   = [];
let searchTimer;

// ── Toast ─────────────────────────────────────────────────────────────────────
function showToast(msg, type = 'info') {
  const c = document.getElementById('toastContainer'); if (!c) return;
  const icons = { success:'fa-check-circle', error:'fa-times-circle', info:'fa-info-circle', warning:'fa-exclamation-triangle' };
  const t = document.createElement('div');
  t.className = `toast toast-${type}`;
  t.innerHTML = `<i class="fas ${icons[type]}"></i><span>${escHtml(msg)}</span>`;
  c.appendChild(t);
  setTimeout(() => { t.style.opacity='0'; t.style.transform='translateX(100%)'; t.style.transition='.3s'; setTimeout(()=>t.remove(),310); }, 3500);
}

// ── Load Dataset Stats ────────────────────────────────────────────────────────
async function loadDatasetStats() {
  try {
    const res  = await fetch('/api/products/stats');
    const json = await res.json();
    if (!json.success) return;
    const d = json.data;
    document.getElementById('ds_total').textContent = (d.total_products || 0).toLocaleString();
    document.getElementById('ds_cats').textContent  = d.total_categories || 0;
    document.getElementById('ds_missing').textContent = '0';
    document.getElementById('ds_dupes').textContent = '0';
    // Populate category filter
    categories = Object.keys(d.category_distribution || {}).sort();
    populateCategoryFilters(categories);
  } catch(e) {}
}

function populateCategoryFilters(cats) {
  const filters = ['categoryFilter', 'modalCategory'];
  filters.forEach(id => {
    const sel = document.getElementById(id);
    if (!sel) return;
    const firstOpt = sel.options[0];
    while (sel.options.length > 1) sel.remove(1);
    cats.forEach(c => { const o = document.createElement('option'); o.value=c; o.textContent=c; sel.appendChild(o); });
  });
}

// ── Load Products Table ───────────────────────────────────────────────────────
async function loadProducts() {
  const search   = document.getElementById('searchInput').value.trim();
  const category = document.getElementById('categoryFilter').value;
  const params   = new URLSearchParams({ page: currentPage, per_page: perPage });
  if (search)   params.append('search', search);
  if (category) params.append('category', category);

  try {
    const res  = await fetch(`/api/products?${params}`);
    const json = await res.json();
    if (!json.success) return;
    const { products, total } = json.data;
    totalProducts = total;
    renderProductsTable(products);
    renderPagination(total);
    loadDatasetStats();
  } catch(e) {}
}

function renderProductsTable(products) {
  const tbody = document.getElementById('productsTableBody');
  if (!products.length) {
    tbody.innerHTML = '<tr><td colspan="8" class="empty-row">No products found. Upload a CSV or add products manually.</td></tr>';
    return;
  }
  tbody.innerHTML = products.map(p => {
    const desc = (p.description||'').length > 50 ? p.description.slice(0,50)+'…' : (p.description||'—');
    const price = p.price ? `$${parseFloat(p.price).toFixed(2)}` : '—';
    const rating = p.rating ? `${parseFloat(p.rating).toFixed(1)} ★` : '—';
    const checked = selectedIds.has(p.id) ? 'checked' : '';
    return `<tr>
      <td><input type="checkbox" class="row-cb" data-id="${p.id}" ${checked} onchange="toggleRowSelect(${p.id})" /></td>
      <td class="text-muted text-sm">${p.id}</td>
      <td><div class="cell-title" title="${escHtml(p.product_title)}">${escHtml(p.product_title)}</div></td>
      <td><div class="cell-desc text-muted" title="${escHtml(p.description||'')}">${escHtml(desc)}</div></td>
      <td><span class="category-pill">${escHtml(p.category)}</span></td>
      <td class="text-sm">${price}</td>
      <td class="text-sm">${rating}</td>
      <td>
        <div style="display:flex;gap:.4rem">
          <button class="btn-icon-sm" onclick="openEditModal(${p.id})" title="Edit"><i class="fas fa-edit"></i></button>
          <button class="btn-icon-sm text-danger" onclick="confirmDelete(${p.id})" title="Delete"><i class="fas fa-trash"></i></button>
        </div>
      </td>
    </tr>`;
  }).join('');
  updateSelectAllCheckbox();
}

function renderPagination(total) {
  const totalPages = Math.ceil(total / perPage);
  const wrap = document.getElementById('paginationWrap');
  if (totalPages <= 1) {
    wrap.innerHTML = `<span class="page-info">Showing ${Math.min(total, perPage)} of ${total} products</span>`;
    return;
  }
  let html = `<span class="page-info">Page ${currentPage} of ${totalPages} (${total} products)</span><div class="page-btns">`;
  html += `<button class="page-btn" ${currentPage===1?'disabled':''} onclick="goPage(${currentPage-1})"><i class="fas fa-chevron-left"></i></button>`;
  const start = Math.max(1, currentPage-2), end = Math.min(totalPages, currentPage+2);
  for (let i=start; i<=end; i++) html += `<button class="page-btn ${i===currentPage?'active':''}" onclick="goPage(${i})">${i}</button>`;
  html += `<button class="page-btn" ${currentPage===totalPages?'disabled':''} onclick="goPage(${currentPage+1})"><i class="fas fa-chevron-right"></i></button></div>`;
  wrap.innerHTML = html;
}

function goPage(p) { currentPage = p; loadProducts(); }
function debounceSearch() { clearTimeout(searchTimer); searchTimer = setTimeout(() => { currentPage=1; loadProducts(); }, 350); }

// ── Select All / Row Select ───────────────────────────────────────────────────
function toggleSelectAll() {
  const checked = document.getElementById('selectAll').checked;
  document.querySelectorAll('.row-cb').forEach(cb => {
    cb.checked = checked;
    const id = parseInt(cb.dataset.id);
    if (checked) selectedIds.add(id); else selectedIds.delete(id);
  });
  updateBulkBar();
}

function toggleRowSelect(id) {
  const cb = document.querySelector(`.row-cb[data-id="${id}"]`);
  if (cb.checked) selectedIds.add(id); else selectedIds.delete(id);
  updateSelectAllCheckbox();
  updateBulkBar();
}

function updateSelectAllCheckbox() {
  const all = document.querySelectorAll('.row-cb');
  const selCount = document.querySelectorAll('.row-cb:checked').length;
  const sa = document.getElementById('selectAll');
  if (sa) { sa.checked = selCount === all.length && all.length > 0; sa.indeterminate = selCount > 0 && selCount < all.length; }
}

function updateBulkBar() {
  const bar = document.getElementById('bulkActions');
  const cnt = document.getElementById('selectedCount');
  if (bar) bar.style.display = selectedIds.size > 0 ? 'flex' : 'none';
  if (cnt) cnt.textContent = `${selectedIds.size} selected`;
}

async function bulkDelete() {
  if (!selectedIds.size || !confirm(`Delete ${selectedIds.size} selected products?`)) return;
  for (const id of selectedIds) {
    try { await fetch(`/api/products/${id}`, { method:'DELETE' }); } catch(e) {}
  }
  selectedIds.clear();
  updateBulkBar();
  loadProducts();
  showToast(`${selectedIds.size} products deleted`, 'success');
}

// ── Add / Edit Modal ──────────────────────────────────────────────────────────
function openAddModal() {
  document.getElementById('modalTitle').textContent   = 'Add Product';
  document.getElementById('editProductId').value      = '';
  document.getElementById('modalTitle_').value        = '';
  document.getElementById('modalDesc').value          = '';
  document.getElementById('modalCategory').value      = '';
  document.getElementById('modalPrice').value         = '';
  document.getElementById('modalRating').value        = '';
  document.getElementById('modalSaveBtn').textContent = 'Save Product';
  document.getElementById('productModal').style.display = 'flex';
}

async function openEditModal(id) {
  try {
    const res  = await fetch(`/api/products/${id}`);
    const json = await res.json();
    if (!json.success) return;
    const p = json.data;
    document.getElementById('modalTitle').textContent   = 'Edit Product';
    document.getElementById('editProductId').value      = p.id;
    document.getElementById('modalTitle_').value        = p.product_title || '';
    document.getElementById('modalDesc').value          = p.description  || '';
    document.getElementById('modalCategory').value      = p.category     || '';
    document.getElementById('modalPrice').value         = p.price        || '';
    document.getElementById('modalRating').value        = p.rating       || '';
    document.getElementById('modalSaveBtn').textContent = 'Update Product';
    document.getElementById('productModal').style.display = 'flex';
  } catch(e) {}
}

function closeModal() { document.getElementById('productModal').style.display = 'none'; }

async function saveProduct() {
  const id    = document.getElementById('editProductId').value;
  const title = document.getElementById('modalTitle_').value.trim();
  const desc  = document.getElementById('modalDesc').value.trim();
  const cat   = document.getElementById('modalCategory').value;
  const price = document.getElementById('modalPrice').value;
  const rating = document.getElementById('modalRating').value;

  if (!title) { showToast('Product title is required', 'error'); return; }
  if (!cat)   { showToast('Category is required', 'error'); return; }

  const body = { product_title: title, description: desc, category: cat, price: parseFloat(price)||0, rating: parseFloat(rating)||0 };
  const btn  = document.getElementById('modalSaveBtn');
  btn.disabled = true; btn.textContent = 'Saving...';

  try {
    const method = id ? 'PUT' : 'POST';
    const url    = id ? `/api/products/${id}` : '/api/products';
    const res    = await fetch(url, { method, headers:{'Content-Type':'application/json'}, body: JSON.stringify(body) });
    const json   = await res.json();
    if (json.success) {
      closeModal();
      loadProducts();
      showToast(id ? 'Product updated successfully' : 'Product added successfully', 'success');
    } else {
      showToast(json.message || 'Save failed', 'error');
    }
  } catch(e) { showToast('Request failed', 'error'); }
  finally { btn.disabled=false; btn.textContent = id ? 'Update Product' : 'Save Product'; }
}

// ── Delete Confirm ────────────────────────────────────────────────────────────
function confirmDelete(id) {
  deleteTarget = id;
  document.getElementById('deleteModal').style.display = 'flex';
  document.getElementById('confirmDeleteBtn').onclick = async () => {
    try {
      await fetch(`/api/products/${deleteTarget}`, { method:'DELETE' });
      closeDeleteModal(); loadProducts();
      showToast('Product deleted', 'success');
    } catch(e) { showToast('Delete failed', 'error'); }
  };
}
function closeDeleteModal() { document.getElementById('deleteModal').style.display='none'; deleteTarget=null; }

// ── CSV Upload ────────────────────────────────────────────────────────────────
function handleDrop(e) {
  e.preventDefault();
  const file = e.dataTransfer.files[0];
  if (file) processUpload(file);
}

function handleFileUpload(input) {
  if (input.files[0]) processUpload(input.files[0]);
}

async function processUpload(file) {
  if (!file.name.endsWith('.csv')) { showToast('Only CSV files are allowed', 'error'); return; }

  const progressWrap = document.getElementById('uploadProgress');
  const fill = document.getElementById('uploadProgressFill');
  const txt  = document.getElementById('uploadProgressText');
  const result = document.getElementById('uploadResult');

  progressWrap.style.display = 'block'; result.style.display='none';
  fill.style.width = '30%'; txt.textContent = 'Uploading...';

  const formData = new FormData();
  formData.append('file', file);

  try {
    fill.style.width = '60%'; txt.textContent = 'Validating...';
    const res  = await fetch('/api/dataset/upload', { method:'POST', body: formData });
    const json = await res.json();
    fill.style.width = '100%'; txt.textContent = 'Done!';
    setTimeout(() => { progressWrap.style.display = 'none'; }, 600);

    result.style.display = 'block';
    if (json.success) {
      const d = json.data;
      result.className = 'upload-result upload-result-success';
      result.innerHTML = `
        <div style="color:var(--success);font-weight:700;margin-bottom:.75rem"><i class="fas fa-check-circle"></i> Upload Successful!</div>
        <div style="display:grid;grid-template-columns:repeat(2,1fr);gap:.5rem;font-size:.84rem">
          <div><strong>File:</strong> ${escHtml(d.original_filename)}</div>
          <div><strong>Rows:</strong> ${d.total_rows?.toLocaleString()}</div>
          <div><strong>Columns:</strong> ${d.total_columns}</div>
          <div><strong>Categories:</strong> ${d.num_categories}</div>
        </div>
        ${d.warnings?.length ? `<div style="margin-top:.5rem;font-size:.78rem;color:var(--warning)"><i class="fas fa-exclamation-triangle"></i> ${d.warnings.join('; ')}</div>` : ''}
        <div style="margin-top:1rem;display:flex;gap:.6rem;flex-wrap:wrap">
          <button class="btn btn-primary btn-sm" onclick="importDataset('${d.file_path}')"><i class="fas fa-database"></i> Import to Database</button>
          <button class="btn btn-outline btn-sm" onclick="this.closest('.upload-result').style.display='none'"><i class="fas fa-times"></i> Dismiss</button>
        </div>`;
    } else {
      result.className = 'upload-result upload-result-error';
      const errs = json.details?.errors || [json.message];
      result.innerHTML = `<div style="color:var(--danger);font-weight:700"><i class="fas fa-times-circle"></i> Upload Failed</div><ul style="margin-top:.5rem;font-size:.84rem">${errs.map(e=>`<li>${escHtml(e)}</li>`).join('')}</ul>`;
    }
  } catch(e) {
    progressWrap.style.display = 'none';
    result.style.display = 'block';
    result.className = 'upload-result upload-result-error';
    result.innerHTML = `<div style="color:var(--danger)"><i class="fas fa-times-circle"></i> Upload failed: ${escHtml(e.message)}</div>`;
  }
}

async function importDataset(filePath) {
  if (!confirm('This will add all CSV products to the database. Continue?')) return;
  try {
    const res  = await fetch('/api/dataset/import', { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({ file_path: filePath, replace: false }) });
    const json = await res.json();
    if (json.success) {
      showToast(`Imported ${json.data.imported} products`, 'success');
      loadProducts();
    } else { showToast(json.message, 'error'); }
  } catch(e) { showToast('Import failed', 'error'); }
}

async function downloadProducts() {
  window.open('/api/products/download', '_blank');
}

// ── Init ───────────────────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  loadDatasetStats();
  loadProducts();
  // Close modals on overlay click
  document.getElementById('productModal')?.addEventListener('click', e => { if (e.target.id==='productModal') closeModal(); });
  document.getElementById('deleteModal')?.addEventListener('click',  e => { if (e.target.id==='deleteModal')  closeDeleteModal(); });
});
