const $ = (selector) => document.querySelector(selector);
const resumeInput = $('#resumeFiles');
const selectedFiles = [];
let latestResults = null;

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, (ch) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[ch]);
}
function renderFiles() {
  $('#fileList').innerHTML = selectedFiles.map((file, index) => `<div class="file-item"><span class="file-ext">${escapeHtml(file.name.split('.').pop().toUpperCase())}</span><span title="${escapeHtml(file.name)}">${escapeHtml(file.name)}</span><button type="button" aria-label="Remove ${escapeHtml(file.name)}" data-index="${index}">×</button></div>`).join('');
  $('#fileList').querySelectorAll('button').forEach((button) => button.addEventListener('click', () => { selectedFiles.splice(Number(button.dataset.index), 1); renderFiles(); }));
}
function addFiles(files) {
  for (const file of files) {
    if (selectedFiles.length >= 30) break;
    if (!selectedFiles.some((existing) => existing.name === file.name && existing.size === file.size)) selectedFiles.push(file);
  }
  renderFiles();
}
resumeInput.addEventListener('change', (event) => { addFiles(event.target.files); resumeInput.value = ''; });
const dropzone = $('#dropzone');
dropzone.addEventListener('dragover', (event) => { event.preventDefault(); dropzone.classList.add('drag'); });
dropzone.addEventListener('dragleave', () => dropzone.classList.remove('drag'));
dropzone.addEventListener('drop', (event) => { event.preventDefault(); dropzone.classList.remove('drag'); addFiles(event.dataTransfer.files); });

function requirementsMarkup(requirements) {
  const chips = requirements.skills.map((skill) => `<span class="req-chip">Skill · ${escapeHtml(skill)}</span>`);
  if (requirements.education.length) chips.push(...requirements.education.map((level) => `<span class="req-chip">Education · ${escapeHtml(level)}</span>`));
  else chips.push('<span class="req-chip neutral">Education · not specified</span>');
  chips.push(requirements.experience_range ? `<span class="req-chip">Experience · ${escapeHtml(requirements.experience_range)}</span>` : '<span class="req-chip neutral">Experience · not specified</span>');
  if (!requirements.skills.length) chips.push('<span class="req-chip neutral">No supported skills detected</span>');
  return chips.join('');
}
function renderCandidates(data) {
  const cards = data.candidates.map((candidate) => {
    const matched = candidate.matched_skills.map((skill) => `<span class="chip">✓ ${escapeHtml(skill)}</span>`).join('');
    const missing = candidate.missing_skills.map((skill) => `<span class="chip missing">− ${escapeHtml(skill)}</span>`).join('');
    const education = candidate.education.length ? candidate.education.join(', ') : 'Not detected';
    const exp = candidate.experience_months === null ? 'Work duration not detected' : candidate.experience_months < 12 ? `${candidate.experience_months} months of experience detected` : `${candidate.experience_years} years of experience detected`;
    const detail = candidate.experience_excerpt ? `<div class="experience"><b>Work history:</b> ${escapeHtml(candidate.experience_excerpt)}</div>` : '';
    const breakdown = Object.entries(candidate.breakdown).map(([key, value]) => `<span>${escapeHtml(key.replace('_', ' '))}: ${value}%</span>`).join('');
    return `<article class="candidate"><div class="rank">Rank #${candidate.rank}</div><div><div class="candidate-name">${escapeHtml(candidate.name)}</div><div class="candidate-file">${escapeHtml(candidate.filename)}</div><div class="meter"><i style="width:${candidate.score}%"></i></div><div class="chips">${matched}${missing}</div><div class="match-detail">Education: ${escapeHtml(education)} · ${escapeHtml(exp)}<br>${candidate.matched_skills.length} of ${data.requirements.skills.length} detected role skills matched</div>${detail}<div class="breakdown">${breakdown}</div></div><div class="candidate-score">${candidate.score}%<small>match</small></div></article>`;
  }).join('');
  $('#candidateResults').innerHTML = cards || '<article class="card">No candidates could be ranked.</article>';
  const topScore = data.candidates[0]?.score ?? 0;
  $('#stats').innerHTML = `<div class="stat"><small>Resumes reviewed</small><b>${data.candidates.length}</b></div><div class="stat"><small>Role skills detected</small><b>${data.requirements.skills.length}</b></div><div class="stat"><small>Top match</small><b>${topScore}%</b></div>`;
  $('#requirementSummary').innerHTML = requirementsMarkup(data.requirements);
  $('#rankingHint').textContent = data.candidates.length === 1
    ? 'Only one resume was submitted. Add more resumes to compare candidates against one another.'
    : `Sorted by match score, highest first across ${data.candidates.length} resumes.`;
  $('#notice').textContent = data.notice;
  $('#results').hidden = false;
  $('#results').scrollIntoView({ behavior: 'smooth', block: 'start' });
  latestResults = data;
}

$('#analyze').addEventListener('click', async () => {
  const description = $('#jobDescription').value.trim();
  const error = $('#error');
  error.textContent = '';
  if (!description) { error.textContent = 'Add a job description first.'; return; }
  if (!selectedFiles.length) { error.textContent = 'Upload at least one resume.'; return; }
  const button = $('#analyze');
  button.disabled = true;
  button.firstChild.textContent = 'Analyzing resumes… ';
  const form = new FormData();
  form.append('job_description', description);
  selectedFiles.forEach((file) => form.append('resumes', file));
  try {
    const response = await fetch('/api/screen', { method: 'POST', body: form });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || 'Screening failed. Please try again.');
    renderCandidates(data);
  } catch (err) {
    error.textContent = err.message || 'Could not reach HireLens. Start the backend and try again.';
  } finally {
    button.disabled = false;
    button.firstChild.textContent = 'Analyze and rank ';
  }
});

$('#export').addEventListener('click', () => {
  if (!latestResults) return;
  const headers = ['Rank', 'Candidate', 'Resume file', 'Match score', 'Matched skills', 'Missing skills', 'Education', 'Experience years'];
  const rows = latestResults.candidates.map((candidate) => [candidate.rank, candidate.name, candidate.filename, `${candidate.score}%`, candidate.matched_skills.join('; '), candidate.missing_skills.join('; '), candidate.education.join('; '), candidate.experience_years ?? 'Not detected']);
  const quote = (value) => `"${String(value).replaceAll('"', '""')}"`;
  const csv = [headers, ...rows].map((row) => row.map(quote).join(',')).join('\r\n');
  const link = document.createElement('a');
  link.href = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }));
  link.download = 'hirelens-candidate-ranking.csv';
  link.click();
  URL.revokeObjectURL(link.href);
});
