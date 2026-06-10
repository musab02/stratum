const USE_CASES = {
  'crm-rag': {
    title: 'CRM → RAG copilot',
    desc: 'Sample Salesforce-style export with dupes, currency strings, and mixed dates — typical feed for a support copilot.',
    tier: 'growth',
  },
  'erp-bi': {
    title: 'ERP → BI dashboards',
    desc: 'Upload your plant/order export. We normalize revenue types, dates, and booleans for warehouse-ready Parquet.',
    tier: 'enterprise',
  },
  'hr-chatbot': {
    title: 'HR → internal Q&A',
    desc: 'Employee directory exports with padded names and inconsistent dates — ready for JSONL ingestion.',
    tier: 'starter',
  },
  'support-churn': {
    title: 'Tickets → churn model',
    desc: 'Zendesk-style ticket dumps with duplicate rows and bad date placeholders — cleansed for ML features.',
    tier: 'growth',
  },
};

const form = document.getElementById('upload-form');
const fileInput = document.getElementById('file-input');
const fileDrop = document.getElementById('file-drop');
const fileLabel = document.getElementById('file-label');
const statusEl = document.getElementById('status');
const resultsPanel = document.getElementById('results-panel');
const summaryEl = document.getElementById('summary');
const recsEl = document.getElementById('recommendations');
const downloadsEl = document.getElementById('downloads');
const rawJsonEl = document.getElementById('raw-json');
const historyEl = document.getElementById('history');
const sampleBtn = document.getElementById('sample-btn');
const runBtn = document.getElementById('run-btn');

let selectedFile = null;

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
    fileLabel.textContent = selectedFile
      ? selectedFile.name
      : 'Drop CSV / JSON / Parquet here or click to browse';
  });
  ['dragenter', 'dragover'].forEach(evt => {
    fileDrop.addEventListener(evt, e => {
      e.preventDefault();
      fileDrop.classList.add('drag');
    });
  });
  ['dragleave', 'drop'].forEach(evt => {
    fileDrop.addEventListener(evt, e => {
      e.preventDefault();
      fileDrop.classList.remove('drag');
    });
  });
  fileDrop.addEventListener('drop', e => {
    selectedFile = e.dataTransfer.files[0] || null;
    fileLabel.textContent = selectedFile ? selectedFile.name : fileLabel.textContent;
  });
}

function renderResult(result) {
  resultsPanel.hidden = false;
  const profile = result.profile || {};
  summaryEl.innerHTML = `
    <div class="metric"><strong>${profile.overall_quality_score ?? '—'}</strong><span>Quality score</span></div>
    <div class="metric"><strong>${result.rows_in ?? 0}</strong><span>Rows in</span></div>
    <div class="metric"><strong>${result.rows_out ?? 0}</strong><span>Rows out</span></div>
    <div class="metric"><strong>${(result.issues_fixed || []).length}</strong><span>Fixes applied</span></div>
  `;
  recsEl.innerHTML = (profile.recommendations || []).length
    ? `<div class="recommendations-list">${(profile.recommendations || [])
        .map(r => `<p>• ${r}</p>`)
        .join('')}</div>`
    : '';
  downloadsEl.innerHTML = Object.keys(result.output_paths || {}).map(key => {
    return `<a class="btn btn-ghost" href="/api/pipelines/${result.pipeline_id}/download/${key}">Download ${key}</a>`;
  }).join('');
  rawJsonEl.textContent = JSON.stringify(result, null, 2);
  resultsPanel.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

async function runPipeline() {
  if (!selectedFile) {
    setStatus('Choose a file first.', true);
    return;
  }
  setLoading(true);
  setStatus('Running pipeline…');
  const fd = new FormData();
  fd.append('file', selectedFile);
  fd.append('dedupe', document.getElementById('opt-dedupe').checked);
  fd.append('normalize_whitespace', document.getElementById('opt-whitespace').checked);
  fd.append('standardize_dates', document.getElementById('opt-dates').checked);
  fd.append('coerce_numeric_strings', document.getElementById('opt-numeric').checked);

  try {
    const res = await fetch('/api/pipelines/run', { method: 'POST', body: fd });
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
  setStatus('Loading sample CRM export…');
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
  const title = document.getElementById('use-case-title');
  const desc = document.getElementById('use-case-desc');
  banner.hidden = false;
  title.textContent = uc.title;
  desc.textContent = uc.desc;

  document.querySelectorAll('.chip').forEach(chip => {
    chip.classList.toggle('active', chip.dataset.id === id);
  });

  const tierSelect = document.querySelector('#engagement-form select[name="tier"]');
  if (tierSelect && uc.tier) tierSelect.value = uc.tier;
}

function initUseCaseChips() {
  const container = document.getElementById('use-case-chips');
  container.innerHTML = Object.entries(USE_CASES).map(([id, uc]) => `
    <button type="button" class="chip" data-id="${id}">${uc.title}</button>
  `).join('');

  container.querySelectorAll('.chip').forEach(chip => {
    chip.addEventListener('click', () => applyUseCase(chip.dataset.id));
  });

  const params = new URLSearchParams(window.location.search);
  const useCase = params.get('use_case') || 'crm-rag';
  applyUseCase(USE_CASES[useCase] ? useCase : 'crm-rag');

  if (params.get('sample') === '1') {
    runSampleCleanse();
  }
}

async function loadHistory() {
  const res = await fetch('/api/pipelines');
  const items = await res.json();
  historyEl.innerHTML = items.length
    ? items.map(item => {
        const score = item.profile?.overall_quality_score ?? '—';
        return `<div class="history-item">
      <div><strong>${item.pipeline_id.slice(0, 8)}</strong> · ${item.status} · score ${score}</div>
      <a href="#" data-id="${item.pipeline_id}" class="view-run">View</a>
    </div>`;
      }).join('')
    : '<p class="section-sub">No runs yet.</p>';

  historyEl.querySelectorAll('.view-run').forEach(link => {
    link.addEventListener('click', async e => {
      e.preventDefault();
      const id = link.dataset.id;
      const r = await fetch(`/api/pipelines/${id}`);
      renderResult(await r.json());
    });
  });
}

form.addEventListener('submit', async e => {
  e.preventDefault();
  await runPipeline();
});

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
  await fetch('/api/clients', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  e.target.reset();
  loadClients();
  loadEngagements();
});

document.getElementById('engagement-form').addEventListener('submit', async e => {
  e.preventDefault();
  const fd = new FormData(e.target);
  const payload = Object.fromEntries(fd.entries());
  await fetch('/api/engagements', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  loadEngagements();
});

async function loadEngagements() {
  const [clientsRes, engRes] = await Promise.all([
    fetch('/api/clients'),
    fetch('/api/engagements'),
  ]);
  const clients = await clientsRes.json();
  const clientMap = Object.fromEntries(clients.map(c => [c.id, c.name]));
  const engagements = await engRes.json();
  const el = document.getElementById('engagements');
  el.innerHTML = engagements.length
    ? engagements.map(e => `
    <div class="history-item">
      <div><strong>${clientMap[e.client_id] || e.client_id}</strong> · ${e.tier} · $${e.setup_fee_usd.toLocaleString()} setup · $${e.monthly_retainer_usd.toLocaleString()}/mo</div>
      <span>${e.status}</span>
    </div>`).join('')
    : '<p class="section-sub">No engagements yet.</p>';
}

bindFileDrop();
initUseCaseChips();
loadHistory();
loadClients();
loadEngagements();
