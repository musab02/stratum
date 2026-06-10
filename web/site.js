/** Landing page: pricing, use-case tabs, before/after previews */

const USE_CASES = [
  {
    id: 'crm-rag',
    label: 'CRM → RAG copilot',
    industry: 'SaaS · 420 employees',
    tier: 'Growth',
    headline: 'Salesforce exports powering a support copilot',
    problem:
      'Weekly CRM dumps land in SharePoint with duplicate accounts, currency strings like "$1,250,000", and mixed date formats. Your RAG bot retrieves conflicting rows and gives reps wrong renewal dates.',
    deliverables: ['Quality report + deduped CRM lake', 'RAG chunk JSONL for vector DB', 'Monthly re-sync on new exports'],
    before: `Customer ID,Customer Name,Annual Revenue,Last Contact Date,Active?
1001, Acme Corp ,"$1,250,000",03/15/2023,yes
1001, Acme Corp ,"$1,250,000",03/15/2023,yes
1003,Gamma Inc ,780000,01/30/2024,YES`,
    after: `customer_id,customer_name,annual_revenue,last_contact_date,active
1001,Acme Corp,1250000.0,2023-03-15T00:00:00Z,true
1003,Gamma Inc,780000.0,2024-01-30T00:00:00Z,true`,
    outcomes: [
      { value: '11%', label: 'dupes removed' },
      { value: '94.8', label: 'quality score' },
      { value: '3', label: 'export formats' },
    ],
    portalSample: true,
  },
  {
    id: 'erp-bi',
    label: 'ERP → BI dashboards',
    industry: 'Manufacturing · 850 employees',
    tier: 'Enterprise',
    headline: 'Legacy ERP tables that Power BI can trust',
    problem:
      'Finance pulls from SAP and a 15-year-old SQL warehouse. Revenue columns mix text and numbers; plant codes have trailing spaces; fiscal weeks use four different date formats.',
    deliverables: ['Snake_case schema registry', 'Cleansed Parquet for warehouse', 'Drift alerts on monthly close'],
    before: `plant_id,order_qty,revenue_usd,ship_date,closed
 CHI-01 ,1200,"$48,500.00",03/15/23,Y
CHI-01,1200,48500,2023-03-15,yes`,
    after: `plant_id,order_qty,revenue_usd,ship_date,closed
CHI-01,1200,48500.0,2023-03-15T00:00:00Z,true`,
    outcomes: [
      { value: '6', label: 'sources unified' },
      { value: '40%', label: 'fewer null joins' },
      { value: '<2wk', label: 'setup time' },
    ],
    portalSample: false,
  },
  {
    id: 'hr-chatbot',
    label: 'HR → internal Q&A',
    industry: 'Professional services · 180 employees',
    tier: 'Starter',
    headline: 'Employee directory for an internal policy chatbot',
    problem:
      'HR ships a CSV from Workday with padded names, missing manager emails, and columns like "Job Title" that break SQL and agent tool calls.',
    deliverables: ['Normalized JSONL for ingestion', 'PII-safe column map', 'Quarterly health checks'],
    before: `Employee ID,Job Title,Manager Email,Start Date
1042, Senior Analyst ,,01/05/2021
1043,Account Manager, jane@co.com ,2021-1-5`,
    after: `employee_id,job_title,manager_email,start_date
1042,Senior Analyst,,2021-01-05T00:00:00Z
1043,Account Manager,jane@co.com,2021-01-05T00:00:00Z`,
    outcomes: [
      { value: '100%', label: 'snake_case cols' },
      { value: '1', label: 'source system' },
      { value: '5M', label: 'rows max tier' },
    ],
    portalSample: false,
  },
  {
    id: 'support-churn',
    label: 'Tickets → churn model',
    industry: 'Retail · 600 employees',
    tier: 'Growth',
    headline: 'Zendesk exports ready for ML and analytics',
    problem:
      'Support history has duplicate tickets, "not-a-date" placeholders, and boolean columns stored as yes/no/TRUE. Models trained on this drift within a quarter.',
    deliverables: ['Deduped ticket lake', 'Coerced types for ML features', 'Monthly pipeline re-runs'],
    before: `ticket_id,customer_id,opened_at,resolved,satisfaction
8821,4410,2024-01-30,yes,4
8821,4410,2024-01-30,yes,4
8822,4410,not-a-date,no,`,
    after: `ticket_id,customer_id,opened_at,resolved,satisfaction
8821,4410,2024-01-30T00:00:00Z,true,4.0
8822,4410,,false,`,
    outcomes: [
      { value: '2×', label: 'cleaner features' },
      { value: 'JSONL', label: 'model-ready' },
      { value: '$3.5k', label: 'mo retainer' },
    ],
    portalSample: false,
  },
];

function renderUseCase(uc) {
  const panel = document.getElementById('use-case-panel');
  if (!panel) return;

  panel.innerHTML = `
    <div class="use-case-detail">
      <div class="use-case-meta">
        <span class="tag">${uc.industry}</span>
        <span class="tag tag-accent">${uc.tier} tier</span>
      </div>
      <h3>${uc.headline}</h3>
      <p class="use-case-problem">${uc.problem}</p>
      <ul class="deliverable-list">
        ${uc.deliverables.map(d => `<li>${d}</li>`).join('')}
      </ul>
      <div class="outcomes">
        ${uc.outcomes.map(o => `
          <div class="outcome">
            <strong>${o.value}</strong>
            <span>${o.label}</span>
          </div>`).join('')}
      </div>
      <a class="btn btn-primary" href="/portal?use_case=${uc.id}${uc.portalSample ? '&sample=1' : ''}">
        ${uc.portalSample ? 'Try this sample in the portal' : 'Start with a lake audit'}
      </a>
    </div>
    <div class="before-after">
      <div class="data-preview messy">
        <div class="data-preview-header">
          <span>Before</span>
          <span class="badge badge-warn">Legacy export</span>
        </div>
        <pre>${escapeHtml(uc.before)}</pre>
      </div>
      <div class="data-preview clean">
        <div class="data-preview-header">
          <span>After Stratum</span>
          <span class="badge badge-ok">AI-ready</span>
        </div>
        <pre>${escapeHtml(uc.after)}</pre>
      </div>
    </div>`;
}

function escapeHtml(str) {
  return str
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;');
}

function initUseCases() {
  const tabs = document.getElementById('use-case-tabs');
  if (!tabs) return;

  tabs.innerHTML = USE_CASES.map((uc, i) => `
    <button type="button" class="use-case-tab${i === 0 ? ' active' : ''}" data-id="${uc.id}">
      ${uc.label}
    </button>`).join('');

  renderUseCase(USE_CASES[0]);

  tabs.querySelectorAll('.use-case-tab').forEach(btn => {
    btn.addEventListener('click', () => {
      tabs.querySelectorAll('.use-case-tab').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      const uc = USE_CASES.find(u => u.id === btn.dataset.id);
      if (uc) renderUseCase(uc);
    });
  });
}

function initPricing() {
  const container = document.getElementById('pricing-cards');
  if (!container) return;

  fetch('/api/pricing')
    .then(r => r.json())
    .then(data => {
      const order = ['starter', 'growth', 'enterprise'];
      const labels = { starter: 'Starter', growth: 'Growth', enterprise: 'Enterprise' };
      const featured = 'growth';
      container.innerHTML = order.map(tier => {
        const p = data[tier];
        return `<article class="card price ${tier === featured ? 'featured' : ''}">
          <h3>${labels[tier]}</h3>
          <p class="price-setup">$${p.setup_fee_usd.toLocaleString()} setup</p>
          <p class="price-month">$${p.monthly_retainer_usd.toLocaleString()}/mo maintenance</p>
          <p>${p.description}</p>
          <a class="btn btn-ghost" href="/portal">Get started</a>
        </article>`;
      }).join('');
    });
}

document.addEventListener('DOMContentLoaded', () => {
  initUseCases();
  initPricing();
});
