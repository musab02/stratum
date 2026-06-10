const TOKEN_KEY = 'stratum_token';

const USE_CASES = {
  'crm-rag': { title: 'CRM → RAG copilot', desc: 'Sample Salesforce-style export with dupes, currency strings, and mixed dates.', tier: 'growth' },
  'erp-bi': { title: 'ERP → BI dashboards', desc: 'Upload plant/order exports. We normalize revenue types, dates, and booleans.', tier: 'enterprise' },
  'hr-chatbot': { title: 'HR → internal Q&A', desc: 'Employee directory exports with padded names and inconsistent dates.', tier: 'starter' },
  'support-churn': { title: 'Tickets → churn model', desc: 'Ticket dumps with duplicate rows and bad date placeholders.', tier: 'growth' },
};

const form = document.getElementById('upload-form');
const fileInput = document.getElementById('file-input');
const fileDrop = document.getElementById('file-drop');
const fileLabel = document.getElementById('file-label');
const statusEl = document.getElementById('status');
const resultsPanel = document.getElementById('results-panel');
const readinessEl = document.getElementById('readiness');
const summaryEl = document.getElementById('summary');
const driftEl = document.getElementById('drift');
const recsEl = document.getElementById('recommendations');
const downloadsEl = document.getElementById('downloads');
const auditEl = document.getElementById('audit-trail');
const rawJsonEl = document.getElementById('raw-json');
const historyEl = document.getElementById('history');
const sampleBtn = document.getElementById('sample-btn');
const runBtn = document.getElementById('run-btn');
const authPanel = document.getElementById('auth-panel');
const authBtn = document.getElementById('auth-btn');
const billingPanel = document.getElementById('billing-panel');

let selectedFile = null;
let currentUser = null;

function token() { return localStorage.getItem(TOKEN_KEY); }

function authHeaders() {
  const t = token();
  return t ? { Authorization: `Bearer ${t}` } : {};
}

async function api(path, opts = {}) {
  return fetch(path, { ...opts, headers: { ...authHeaders(), ...(opts.headers || {}) } });
}

function setStatus(msg, isError = false) {
  statusEl.textContent = msg;
  statusEl.classList.toggle('error', isError);
}

function setLoading(loading) {
  runBtn.disabled = loading;
  sampleBtn.disabled = loading;
  runBtn.textContent = loading ? 'Running…' : 'Run Pipeline';
}

function bindFileDrop() {
  fileDrop.addEventListener('click', () => fileInput.click());
  fileInput.addEventListener('change', () => {
    selectedFile = fileInput.files[0] || null;
    fileLabel.textContent = selectedFile ? selectedFile.name : 'Drop CSV / JSON / Parquet here or click to browse';
  });
  ['dragenter', 'dragover'].forEach(evt => {
    fileDrop.addEventListener(evt, e => { e.preventDefault(); fileDrop.classList.add('drag'); });
  });
  ['dragleave', 'drop'].forEach(evt => {
    fileDrop.addEventListener(evt, e => { e.preventDefault(); fileDrop.classList.remove('drag'); });
  });
  fileDrop.addEventListener('drop', e => {
    selectedFile = e.dataTransfer.files[0] || null;
    fileLabel.textContent = selectedFile ? selectedFile.name : fileLabel.textContent;
  });
}

function renderReadiness(readiness) {
  if (!readiness) {
    readinessEl.innerHTML = '';
    return;
  }
  const dims = [
    ['Completeness', readiness.completeness],
    ['Consistency', readiness.consistency],
    ['Duplication', readiness.duplication],
    ['Standardization', readiness.standardization],
    ['AI-Readiness', readiness.ai_readiness],
  ];
  readinessEl.innerHTML = `
    <p class="eyebrow">Data Readiness Score™</p>
    <div class="readiness-total">
      <strong>${readiness.total}</strong>
      <span>/ 100 · Grade ${readiness.grade}</span>
    </div>
    <div class="readiness-dims">
      ${dims.map(([label, score]) => `
        <div class="dim-bar">
          <span>${label} · ${score}</span>
          <div class="bar"><i style="width:${score}%"></i></div>
        </div>`).join('')}
    </div>`;
}

function renderResult(result) {
  resultsPanel.hidden = false;
  const profile = result.profile || {};
  renderReadiness(profile.readiness);
  summaryEl.innerHTML = `
    <div class="metric"><strong>${profile.readiness?.total ?? profile.overall_quality_score ?? '—'}</strong><span>Readiness score</span></div>
    <div class="metric"><strong>${result.rows_in ?? 0}</strong><span>Rows in</span></div>
    <div class="metric"><strong>${result.rows_out ?? 0}</strong><span>Rows out</span></div>
    <div class="metric"><strong>${(result.issues_fixed || []).length}</strong><span>Fixes applied</span></div>
  `;

  if (result.drift) {
    driftEl.hidden = false;
    driftEl.innerHTML = `<h3>⚠ Drift detected</h3>
      <p>Score changed ${result.drift.score_delta >= 0 ? '+' : ''}${result.drift.score_delta} (${result.drift.previous_score} → ${result.drift.current_score})</p>
      <ul>${result.drift.alerts.map(a => `<li>${a}</li>`).join('')}</ul>`;
  } else {
    driftEl.hidden = true;
  }

  recsEl.innerHTML = (profile.recommendations || []).length
    ? `<div class="recommendations-list">${profile.recommendations.map(r => `<p>• ${r}</p>`).join('')}</div>` : '';

  const dl = Object.keys(result.output_paths || {}).map(key =>
    `<a class="btn btn-ghost" href="/api/pipelines/${result.pipeline_id}/download/${key}">Download ${key}</a>`
  );
  dl.push(`<a class="btn btn-ghost" href="/api/pipelines/${result.pipeline_id}/download/config">Pipeline config (YAML)</a>`);
  downloadsEl.innerHTML = dl.join('');

  auditEl.innerHTML = (result.audit_log || []).map(a =>
    `<div class="history-item audit-item"><div><strong>${a.event_type}</strong> · ${a.action}</div>
     <span class="audit-meta">${a.step} · ${new Date(a.created_at).toLocaleString()}</span></div>`
  ).join('') || '<p class="section-sub">No audit events.</p>';

  rawJsonEl.textContent = JSON.stringify(result, null, 2);
  resultsPanel.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

async function runPipeline() {
  if (!selectedFile) { setStatus('Choose a file first.', true); return; }
  setLoading(true);
  setStatus('Running pipeline…');
  const fd = new FormData();
  fd.append('file', selectedFile);
  fd.append('dedupe', document.getElementById('opt-dedupe').checked);
  fd.append('normalize_whitespace', document.getElementById('opt-whitespace').checked);
  fd.append('standardize_dates', document.getElementById('opt-dates').checked);
  fd.append('coerce_numeric_strings', document.getElementById('opt-numeric').checked);

  try {
    const res = await api('/api/pipelines/run', { method: 'POST', body: fd });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || 'Pipeline failed');
    setStatus('Pipeline complete.');
    renderResult(data);
    loadHistory();
  } catch (err) {
    setStatus(err.message, true);
  } finally {
    setLoading(false);
  }
}

async function loadSampleFile() {
  const res = await fetch('/api/demo/sample');
  if (!res.ok) throw new Error('Could not load sample file');
  const blob = await res.blob();
  selectedFile = new File([blob], 'messy_crm_export.csv', { type: 'text/csv' });
  fileLabel.textContent = selectedFile.name;
}

async function runSampleCleanse() {
  try {
    setLoading(true);
    await loadSampleFile();
    await runPipeline();
  } catch (err) {
    setStatus(err.message, true);
    setLoading(false);
  }
}

function applyUseCase(id) {
  const uc = USE_CASES[id];
  if (!uc) return;
  const banner = document.getElementById('use-case-banner');
  document.getElementById('use-case-title').textContent = uc.title;
  document.getElementById('use-case-desc').textContent = uc.desc;
  banner.hidden = false;
  document.querySelectorAll('.chip').forEach(c => c.classList.toggle('active', c.dataset.id === id));
  const tierSelect = document.querySelector('#engagement-form select[name="tier"]');
  if (tierSelect) tierSelect.value = uc.tier;
}

function initUseCaseChips() {
  const container = document.getElementById('use-case-chips');
  container.innerHTML = Object.entries(USE_CASES).map(([id, uc]) =>
    `<button type="button" class="chip" data-id="${id}">${uc.title}</button>`
  ).join('');
  container.querySelectorAll('.chip').forEach(chip => {
    chip.addEventListener('click', () => applyUseCase(chip.dataset.id));
  });
  const params = new URLSearchParams(window.location.search);
  applyUseCase(USE_CASES[params.get('use_case')] ? params.get('use_case') : 'crm-rag');
  if (params.get('sample') === '1') runSampleCleanse();
}

async function loadHistory() {
  const res = await api('/api/pipelines');
  const items = await res.json();
  historyEl.innerHTML = items.length ? items.map(item => {
    const score = item.profile?.readiness?.total ?? item.profile?.overall_quality_score ?? '—';
    return `<div class="history-item">
      <div><strong>${item.pipeline_id.slice(0, 8)}</strong> · ${item.status} · score ${score}</div>
      <a href="#" data-id="${item.pipeline_id}" class="view-run">View</a>
    </div>`;
  }).join('') : '<p class="section-sub">No runs yet.</p>';
  historyEl.querySelectorAll('.view-run').forEach(link => {
    link.addEventListener('click', async e => {
      e.preventDefault();
      const r = await api(`/api/pipelines/${link.dataset.id}`);
      renderResult(await r.json());
    });
  });
}

async function loadConnectors() {
  const el = document.getElementById('connectors');
  try {
    const res = await api('/api/connectors/');
    if (res.status === 401) {
      el.innerHTML = '<p class="section-sub">Sign in to view and sync enterprise connectors.</p>';
      return;
    }
    const items = await res.json();
    el.innerHTML = items.map(c => `
      <article class="card compact connector-card ${c.configured ? 'configured' : ''}">
        <h3>${c.display_name}</h3>
        <p>${c.description}</p>
        <span class="tag ${c.configured ? 'tag-accent' : ''}">${c.configured ? 'Configured' : 'Setup required'}</span>
      </article>`).join('');
  } catch {
    el.innerHTML = '<p class="section-sub">Connectors available after sign-in.</p>';
  }
}

async function refreshAuth() {
  if (!token()) {
    authBtn.textContent = 'Sign in';
    document.getElementById('user-label').textContent = '';
    billingPanel.hidden = true;
    return;
  }
  const res = await api('/api/auth/me');
  if (!res.ok) { localStorage.removeItem(TOKEN_KEY); return refreshAuth(); }
  currentUser = await res.json();
  authBtn.textContent = 'Log out';
  document.getElementById('user-label').textContent = currentUser.email;
  billingPanel.hidden = false;
  loadConnectors();
}

authBtn.addEventListener('click', () => {
  if (token()) {
    localStorage.removeItem(TOKEN_KEY);
    currentUser = null;
    refreshAuth();
    loadConnectors();
  } else {
    authPanel.hidden = !authPanel.hidden;
  }
});

document.getElementById('login-form').addEventListener('submit', async e => {
  e.preventDefault();
  const fd = new FormData(e.target);
  const res = await fetch('/api/auth/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(Object.fromEntries(fd.entries())),
  });
  const data = await res.json();
  if (!res.ok) { setStatus(data.detail || 'Login failed', true); return; }
  localStorage.setItem(TOKEN_KEY, data.access_token);
  authPanel.hidden = true;
  refreshAuth();
});

document.querySelectorAll('[data-checkout]').forEach(btn => {
  btn.addEventListener('click', async () => {
    if (!token()) { authPanel.hidden = false; return; }
    const tier = btn.dataset.checkout;
    const mode = btn.dataset.mode;
    const res = await api(`/api/billing/checkout?tier=${tier}&mode=${mode}`, { method: 'POST' });
    const data = await res.json();
    if (data.url) window.location.href = data.url;
  });
});

form.addEventListener('submit', e => { e.preventDefault(); runPipeline(); });
sampleBtn.addEventListener('click', () => runSampleCleanse());

async function loadClients() {
  const res = await fetch('/api/clients');
  const clients = await res.json();
  const select = document.getElementById('client-select');
  select.innerHTML = clients.length
    ? clients.map(c => `<option value="${c.id}">${c.name}</option>`).join('')
    : '<option value="" disabled selected>Add a client first</option>';
}

document.getElementById('client-form').addEventListener('submit', async e => {
  e.preventDefault();
  const fd = new FormData(e.target);
  const payload = Object.fromEntries(fd.entries());
  payload.employee_count = Number(payload.employee_count || 100);
  await fetch('/api/clients', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) });
  e.target.reset();
  loadClients();
  loadEngagements();
});

document.getElementById('engagement-form').addEventListener('submit', async e => {
  e.preventDefault();
  const fd = new FormData(e.target);
  await fetch('/api/engagements', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(Object.fromEntries(fd.entries())) });
  loadEngagements();
});

async function loadEngagements() {
  const [clientsRes, engRes] = await Promise.all([fetch('/api/clients'), fetch('/api/engagements')]);
  const clientMap = Object.fromEntries((await clientsRes.json()).map(c => [c.id, c.name]));
  const engagements = await engRes.json();
  document.getElementById('engagements').innerHTML = engagements.length ? engagements.map(e => `
    <div class="history-item">
      <div><strong>${clientMap[e.client_id] || e.client_id}</strong> · ${e.tier} · $${e.setup_fee_usd.toLocaleString()} setup</div>
      <span>${e.status}</span>
    </div>`).join('') : '<p class="section-sub">No engagements yet.</p>';
}

bindFileDrop();
initUseCaseChips();
loadHistory();
loadClients();
loadEngagements();
refreshAuth();
loadConnectors();
