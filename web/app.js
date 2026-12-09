const main = document.querySelector('#main');
const topbar = document.querySelector('#topbar');
let currentUser = JSON.parse(localStorage.getItem('dqiUser') || 'null');
let state = null;

const esc = value => String(value ?? '').replace(/[&<>'"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;',"'":'&#39;','"':'&quot;'}[c]));
const fmt = value => value === null || value === undefined || value === '' ? '—' : esc(value);
const badge = status => `<span class="badge ${String(status).toLowerCase()}">${esc(status)}</span>`;

async function api(path, options={}) {
  const headers = {'Content-Type':'application/json', ...(options.headers || {})};
  if (currentUser) headers['X-User-ID'] = String(currentUser.id);
  const response = await fetch(path, {...options, headers});
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error || `Request failed (${response.status})`);
  return data;
}

function message(text, kind='success') {
  const box = document.createElement('div'); box.className=`alert ${kind}`; box.setAttribute('role','alert'); box.textContent=text;
  main.prepend(box); setTimeout(() => box.remove(), 6000);
}

async function loadState() { state = await api('/api/state'); return state; }

async function showLogin() {
  topbar.hidden = true;
  const {users} = await api('/api/bootstrap');
  main.innerHTML = `<section class="login-card"><p class="eyebrow">LOCAL DEMO</p><h1>Choose a persona</h1><p>Use the four demo identities to test contributor, steward, manager, and administrator behavior. This is intentionally not production authentication.</p><form id="login-form" class="stack"><label>Demo user<select name="user_id" required><option value="">Select a user</option>${users.map(u=>`<option value="${u.id}">${esc(u.display_name)} — ${esc(u.role)}</option>`).join('')}</select></label><button class="primary">Continue</button></form></section>`;
  document.querySelector('#login-form').addEventListener('submit', e => {e.preventDefault(); const id=Number(new FormData(e.target).get('user_id')); currentUser=users.find(u=>u.id===id); localStorage.setItem('dqiUser',JSON.stringify(currentUser)); startApp();});
}

async function startApp() {
  topbar.hidden=false;
  document.querySelector('#current-user').textContent=`${currentUser.display_name} · ${currentUser.role}`;
  document.querySelector('#admin-nav').hidden=currentUser.role!=='Administrator';
  await navigate('dashboard');
}

async function navigate(view, id=null) {
  main.innerHTML='<div class="spinner">Loading…</div>';
  try {
    if (view==='dataset-detail') return renderDatasetDetail(id);
    if (view==='issue-detail') return renderIssueDetail(id);
    await loadState();
    if (view==='dashboard') renderDashboard();
    else if (view==='datasets') renderDatasets();
    else if (view==='new-dataset') renderNewDataset();
    else if (view==='issues') renderIssues();
    else if (view==='manual') renderManualIssue();
    else if (view==='admin') renderAdmin();
  } catch(err) { main.innerHTML=`<div class="alert error" role="alert">${esc(err.message)}</div>`; }
  main.focus();
}

function renderDashboard() {
  const m=state.metrics, recent=state.datasets.slice(0,8), max=Math.max(1,...state.rules.map(r=>r.failures));
  main.innerHTML=`<div class="page-head"><div><p class="eyebrow">EXECUTIVE OVERVIEW</p><h1>Data quality dashboard</h1><p>Scores, issue backlog, and recent processing activity.</p></div><button class="primary" data-view="new-dataset">New dataset</button></div>
  <section class="cards" aria-label="Key metrics">${[['Datasets',m.datasets],['Rows checked',m.rows_checked],['Open issues',m.open_issues],['Critical open',m.critical_open],['Overdue',m.overdue]].map(x=>`<article><span>${x[0]}</span><strong>${x[1]}</strong></article>`).join('')}</section>
  <div class="grid-2"><section class="panel"><div class="section-head"><h2>Recent datasets</h2><button data-view="datasets">View all</button></div><table><thead><tr><th>Dataset</th><th>Status</th><th>Rows</th><th>Score</th></tr></thead><tbody>${recent.length?recent.map(d=>`<tr><td><button class="plain" data-dataset="${d.id}">${esc(d.dataset_number)}<br><small>${esc(d.dataset_name)}</small></button></td><td>${badge(d.status)}</td><td>${d.total_rows}</td><td>${fmt(d.quality_score)}</td></tr>`).join(''):'<tr><td colspan="4" class="empty">No datasets yet. Upload the valid sample first.</td></tr>'}</tbody></table></section>
  <section class="panel"><h2>Failures by rule</h2><div class="bars">${state.rules.map(r=>`<div><span>${esc(r.rule_code)} · ${esc(r.name)}</span><strong>${r.failures}</strong><i style="width:${Math.max(1,r.failures/max*100)}%"></i></div>`).join('')}</div></section></div>
  ${currentUser.role==='Administrator'?'<button id="run-sla">Run SLA monitor now</button>':''}`;
  wireNavigation(); if(currentUser.role==='Administrator') document.querySelector('#run-sla').onclick=async()=>{const r=await api('/api/admin/run-sla',{method:'POST',body:'{}'});await navigate('dashboard');message(`Marked ${r.updated} issue(s) overdue.`)};
}

function renderDatasets() {
  main.innerHTML=`<div class="page-head"><div><p class="eyebrow">DATASET INTAKE</p><h1>Datasets</h1></div><button class="primary" data-view="new-dataset">New dataset</button></div><section class="panel"><table><thead><tr><th>Number</th><th>Name</th><th>Status</th><th>Rows</th><th>Issues</th><th>Score</th><th>Submitted</th></tr></thead><tbody>${state.datasets.length?state.datasets.map(d=>`<tr><td><button class="plain" data-dataset="${d.id}">${esc(d.dataset_number)}</button></td><td>${esc(d.dataset_name)}</td><td>${badge(d.status)}</td><td>${d.total_rows}</td><td>${d.issue_count}</td><td>${fmt(d.quality_score)}</td><td>${fmt(d.submitted_on)}</td></tr>`).join(''):'<tr><td colspan="7" class="empty">No datasets.</td></tr>'}</tbody></table></section>`; wireNavigation();
}

function renderNewDataset() {
  main.innerHTML=`<p class="eyebrow">CUSTOMER MASTER</p><h1>New dataset</h1><p>Use the exact seven-column UTF-8 CSV contract. Start with <code>data/sample_valid.csv</code>.</p><form id="dataset-form" class="panel form-grid"><label>Dataset name *<input name="dataset_name" required maxlength="200"></label><label>Source system<input name="source_system" maxlength="100" value="Training CRM"></label><label>Business owner email *<input type="email" name="business_owner" required value="manager@example.com"></label><label>Data steward email<input type="email" name="data_steward" value="steward1@example.com"></label><label>Version label<input name="version_label" value="v1"></label><label>Customer Master CSV<input type="file" name="data_file" accept=".csv,text/csv" required></label><div class="full actions"><button name="action" value="draft">Save draft</button><button class="primary" name="action" value="submit">Save and submit</button></div></form><section class="note"><strong>Exact header</strong><code>CustomerID,CustomerName,Email,Phone,Country,OwnerEmail,CreatedDate</code><p>Quoted commas and multiline values are intentionally rejected by this MVP.</p></section>`;
  const form=document.querySelector('#dataset-form'); let action='submit'; form.querySelectorAll('button[name=action]').forEach(b=>b.onclick=()=>action=b.value);
  form.addEventListener('submit',async e=>{e.preventDefault(); const fd=new FormData(form),file=fd.get('data_file'); if(!file.name.toLowerCase().endsWith('.csv')) return message('Choose a .csv file.','error'); const payload=Object.fromEntries(fd.entries()); delete payload.data_file; payload.file_name=file.name; payload.csv_text=await file.text(); payload.action=action; try{const r=await api('/api/datasets',{method:'POST',body:JSON.stringify(payload)});navigate('dataset-detail',r.id)}catch(err){message(err.message,'error')}});
}

async function renderDatasetDetail(id) {
  const data=await api(`/api/datasets/${id}`),d=data.dataset;
  main.innerHTML=`<div class="page-head"><div><p class="eyebrow">${esc(d.dataset_number)}</p><h1>${esc(d.dataset_name)}</h1><p>${fmt(d.source_system)} · ${esc(d.data_domain)}</p></div>${badge(d.status)}</div>${d.status==='Failed'?`<div class="alert error"><strong>Processing failed.</strong> ${esc(d.error_summary)}<br>Correlation ID: <code>${esc(d.correlation_id)}</code></div>`:''}${d.status==='Draft'?`<button class="primary" id="submit-draft">Submit dataset</button>`:''}
  <section class="cards">${[['Quality score',fmt(d.quality_score)],['Total rows',d.total_rows],['Valid rows',d.valid_rows],['Issues',d.issue_count],['Critical',d.critical_issue_count]].map(x=>`<article><span>${x[0]}</span><strong>${x[1]}</strong></article>`).join('')}</section>
  <section class="panel"><h2>Source rows</h2><div class="table-scroll"><table><thead><tr><th>Line</th><th>Customer ID</th><th>Name</th><th>Email</th><th>Phone</th><th>Country</th><th>Owner</th><th>Date</th><th>Valid</th></tr></thead><tbody>${data.rows.length?data.rows.map(r=>`<tr><td>${r.row_number}</td><td>${fmt(r.customer_id)}</td><td>${fmt(r.customer_name)}</td><td>${fmt(r.email)}</td><td>${fmt(r.phone)}</td><td>${fmt(r.country)}</td><td>${fmt(r.owner_email)}</td><td>${fmt(r.created_date_text)}</td><td>${r.is_valid?'Yes':`No (${r.issue_count})`}</td></tr>`).join(''):'<tr><td colspan="9" class="empty">No rows created.</td></tr>'}</tbody></table></div></section>
  <section class="panel"><h2>Generated issues</h2><table><thead><tr><th>Issue</th><th>Line</th><th>Rule</th><th>Severity</th><th>Status</th><th>Field/value</th></tr></thead><tbody>${data.issues.length?data.issues.map(i=>`<tr><td><button class="plain" data-issue="${i.id}">${esc(i.issue_number)}</button></td><td>${fmt(i.row_number)}</td><td>${fmt(i.rule_code)}</td><td>${esc(i.severity)}</td><td>${badge(i.status)}</td><td>${fmt(i.field_name)}: ${fmt(i.current_value)}</td></tr>`).join(''):'<tr><td colspan="6" class="empty">No issues.</td></tr>'}</tbody></table></section>
  <section class="panel"><h2>Processing runs</h2><table><thead><tr><th>Run</th><th>Status</th><th>Stage</th><th>Started</th><th>Ended</th><th>Correlation ID</th></tr></thead><tbody>${data.runs.map(r=>`<tr><td>${esc(r.run_number)}</td><td>${esc(r.status)}</td><td>${esc(r.stage)}</td><td>${esc(r.started_on)}</td><td>${fmt(r.ended_on)}</td><td><code>${esc(r.correlation_id)}</code></td></tr>`).join('')}</tbody></table></section>`;
  wireNavigation(); const submit=document.querySelector('#submit-draft'); if(submit) submit.onclick=async()=>{try{await api(`/api/datasets/${id}/submit`,{method:'POST',body:'{}'});renderDatasetDetail(id)}catch(err){message(err.message,'error')}};
}

function renderIssues() {
  main.innerHTML=`<div class="page-head"><div><p class="eyebrow">REMEDIATION</p><h1>Issues</h1></div><button class="primary" data-view="manual">Register manual issue</button></div><section class="panel"><table><thead><tr><th>Issue</th><th>Dataset/line</th><th>Rule</th><th>Title</th><th>Severity</th><th>Status</th><th>Owner</th><th>Due</th></tr></thead><tbody>${state.issues.length?state.issues.map(i=>`<tr><td><button class="plain" data-issue="${i.id}">${esc(i.issue_number)}</button></td><td>${fmt(i.dataset_number)}${i.row_number?` / ${i.row_number}`:''}</td><td>${fmt(i.rule_code)}</td><td>${esc(i.title)}</td><td>${esc(i.severity)}</td><td>${badge(i.status)}</td><td>${fmt(i.assigned_to)}</td><td>${fmt(i.due_date)}${i.sla_breached?' · Overdue':''}</td></tr>`).join(''):'<tr><td colspan="8" class="empty">No issues.</td></tr>'}</tbody></table></section>`; wireNavigation();
}

function renderManualIssue() {
  main.innerHTML=`<p class="eyebrow">MANUAL INTAKE</p><h1>Register a data-quality issue</h1><form id="manual-form" class="panel form-grid"><label>Title *<input name="title" required maxlength="250"></label><label>Severity<select name="severity"><option>Low</option><option selected>Medium</option><option>High</option><option>Critical</option></select></label><label class="full">Description *<textarea name="description" rows="6" required></textarea></label><label>Assign to<input name="assigned_to" value="steward1@example.com"></label><div class="full"><button class="primary">Create issue</button></div></form>`; document.querySelector('#manual-form').onsubmit=async e=>{e.preventDefault();try{const r=await api('/api/issues/manual',{method:'POST',body:JSON.stringify(Object.fromEntries(new FormData(e.target).entries()))});navigate('issue-detail',r.id)}catch(err){message(err.message,'error')}};
}

async function renderIssueDetail(id) {
  const data=await api(`/api/issues/${id}`),i=data.issue,canManage=['Steward','Manager','Administrator'].includes(currentUser.role),canClose=['Manager','Administrator'].includes(currentUser.role);
  main.innerHTML=`<div class="page-head"><div><p class="eyebrow">${esc(i.issue_number)}</p><h1>${esc(i.title)}</h1><p>${esc(i.issue_source)} · ${esc(i.severity)} · due ${fmt(i.due_date)}</p></div>${badge(i.status)}</div><div class="grid-2"><section class="panel"><h2>Evidence</h2><dl><dt>Dataset</dt><dd>${fmt(i.dataset_number)} ${fmt(i.dataset_name)}</dd><dt>CSV line</dt><dd>${fmt(i.row_number)}</dd><dt>Rule</dt><dd>${fmt(i.rule_code)} ${fmt(i.rule_name)}</dd><dt>Field</dt><dd>${fmt(i.field_name)}</dd><dt>Current value</dt><dd><code>${fmt(i.current_value)}</code></dd><dt>Description</dt><dd>${fmt(i.description)}</dd><dt>Assigned to</dt><dd>${fmt(i.assigned_to)}</dd><dt>Resolution</dt><dd>${fmt(i.resolution_comment)}</dd></dl></section><section class="panel"><h2>Take action</h2>${canManage?`<form id="issue-action" class="stack"><label>Assign to<input name="assigned_to" placeholder="steward1@example.com"></label><label>Comment / evidence<input name="comment" placeholder="Required for Resolve or Reject"></label><div class="actions"><button name="action" value="assign">Assign</button><button name="action" value="start">Start work</button><button class="primary" name="action" value="resolve">Resolve</button>${canClose?'<button name="action" value="verify">Verify & close</button><button class="danger" name="action" value="reject">Reject fix</button>':''}</div></form>`:'<p>Your persona has read-only access to remediation actions.</p>'}<p class="hint">The server enforces role permissions; hiding buttons alone is not security.</p></section></div><section class="panel"><h2>Action timeline</h2><table><thead><tr><th>When</th><th>Action</th><th>From → To</th><th>By</th><th>Comment</th></tr></thead><tbody>${data.actions.length?data.actions.map(a=>`<tr><td>${esc(a.performed_on)}</td><td>${esc(a.action_type)}</td><td>${fmt(a.from_status)} → ${fmt(a.to_status)}</td><td>${esc(a.performed_by)}</td><td>${fmt(a.comment)}</td></tr>`).join(''):'<tr><td colspan="5" class="empty">No actions yet.</td></tr>'}</tbody></table></section>`;
  const form=document.querySelector('#issue-action'); if(form){let action='';form.querySelectorAll('button[name=action]').forEach(b=>b.onclick=()=>action=b.value);form.onsubmit=async e=>{e.preventDefault();const payload=Object.fromEntries(new FormData(form).entries());payload.action=action;try{await api(`/api/issues/${id}/action`,{method:'POST',body:JSON.stringify(payload)});renderIssueDetail(id)}catch(err){message(err.message,'error')}}}
}

function renderAdmin() {
  if(currentUser.role!=='Administrator') return navigate('dashboard');
  const weight=state.rules.filter(r=>r.enabled).reduce((a,r)=>a+Number(r.weight),0);
  main.innerHTML=`<p class="eyebrow">ADMINISTRATION</p><h1>Quality rule catalogue</h1><p>Enabled rule weight total: <strong>${weight}</strong>. The approved baseline is 100.</p><section class="panel"><table><thead><tr><th>Order</th><th>Code</th><th>Name</th><th>Dimension</th><th>Field</th><th>Severity</th><th>Weight</th><th>Enabled</th><th></th></tr></thead><tbody>${state.rules.map(r=>`<tr><td>${r.evaluation_order}</td><td>${esc(r.rule_code)}</td><td>${esc(r.name)}</td><td>${esc(r.dimension)}</td><td>${esc(r.target_field)}</td><td>${esc(r.severity)}</td><td>${r.weight}</td><td>${r.enabled?'Yes':'No'}</td><td><button data-toggle-rule="${r.id}">${r.enabled?'Disable':'Enable'}</button></td></tr>`).join('')}</tbody></table></section>`; document.querySelectorAll('[data-toggle-rule]').forEach(b=>b.onclick=async()=>{try{await api(`/api/admin/rules/${b.dataset.toggleRule}/toggle`,{method:'POST',body:'{}'});await navigate('admin');message('Rule status updated.')}catch(err){message(err.message,'error')}});
}

function wireNavigation() {
  main.querySelectorAll('[data-view]').forEach(b=>b.addEventListener('click',()=>navigate(b.dataset.view)));
  main.querySelectorAll('[data-dataset]').forEach(b=>b.addEventListener('click',()=>navigate('dataset-detail',b.dataset.dataset)));
  main.querySelectorAll('[data-issue]').forEach(b=>b.addEventListener('click',()=>navigate('issue-detail',b.dataset.issue)));
}

document.querySelectorAll('#topbar [data-view]').forEach(b=>b.addEventListener('click',()=>navigate(b.dataset.view)));
document.querySelector('#sign-out').addEventListener('click',()=>{localStorage.removeItem('dqiUser');currentUser=null;state=null;showLogin()});
currentUser ? startApp() : showLogin();
