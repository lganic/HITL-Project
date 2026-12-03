'use strict';
const $ = s => document.querySelector(s);
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const pretty = v => JSON.stringify(v, null, 2);
const fragment = new URLSearchParams(location.hash.slice(1));
const token = fragment.get('session') || sessionStorage.getItem('hitl-session') || '';
if (token) sessionStorage.setItem('hitl-session', token);
history.replaceState(null, '', location.pathname);
// Remember the workspace for this tab: a reload must not silently switch live work to the demo.
let mode = (fragment.get('mode') || sessionStorage.getItem('hitl-mode')) === 'live' ? 'live' : 'demo';
sessionStorage.setItem('hitl-mode', mode);
let selected = null, snapshot = null, activeTab = 'review', renderKey = '', refreshing = false, viewGeneration = 0;
const cache = new Map();
$('#mode').value = mode;

// ---------- vocabulary ----------
const KIND_LABELS = {
  collected:'Collected requirements', model:'Requirements model', srs:'Software requirements spec (SRS)', srs_prose:'SRS prose',
  design_search:'Catalog searches', design_observations:'Catalog observations', design_options:'Architecture options',
  design_refined:'Refined architecture', adr:'Architecture decision record', main:'Canonical source',
  plan_a:'Plan A', plan_b:'Plan B', candidate_a:'Candidate A source', candidate_b:'Candidate B source',
  evidence_a:'Measured checks · candidate A', evidence_b:'Measured checks · candidate B', candidate_diff:'A → B source diff',
  review_a:'Independent review A', review_b:'Independent review B', test_context:'Testing context', test_plan:'Test plan',
  test_bundle:'Code bundle under test', test_action:'Proposed check', test_result:'Check result', test_summary:'Result summary',
  action_log:'Action log entry', test_completion:'Completion request', test_signoff:'Testing sign-off',
  deployment_help:'Deployment instructions', deployment_record:'Deployment record', review_pack:'Demo & review pack',
  explanation:'Answer to your question'
};
// Artifacts to show expanded at each checkpoint; everything else is supporting context.
const PRIMARY = {
  'req.clarify':['collected'], 'req.check':['model'], 'design.direction':['design_options','design_refined'],
  'design.decision':['design_refined'], 'dev.plan_review':['plan_a','plan_b'], 'dev.final':['review_a','review_b','evidence_a','evidence_b'],
  'test.plan_review':['test_plan','test_action','test_summary','test_result'], 'test.policy':['test_action'],
  'test.verify':['test_completion','test_summary'], 'deploy.manual':['deployment_help'], 'review.feedback':['review_pack']
};
const ACTION_LABELS = {approve:'Approve', modify:'Request modifications', reject:'Reject', info:'Ask for information'};
const humanize = k => String(k).replaceAll('_',' ').replace(/^./, c => c.toUpperCase());
const kindLabel = k => KIND_LABELS[k] || humanize(k);
const guide = () => snapshot?.guide || {steps:{}, checkpoints:{}, routes:{}};
const stepInfo = s => guide().steps[s] || {actor:'Engine', doing:s};
const seconds = n => n >= 60 ? `${Math.floor(n/60)}m ${Math.round(n%60)}s` : `${Math.max(0, Math.round(n))}s`;

function showError(error) { $('#error').textContent = error.message || error; $('#error').hidden = false; }
async function api(path, body) {
  const response = await fetch(path, {method: body ? 'POST' : 'GET', headers: {'X-HITL-Session': token, ...(body ? {'Content-Type':'application/json'} : {})}, ...(body ? {body:JSON.stringify(body)} : {})});
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || 'Request failed');
  return data;
}
function query(path, extra={}) { return path + '?' + new URLSearchParams({mode, ...(selected ? {project:selected} : {}), ...extra}); }
function status(p) { return p.state === 'review.closed' ? 'complete' : (snapshot.jobs[p.id]?.status === 'running' ? 'running' : p.status); }
function badge(value, label) { return `<span class="badge ${esc(value)}">${esc(label ?? value)}</span>`; }

async function refresh(force=false) {
  if (refreshing) return;
  refreshing = true;
  const requestMode = mode, requestProject = selected;
  try {
    const data = await api(query('/api/state'));
    if (requestMode !== mode || requestProject !== selected) return;
    snapshot = data;
    $('#connection').textContent = '● Connected locally';
    $('#notice').textContent = mode === 'demo' ? 'INTERACTIVE DEMO · Scripted agents, a fixed normalizer task, and real checks on allowlisted fixture code. You make every decision. Nothing is deployed.' : 'LIVE WORKSPACE · Agents use your configured provider; API charges may apply. Generated code runs in Docker after your explicit approval.';
    renderProjects();
    const counts = ['waiting','running','ready','complete'].map(s => data.projects.filter(p => status(p) === s).length);
    $('#metrics').innerHTML = counts.map((n,i)=>`<div class="metric"><strong>${n}</strong><span>${['Needs your review','Work in progress','Ready to continue','Completed'][i]}</span></div>`).join('');
    if (!selected && data.projects.length) { selected = data.projects[0].id; renderKey = ''; return; }
    $('#empty').hidden = Boolean(selected); $('#detail').hidden = !selected;
    if (data.project) {
      renderProject();
      const job = data.jobs[selected];
      const key = [mode,selected,data.project.revision,data.gate?.id,activeTab,data.artifacts.length,job?.status,job?.state,job?.error].join('|');
      if (force || key !== renderKey) {
        // A question response changes artifacts without replacing the gate. Preserve the user's draft.
        const form = $('#decision-form');
        const draft = form && form.dataset.gate === data.gate?.id ? Object.fromEntries(new FormData(form)) : null;
        renderKey = key;
        await renderPanel(draft);
      }
    }
  } catch(error) {
    if (requestMode !== mode || requestProject !== selected) return;
    // The selected project was deleted (possibly from another window); fall back to the list.
    if (requestProject && error.message === 'Record not found') { selected = null; renderKey = ''; $('#detail').hidden = true; return; }
    $('#connection').textContent = 'Connection needs attention'; showError(error);
  }
  finally { refreshing = false; }
}

function projectLine(p) {
  const s = status(p), info = stepInfo(snapshot.jobs[p.id]?.state || p.state);
  if (s === 'complete') return 'Iteration closed';
  if (s === 'waiting') return 'Your turn · ' + info.doing;
  if (s === 'running') return 'Working · ' + info.actor;
  if (s === 'failed') return 'Stopped · needs recovery';
  return 'Ready · next: ' + info.actor;
}
function renderProjects() {
  const filter = $('#search').value.toLowerCase();
  $('#project-count').textContent = snapshot.projects.length;
  $('#projects').innerHTML = snapshot.projects.filter(p=>p.name.toLowerCase().includes(filter)).map(p=>`<button class="project-card ${p.id===selected?'selected':''} ${esc(status(p))}" data-project="${esc(p.id)}"><strong>${esc(p.name)}</strong><small>${esc(projectLine(p))}</small></button>`).join('');
}

// Automated steps "Run to next checkpoint" will typically perform from a state (branches are conditional).
function upcoming(state) {
  const order = Object.values(snapshot.workflows).flat(), steps = [];
  for (let i = order.indexOf(state); i >= 0 && i < order.length; i++) {
    const s = order[i];
    if (snapshot.human_states.includes(s)) return {steps, gate: s};
    if (s === 'review.closed') break;
    steps.push(s);
  }
  return {steps, gate: null};
}

function renderJob(p) {
  const job = snapshot.jobs[selected], box = $('#job');
  if (p.error) {
    box.className = 'job-failed';
    box.innerHTML = `<strong>Stopped at ${esc(stepInfo(p.state).actor)}.</strong> ${esc(p.error)}<p class="hint">Correct the cause (for example provider settings or Docker), then choose <em>Recover interrupted work</em> to retry this step.</p>`;
    return;
  }
  if (!job) { box.className = ''; box.innerHTML = ''; return; }
  const done = job.steps || [];
  const doneList = done.length ? `<ol class="run-steps">${done.map(s=>`<li><span class="tick">✓</span>${esc(stepInfo(s.state).actor)} <span class="muted">· ${esc(stepInfo(s.state).doing)}</span><span class="time">${seconds(s.seconds)}</span></li>`).join('')}</ol>` : '';
  if (job.status === 'running') {
    const info = stepInfo(job.state || p.state), now = snapshot.now;
    const label = job.state ? `<strong>${esc(info.actor)}</strong> · ${esc(info.doing)}…` : `<strong>Recording your decision…</strong>`;
    box.className = 'job-running';
    box.innerHTML = `<div class="now"><span class="spinner" aria-hidden="true"></span><div>${label}<small>This step ${seconds(now - (job.step_started || job.started))} · whole run ${seconds(now - job.started)} · You can inspect other projects meanwhile.</small></div></div>${doneList}`;
    return;
  }
  if (job.status === 'failed') { box.className = 'job-failed'; box.innerHTML = `<strong>That operation did not complete.</strong> ${esc(job.error)}`; return; }
  const total = done.reduce((t,s)=>t+s.seconds,0);
  const next = p.status === 'waiting' ? `Now waiting for you: <strong>${esc(stepInfo(p.state).doing)}</strong>.` : p.state === 'review.closed' ? 'The iteration is closed.' : 'Ready to continue.';
  box.className = 'job-done';
  box.innerHTML = done.length ? `<details><summary>Agents finished ${done.length} step${done.length===1?'':'s'} in ${seconds(total)}. ${next}</summary>${doneList}</details>` : `<p>${job.operation === 'decide' ? 'Decision recorded.' : 'Operation finished.'} ${next}</p>`;
}

function renderProject() {
  const p = snapshot.project, busy = snapshot.jobs[selected]?.status === 'running' || p.status === 'running';
  $('#project-name').textContent = p.name; $('#project-goal').textContent = p.goal;
  $('#project-meta').textContent = `ITERATION ${p.iteration} / ${p.state}`;
  $('#project-status').outerHTML = `<span id="project-status" class="badge ${esc(status(p))}">${esc(status(p) === 'waiting' ? 'your turn' : status(p))}</span>`;
  const visited = new Set(snapshot.events.filter(e=>e.type==='step_completed'||e.type==='human_decision').map(e=>e.state));
  const live = snapshot.jobs[selected]?.status === 'running' && snapshot.jobs[selected].state || p.state;
  $('#workflow').innerHTML = Object.entries(snapshot.workflows).map(([phase,states],i)=>`<div class="phase ${states.includes(live)?'current':states.some(s=>visited.has(s))?'visited':''}">${String(i+1).padStart(2,'0')} ${phase}<small>${states.includes(live)?'Current phase':states.some(s=>visited.has(s))?'Previously visited':'Upcoming'}</small></div>`).join('');
  const phase = Object.values(snapshot.workflows).find(states => states.includes(live)) || [];
  $('#substeps').innerHTML = phase.map(s => {
    const info = stepInfo(s), human = snapshot.human_states.includes(s);
    const cls = s === live ? 'current' : visited.has(s) ? 'done' : '';
    const label = human ? (s === live ? 'You: ' + info.doing : 'You') : info.actor;
    return `<span class="substep ${cls} ${human?'human':''}" title="${esc(info.actor + ': ' + info.doing)}">${human?'👤 ':''}${esc(label)}</span>`;
  }).join('<span class="arrow">→</span>');
  $('#run').disabled = $('#step').disabled = busy || p.status !== 'ready' || p.state === 'review.closed';
  $('#recover').hidden = !['failed','running'].includes(p.status);
  $('#recover').disabled = busy && snapshot.jobs[selected]?.status === 'running';
  $('#rework').hidden = !p.state.startsWith('test.'); $('#rework').disabled = busy;
  const undo = snapshot.rewind;
  $('#rewind').hidden = !undo; $('#rewind').disabled = busy || !undo?.rewindable;
  $('#rewind').title = !undo ? '' : undo.rewindable ? `Undo “${ACTION_LABELS[undo.action] || undo.action}” at ${stepInfo(undo.state).doing}` : 'That decision was made before rewind was available, so it cannot be rewound';
  $('#delete').disabled = busy;
  renderJob(p);
  const values = {audit:true, accepted:Boolean(p.data.merge_decision || p.data.selected_candidate || p.iteration > 1), tested:Boolean(p.data.test_bundle)};
  for(const option of $('#export-kind').options) option.disabled = !values[option.value];
  if($('#export-kind').selectedOptions[0].disabled) $('#export-kind').value='audit';
}

async function artifact(id) {
  if(!cache.has(id)) cache.set(id, await api(query('/api/artifact',{id})));
  return cache.get(id);
}

// ---------- readable artifact rendering ----------
function jsonBlock(value) { return `<pre>${esc(pretty(value))}</pre>`; }
function sourceFiles(files) {
  return Object.entries(files || {}).map(([name,text])=>`<div class="file-label">${esc(name)}</div><pre class="source">${esc(text)}</pre>`).join('') || '<p class="muted">No source files in this snapshot.</p>';
}
const ORDER = ['summary','recommendation','questions','answer','objective','approach','tool','expected_result','confidence','next','status','record',
  'observations','requirements','options','decision','human_rationale','steps','acceptance_mapping','failures','differences','risk_analysis','tradeoffs',
  'success_criteria','assumptions','constraints','entities','relationships','overview','glossary','instructions','rollback','demo_steps',
  'stakeholder_questions','evidence','remaining_work','side_effects','interventions','risks','alternatives','rationale'];
const SKIP = new Set(['_invocation','files','test_files','diff','checks','stdout','stderr']);
const isArtId = v => typeof v === 'string' && /^(art|dec|exec|gate)_[a-f0-9]{8,}$/.test(v);
function chips(list) { return `<span class="chips">${list.map(x=>`<code class="chip">${esc(isArtId(x) ? x.slice(0,4)+'…'+x.slice(-6) : x)}</code>`).join('')}</span>`; }
function textValue(v) { return isArtId(v) ? `<code class="chip">${esc(v)}</code>` : `<p>${esc(v)}</p>`; }
function itemHtml(item, depth) {
  if (item && typeof item === 'object' && !Array.isArray(item)) {
    if ('claim' in item) return `${esc(item.claim)} ${item.evidence ? chips(item.evidence) : ''}`;
    if ('statement' in item) return `<strong>${esc(item.id)}</strong> ${esc(item.statement)} ${item.priority ? badge('neutral', item.priority) : ''}${item.acceptance ? `<ul class="acceptance">${item.acceptance.map(a=>`<li>${esc(a)}</li>`).join('')}</ul>` : ''}`;
    if ('requirement' in item && 'test' in item) return `<strong>${esc(item.requirement)}</strong> → <code>${esc(item.test)}</code>`;
    if ('source' in item && 'target' in item) return `<strong>${esc(item.source)}</strong> → <strong>${esc(item.target)}</strong>: ${esc(item.description)}`;
    if ('name' in item && 'attributes' in item) return `<strong>${esc(item.name)}</strong>: ${esc(item.attributes.join(', '))}`;
    if ('query' in item && 'results' in item) return `<em>${esc(item.query)}</em> ${chips(item.results.map(r=>r.id))}`;
    return depth > 1 ? `<details><summary>Details</summary>${jsonBlock(item)}</details>` : definitionList(item, depth + 1);
  }
  return esc(item);
}
function valueHtml(v, depth=0) {
  if (v === null || v === undefined || v === '') return '<p class="muted">—</p>';
  if (typeof v === 'boolean') return `<p>${v ? 'Yes' : 'No'}</p>`;
  if (typeof v === 'number') return `<p>${esc(v)}</p>`;
  if (typeof v === 'string') return textValue(v);
  if (Array.isArray(v)) {
    if (!v.length) return '<p class="muted">None</p>';
    if (v.every(x => typeof x === 'string')) return v.every(isArtId) ? chips(v) : `<ul>${v.map(x=>`<li>${esc(x)}</li>`).join('')}</ul>`;
    return `<ul class="items">${v.map(x=>`<li>${itemHtml(x, depth)}</li>`).join('')}</ul>`;
  }
  if (depth > 1) return `<details><summary>Details</summary>${jsonBlock(v)}</details>`;
  return definitionList(v, depth + 1);
}
function definitionList(obj, depth) {
  return `<dl>${Object.entries(obj).filter(([k])=>!SKIP.has(k)).map(([k,v])=>`<dt>${esc(humanize(k))}</dt><dd>${valueHtml(v, depth)}</dd>`).join('')}</dl>`;
}
function optionCards(options, recommended) {
  return `<div class="options">${options.map(o=>`<div class="option-card ${recommended && recommended.includes(o.id) ? 'recommended' : ''}"><div class="row"><code>${esc(o.id)}</code>${recommended && recommended.includes(o.id) ? badge('pass','agent pick') : ''}</div><p>${esc(o.description)}</p><ul>${o.tradeoffs.map(t=>`<li>${esc(t)}</li>`).join('')}</ul>${o.evidence ? `<small class="muted">Evidence ${chips(o.evidence)}</small>` : ''}</div>`).join('')}</div>`;
}
function readable(p) {
  const keys = Object.keys(p).filter(k => !SKIP.has(k)).sort((a,b) => (ORDER.indexOf(a)+1 || 999) - (ORDER.indexOf(b)+1 || 999));
  return keys.map(k => {
    const v = p[k];
    if (k === 'summary') return `<p class="lead">${esc(v)}</p>`;
    if (k === 'recommendation' || k === 'answer') return `<div class="callout"><strong>${k === 'answer' ? 'Answer' : 'Agent recommendation'}</strong><p>${esc(v)}</p></div>`;
    if (k === 'questions') return v.length ? `<div class="callout warn"><strong>Questions for you</strong><ol>${v.map(q=>`<li>${esc(q)}</li>`).join('')}</ol></div>` : '';
    if (k === 'options' && Array.isArray(v)) return `<h5>Options</h5>${optionCards(v, p.recommendation)}`;
    if (k === 'confidence') return `<h5>Confidence</h5><p>${Math.round(v*100)}% ${v < .7 ? badge('fail','low') : ''}</p>`;
    if (k === 'tool') return `<h5>Check to run</h5><p><code class="chip">${esc(v)}</code></p>`;
    if (k === 'next') return `<h5>Agent suggests</h5><p>${v === 'complete' ? 'Request completion' : 'Run another check'}</p>`;
    return `<h5>${esc(humanize(k))}</h5>${valueHtml(v)}`;
  }).join('');
}
function agentMeta(p) {
  const inv = p._invocation;
  if (!inv) return '';
  const tokens = inv.usage?.total_tokens;
  return `<div class="meta-line">Produced by <strong>${esc(inv.role)}</strong>${inv.model ? ' · '+esc(inv.model) : ''} · ${inv.attempts} attempt${inv.attempts===1?'':'s'}${tokens ? ' · '+tokens.toLocaleString()+' tokens' : ''}</div>`;
}
function artifactContent(art, withHeading=true) {
  const p = art.payload || art.content;
  let html = withHeading ? `<div class="eyebrow">${esc(kindLabel(art.kind))} ${art.version ? '· VERSION '+art.version : ''}</div>` : '';
  if (art.kind === 'test_action' && p.proposal) {
    // The agent's proposal is what the human reads; scope and policy are the engine's binding of it.
    const policy = p.policy || {};
    return html + agentMeta(p.proposal) + `<p>${badge(policy.allowed ? 'pass' : 'fail', policy.allowed ? 'policy allows' : 'policy denies')} <span class="muted">${esc(policy.reason || '')}</span></p>`
      + (p.interventions?.length ? `<div class="callout warn"><strong>Intervention signals</strong><ul>${p.interventions.map(i=>`<li>${esc(i)}</li>`).join('')}</ul></div>` : '')
      + readable(p.proposal) + `<details class="raw"><summary>Exact scope and raw JSON</summary>${jsonBlock(p)}</details>`;
  }
  html += agentMeta(p);
  if(p.checks) html += evidenceContent(p);
  html += readable(p);
  if(p.files) html += `<details><summary>Source files (${Object.keys(p.files).length})</summary>${sourceFiles(p.files)}</details>`;
  if(p.test_files) html += `<details><summary>Proposed tests (${Object.keys(p.test_files).length})</summary>${sourceFiles(p.test_files)}</details>`;
  if(p.diff !== undefined) html += diffBlock(p.diff);
  if(!p.checks) for(const k of ['stdout','stderr']) if(p[k]) html += `<h5>${k}</h5><pre>${esc(p[k])}</pre>`;
  html += `<details class="raw"><summary>Raw JSON</summary>${jsonBlock(Object.fromEntries(Object.entries(p).filter(([k])=>!['files','test_files','diff','stdout','stderr'].includes(k))))}</details>`;
  return html;
}
function diffBlock(diff) {
  return `<pre class="diff">${diff ? diff.split('\n').map(line=>`<span class="${line.startsWith('+')?'added':line.startsWith('-')?'removed':'context'}">${esc(line)||' '}</span>`).join('') : 'Candidates have identical source.'}</pre>`;
}
function checkSummary(checks) {
  return Object.entries(checks || {}).map(([name, c]) => {
    const detail = name === 'python_tests' ? `${c.tests_run ?? 0} run · ${c.failures ?? 0} failed · ${c.errors ?? 0} errors` : `${(c.errors||[]).length} errors · ${(c.warnings||[]).length} warnings`;
    return `<div class="check">${badge(c.passed?'pass':'fail', c.passed?'pass':'fail')} <strong>${esc(humanize(name))}</strong> <span class="muted">${esc(detail)}</span></div>`;
  }).join('');
}
function evidenceContent(p) {
  return `<div class="row"><h3>Measured execution</h3>${badge(p.passed?'pass':'fail')}</div><p class="hint">Exit code: ${esc(p.exit_code)} · Duration: ${esc(p.duration_seconds)}s · ${esc(p.execution_mode || p.tool || '')}</p>${checkSummary(p.checks)}<details><summary>Check details</summary>${jsonBlock(p.checks)}</details>${['stdout','stderr'].map(k=>`<details ${p[k] && !p.passed ?'open':''}><summary>Raw ${k}</summary><pre>${esc(p[k] || '(empty)')}</pre></details>`).join('')}${p.stopped?`<p class="error">Stopped: ${esc(p.stopped)}</p>`:''}`;
}

// ---------- panels ----------
async function renderPanel(draft=null) {
  const generation = ++viewGeneration;
  const data = snapshot, p = data.project, panel = $('#panel');
  if(activeTab === 'review') { renderReview(draft); return; }
  if(activeTab === 'tasks') {
    const seen = new Set(data.events.filter(e=>e.type==='step_completed'||e.type==='human_decision').map(e=>e.state));
    panel.innerHTML = `<div class="panel-card"><h3>All workflow tasks</h3><p class="muted">The current task is authoritative. Previously visited tasks can repeat after feedback; upcoming branches are conditional.</p>${Object.entries(data.workflows).map(([phase,states])=>`<h4>${esc(phase.toUpperCase())}</h4><div class="table-wrap"><table><thead><tr><th>Task</th><th>Who</th><th>What happens</th><th>State</th></tr></thead><tbody>${states.map(s=>`<tr class="${s===p.state?'task-current':''}"><td class="task-code">${esc(s)}</td><td>${esc(stepInfo(s).actor)}</td><td>${esc(stepInfo(s).doing)}</td><td>${s===p.state?badge(status(p)):seen.has(s)?'Previously performed':'Pending / conditional'}</td></tr>`).join('')}</tbody></table></div>`).join('')}</div>`; return;
  }
  if(activeTab === 'history') {
    const shown = [...data.events].reverse().filter(e => e.type !== 'step_started');
    panel.innerHTML = `<div class="panel-card"><h3>Activity & decisions</h3>${shown.map(activityItem).join('')}</div>`; return;
  }
  if(activeTab === 'artifacts') {
    panel.innerHTML = `<div class="panel-card"><h3>Versioned artifacts</h3><p class="muted">Inspect any version, including earlier iterations and answers to your questions.</p><select id="artifact-select" aria-label="Artifact version"><option value="">Choose an artifact…</option>${[...data.artifacts].reverse().map(a=>`<option value="${esc(a.id)}">${esc(kindLabel(a.kind))} · v${a.version} · iteration ${a.iteration} · ${esc(a.producer)}</option>`).join('')}</select><div id="artifact-body"></div></div>`; return;
  }
  panel.innerHTML = '<div class="panel-card">Loading evidence…</div>';
  try {
    let html = '';
    if(activeTab === 'code') {
      const keys = ['candidate_a','candidate_b','candidate_diff','review_a','review_b','main','test_bundle'].filter(k=>p.data[k]);
      const arts = await Promise.all(keys.map(k=>artifact(p.data[k])));
      const byKey = Object.fromEntries(keys.map((k,i)=>[k,arts[i]]));
      const source = a => `${agentMeta(a.payload)}${sourceFiles(a.payload.files)}`;
      if(byKey.candidate_a || byKey.candidate_b) html += '<div class="columns">'+['a','b'].map(side=>`<div class="panel-card"><h3>Candidate ${side.toUpperCase()}</h3>${byKey['candidate_'+side]?source(byKey['candidate_'+side]):'<p>Not generated yet.</p>'}</div>`).join('')+'</div>';
      if(byKey.candidate_diff) html += `<div class="panel-card"><h3>Candidate A → B diff</h3>${diffBlock(byKey.candidate_diff.payload.diff)}</div>`;
      html += ['review_a','review_b'].filter(k=>byKey[k]).map(k=>`<div class="panel-card"><h3>${esc(kindLabel(k))}</h3>${artifactContent(byKey[k], false)}</div>`).join('');
      html += ['main','test_bundle'].filter(k=>byKey[k]).map(k=>`<div class="panel-card"><h3>${k==='main'?'Canonical source':'Testing bundle (includes independent tests)'}</h3>${source(byKey[k])}</div>`).join('');
    } else if(activeTab === 'tests') {
      const keys = ['evidence_a','evidence_b','test_plan','test_action','test_result','test_summary','test_completion','test_signoff'].filter(k=>p.data[k]);
      const arts = await Promise.all(keys.map(k=>artifact(p.data[k])));
      html = arts.map(a=>`<div class="panel-card"><h3>${esc(kindLabel(a.kind))}</h3>${artifactContent(a, false)}</div>`).join('');
    }
    if(generation===viewGeneration) panel.innerHTML = html || '<div class="panel-card"><h3>No evidence yet</h3><p class="muted">Run the next workflow task to produce artifacts. Earlier versions remain available under All artifacts.</p></div>';
  } catch(e) { if(generation===viewGeneration) panel.innerHTML=`<div class="error">${esc(e.message)}</div>`; }
}
function activityItem(e) {
  const info = stepInfo(e.state), pl = e.payload || {};
  let title = humanize(e.type), body = '';
  if (e.type === 'step_completed') {
    title = `${info.actor} finished`;
    const kinds = Object.keys(pl.artifacts || {}).map(k => kindLabel(k.replace('@out:','')));
    body = `<p>${esc(info.doing)}${kinds.length ? ` → produced ${esc(kinds.join(', '))}` : ''}</p>`;
  } else if (e.type === 'gate_opened') { title = 'Checkpoint opened for you'; body = `<p>${esc(info.doing)}</p>`; }
  else if (e.type === 'human_decision') { title = `${pl.actor || 'Human'} chose “${ACTION_LABELS[pl.action] || pl.action}”`; body = `${pl.feedback ? `<p>${esc(pl.feedback)}</p>` : ''}<p class="hint">At: ${esc(info.doing)} · Next: ${esc(stepInfo(pl.next).actor)}</p>`; }
  else if (e.type === 'human_rewind') { title = `${pl.actor || 'Human'} rewound “${ACTION_LABELS[pl.action] || pl.action}”`; body = `<p class="hint">Back to: ${esc(stepInfo(pl.restored).doing)}</p>`; }
  else if (e.type === 'step_failed') { title = `${info.actor} failed`; body = `<p class="error">${esc(pl.error)}</p>`; }
  else if (pl.feedback) body = `<p>${esc(pl.feedback)}</p>`;
  return `<div class="activity ${esc(e.type)}"><strong>${esc(title)}</strong><small>${esc(new Date(e.created).toLocaleString())} · ${esc(e.state)}</small>${body}<details><summary>Event details</summary>${jsonBlock(pl)}</details></div>`;
}

function renderNext(p) {
  if (p.state === 'review.closed') return `<div class="panel-card"><div class="eyebrow accent">ITERATION COMPLETE</div><h3>This iteration is closed</h3><p class="muted">Download the accepted source or full audit above.</p></div>`;
  if (p.status === 'failed') return `<div class="panel-card"><div class="eyebrow accent">STOPPED</div><h3>${esc(stepInfo(p.state).actor)} could not finish</h3><p class="muted">Inspect the error above, correct the cause, then choose Recover interrupted work.</p></div>`;
  const job = snapshot.jobs[selected];
  if (job?.status === 'running' || p.status === 'running') return `<div class="panel-card"><div class="eyebrow accent">AGENTS AT WORK</div><h3>Nothing needs you yet</h3><p class="muted">Follow progress above. The next checkpoint opens here automatically.</p></div>`;
  const plan = upcoming(p.state);
  return `<div class="panel-card"><div class="eyebrow accent">NEXT TASK</div><h3>${esc(p.state)}</h3><p>Press <strong>Run to next checkpoint</strong>. The agents will typically:</p><ol class="plan">${plan.steps.map(s=>`<li><strong>${esc(stepInfo(s).actor)}</strong> <span class="muted">${esc(stepInfo(s).doing)}</span></li>`).join('')}</ol>${plan.gate ? `<p>…then stop and ask you: <strong>${esc(stepInfo(plan.gate).doing)}</strong>.</p>` : ''}<p class="hint">Feedback can change the route; every checkpoint still waits for you.</p></div>`;
}

function renderReview(draft) {
  const gate = snapshot.gate, p = snapshot.project;
  if(!gate) { $('#panel').innerHTML = renderNext(p); return; }
  const g = gate.proposal, cp = guide().checkpoints[gate.state] || {}, routes = g.routes || guide().routes[gate.state] || {};
  const denied = g.policy && g.policy.allowed === false;
  // On a design feedback round the refined options are the proposal; the originals are history.
  const primaryKinds = g.revision ? ['design_refined'] : PRIMARY[gate.state] || [];
  const label = a => g.revision && a.kind === 'design_options' ? 'Original options (before your feedback)' : g.revision && a.kind === 'design_refined' ? 'Revised options (after your feedback)' : kindLabel(a.kind);
  const rev = g.revision;
  const revision = rev ? `<div class="callout ${rev.changed.length || rev.added.length || rev.dropped.length ? '' : 'warn'}"><strong>Revised after your feedback</strong>
    ${rev.your_feedback ? `<p class="hint">You said: “${esc(rev.your_feedback)}”</p>` : ''}
    <p>${rev.changed.length ? `Changed: ${chips(rev.changed)} ` : ''}${rev.added.length ? `New: ${chips(rev.added)} ` : ''}${rev.dropped.length ? `Dropped: ${chips(rev.dropped)} ` : ''}${rev.unchanged.length ? `Unchanged: ${chips(rev.unchanged)}` : ''}</p>
    ${rev.changed.length || rev.added.length || rev.dropped.length ? '' : '<p>The Refiner did not change any option. Request modifications again with more specific direction, or Reject to explore new options.</p>'}</div>` : '';
  const all = [...g.artifacts, ...(g.test_evidence||[])];
  const primary = primaryKinds.flatMap(k => all.filter(a => a.kind === k));
  const context = all.filter(a => !primary.includes(a));
  const questions = gate.state === 'req.clarify' ? (g.artifacts.find(a=>a.kind==='collected')?.content.questions || []) : [];
  const explanations = snapshot.artifacts.filter(a=>a.kind==='explanation');
  const technical = Object.fromEntries(Object.entries(g).filter(([k])=>!['title','state','proposal','artifacts','test_evidence','risks','required_input','agent_rationales','human_feedback'].includes(k)));

  const choiceOptions = (g.selection_options||[]).map(o=>`<option value="${esc(o)}">${esc(o === 'custom' ? 'custom (write your own approach)' : o)}</option>`).join('');
  const choice = g.selection_options ? `<label data-for="approve">Choose an option<select name="selection" aria-label="Choose an option"><option value="">Select explicitly…</option>${choiceOptions}</select></label>` : '';
  const custom = gate.state==='dev.plan_review'?'<label data-for="approve">Custom approach (when selected)<textarea name="approach" rows="3"></textarea></label>':'';
  const permissionFor = gate.state==='dev.plan_review' ? 'approve' : 'modify';
  const permission = ['dev.plan_review','dev.final'].includes(gate.state)?`<label class="check" data-for="${permissionFor}"><input type="checkbox" name="allow_evaluation">I authorize the displayed bounded sandbox evaluation scope (fixed checks, no network). Required for ${permissionFor === 'approve' ? 'plan approval' : 'a correction round'}.</label>`:'';
  const deploy = gate.state==='deploy.manual'?'<label data-for="approve">Manual deployment status<select name="status" aria-label="Manual deployment status"><option value="">Choose…</option><option value="deferred">Deferred</option><option value="deployed">Deployed manually</option></select></label><label data-for="approve">What you did, or why deferred<textarea name="record" rows="3"></textarea></label>':'';
  const review = gate.state==='review.feedback'?'<label data-for="approve">Demonstration / stakeholder notes<textarea name="demo_notes" rows="3"></textarea></label><label data-for="approve">Next step<select name="outcome" aria-label="Next step"><option value="">Choose…</option><option value="close">Close iteration</option><option value="iterate">Start another iteration</option></select></label><label data-for="approve">New requirements (for another iteration)<textarea name="new_requirements" rows="3"></textarea></label>':'';
  const answers = questions.length ? `<fieldset class="answers" data-for="approve modify"><legend>Answer the questions you care about</legend>${questions.map((q,i)=>`<label>${i+1}. ${esc(q)}<textarea name="answer_${i}" rows="2" placeholder="Leave blank to accept the agent's default assumption"></textarea></label>`).join('')}</fieldset>` : '';
  const actionOptions = g.actions.map(a=>`<option value="${a}" ${a==='approve'&&denied?'disabled':''}>${ACTION_LABELS[a]}${a==='approve'&&denied?' (blocked by policy)':''}</option>`).join('');

  const left = `<div class="panel-card ask-card"><div class="eyebrow accent">YOUR TURN · CHECKPOINT · ${esc(g.source_requirement)}</div><h3>${esc(g.title)}</h3>
    ${rev ? `<p class="ask">${esc(g.proposal)}</p>${revision}` : `${cp.ask ? `<p class="ask">${esc(cp.ask)}</p>` : ''}<p class="muted">${esc(g.proposal)}</p>`}
    ${denied ? `<div class="callout danger"><strong>Policy blocks this action</strong><p>${esc(g.policy.reason)}. Choose Reject so the agent proposes an allowed check.</p></div>` : ''}
    ${g.interventions?.length ? `<div class="callout warn"><strong>Why the agents stopped here</strong><ul>${g.interventions.map(i=>`<li>${esc(i)}</li>`).join('')}</ul></div>` : ''}
    ${g.measured_checks_pass!==undefined?`<p><strong>Current measured checks</strong> ${badge(g.measured_checks_pass?'pass':'fail')}</p>`:''}
    ${cp.look_for ? `<h4>Check before deciding</h4><ul class="checklist">${cp.look_for.map(x=>`<li>${esc(x)}</li>`).join('')}</ul>` : ''}
    <h4>Risks flagged by the agents</h4><ul>${g.risks.map(r=>`<li>${esc(r)}</li>`).join('')}</ul>
    <details><summary>Technical details: scope, policy, routing, checkpoint identity</summary><p class="hint">${esc(g.required_input)}</p>${jsonBlock(technical)}<p class="hint">Gate ${esc(gate.id)}<br>Digest ${esc(gate.digest)}</p></details></div>
    <div class="panel-card"><h3>What the agents produced</h3>
    ${primary.map(a=>`<section class="artifact-section"><h4>${esc(label(a))}</h4>${artifactContent(a, false)}</section>`).join('') || '<p class="muted">See the supporting artifacts below.</p>'}
    ${context.length ? `<h4>Supporting context</h4>${context.map(a=>`<details><summary>${esc(label(a))} · ${esc(a.artifact_id.slice(-8))}</summary>${artifactContent(a, false)}</details>`).join('')}` : ''}
    ${explanations.length?`<h4>Answers to your questions</h4>${explanations.map(a=>`<button class="evidence-link" data-artifact="${a.id}">Explanation v${a.version}</button>`).join('')}<div id="explanation"></div>`:''}</div>`;

  const form = `<form id="decision-form" data-gate="${gate.id}" data-state="${esc(gate.state)}" class="panel-card decision"><div class="eyebrow accent">YOUR DECISION</div><h3>Review, then move forward</h3>
    <label>Reviewer<input name="actor" required value="${esc(snapshot.actor)}"></label>
    <label>Action<select name="action" aria-label="Action">${actionOptions}</select></label>
    <div id="action-effect" class="action-effect" aria-live="polite"></div>
    ${answers}
    <label>Reason, corrections, or question<textarea name="feedback" rows="5" ${questions.length?'':'required'} placeholder=""></textarea></label>
    ${choice}${custom}${permission}${deploy}${review}
    <label class="check" data-for="approve modify reject"><input name="confirmed" type="checkbox" required>I reviewed this checkpoint and intend to submit this decision.</label>
    <label class="check" data-for="approve modify reject"><input name="continue" type="checkbox" checked>Continue automatically to the next checkpoint</label>
    <p id="decision-error" class="error" hidden></p>
    <button type="submit" class="primary wide" ${snapshot.jobs[selected]?.status==='running'?'disabled':''}>Submit decision</button></form>`;

  $('#panel').innerHTML = `<div class="checkpoint-grid"><div>${left}</div>${form}</div>`;
  const f = $('#decision-form');
  if (denied) f.elements.action.value = 'reject';
  if(draft) for(const [name,value] of Object.entries(draft)) { const input = f.elements.namedItem(name); if(input) { if(input.type==='checkbox') input.checked=value==='on'; else input.value=value; } }
  if(draft && !('continue' in draft)) f.elements.continue.checked = false;
  const sync = () => {
    const a = f.elements.action.value, target = a === 'info' ? null : routes[a];
    for (const el of f.querySelectorAll('[data-for]')) el.hidden = !el.dataset.for.split(' ').includes(a);
    f.elements.confirmed.required = a !== 'info';
    f.elements.feedback.placeholder = {approve:'What did you check? Any notes for later agents?', modify:'What should change? Be specific: the agents act on this.', reject:'Why is this wrong, and what should happen instead?', info:'What do you want the agents to explain? The checkpoint stays open.'}[a];
    $('#action-effect').innerHTML = a === 'info'
      ? '<strong>What happens:</strong> an explainer agent answers from the evidence. Nothing advances; this checkpoint stays open.'
      : `<strong>What happens:</strong> ${esc(rev && a === 'approve' ? 'Take the selected revised option to the final architecture decision.' : cp[a] || 'The workflow continues.')}${target ? `<small>Next up: ${esc(stepInfo(target).actor)} · ${esc(stepInfo(target).doing)}</small>` : ''}`;
  };
  f.elements.action.addEventListener('change', sync); sync();
  f.addEventListener('submit', submitDecision);
}

async function submitDecision(event) {
  event.preventDefault();
  const form=event.currentTarget, f=Object.fromEntries(new FormData(form)), gate=snapshot.gate;
  const error = $('#decision-error');
  const answered = Object.keys(f).filter(k=>k.startsWith('answer_') && f[k].trim()).map(k=>{
    const i = Number(k.slice(7)), q = gate.proposal.artifacts.find(a=>a.kind==='collected')?.content.questions[i];
    return `Q${i+1}. ${q}\nA: ${f[k].trim()}`;
  });
  let feedback = f.feedback.trim();
  if (answered.length && f.action !== 'info') feedback = answered.join('\n\n') + (feedback ? '\n\nNotes: ' + feedback : '');
  if (!feedback) { error.hidden=false; error.textContent='Write your answers, reasons or corrections first.'; return; }
  const payload={};
  if(f.action==='approve') {
    if(gate.proposal.selection_options) payload.selection=f.selection;
    if(gate.state==='dev.plan_review') { payload.approach=f.approach; payload.allow_evaluation=Boolean(f.allow_evaluation); }
    if(gate.state==='deploy.manual') Object.assign(payload,{status:f.status,record:f.record});
    if(gate.state==='review.feedback') { payload.demo_notes=f.demo_notes; if(f.outcome==='iterate') payload.new_requirements=f.new_requirements; else if(f.outcome==='close') payload.close=true; }
  }
  if(f.action==='modify' && gate.state==='dev.final') payload.allow_evaluation=Boolean(f.allow_evaluation);
  try { await action('decide',{gate:gate.id,digest:gate.digest,action:f.action,feedback,actor:f.actor,payload,continue:Boolean(f.continue) && f.action!=='info'}); }
  catch(e) { error.hidden=false; error.textContent=e.message; }
}
async function action(operation, extra={}) {
  $('#error').hidden=true;
  await api('/api/action',{mode,project:selected,operation,...extra});
  renderKey=''; await refresh(true);
}
function openNew() {
  $('#new-form').reset(); $('#new-error').hidden=true;
  $('#goal-label').hidden=mode==='demo'; $('#demo-description').hidden=mode!=='demo';
  $('#new-form').elements.goal.required=mode==='live';
  if(mode==='demo') $('#new-form').elements.name.value='Unicode normalizer';
  $('#new-dialog').showModal();
}
$('#new-project').onclick=$('#empty-create').onclick=openNew;
$('#new-form').onsubmit=async e=>{e.preventDefault();const form=e.currentTarget,button=form.querySelector('[type=submit]');button.disabled=true;try{const f=Object.fromEntries(new FormData(form));const result=await api('/api/create',{mode,...f});selected=result.project;renderKey='';$('#new-dialog').close();await refresh(true);}catch(error){$('#new-error').hidden=false;$('#new-error').textContent=error.message;}finally{button.disabled=false;}};
$('#mode').onchange=()=>{mode=$('#mode').value;sessionStorage.setItem('hitl-mode',mode);selected=null;renderKey='';viewGeneration++;snapshot=null;$('#detail').hidden=true;$('#error').hidden=true;refresh(true);};
$('#search').oninput=()=>{if(snapshot)renderProjects();};
$('#projects').onclick=e=>{const button=e.target.closest('[data-project]');if(button){selected=button.dataset.project;renderKey='';viewGeneration++;$('#detail').hidden=true;$('#error').hidden=true;refresh(true);}};
$('.tabs').onclick=e=>{const b=e.target.closest('[data-tab]');if(!b)return;activeTab=b.dataset.tab;for(const tab of document.querySelectorAll('[data-tab]'))tab.classList.toggle('active',tab===b);renderKey='';renderPanel();};
for(const op of ['run','step','recover']) $('#'+op).onclick=()=>action(op).catch(showError);
$('#rework').onclick=()=>$('#rework-dialog').showModal();
$('#rewind').onclick=()=>{const u=snapshot.rewind;if(!u)return;$('#rewind-summary').innerHTML=`Undo your <strong>${esc(ACTION_LABELS[u.action]||u.action)}</strong> at <strong>${esc(stepInfo(u.state).doing)}</strong> (${esc(new Date(u.created).toLocaleString())})${u.feedback?`:<br><span class="hint">“${esc(u.feedback)}”</span>`:''}`;$('#rewind-dialog').showModal();};
$('#rewind-form').onsubmit=async e=>{e.preventDefault();const button=e.currentTarget.querySelector('[type=submit]');button.disabled=true;try{await action('rewind',{actor:snapshot.actor});$('#rewind-dialog').close();}catch(error){$('#rewind-dialog').close();showError(error);}finally{button.disabled=false;}};
$('#rework-form').onsubmit=async e=>{e.preventDefault();const form=e.currentTarget;try{await action('rework',{feedback:new FormData(form).get('feedback')});$('#rework-dialog').close();form.reset();}catch(error){showError(error);}};
$('#delete').onclick=()=>{$('#delete-form').reset();$('#delete-error').hidden=true;$('#delete-name').textContent=snapshot.project.name;$('#delete-dialog').showModal();};
$('#delete-form').onsubmit=async e=>{e.preventDefault();const form=e.currentTarget,button=form.querySelector('[type=submit]'),name=snapshot.project.name;if(new FormData(form).get('confirm')!==name){$('#delete-error').hidden=false;$('#delete-error').textContent='The name does not match.';return;}button.disabled=true;try{await api('/api/delete',{mode,project:selected});$('#delete-dialog').close();selected=null;renderKey='';viewGeneration++;$('#detail').hidden=true;$('#error').hidden=true;await refresh(true);}catch(error){$('#delete-error').hidden=false;$('#delete-error').textContent=error.message;}finally{button.disabled=false;}};
for(const b of document.querySelectorAll('[data-close]')) b.onclick=()=>$('#'+b.dataset.close).close();
$('#export').onclick=async()=>{try{const response=await fetch(query('/api/download',{kind:$('#export-kind').value}),{headers:{'X-HITL-Session':token}});if(!response.ok)throw new Error((await response.json()).error);const url=URL.createObjectURL(await response.blob()),a=document.createElement('a');a.href=url;a.download=response.headers.get('Content-Disposition').match(/filename="([^"]+)"/)[1];a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}catch(e){showError(e);}};
$('#panel').addEventListener('change',async e=>{if(e.target.id==='artifact-select'){const target=$('#artifact-body'),id=e.target.value;if(!id){target.innerHTML='';return;}try{const a=await artifact(id);if(target.isConnected&&$('#artifact-select').value===id)target.innerHTML=artifactContent(a);}catch(error){showError(error);}}});
$('#panel').addEventListener('click',async e=>{const b=e.target.closest('[data-artifact]');if(b){const target=$('#explanation');try{const a=await artifact(b.dataset.artifact);if(target?.isConnected)target.innerHTML=artifactContent(a);}catch(error){showError(error);}}});
$('#settings').onclick=async()=>{try{const config=await api('/api/config'),f=$('#settings-form');f.reset();f.elements.base_url.value=config.provider.base_url;f.elements.model.value=config.provider.model;f.elements.api_key_env.value=config.provider.api_key_env;f.elements.image.value=config.runner.image;f.elements.advanced.value=pretty(config);$('#settings-error').hidden=true;$('#settings-dialog').showModal();}catch(e){showError(e);}};
$('#settings-form').onsubmit=async e=>{e.preventDefault();const form=e.currentTarget,f=Object.fromEntries(new FormData(form));try{const config=JSON.parse(f.advanced);Object.assign(config.provider,{base_url:f.base_url,model:f.model,api_key_env:f.api_key_env});config.runner.image=f.image;await api('/api/config',{config,api_key:f.api_key});form.elements.api_key.value='';$('#settings-dialog').close();}catch(error){$('#settings-error').hidden=false;$('#settings-error').textContent=error.message;}};
refresh();setInterval(()=>refresh(),1500);
