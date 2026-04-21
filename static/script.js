/* ═══════════════════════════════════════════════════════════════════
   SkillBridge AI v3 – script.js
   Handles: role loading, 3-step flow, API calls, result rendering
   ═══════════════════════════════════════════════════════════════════ */

// ── State ────────────────────────────────────────────────────────────
let selectedRole = null;
let uploadedFile = null;   // File object (kept for explore modal re-use)

// ═══════════════════════════════════════════════════════════════════════
// INIT – Load roles from backend on page load
// ═══════════════════════════════════════════════════════════════════════
async function loadRoles() {
  try {
    const res   = await fetch('/roles');
    const roles = await res.json();           // { roleName: {icon, description} }
    buildRoleGrid(roles);
  } catch {
    document.getElementById('roleGrid').innerHTML =
      '<p style="color:var(--t3)">Could not load roles. Is the server running?</p>';
  }
}

function buildRoleGrid(roles) {
  const grid = document.getElementById('roleGrid');
  grid.innerHTML = '';

  Object.entries(roles).forEach(([name, data]) => {
    const card = document.createElement('button');
    card.className = 'role-card';
    card.dataset.role = name;
    const diffClass = { Easy: 'diff-easy', Medium: 'diff-medium', Hard: 'diff-hard' }[data.difficulty] || 'diff-medium';
    card.innerHTML = `
      <div class="rc-top-row">
        <div class="rc-icon">${data.icon}</div>
        <span class="diff-badge ${diffClass}">${data.difficulty}</span>
      </div>
      <div class="rc-name">${name}</div>
      <div class="rc-desc">${data.description}</div>
      <div class="rc-check">✓ Selected</div>`;
    card.addEventListener('click', () => selectRole(card, name));
    grid.appendChild(card);
  });
}

// ═══════════════════════════════════════════════════════════════════════
// STEP 1 – Role selection
// ═══════════════════════════════════════════════════════════════════════
function selectRole(card, name) {
  document.querySelectorAll('.role-card').forEach(c => c.classList.remove('selected'));
  card.classList.add('selected');
  selectedRole = name;
  document.getElementById('toStep2').disabled = false;
}

function goStep2() {
  if (!selectedRole) return;
  showStep(2);

  // show chosen role as pill
  const roles = {};
  document.querySelectorAll('.role-card').forEach(c => {
    roles[c.dataset.role] = c.querySelector('.rc-icon').textContent;
  });
  document.getElementById('chosenPill').innerHTML =
    `${roles[selectedRole] || ''} Analyzing for: <strong>${selectedRole}</strong>`;
}

function goStep1() {
  showStep(1);
  // reset file
  uploadedFile = null;
  document.getElementById('dzFilename').textContent = 'No file selected';
  document.getElementById('dropzone').classList.remove('has-file');
  document.getElementById('analyzeBtn').disabled = true;
  document.getElementById('fileInput').value = '';
}

// ═══════════════════════════════════════════════════════════════════════
// STEP 2 – File upload
// ═══════════════════════════════════════════════════════════════════════
const fileInput = document.getElementById('fileInput');
const dropzone  = document.getElementById('dropzone');

fileInput.addEventListener('change', () => handleFile(fileInput.files[0]));

dropzone.addEventListener('dragover', e => { e.preventDefault(); dropzone.classList.add('drag-over'); });
dropzone.addEventListener('dragleave', ()  => dropzone.classList.remove('drag-over'));
dropzone.addEventListener('drop', e => {
  e.preventDefault(); dropzone.classList.remove('drag-over');
  const f = e.dataTransfer.files[0];
  if (f?.type === 'application/pdf') handleFile(f);
  else alert('Please drop a PDF file.');
});

function handleFile(file) {
  if (!file) return;
  uploadedFile = file;
  document.getElementById('dzFilename').textContent = `📎 ${file.name}`;
  dropzone.classList.add('has-file');
  document.getElementById('analyzeBtn').disabled = false;
}

// ═══════════════════════════════════════════════════════════════════════
// STEP 3 – Analyze
// ═══════════════════════════════════════════════════════════════════════
async function runAnalysis() {
  if (!uploadedFile || !selectedRole) return;
  setLoading(true);
  try {
    const form = new FormData();
    form.append('file', uploadedFile);
    form.append('role', selectedRole);

    const res = await fetch('/analyze', { method: 'POST', body: form });
    if (!res.ok) throw new Error((await res.json()).detail || 'Server error');

    const data = await res.json();
    renderResults(data);
    showStep(3);

  } catch (err) {
    alert('Error: ' + err.message);
  } finally {
    setLoading(false);
  }
}

// ═══════════════════════════════════════════════════════════════════════
// RENDER RESULTS
// ═══════════════════════════════════════════════════════════════════════
function renderResults(d) {
  const pct        = d.match_percent;
  const allFound   = (d.found_core||[]).length + (d.found_secondary||[]).length + (d.found_soft||[]).length;
  const allMissing = (d.missing_core||[]).length + (d.missing_secondary||[]).length + (d.missing_soft||[]).length;

  // ── Summary bar ────────────────────────────────────────────────────
  el('sbIcon').textContent    = d.role_icon;
  el('sbName').textContent    = d.chosen_role;
  el('sbPct').textContent     = pct + '%';
  el('sbFound').textContent   = allFound;
  el('sbMissing').textContent = allMissing;
  const fp = el('fitPill');
  fp.textContent = d.fit_status;
  fp.className   = 'fit-pill ' + fitClass(d.fit_status);

  // Confidence badge
  const cb = el('confidenceBadge');
  cb.textContent = d.confidence_label;
  cb.className   = 'confidence-badge conf-' + d.confidence_class;

  // ── Match Ring ─────────────────────────────────────────────────────
  el('ringPct').textContent = pct + '%';
  el('ringFit').textContent = d.fit_status;
  setTimeout(() => {
    el('rFill').style.strokeDashoffset = 377 - (377 * pct / 100);
  }, 80);

  // ── Comparison Bars ────────────────────────────────────────────────
  const barsWrap = el('compareBars');
  barsWrap.innerHTML = '';
  Object.entries(d.all_scores)
    .sort((a,b) => b[1]-a[1])
    .forEach(([role, p]) => {
      const isChosen = role === d.chosen_role;
      barsWrap.innerHTML += `
        <div class="cbar-row">
          <div class="cbar-name" title="${role}">${role}</div>
          <div class="cbar-track">
            <div class="cbar-fill" style="width:0%" data-w="${p}%"
              ${isChosen ? 'style-extra="background:var(--ga)"' : ''}></div>
          </div>
          <div class="cbar-pct">${p}%</div>
        </div>`;
    });
  setTimeout(() => {
    barsWrap.querySelectorAll('.cbar-fill').forEach(e => e.style.width = e.dataset.w);
  }, 150);

  // ── AI Insight ─────────────────────────────────────────────────────
  el('insightBody').innerHTML = d.insight;

  // ── Why This Role Fits You (NEW) ───────────────────────────────────
  el('reasoningBody').innerHTML = d.reasoning;

  // ── Skills Found ───────────────────────────────────────────────────
  renderChips('foundCore',      d.found_core,      'core');
  renderChips('foundSecondary', d.found_secondary, 'sec');
  renderChips('foundSoft',      d.found_soft,      'soft');

  // ── Skills to Improve ──────────────────────────────────────────────
  const missEl = el('missingSection');
  missEl.innerHTML = '';
  const groups = [
    { label: 'Core Skills (High Priority)',  skills: d.missing_core,      cls: 'miss-core' },
    { label: 'Additional Skills',            skills: d.missing_secondary, cls: 'miss' },
    { label: 'Soft Skills',                  skills: d.missing_soft,      cls: 'soft' },
  ];
  groups.forEach(g => {
    if (!g.skills?.length) return;
    const grp = document.createElement('div');
    grp.className = 'miss-group';
    grp.innerHTML = `<div class="miss-group-title">${g.label}</div>`;
    g.skills.forEach(skill => {
      const course = d.skill_courses?.[skill];
      grp.innerHTML += `
        <div class="miss-item">
          <span class="chip ${g.cls}">${skill}</span>
          <span class="miss-skill"></span>
          ${course ? `<a class="miss-link" href="${course.link}" target="_blank" rel="noopener">${course.title} ↗</a>` : ''}
        </div>`;
    });
    missEl.appendChild(grp);
  });
  if (!allMissing) {
    missEl.innerHTML = '<span style="color:var(--green);font-size:14px">🎉 You have all required skills!</span>';
  }

  // ── Alternative Career Paths ───────────────────────────────────────
  const altCard = el('altCard');
  const altNote = el('altNote');
  const altList = el('altList');
  altList.innerHTML = '';
  if (d.show_alternatives && d.alternatives?.length) {
    altCard.style.display = 'block';
    altNote.innerHTML = `Your match for <b>${d.chosen_role}</b> is <b>${pct}%</b> (${d.fit_status}). Based on your skills, these roles suit you better:`;
    d.alternatives.forEach(alt => {
      const diffClass = { Easy: 'diff-easy', Medium: 'diff-medium', Hard: 'diff-hard' }[alt.difficulty] || 'diff-medium';
      const row = document.createElement('div');
      row.className = 'alt-row';
      row.innerHTML = `
        <div class="alt-icon">${alt.icon}</div>
        <div class="alt-info">
          <div class="alt-name">${alt.role} <span class="diff-badge ${diffClass}" style="font-size:10px;padding:2px 7px">${alt.difficulty}</span></div>
          <div class="alt-pct">${alt.pct}% match · ${alt.fit}</div>
        </div>
        <div class="alt-bar-wrap">
          <div class="alt-bar-track"><div class="alt-bar-fill" style="width:0%" data-w="${alt.pct}%"></div></div>
        </div>
        <button class="btn-explore" onclick="exploreRole('${alt.role}')">Explore →</button>`;
      altList.appendChild(row);
    });
    setTimeout(() => {
      altList.querySelectorAll('.alt-bar-fill').forEach(e => e.style.width = e.dataset.w);
    }, 200);
  } else if (!d.show_alternatives && pct < 50) {
    altCard.style.display = 'block';
    altNote.textContent = '';
    altList.innerHTML = '<p class="alt-none">No strong alternative roles found. Focus on improving your current path.</p>';
  } else {
    altCard.style.display = 'none';
  }

  // ── ATS Score (NEW) ────────────────────────────────────────────────
  if (d.ats) {
    const ats = d.ats;
    const atsVal = el('atsVal');
    atsVal.textContent = ats.score;
    const circle = el('atsCircle');
    circle.className = 'ats-score-circle ' + (ats.score >= 7 ? 'ats-high' : ats.score >= 4 ? 'ats-mid' : 'ats-low');

    // Breakdown bars
    const bd = el('atsBreakdown');
    bd.innerHTML = Object.entries(ats.breakdown).map(([key, v]) => `
      <div class="ats-brow">
        <div class="ats-blabel">${atsLabel(key)}</div>
        <div class="ats-bbar-track">
          <div class="ats-bbar-fill" style="width:${(v.pts/v.max)*100}%"></div>
        </div>
        <div class="ats-bscore">${v.pts}/${v.max}</div>
      </div>
      <div class="ats-bnote">${v.note}</div>`).join('');

    // Tips
    const tips = el('atsTips');
    tips.innerHTML = '<div class="ats-tips-title">💡 How to improve your ATS score:</div>' +
      ats.tips.map(t => `<div class="ats-tip">→ <span>${t}</span></div>`).join('');
  }

  // ── Bullet Examples (NEW) ──────────────────────────────────────────
  if (d.bullet_examples?.length) {
    el('bulletExamples').innerHTML = d.bullet_examples.map(ex => `
      <div class="bullet-example">
        <div class="bullet-before"><span class="bullet-label">Before</span>${ex.before}</div>
        <div class="bullet-arrow">↓</div>
        <div class="bullet-after"><span class="bullet-label good">After</span>${ex.after}</div>
      </div>`).join('');
  }

  // ── Project Roadmap (NEW) ──────────────────────────────────────────
  el('rmRole').textContent = d.chosen_role;
  renderProjectRoadmap('roadmapWrap', d.project_roadmap);

  // ── Skill-Gap Projects (NEW) ───────────────────────────────────────
  const gapCard = el('gapProjectsCard');
  const gapList = el('gapProjectsList');
  if (d.gap_projects?.length) {
    gapCard.style.display = 'block';
    gapList.innerHTML = d.gap_projects.map(gp => `
      <div class="gap-proj-item">
        <div class="gap-proj-skill"><span class="chip miss-core">${gp.skill}</span></div>
        <div class="gap-proj-info">
          <div class="gap-proj-name">📁 ${gp.project_name}</div>
          <div class="gap-proj-bullet">
            <span class="bullet-label good" style="font-size:10px">Resume Bullet</span>
            "${gp.resume_bullet}"
          </div>
        </div>
      </div>`).join('');
  } else {
    gapCard.style.display = 'none';
  }
}

// ── Roadmap renderer (shared) ────────────────────────────────────────
function renderRoadmap(containerId, steps, compact = false) {
  const wrap = el(containerId);
  wrap.className = 'roadmap' + (compact ? ' compact' : '');
  wrap.innerHTML = steps.map(s => `
    <div class="rm-step">
      <div class="rm-num">${s.step}</div>
      <div>
        <div class="rm-skill">${s.skill ? s.skill.toUpperCase() : 'PROJECT'}</div>
        <div class="rm-title">${s.title}</div>
        <div class="rm-resource"><a href="${s.link}" target="_blank" rel="noopener">${s.resource} ↗</a></div>
      </div>
    </div>`).join('');
}

// ── Chip renderer ────────────────────────────────────────────────────
function renderChips(containerId, skills, chipClass) {
  const wrap = el(containerId);
  if (!skills?.length) {
    wrap.innerHTML = '<span class="chip empty">—</span>';
    return;
  }
  wrap.innerHTML = skills.map(s => `<span class="chip ${chipClass}">${s}</span>`).join('');
}

// ── Project Roadmap renderer (NEW) ──────────────────────────────────
function renderProjectRoadmap(containerId, steps) {
  const wrap = el(containerId);
  if (!steps?.length) { wrap.innerHTML = '<p style="color:var(--t3)">No projects available.</p>'; return; }
  wrap.innerHTML = steps.map(s => {
    const diffClass = { Easy: 'diff-easy', Medium: 'diff-medium', Hard: 'diff-hard' }[s.difficulty] || 'diff-medium';
    return `
    <div class="proj-step">
      <div class="proj-step-num">${s.step}</div>
      <div class="proj-step-body">
        <div class="proj-step-header">
          <span class="proj-step-name">${s.name}</span>
          <span class="diff-badge ${diffClass}">${s.difficulty}</span>
          <span class="proj-time">⏱ ${s.time}</span>
        </div>
        <div class="proj-step-desc">${s.description}</div>
        <div class="proj-step-skills">Skills: <b>${s.skill}</b></div>
        <div class="proj-step-bullet">
          <span class="bullet-label good">Resume Bullet</span>
          "${s.resume_bullet}"
        </div>
        <a class="proj-step-link" href="${s.link}" target="_blank" rel="noopener">Search on GitHub ↗</a>
      </div>
    </div>`;
  }).join('');
}

// ── ATS label helper ─────────────────────────────────────────────────
function atsLabel(key) {
  return { core_skills: 'Core Skills', sections: 'Resume Sections', action_verbs: 'Action Verbs', readability: 'Readability' }[key] || key;
}

// ═══════════════════════════════════════════════════════════════════════
// EXPLORE ROLE MODAL
// ═══════════════════════════════════════════════════════════════════════
async function exploreRole(role) {
  if (!uploadedFile) return;
  openModal();
  el('mTitle').textContent = '⏳ Loading…';
  el('mDesc').textContent  = '';

  try {
    const form = new FormData();
    form.append('file', uploadedFile);
    form.append('role', role);
    const res  = await fetch('/explore', { method: 'POST', body: form });
    const data = await res.json();

    el('mIcon').textContent  = data.icon;
    el('mTitle').textContent = data.role;
    el('mDesc').textContent  = data.description;
    el('mPct').textContent   = data.match_percent + '%';
    el('mFit').textContent   = data.fit_status;
    el('mDiff').textContent  = data.difficulty || '—';

    // Confidence
    const conf = el('mConfidence');
    conf.textContent = data.confidence_label || '';
    conf.className   = 'm-confidence conf-' + (data.match_percent >= 70 ? 'high' : data.match_percent >= 50 ? 'emerging' : 'low');

    // First step
    if (data.first_step) {
      el('mFirstStep').textContent = data.first_step;
      el('mFirstStepWrap').style.display = 'block';
    } else {
      el('mFirstStepWrap').style.display = 'none';
    }

    // Skills chips
    const allF = [...(data.found_core||[]), ...(data.found_secondary||[]), ...(data.found_soft||[])];
    el('mFound').innerHTML = allF.length
      ? allF.map(s => `<span class="chip core">${s}</span>`).join('')
      : '<span class="chip empty">None found</span>';

    const allM = [...(data.missing_core||[]), ...(data.missing_secondary||[]), ...(data.missing_soft||[])];
    el('mMissing').innerHTML = allM.length
      ? allM.map(s => `<span class="chip miss">${s}</span>`).join('')
      : '<span style="color:var(--green);font-size:13px">🎉 No gaps!</span>';

    renderRoadmap('mRoadmap', data.roadmap, true);

    // Gap projects in modal
    const gapWrap = el('mGapWrap');
    const gapProj = el('mGapProjects');
    if (data.gap_projects?.length) {
      gapWrap.style.display = 'block';
      gapProj.innerHTML = data.gap_projects.map(gp => `
        <div class="gap-proj-item" style="margin-bottom:10px">
          <span class="chip miss-core">${gp.skill}</span>
          <span style="font-size:13px;color:var(--text);margin-left:8px">→ ${gp.project_name}</span>
        </div>`).join('');
    } else {
      gapWrap.style.display = 'none';
    }

  } catch (err) {
    el('mTitle').textContent = 'Error loading role data.';
  }
}

function openModal()  { el('modalBg').classList.add('open'); }
function closeModal(e) {
  if (!e || e.target === el('modalBg')) el('modalBg').classList.remove('open');
}

// ═══════════════════════════════════════════════════════════════════════
// UTILITIES
// ═══════════════════════════════════════════════════════════════════════
function el(id) { return document.getElementById(id); }

function showStep(n) {
  // panels
  ['step1','step2','step3'].forEach((id,i) => {
    el(id).classList.toggle('active', i + 1 === n);
  });
  // wizard dots
  ['wz1','wz2','wz3'].forEach((id,i) => {
    const s = el(id);
    s.classList.remove('active','done');
    if (i + 1 < n)  s.classList.add('done');
    if (i + 1 === n) s.classList.add('active');
  });
  // wizard connectors
  el('wc1').classList.toggle('done', n > 1);
  el('wc2').classList.toggle('done', n > 2);

  window.scrollTo({ top: 0, behavior: 'smooth' });
}

function fitClass(status) {
  if (status === 'Good Fit')     return 'good';
  if (status === 'Moderate Fit') return 'moderate';
  return 'low';
}

function setLoading(on) {
  el('analyzeBtn').disabled   = on;
  el('btnLabel').textContent  = on ? 'Analyzing…' : 'Analyze Resume';
  el('spin').hidden            = !on;
}

function restart() {
  selectedRole = null;
  uploadedFile = null;
  document.querySelectorAll('.role-card').forEach(c => c.classList.remove('selected'));
  el('toStep2').disabled = true;
  el('analyzeBtn').disabled = true;
  el('dzFilename').textContent = 'No file selected';
  el('dropzone').classList.remove('has-file','drag-over');
  el('fileInput').value = '';
  showStep(1);
}

// ── Boot ─────────────────────────────────────────────────────────────
loadRoles();
