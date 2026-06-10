const TOKEN_KEY = 'stratum_token';

function token() {
  return localStorage.getItem(TOKEN_KEY);
}

function authHeaders() {
  const t = token();
  return t ? { Authorization: `Bearer ${t}` } : {};
}

async function api(path, opts = {}) {
  const res = await fetch(path, {
    ...opts,
    headers: { ...authHeaders(), ...(opts.headers || {}) },
  });
  if (res.status === 401) {
    logout();
    throw new Error('Session expired');
  }
  return res;
}

function logout() {
  localStorage.removeItem(TOKEN_KEY);
  document.getElementById('dashboard').hidden = true;
  document.getElementById('login-panel').hidden = false;
  document.getElementById('logout-btn').hidden = true;
}

document.getElementById('logout-btn').addEventListener('click', logout);

document.getElementById('login-form').addEventListener('submit', async e => {
  e.preventDefault();
  const fd = new FormData(e.target);
  const status = document.getElementById('login-status');
  status.textContent = 'Signing in…';
  try {
    const res = await fetch('/api/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(Object.fromEntries(fd.entries())),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || 'Login failed');
    if (data.user.role !== 'admin') throw new Error('Admin access required');
    localStorage.setItem(TOKEN_KEY, data.access_token);
    status.textContent = '';
    await loadDashboard();
  } catch (err) {
    status.textContent = err.message;
    status.classList.add('error');
  }
});

async function loadDashboard() {
  document.getElementById('login-panel').hidden = true;
  document.getElementById('dashboard').hidden = false;
  document.getElementById('logout-btn').hidden = false;

  const [statsRes, pipesRes, auditRes, clientsRes, engRes] = await Promise.all([
    api('/api/admin/stats'),
    api('/api/admin/pipelines?limit=20'),
    api('/api/admin/audit?limit=50'),
    api('/api/admin/clients'),
    api('/api/admin/engagements'),
  ]);

  const stats = await statsRes.json();
  document.getElementById('stats').innerHTML = `
    <div class="metric"><strong>${stats.clients}</strong><span>Clients</span></div>
    <div class="metric"><strong>${stats.engagements}</strong><span>Engagements</span></div>
    <div class="metric"><strong>${stats.pipelines}</strong><span>Pipelines</span></div>
    <div class="metric"><strong>${stats.users}</strong><span>Users</span></div>
    <div class="metric"><strong>${stats.avg_readiness_score ?? '—'}</strong><span>Avg readiness</span></div>
    <div class="metric"><strong>${stats.active_retainers}</strong><span>Active retainers</span></div>
  `;

  const pipes = await pipesRes.json();
  document.getElementById('pipelines').innerHTML = pipes.length
    ? pipes.map(p => {
        const score = p.profile?.readiness?.total ?? p.profile?.overall_quality_score ?? '—';
        const grade = p.profile?.readiness?.grade ?? '';
        return `<div class="history-item">
          <div><strong>${p.pipeline_id.slice(0, 8)}</strong> · ${p.status} · score ${score} ${grade}</div>
          <span>${p.rows_in}→${p.rows_out} rows</span>
        </div>`;
      }).join('')
    : '<p class="section-sub">No pipelines yet.</p>';

  const audit = await auditRes.json();
  document.getElementById('audit').innerHTML = audit.length
    ? audit.map(a => `<div class="history-item audit-item">
        <div><strong>${a.event_type}</strong> · ${a.action}</div>
        <span class="audit-meta">${a.pipeline_id.slice(0, 8)} · ${new Date(a.created_at).toLocaleString()}</span>
      </div>`).join('')
    : '<p class="section-sub">No audit events yet.</p>';

  const clients = await clientsRes.json();
  document.getElementById('clients').innerHTML = clients.map(c =>
    `<div class="history-item"><div><strong>${c.name}</strong> · ${c.industry}</div><span>${c.employee_count} emp</span></div>`
  ).join('') || '<p class="section-sub">No clients.</p>';

  const engagements = await engRes.json();
  document.getElementById('engagements').innerHTML = engagements.map(e =>
    `<div class="history-item"><div><strong>${e.tier}</strong> · $${e.setup_fee_usd.toLocaleString()}</div><span>${e.status}</span></div>`
  ).join('') || '<p class="section-sub">No engagements.</p>';

  const templates = ['proposal_starter', 'sow_growth', 'sow_enterprise', 'onboarding_checklist', 'delivery_playbook', 'monthly_report'];
  document.getElementById('templates').innerHTML = templates.map(t =>
    `<a class="btn btn-ghost" href="/api/templates/${t}" download>${t.replace(/_/g, ' ')}</a>`
  ).join('');
}

if (token()) {
  loadDashboard().catch(() => logout());
}
