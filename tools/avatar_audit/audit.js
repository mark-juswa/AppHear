// AppHear avatar audit viewer. Plays every deployed clip in model-viewer 4.3.1 (the app's player), runs skeleton
// checks on model-viewer's own three.js scene, and stores reviews in the data folder (tools/avatar_audit/serve.py).
'use strict';

const $ = (id) => document.getElementById(id);
const mv = $('mv');
const ISSUE_TAGS = ['handshape', 'finger articulation', 'thumb', 'palm orientation', 'location', 'movement path',
  'speed / timing', 'two-hand coordination', 'wrist / arm twist', 'hand through body', 'mesh distortion',
  'facial expression', 'start / end pose', 'wrong sign'];
const CAMS = {  // camera presets: orbit, target (metres, model space; the avatar faces +Z, its right is -X)
  front: ['0deg 85deg 2.1m', '0m 1.2m 0m'], side: ['-75deg 85deg 2.0m', '-0.05m 1.25m 0.05m'],
  left: ['75deg 85deg 2.0m', '0.05m 1.25m 0.05m'], threeq: ['-35deg 78deg 1.9m', '-0.05m 1.3m 0.05m'],
  hand: ['-15deg 82deg 0.65m', null], face: ['0deg 85deg 0.7m', '0m 1.55m 0.05m'],
};
const RIGS = {
  mixamo: {
    body: { head: 'Head', neck: 'Neck', chest: 'Spine2', hips: 'Hips' },
    side: (s) => { const S = s === 'R' ? 'Right' : 'Left';
      const f = (n) => [1, 2, 3, 4].map((i) => `${S}Hand${n}${i}`);
      return { shoulder: `${S}Arm`, elbow: `${S}ForeArm`, wrist: `${S}Hand`,
        fingers: { Index: f('Index'), Middle: f('Middle'), Ring: f('Ring'), Pinky: f('Pinky') }, thumb: f('Thumb') }; },
  },
  ue: {
    body: { head: 'head', neck: 'neck_01', chest: 'spine_05', hips: 'pelvis' },
    side: (s) => { const x = s === 'R' ? 'r' : 'l';
      const f = (n) => ['01', '02', '03'].map((i) => `${n}_${i}_${x}`);
      return { shoulder: `upperarm_${x}`, elbow: `lowerarm_${x}`, wrist: `hand_${x}`,
        fingers: { Index: f('index'), Middle: f('middle'), Ring: f('ring'), Pinky: f('pinky') }, thumb: f('thumb') }; },
  },
};

let inv = null, character = 'original', clips = [], view = [], sel = null;
let reviews = {}, metrics = { original: {}, new: {} };
let scene = null, nodes = {}, loadedGlb = null, follow = false, loop = true, busy = false, thenRest = false, restTimer = null;

// ------------------------------------------------------------------ vector helpers
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
const mul = (a, k) => [a[0] * k, a[1] * k, a[2] * k];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const len = (a) => Math.hypot(a[0], a[1], a[2]);
const norm = (a) => { const l = len(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
const angle = (a, b) => Math.acos(Math.max(-1, Math.min(1, dot(norm(a), norm(b))))) * 180 / Math.PI;

// ------------------------------------------------------------------ data
async function getJson(url, fallback) {
  try { const r = await fetch(url, { cache: 'no-store' }); return r.ok ? await r.json() : fallback; } catch { return fallback; }
}
let saveTimer = null, dirty = false;
function showSaved(ok) {
  const el = $('saved'); if (!el) return;
  el.textContent = ok ? `saved ✓ ${new Date().toLocaleTimeString()}` : 'save failed: kept in this browser, will retry';
  el.className = 'hint ' + (ok ? 'ok' : 'err');
}
/** Writes all reviews to the data folder now (and to this browser as a backup). */
async function flushReviews() {
  clearTimeout(saveTimer);
  localStorage.setItem('apphear-audit-reviews', JSON.stringify(reviews));
  if (!dirty) return true;
  try {
    const r = await fetch('/api/save/reviews.json', { method: 'POST', body: JSON.stringify(reviews, null, 1) });
    if (r.ok) dirty = false;
    showSaved(r.ok);
    return r.ok;
  } catch { showSaved(false); return false; }
}
function saveReviews(now) {
  dirty = true;
  localStorage.setItem('apphear-audit-reviews', JSON.stringify(reviews));
  clearTimeout(saveTimer);
  if (now) flushReviews(); else saveTimer = setTimeout(flushReviews, 500);
}
// Closing the tab: last chance to save.
window.addEventListener('beforeunload', () => {
  localStorage.setItem('apphear-audit-reviews', JSON.stringify(reviews));
  if (dirty) navigator.sendBeacon('/api/save/reviews.json', new Blob([JSON.stringify(reviews, null, 1)], { type: 'application/json' }));
});

// Where you were: character, filters, sort, search and the selected clip.
const STATE_KEY = 'apphear-audit-position';
function saveState() {
  localStorage.setItem(STATE_KEY, JSON.stringify({ character, sel: sel && sel.key,
    filters: Object.fromEntries(['fType', 'fStatus', 'fFlag', 'fReview', 'sort', 'q'].map((id) => [id, $(id).value])) }));
}
function loadState() { try { return JSON.parse(localStorage.getItem(STATE_KEY) || 'null'); } catch { return null; } }
function status(s) { $('status').textContent = s; }

async function init() {
  inv = await getJson('/data/inventory.json', null);
  if (!inv) { status('No /data/inventory.json: run tools/avatar_audit/inventory.py first'); return; }
  const server = await getJson('/data/reviews.json', null) || {};
  const local = JSON.parse(localStorage.getItem('apphear-audit-reviews') || '{}');
  reviews = { ...server };
  for (const [k, v] of Object.entries(local)) {  // keep whichever copy was edited last
    if (!reviews[k] || (v.updated || '') > (reviews[k].updated || '')) { reviews[k] = v; dirty = true; }
  }
  if (dirty) flushReviews();
  metrics.original = await getJson('/data/metrics_original.json', {});
  metrics.new = await getJson('/data/metrics_new.json', {});
  $('character').innerHTML = Object.entries(inv.characters).map(([k, c]) => `<option value="${k}">${c.label}</option>`).join('');
  $('tags').innerHTML = ISSUE_TAGS.map((t) => `<label><input type="checkbox" value="${t}"> ${t}</label>`).join('');
  for (const id of ['fType', 'fStatus', 'fFlag', 'fReview', 'sort']) $(id).onchange = renderList;
  $('q').oninput = renderList;
  $('character').onchange = () => setCharacter($('character').value);
  await customElements.whenDefined('model-viewer');
  const st = loadState();
  if (st && st.filters) for (const [id, v] of Object.entries(st.filters)) if ($(id)) $(id).value = v;
  const ch = st && inv.characters[st.character] ? st.character : 'original';
  $('character').value = ch;
  await setCharacter(ch, st && st.sel);
}

async function setCharacter(c, resumeKey) {
  await flushReviews();
  character = c;
  clips = inv.clips.filter((x) => x.character === c);
  sel = null;
  renderList();
  await ensureModel();
  const resume = resumeKey && clips.find((x) => x.key === resumeKey);
  const first = resume || view[0];
  if (first) select(first.key);
}

function ensureModel() {
  const glb = inv.characters[character].glb;
  if (loadedGlb === glb && scene) return Promise.resolve();
  status('loading model…');
  return new Promise((resolve) => {
    mv.addEventListener('load', () => {
      loadedGlb = glb;
      const sym = Object.getOwnPropertySymbols(mv).find((s) => s.description === 'scene');
      scene = mv[sym];
      nodes = {};
      targetObj = null;
      scene.traverse((o) => { if (o.name && !(o.name in nodes)) nodes[o.name] = o; if (o.name === 'Target' && !targetObj) targetObj = o; });
      const rig = rigSpec();
      const missing = [...Object.values(rig.body), rig.R.wrist, rig.R.elbow, ...rig.R.fingers.Index].filter((n) => !nodes[n]);
      status(`${mv.availableAnimations.length} animations in the model` + (missing.length ? ` · missing bones: ${missing.join(', ')}` : ''));
      resolve();
    }, { once: true });
    mv.src = glb;
  });
}

// ------------------------------------------------------------------ list
function flagsOf(c) { return (metrics[c.character] || {})[c.animation]; }
function worst(m) { if (!m) return -1; return m.flags.reduce((s, f) => s + (f.sev === 'error' ? 100 : f.sev === 'warn' ? 10 : 1), 0); }
function count(m, sev) { return m ? m.flags.filter((f) => f.sev === sev).length : 0; }

function renderList() {
  const t = $('fType').value, st = $('fStatus').value, fl = $('fFlag').value, rv = $('fReview').value;
  const q = $('q').value.trim().toLowerCase();
  view = clips.filter((c) => (!t || c.type === t)
    && (st === '' || (st === 'live' ? !c.status.startsWith('replaced') : st === 'upgrade' ? !!c.upgrade : st.startsWith('phase') ? c.phase === Number(st.slice(5)) : c.status === st))
    && (!q || c.words.join(' ').toLowerCase().includes(q) || c.animation.toLowerCase().includes(q))
    && (() => { const m = flagsOf(c);
      if (fl === 'unchecked') return !m; if (fl === 'clean') return m && m.flags.length === 0;
      if (fl === 'error') return count(m, 'error') > 0; if (fl === 'warn') return count(m, 'error') + count(m, 'warn') > 0; return true; })()
    && (() => { const r = reviews[c.key]; if (!rv) return true; if (rv === 'none') return !r || !r.verdict; return r && r.verdict === rv; })());
  if ($('sort').value === 'severity') view.sort((a, b) => worst(flagsOf(b)) - worst(flagsOf(a)));
  else view.sort((a, b) => (a.type + a.words[0]).localeCompare(b.type + b.words[0]) || a.status.localeCompare(b.status));
  const reviewed = clips.filter((c) => reviews[c.key] && reviews[c.key].verdict).length;
  $('list').innerHTML = `<div class="row" style="cursor:default"><span class="hint">${view.length} shown · ${reviewed}/${clips.length} reviewed</span></div>` +
    view.map((c) => {
      const m = flagsOf(c), r = reviews[c.key];
      const b = [count(m, 'error') && `<span class="b error">${count(m, 'error')}</span>`,
        count(m, 'warn') && `<span class="b warn">${count(m, 'warn')}</span>`,
        c.status === 'active-v2' && '<span class="b v2">v2</span>', c.status === 'replaced-v1' && '<span class="b v1">old v1</span>', c.status === 'active-v3' && '<span class="b v2">v3</span>', c.status === 'replaced-v3' && '<span class="b v1">before v3</span>', c.status === 'active-v4' && '<span class="b v2">new v4</span>', c.upgrade && '<span class="b v2">v4b</span>',
        r && r.verdict && `<span class="b ${r.verdict}">${r.verdict}</span>`].filter(Boolean).join('');
      const img = c.character === 'original' ? `<img loading="lazy" src="/data/thumbs/original/${c.animation}.jpg" onerror="this.remove()">` : '';
      return `<div class="row${sel && sel.key === c.key ? ' sel' : ''}" data-key="${c.key}"><span class="w">${c.type === 'letter' ? 'Letter ' : ''}${esc(c.words.slice(0, 3).join(', '))}</span>
        <span class="badges">${b}</span><span class="a">${c.animation} · ${(c.durationMs / 1000).toFixed(2)} s</span>${img}</div>`;
    }).join('');
  $('list').querySelectorAll('.row[data-key]').forEach((el) => el.onclick = () => select(el.dataset.key));
}
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

// ------------------------------------------------------------------ selection + playback
async function setAnimation(name) {
  mv.pause();
  mv.animationCrossfadeDuration = 0;
  if (mv.animationName === name) { mv.animationName = undefined; await mv.updateComplete; }
  mv.animationName = name;
  await mv.updateComplete;
  mv.play({ repetitions: 1 });
  mv.pause();
  mv.currentTime = 0;
}

let selIndex = 0;
async function select(key) {
  clearTimeout(restTimer);
  const c = clips.find((x) => x.key === key) || inv.clips.find((x) => x.key === key);
  if (!c) return;
  if (sel && sel.key !== key) await flushReviews();  // moving on: the current clip's review is saved first
  sel = c;
  const i = view.findIndex((x) => x.key === key);
  if (i >= 0) selIndex = i;
  saveState();
  await ensureModel();
  await setAnimation(c.animation);
  $('scrub').max = mv.duration || 1;
  renderInfo();
  renderList();
  const row = $('list').querySelector(`.row[data-key="${CSS.escape(key)}"]`);
  if (row) row.scrollIntoView({ block: 'nearest' });
  if (CAMS.hand && $('controls').dataset.cam === 'hand') setCam('hand');
  playNow();
}

function playNow() {
  clearTimeout(restTimer);
  if (sel && mv.animationName !== sel.animation) { setAnimation(sel.animation).then(playNow); return; }
  mv.timeScale = Number($('speed').value);
  if (clipTime() >= mv.duration - 0.01) mv.currentTime = 0;
  mv.play({ repetitions: loop && !thenRest ? Infinity : 1 });
}

// "then rest": like the app after the last sign (pilot_player.js): blend 0.22 s into the relaxed pose, hold, repeat.
async function goRest() {
  const neutral = inv.characters[character].neutral;
  if (!thenRest || !sel || !neutral || busy) return;
  mv.animationCrossfadeDuration = 220;
  mv.animationName = neutral;
  await mv.updateComplete;
  mv.play({ repetitions: Infinity });
  restTimer = setTimeout(async () => {
    mv.animationCrossfadeDuration = 0;
    if (loop && thenRest && sel) { await setAnimation(sel.animation); playNow(); }
  }, 1200);
}
// model-viewer 4.3.1 does not reliably fire 'finished' (see pilot_player.js): watch the timeline in tick().
function togglePlay() { if (mv.paused) playNow(); else mv.pause(); }
// model-viewer's currentTime is in timeScale units; convert so the scrubber and frame steps use clip seconds.
const clipTime = () => mv.currentTime * (mv.timeScale || 1);
const seek = (t) => { mv.pause(); mv.currentTime = Math.max(0, Math.min(mv.duration - 0.002, t)) / (mv.timeScale || 1); };
function step(dir) { seek(clipTime() + dir / 30); }

function setCam(name) {
  const [orbit, target] = CAMS[name];
  $('controls').dataset.cam = name;
  mv.cameraOrbit = orbit;
  mv.cameraTarget = target || handTargetString();
  document.querySelectorAll('[data-cam]').forEach((b) => b.classList.toggle('on', b.dataset.cam === name));
}

function rigSpec() {
  const r = RIGS[inv.characters[character].rig];
  return { body: r.body, R: r.side('R'), L: r.side('L') };
}
// Model-space position: model-viewer parents the model under a 'Target' object it moves with the camera target.
let targetObj = null;
function wpos(name) {
  const o = nodes[name]; if (!o) return null;
  const e = o.matrixWorld.elements, t = targetObj ? targetObj.matrixWorld.elements : null;
  return t ? [e[12] - t[12], e[13] - t[13], e[14] - t[14]] : [e[12], e[13], e[14]];
}
function dominantSide() { const m = sel && flagsOf(sel); return m && m.stats.dominant === 'L' ? 'L' : 'R'; }
function handTargetString() {
  if (!scene) return '0m 1.3m 0.2m';
  scene.updateMatrixWorld(true);
  const s = rigSpec()[dominantSide()];
  const p = wpos(s.fingers.Middle[0]) || wpos(s.wrist) || [0, 1.3, 0.2];
  return `${p[0].toFixed(3)}m ${p[1].toFixed(3)}m ${p[2].toFixed(3)}m`;
}

function tick() {
  if (sel && mv.duration) {
    $('scrub').value = clipTime();
    $('time').textContent = `${clipTime().toFixed(2)} / ${mv.duration.toFixed(2)} s · frame ${Math.round(clipTime() * 30)}`;
    $('play').textContent = mv.paused ? '▶' : '❚❚';
    if (follow && !busy) mv.cameraTarget = handTargetString();
    if (thenRest && !busy && !mv.paused && mv.animationName === sel.animation && clipTime() >= mv.duration - 0.03) goRest();
    drawTimeline();
  }
  requestAnimationFrame(tick);
}

function renderInfo() {
  const c = sel, m = flagsOf(c), r = reviews[c.key] || {};
  const other = inv.clips.find((x) => x.character === c.character && x.id === c.id && x.type === c.type && x.key !== c.key);
  const q = encodeURIComponent(c.words[0]);
  const refs = c.type === 'letter'
    ? `<a href="https://www.lifeprint.com/asl101/fingerspelling/abc.htm" target="_blank">Lifeprint ABC</a>`
    : `${c.ref ? `<a href="${c.ref}" target="_blank">Lifeprint</a> · ` : ''}<a href="https://www.handspeak.com/word/search/index.php?id=0&wd=${q}" target="_blank">HandSpeak</a> · <a href="https://www.signingsavvy.com/search/${q}" target="_blank">SigningSavvy</a>`;
  $('info').innerHTML = `<h2>${c.type === 'letter' ? 'Letter ' : ''}${esc(c.words.join(', '))}</h2>
    <div class="kv">clip <b>${c.animation}</b></div>
    <div class="kv">${c.character} character · ${c.type} · <b>${c.status}</b>${c.note ? ' · ' + esc(c.note) : ''}</div>
    <div class="kv">catalog ${(c.durationMs / 1000).toFixed(2)} s · in model ${(mv.duration || 0).toFixed(2)} s</div>
    <div class="kv">references: ${refs}</div>
    ${other ? `<div class="kv">other version: <a href="#" id="goOther">${other.animation}</a> (${other.status})</div>` : ''}`;
  if (other) $('goOther').onclick = (e) => { e.preventDefault(); select(other.key); };
  $('compare').disabled = !other;
  $('flags').innerHTML = !m ? '<span class="hint">Not checked yet: press “Run checks”.</span>'
    : m.flags.length === 0 ? '<span class="hint">No automatic flags. Still check handshape, location and movement by eye.</span>'
    : m.flags.map((f, i) => `<div class="flag ${f.sev}" data-i="${i}">${f.sev.toUpperCase()} · ${esc(f.msg)}${f.t != null ? ` <span class="hint">@ ${f.t.toFixed(2)} s</span>` : ''}</div>`).join('');
  if (m) {
    const s = m.stats;
    $('flags').innerHTML += `<div class="hint" style="margin-top:4px">dominant ${s.dominant} · wrist travel R ${s.travelR} cm / L ${s.travelL} cm · finger range ${s.fingerRange}° · peak wrist speed ${s.maxSpeed} m/s</div>`;
    $('flags').querySelectorAll('.flag').forEach((el) => el.onclick = () => { const f = m.flags[el.dataset.i]; if (f.t != null) seek(f.t); });
  }
  document.querySelectorAll('.verdicts button').forEach((b) => b.classList.toggle('on', b.dataset.v === r.verdict));
  $('tags').querySelectorAll('input').forEach((i) => i.checked = (r.tags || []).includes(i.value));
  $('notes').value = r.notes || '';
}

function review(patch) {
  if (!sel) return;
  const r = { ...(reviews[sel.key] || {}), ...patch, updated: new Date().toISOString(),
    animation: sel.animation, character: sel.character, words: sel.words };
  reviews[sel.key] = r;
  saveReviews(true);
  renderInfo();
  renderList();
}

// ------------------------------------------------------------------ timeline
function drawTimeline() {
  const cv = $('timeline'), w = cv.width = cv.clientWidth, h = cv.height = cv.clientHeight, g = cv.getContext('2d');
  g.clearRect(0, 0, w, h);
  const m = sel && flagsOf(sel);
  if (m && m.series) {
    const s = m.series, n = s.t.length, dur = s.t[n - 1] || 1;
    const line = (arr, max, col) => { g.strokeStyle = col; g.beginPath();
      arr.forEach((v, i) => { const x = s.t[i] / dur * w, y = h - 4 - Math.min(v / max, 1) * (h - 8); i ? g.lineTo(x, y) : g.moveTo(x, y); }); g.stroke(); };
    line(s.speed, 3, '#57c7c0'); line(s.pen, 0.05, '#e5534b'); line(s.hyper, 60, '#e3b341');
    for (const f of m.flags) if (f.t != null) { g.fillStyle = f.sev === 'error' ? '#e5534b' : f.sev === 'warn' ? '#e3b341' : '#6cb6ff'; g.fillRect(f.t / dur * w - 1, 0, 3, 8); }
  }
  if (mv.duration) { g.fillStyle = '#fff'; g.fillRect(clipTime() / mv.duration * w, 0, 1, h); }
}

// ------------------------------------------------------------------ automatic checks
async function sampleClip(c) {
  await setAnimation(c.animation);
  mv.timeScale = 1;  // currentTime is scaled by timeScale in model-viewer; sample at real time
  const dur = mv.duration, rig = rigSpec(), n = Math.max(2, Math.round(dur * 30) + 1), frames = [];
  const names = new Set([...Object.values(rig.body)]);
  for (const s of [rig.R, rig.L]) [s.shoulder, s.elbow, s.wrist, ...s.thumb, ...Object.values(s.fingers).flat()].forEach((x) => names.add(x));
  // Never sample exactly at the end: a finished one-shot clip releases the bones to the bind pose.
  const last = Math.max(0, dur - 0.002);
  for (let k = 0; k < n; k++) {
    const t = Math.min(last, k / 30);
    mv.currentTime = t;
    scene.updateMatrixWorld(true);
    const f = { t };
    for (const x of names) f[x] = wpos(x);
    frames.push(f);
  }
  return { dur, frames };
}

function fingerChain(f, s, name) {
  const j = s.fingers[name].map((x) => f[x]).filter(Boolean);
  if (j.length === 3) j.push(add(j[2], mul(sub(j[2], j[1]), 0.85)));  // rigs without tip joints: extrapolate
  return j;
}

function analyzeFrames(c, data, neutral) {
  const rig = rigSpec(), { frames, dur } = data, flags = [];
  const flag = (sev, code, msg, t) => { if (!flags.some((x) => x.code === code)) flags.push({ sev, code, msg, t }); };
  const B = rig.body, f0 = frames[0];
  const sw = len(sub(f0[rig.R.shoulder], f0[rig.L.shoulder])), k = sw / 0.262;
  // body volumes scale with shoulder width; a character may give its own torso / head scale (inventory
  // characters[c].bodyScale, measured from its mesh: a broad-shouldered signer has no larger head)
  const bs = inv.characters[character].bodyScale || {}, kt = bs.torso ?? k, kh = bs.head ?? k;
  const travel = { R: 0, L: 0 }, series = { t: [], speed: [], pen: [], hyper: [] };
  let fingerMin = {}, fingerMax = {}, maxSpeed = 0, maxSpeedT = 0, maxPen = 0, maxPenT = 0, penWhere = '';
  let worstHyper = 0, worstHyperT = 0, worstHyperJ = '', worstFlex = 0, worstFlexT = 0, worstFlexJ = '', maxWrist = 0, maxWristT = 0;
  let maxSplay = 0, maxSplayT = 0, splayPair = '', crossT = null, jumpT = null, jump = 0, jumpJ = '', flip = 0, flipT = null;
  const prevAng = {}, prevHand = {}, prevSeg = {};
  for (let i = 0; i < frames.length; i++) {
    const f = frames[i], p = i ? frames[i - 1] : null;
    let speed = 0, pen = 0, hyper = 0;
    for (const sd of ['R', 'L']) {
      const s = rig[sd], W = f[s.wrist], E = f[s.elbow];
      if (!W || !E) continue;
      if (p) { const v = len(sub(W, p[s.wrist])) * 30; travel[sd] += len(sub(W, p[s.wrist])); speed = Math.max(speed, v);
        if (v > maxSpeed) { maxSpeed = v; maxSpeedT = f.t; } }
      const chains = Object.fromEntries(Object.keys(s.fingers).map((n) => [n, fingerChain(f, s, n)]));
      const radial = norm(sub(chains.Index[0], chains.Pinky[0])), hand = norm(sub(chains.Middle[0], W));
      const sign = sd === 'R' ? 1 : -1;
      // wrist bend: forearm vs hand direction
      const wb = angle(sub(W, E), hand);
      if (wb > maxWrist) { maxWrist = wb; maxWristT = f.t; }
      for (const [name, j] of Object.entries(chains)) {
        const segs = [sub(j[0], W), sub(j[1], j[0]), sub(j[2], j[1]), sub(j[3], j[2])];
        ['MCP', 'PIP', 'DIP'].forEach((jn, q) => {
          const a = segs[q], b = segs[q + 1];
          const ang = angle(a, b) * Math.sign(dot(cross(a, b), radial) * sign || 1);
          const key = `${sd}${name}${jn}`;
          // joint change in one frame: the bone's direction in a frame fixed to its parent segment (the signed bend
          // above flips sign when a finger bends sideways, which is not a snap)
          const ax = norm(a), ay = norm(sub(radial, mul(ax, dot(radial, ax)))), az = cross(ax, ay);
          const local = [dot(b, ax), dot(b, ay), dot(b, az)];
          if (prevSeg[key]) {
            const d = angle(prevSeg[key], local);
            if (d > jump) { jump = d; jumpT = f.t; jumpJ = `${sd === 'R' ? 'right' : 'left'} ${name.toLowerCase()} ${jn}`; }
          }
          prevSeg[key] = local;
          prevAng[key] = ang;
          fingerMin[key] = Math.min(fingerMin[key] ?? ang, ang); fingerMax[key] = Math.max(fingerMax[key] ?? ang, ang);
          const lim = jn === 'MCP' ? -35 : -25;
          if (ang < lim && ang - lim < worstHyper) { worstHyper = ang - lim; worstHyperT = f.t; worstHyperJ = `${sd === 'R' ? 'right' : 'left'} ${name.toLowerCase()} ${jn} ${ang.toFixed(0)}°`; }
          hyper = Math.max(hyper, -Math.min(0, ang));
          const over = ang - (jn === 'MCP' ? 105 : jn === 'PIP' ? 125 : 100);
          if (over > worstFlex) { worstFlex = over; worstFlexT = f.t; worstFlexJ = `${sd === 'R' ? 'right' : 'left'} ${name.toLowerCase()} ${jn} ${ang.toFixed(0)}°`; }
        });
      }
      // splay between neighbouring fingers (proximal segments)
      const order = ['Index', 'Middle', 'Ring', 'Pinky'];
      for (let q = 0; q < 3; q++) {
        // abduction only: project the proximal segments onto the palm plane (hand direction x radial axis)
        const pn = norm(cross(radial, hand)), flat = (v) => sub(v, mul(pn, dot(v, pn)));
        const a = flat(sub(chains[order[q]][1], chains[order[q]][0])), b = flat(sub(chains[order[q + 1]][1], chains[order[q + 1]][0]));
        // only fingers that point forward along the hand: a curled or folded finger has no meaningful spread
        if (dot(a, hand) < 0.6 * len(a) || dot(b, hand) < 0.6 * len(b) || len(a) < 0.008 || len(b) < 0.008) continue;
        const sp = angle(a, b); if (sp > maxSplay) { maxSplay = sp; maxSplayT = f.t; splayPair = `${sd === 'R' ? 'right' : 'left'} ${order[q].toLowerCase()}–${order[q + 1].toLowerCase()}`; }
      }
      // fingertips out of their side order across the palm (crossed fingers) -- normal only for R
      const tipX = order.map((n) => dot(sub(chains[n][3], W), radial));
      if (crossT == null && tipX[0] < tipX[1] - 0.012 && dot(sub(chains.Index[3], W), hand) > 0.05) crossT = f.t;
      // whole-hand flips: hand orientation change in one frame
      if (prevHand[sd]) { const a = Math.max(angle(prevHand[sd][0], hand), angle(prevHand[sd][1], radial)); if (a > flip) { flip = a; flipT = f.t; } }
      prevHand[sd] = [hand, radial];
      // hand inside the torso / head (approximate volumes scaled by shoulder width)
      const H = f[B.hips], N = f[B.neck], HD = f[B.head];
      const pts = [['wrist', W], ...order.map((n) => [n.toLowerCase() + ' tip', chains[n][3]]), ['palm', chains.Middle[0]]];
      for (const [label, P] of pts) {
        if (H && N && P[1] > H[1] + 0.05 * kt && P[1] < N[1] - 0.03 * kt) {
          const cx = (H[0] + N[0]) / 2, cz = (H[2] + N[2]) / 2 + 0.03 * kt, ax = 0.135 * kt, az = 0.105 * kt;
          const qv = ((P[0] - cx) / ax) ** 2 + ((P[2] - cz) / az) ** 2;
          if (qv < 1) { const d = (1 - Math.sqrt(qv)) * az; pen = Math.max(pen, d); if (d > maxPen) { maxPen = d; maxPenT = f.t; penWhere = `${sd === 'R' ? 'right' : 'left'} ${label} inside the torso`; } }
        }
        if (HD) {
          const C = add(HD, [0, 0.075 * kh, 0.025 * kh]), r = 0.085 * kh, d = r - len(sub(P, C));
          if (d > 0) { pen = Math.max(pen, d); if (d > maxPen) { maxPen = d; maxPenT = f.t; penWhere = `${sd === 'R' ? 'right' : 'left'} ${label} inside the head`; } }
        }
      }
    }
    series.t.push(f.t); series.speed.push(+speed.toFixed(3)); series.pen.push(+pen.toFixed(4)); series.hyper.push(+hyper.toFixed(1));
  }
  const fingerRange = Math.max(0, ...Object.keys(fingerMax).map((x) => fingerMax[x] - fingerMin[x]));
  const dominant = travel.L > travel.R * 1.5 && travel.L > 0.03 ? 'L' : 'R';
  // ---- flags
  if (worstHyper < 0) flag(worstHyper < -20 ? 'error' : 'warn', 'hyperext', `finger bends backwards: ${worstHyperJ}`, worstHyperT);
  if (worstFlex > 0) flag(worstFlex > 20 ? 'error' : 'warn', 'overflex', `finger joint over-bent: ${worstFlexJ}`, worstFlexT);
  if (maxSplay > 40) flag(maxSplay > 60 ? 'error' : 'warn', 'splay', `fingers spread apart ${maxSplay.toFixed(0)}° (${splayPair})`, maxSplayT);
  if (crossT != null && !(c.type === 'letter' && c.id === 'r')) flag('info', 'crossed', 'index finger crosses the middle finger (check)', crossT);
  if (maxWrist > 80) flag(maxWrist > 95 ? 'error' : 'warn', 'wrist', `wrist bent ${maxWrist.toFixed(0)}° from the forearm`, maxWristT);
  if (maxPen > 0.015) flag(maxPen > 0.04 ? 'error' : 'warn', 'penetration', `${penWhere} (~${(maxPen * 100).toFixed(1)} cm)`, maxPenT);
  if (maxSpeed > 3) flag(maxSpeed > 4.5 ? 'error' : 'warn', 'pop', `arm jumps (wrist ${maxSpeed.toFixed(1)} m/s)`, maxSpeedT);
  if (jump > 40) flag(jump > 70 ? 'error' : 'warn', 'fingerpop', `finger snaps ${jump.toFixed(0)}° in one frame (${jumpJ})`, jumpT);
  if (flip > 45) flag(flip > 80 ? 'error' : 'warn', 'handflip', `hand turns ${flip.toFixed(0)}° in one frame`, flipT);
  const tr = Math.max(travel.R, travel.L);
  if (c.type === 'word' && tr < 0.02 && fingerRange < 8) flag('error', 'static', 'almost no motion (arm and fingers still)', null);
  else if (c.type === 'word' && tr < 0.04) flag('info', 'armstill', `arm almost still (wrist travels ${(tr * 100).toFixed(1)} cm); fingers only`, null);
  if (dominant === 'L' && c.type !== 'pose') flag(c.type === 'letter' ? 'error' : 'info', 'lefthand', 'left hand does most of the movement (signer is right-handed)', null);
  if (c.type === 'letter') {
    const mid = frames[Math.floor(frames.length * 0.6)], s = rig.R, W = mid[s.wrist], S = mid[s.shoulder];
    if (W && S && W[1] < S[1] - 0.25 * k) flag('warn', 'letterlow', `letter held low (wrist ${((S[1] - W[1]) * 100).toFixed(0)} cm below the shoulder)`, mid.t);
    if (W && S && W[0] > S[0] + 0.12 * k) flag('info', 'lettermid', 'letter held across the body, not beside the shoulder', mid.t);
  }
  if (c.type === 'word' && neutral) {
    for (const [label, f] of [['starts', frames[0]], ['ends', frames[frames.length - 1]]]) {
      const d = Math.max(...['R', 'L'].map((sd) => len(sub(f[rig[sd].wrist], neutral[rig[sd].wrist]))));
      if (d > 0.08) flag('warn', 'edge' + label, `${label} ${(d * 100).toFixed(0)} cm away from the rest pose (the player cuts between words)`, f.t);
    }
  }
  if (Math.abs(dur * 1000 - c.durationMs) > 150) flag(dur * 1000 > c.durationMs + 2000 ? 'warn' : 'info', 'duration',
    `catalog says ${(c.durationMs / 1000).toFixed(2)} s, clip is ${dur.toFixed(2)} s`, null);
  // downsample the series for storage
  const stepN = Math.max(1, Math.ceil(series.t.length / 120));
  for (const k2 of Object.keys(series)) series[k2] = series[k2].filter((_, i) => i % stepN === 0);
  return { flags, series, stats: { dominant, travelR: +(travel.R * 100).toFixed(1), travelL: +(travel.L * 100).toFixed(1),
    fingerRange: +fingerRange.toFixed(0), maxSpeed: +maxSpeed.toFixed(2), maxPenCm: +(maxPen * 100).toFixed(1), maxWrist: +maxWrist.toFixed(0) } };
}

async function runChecks(subset) {
  if (busy) return;
  busy = true;
  const keep = sel && sel.key;
  try {
    await ensureModel();
    const neutralName = inv.characters[character].neutral;
    const neutral = neutralName ? (await sampleClip({ animation: neutralName })).frames[0] : null;
    const list = subset || clips;
    for (let i = 0; i < list.length; i++) {
      const c = list[i];
      status(`checking ${i + 1}/${list.length}: ${c.animation}`);
      if (!mv.availableAnimations.includes(c.animation)) {
        metrics[character][c.animation] = { flags: [{ sev: 'error', code: 'missing', msg: 'clip not found in the model', t: null }], stats: {}, series: null };
        continue;
      }
      metrics[character][c.animation] = analyzeFrames(c, await sampleClip(c), neutral);
      if (i % 10 === 9) await new Promise((r) => setTimeout(r, 0));
    }
    await fetch(`/api/save/metrics_${character}.json`, { method: 'POST', body: JSON.stringify(metrics[character]) });
    const all = Object.values(metrics[character]);
    status(`checked ${list.length} clips · ${all.filter((m) => count(m, 'error')).length} with errors · ${all.filter((m) => count(m, 'warn')).length} with warnings`);
  } finally {
    busy = false;
    mv.timeScale = Number($('speed').value);
    renderList();
    if (keep) select(keep);
  }
}
window.auditRunChecks = runChecks;  // for scripted runs

// ------------------------------------------------------------------ export
function exportCsv() {
  const rows = [['character', 'type', 'words', 'animation', 'status', 'verdict', 'tags', 'notes', 'auto_errors', 'auto_warnings', 'auto_flags']];
  for (const c of inv.clips) {
    const r = reviews[c.key] || {}, m = flagsOf(c);
    rows.push([c.character, c.type, c.words.join(' / '), c.animation, c.status, r.verdict || '', (r.tags || []).join('; '), r.notes || '',
      count(m, 'error'), count(m, 'warn'), m ? m.flags.map((f) => f.msg).join(' | ') : 'not checked']);
  }
  const csv = rows.map((r) => r.map((v) => `"${String(v).replace(/"/g, '""')}"`).join(',')).join('\n');
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([csv], { type: 'text/csv' }));
  a.download = `avatar-audit-${new Date().toISOString().slice(0, 10)}.csv`;
  a.click();
}

// ------------------------------------------------------------------ wiring
$('play').onclick = togglePlay;
$('prevFrame').onclick = () => step(-1);
$('nextFrame').onclick = () => step(1);
$('speed').onchange = () => { mv.timeScale = Number($('speed').value); };
$('rest').onclick = () => { thenRest = !thenRest; $('rest').classList.toggle('on', thenRest); if (sel) setAnimation(sel.animation).then(playNow); };
$('loop').onclick = () => { loop = !loop; $('loop').classList.toggle('on', loop); if (!mv.paused) playNow(); };
$('scrub').oninput = () => seek(Number($('scrub').value));
$('timeline').onclick = (e) => { if (mv.duration) seek(e.offsetX / e.target.clientWidth * mv.duration); };
document.querySelectorAll('[data-cam]').forEach((b) => b.onclick = () => { follow = false; $('follow').classList.remove('on'); setCam(b.dataset.cam); });
$('follow').onclick = () => { follow = !follow; $('follow').classList.toggle('on', follow); if (follow) mv.cameraOrbit = CAMS.hand[0]; };
$('compare').onclick = () => { const c = sel, o = c && inv.clips.find((x) => x.character === c.character && x.id === c.id && x.type === c.type && x.key !== c.key); if (o) select(o.key); };
document.querySelectorAll('.verdicts button').forEach((b) => b.onclick = () => review({ verdict: (reviews[sel?.key] || {}).verdict === b.dataset.v ? '' : b.dataset.v }));
$('tags').onchange = () => review({ tags: [...$('tags').querySelectorAll('input:checked')].map((i) => i.value) });
$('notes').oninput = () => { if (!sel) return; reviews[sel.key] = { ...(reviews[sel.key] || {}), notes: $('notes').value, updated: new Date().toISOString(), animation: sel.animation, character: sel.character, words: sel.words }; saveReviews(false); };
$('notes').onblur = () => flushReviews();
// Prev / Next walk the list as shown (filters + sort). If the current clip just left the list (e.g. the
// "not reviewed" filter after giving a verdict), Next goes to the clip now at its old position.
function go(dir) {
  if (!view.length) return;
  let i = view.findIndex((c) => sel && c.key === sel.key);
  if (i < 0) i = dir > 0 ? selIndex - 1 : selIndex;
  const j = Math.max(0, Math.min(view.length - 1, i + dir));
  if (view[j] && (!sel || view[j].key !== sel.key)) select(view[j].key);
}
function goUnreviewed() {
  const i = Math.max(0, view.findIndex((c) => sel && c.key === sel.key));
  const order = [...view.slice(i + 1), ...view.slice(0, i)];
  const next = order.find((c) => !(reviews[c.key] && reviews[c.key].verdict));
  if (next) select(next.key); else status('every clip in this list has a verdict');
}
$('prevClip').onclick = () => go(-1);
$('nextClip').onclick = () => go(1);
$('nextOpen').onclick = goUnreviewed;
for (const id of ['fType', 'fStatus', 'fFlag', 'fReview', 'sort']) $(id).addEventListener('change', saveState);
$('q').addEventListener('input', saveState);
$('runChecks').onclick = () => runChecks();
$('exportCsv').onclick = exportCsv;
document.addEventListener('keydown', (e) => {
  if (['TEXTAREA', 'INPUT', 'SELECT'].includes(e.target.tagName)) return;
  if (e.key === 'ArrowDown' || e.key === 'n') { e.preventDefault(); go(1); }
  else if (e.key === 'ArrowUp' || e.key === 'p') { e.preventDefault(); go(-1); }
  else if (e.key === 'u') { e.preventDefault(); goUnreviewed(); }
  else if (e.key === ' ') { e.preventDefault(); togglePlay(); }
  else if (e.key === ',') step(-1); else if (e.key === '.') step(1);
  else if ('1234'.includes(e.key)) document.querySelector(`.verdicts button[data-v=${['ok', 'minor', 'fix', 'wrong'][+e.key - 1]}]`).click();
  else if (e.key === 'f') $('follow').click(); else if (e.key === 'c') $('compare').click(); else if (e.key === 'r') $('rest').click();
});
requestAnimationFrame(tick);
init();
