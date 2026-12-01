// Fast offline validator for shot.json (no Blender startup needed).
// Catches typos in recipe names or fields, bad colours, missing files, broken target ids and missing cameras in milliseconds.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {KIT} from './blender.mjs';

const COMMON = new Set(['use', 'id', 'material', 'why']);
const HEX_RE = /^#?([0-9a-fA-F]{3}|[0-9a-fA-F]{6})$/;
const COLOR_KEYS = new Set(['color', 'world', 'bottom', 'top', 'body', 'cap', 'label_color', 'key_color', 'rim_color', 'gold', 'cool', 'background', 'vein', 'slab_color', 'fill', 'panel', 'letters', 'glow', 'ground_color', 'accent', 'low', 'high']);

function loadCatalog() {
  const j = JSON.parse(fs.readFileSync(path.join(KIT, 'catalog', 'catalog.json'), 'utf8'));
  return new Map(j.items.map((i) => [i.kind, i]));
}

function editDistance(a, b) {
  const m = a.length, n = b.length;
  const dp = Array.from({length: m + 1}, (_, i) => [i, ...Array(n).fill(0)]);
  for (let j = 1; j <= n; j++) dp[0][j] = j;
  for (let i = 1; i <= m; i++) {
    for (let j = 1; j <= n; j++) {
      dp[i][j] = a[i - 1] === b[j - 1] ? dp[i - 1][j - 1] : 1 + Math.min(dp[i - 1][j], dp[i][j - 1], dp[i - 1][j - 1]);
    }
  }
  return dp[m][n];
}

function suggest(word, pool) {
  const w = String(word || '').toLowerCase();
  const tail = w.split('/').pop();
  return [...pool]
    .map((k) => ({k, d: Math.min(editDistance(w, k), editDistance(tail, k.split('/').pop()) + 1)}))
    .filter((x) => x.d <= 4 || x.k.includes(tail) || w.includes(x.k.split('/').pop()))
    .sort((a, b) => a.d - b.d)
    .slice(0, 3)
    .map((x) => x.k);
}

function resolvePath(baseDir, p) {
  if (!p) return '';
  if (p.startsWith('~/') || p === '~') return path.join(os.homedir(), p.slice(1));
  return path.isAbsolute(p) ? p : path.resolve(baseDir, p);
}

function isColorParam(kind, key, paramDef) {
  if (key === 'fill' && kind !== 'text/engraved') return false;
  if (key === 'glow' && kind !== 'text/sign-board') return false;
  if (key === 'letters' && kind !== 'text/sign-board') return false;
  if (key === 'background' && kind !== 'light/hdri') return false;
  if (COLOR_KEYS.has(key)) return true;
  return typeof paramDef?.default === 'string' && /^#[0-9a-fA-F]{6}$/.test(paramDef.default);
}

export function validateShot(shot) {
  const kinds = loadCatalog();
  const errors = [], advice = [], info = [];
  const E = (code, msg) => errors.push({code, msg});
  const A = (code, msg) => advice.push({code, msg});
  const spec = shot?.spec;
  const dir = shot?.dir || process.cwd();
  if (!spec || typeof spec !== 'object' || Array.isArray(spec)) {
    E('not-object', 'The shot file must be a JSON object with a "steps" list.');
    return {ok: false, errors, advice, info};
  }

  // ---- render block
  const r = spec.render || {};
  if (r.size !== undefined) {
    if (!Array.isArray(r.size) || r.size.length !== 2 || !r.size.every((n) => typeof n === 'number' && n >= 16)) {
      E('render-size', 'render.size must be [width, height] in pixels, for example [1920, 1080].');
    }
  }
  for (const [k, min] of [['fps', 1], ['seconds', 0.01], ['samples', 1], ['scale', 0.05]]) {
    if (r[k] !== undefined && (typeof r[k] !== 'number' || Number.isNaN(r[k]) || r[k] < min)) {
      E(`render-${k}`, `render.${k} must be a number >= ${min}.`);
    }
  }
  if (r.engine !== undefined && !['cycles', 'eevee', 'blender_eevee', 'blender_eevee_next'].includes(String(r.engine).toLowerCase())) {
    E('render-engine', `render.engine "${r.engine}" is unknown. Use "cycles" or "eevee".`);
  }

  // ---- plate block
  if (spec.plate?.video) {
    const vp = resolvePath(dir, spec.plate.video);
    if (!fs.existsSync(vp)) {
      if (/docs[\\/]sample[\\/]/.test(vp)) {
        A('plate-sample', `plate.video points at the repository sample (${spec.plate.video}). Pass your own clip with --video my-clip.mp4.`);
      } else {
        E('missing-video', `plate.video "${spec.plate.video}" was not found (looked at ${vp}).`);
      }
    }
  }
  if (spec.font && spec.font !== 'brand') {
    const fp = resolvePath(dir, spec.font);
    if (!fs.existsSync(fp)) E('missing-font', `font "${spec.font}" was not found (looked at ${fp}).`);
  }

  // ---- steps
  if (!Array.isArray(spec.steps) || !spec.steps.length) {
    E('no-steps', 'The shot has no "steps" list. Add at least a subject, a light and a camera.');
    return {ok: false, errors, advice, info};
  }

  const knownIds = new Set();
  let hasCamera = false, hasLight = false, hasScript = false;

  for (const [idx, st] of spec.steps.entries()) {
    const n = idx + 1;
    if (!st || typeof st !== 'object') { E('bad-step', `Step ${n} is not an object.`); continue; }
    const use = st.use;
    const meta = kinds.get(use);
    if (!meta) {
      const near = suggest(use, kinds.keys());
      E('unknown-recipe', `Step ${n} uses "${use}", which is not in the catalog.${near.length ? ` Did you mean ${near.join(', ')}?` : ' Run "catalog" to see every recipe.'}`);
      continue;
    }

    // unknown fields
    for (const k of Object.keys(st)) {
      if (COMMON.has(k) || k in meta.params) continue;
      const near = suggest(k, Object.keys(meta.params));
      A('unknown-field', `Step ${n} (${use}) has an unknown field "${k}".${near.length ? ` Did you mean "${near[0]}"?` : ` Valid fields: ${Object.keys(meta.params).join(', ') || 'none'}.`}`);
    }

    // colour fields
    for (const [k, v] of Object.entries(st)) {
      if (!(k in meta.params) || v == null || v === '') continue;
      if (isColorParam(use, k, meta.params[k])) {
        if (typeof v === 'string' && !HEX_RE.test(v)) {
          E('bad-color', `Step ${n} (${use}) field "${k}" colour "${v}" is not a hex colour like #D6892A.`);
        }
      }
    }
    if (Array.isArray(st.colors)) {
      for (const c of st.colors) {
        if (typeof c === 'string' && !HEX_RE.test(c)) E('bad-color', `Step ${n} (${use}) has invalid colour "${c}" in "colors".`);
      }
    }

    // inline material
    if (st.material) {
      const m = typeof st.material === 'string' ? {use: st.material} : st.material;
      const mMeta = kinds.get(m?.use);
      if (!mMeta || !String(m?.use || '').startsWith('material/')) {
        const near = suggest(m?.use, [...kinds.keys()].filter((k) => k.startsWith('material/')));
        E('unknown-material', `Step ${n} (${use}) uses unknown material "${m?.use}".${near.length ? ` Did you mean ${near.join(', ')}?` : ''}`);
      } else if (typeof st.material === 'object') {
        for (const k of Object.keys(m)) {
          if (k === 'use') continue;
          if (!(k in mMeta.params)) A('unknown-field', `Step ${n} (${use}) material "${m.use}" has unknown field "${k}".`);
          else if (isColorParam(m.use, k, mMeta.params[k]) && typeof m[k] === 'string' && !HEX_RE.test(m[k])) {
            E('bad-color', `Step ${n} (${use}) material "${m.use}" field "${k}" colour "${m[k]}" is not a hex colour like #D6892A.`);
          }
        }
        if (m.use === 'material/pbr-textures' && m.folder) {
          const p = resolvePath(dir, m.folder);
          if (!fs.existsSync(p) || !fs.statSync(p).isDirectory()) E('missing-file', `Step ${n} (${use}) material folder "${m.folder}" was not found (looked at ${p}).`);
        }
      }
    }

    // required / file checks
    if (use === 'asset/model') {
      if (!st.file) E('missing-file', `Step ${n} (asset/model) needs "file": path to a model.`);
      else {
        const p = resolvePath(dir, st.file);
        if (!fs.existsSync(p)) {
          const hint = spec.asset?.source ? ` Download it from ${spec.asset.source}${spec.asset.license ? ` (${spec.asset.license})` : ''} and put it there.` : '';
          E('missing-file', `Step ${n} (asset/model) file "${st.file}" was not found (looked at ${p}).${hint}`);
        }
      }
    }
    if (use === 'light/hdri') {
      if (!st.file) E('missing-file', `Step ${n} (light/hdri) needs "file": path to a .hdr or .exr.`);
      else {
        const p = resolvePath(dir, st.file);
        if (!fs.existsSync(p)) E('missing-file', `Step ${n} (light/hdri) file "${st.file}" was not found (looked at ${p}).`);
      }
    }
    if (use === 'material/pbr-textures') {
      if (!st.folder) E('missing-file', `Step ${n} (material/pbr-textures) needs "folder": path to a texture set.`);
      else {
        const p = resolvePath(dir, st.folder);
        if (!fs.existsSync(p) || !fs.statSync(p).isDirectory()) E('missing-file', `Step ${n} (material/pbr-textures) folder "${st.folder}" was not found (looked at ${p}).`);
      }
    }
    if (use === 'scene/script') {
      const f = st.file || 'scene.py';
      const p = resolvePath(dir, f);
      if (!fs.existsSync(p)) E('missing-file', `Step ${n} (scene/script) file "${f}" was not found (looked at ${p}).`);
      hasScript = true;
      hasLight = true; // scripts often build their own lights
    }
    if (st.font && st.font !== 'brand') {
      const p = resolvePath(dir, st.font);
      if (!fs.existsSync(p)) E('missing-font', `Step ${n} (${use}) font "${st.font}" was not found (looked at ${p}).`);
    }
    if (use === 'camera/rack-focus' && (!st.focus_from || !st.focus_to)) {
      E('missing-field', `Step ${n} (camera/rack-focus) needs both "focus_from" and "focus_to".`);
    }
    if (use === 'physics/cloth-drape' && !st.over) {
      E('missing-field', `Step ${n} (physics/cloth-drape) needs "over": id of what the cloth lands on.`);
    }
    if (use === 'geo/voxelize' && !st.target) {
      E('missing-field', `Step ${n} (geo/voxelize) needs "target": id of the object to rebuild.`);
    }
    if (use === 'plate/place' && !st.what) {
      E('missing-field', `Step ${n} (plate/place) needs "what": id of the object to place.`);
    }
    if (use.startsWith('material/') && !st.to) {
      E('missing-field', `Step ${n} (${use}) needs "to": id (or list of ids) to paint.`);
    }
    if (use === 'look/depth-of-field' && !hasCamera) {
      E('order', `Step ${n} (look/depth-of-field) must come after a camera step.`);
    }
    if ((use === 'plate/place' || use === 'plate/room-light') && !hasCamera) {
      E('order', `Step ${n} (${use}) must come after plate/camera.`);
    }

    // check target id references (skip if a preceding scene/script can return arbitrary ids)
    if (!hasScript) {
      for (const refKey of ['target', 'to', 'what', 'over', 'focus_from', 'focus_to', 'on', 'instance', 'focus']) {
        const val = st[refKey];
        if (val == null || val === '') continue;
        if (refKey === 'focus' && typeof val === 'number') continue; // plate/camera focus is a distance in metres
        if (Array.isArray(val) && val.length === 3 && typeof val[0] === 'number') continue; // 3D point [x,y,z]
        const refs = Array.isArray(val) ? val : [val];
        for (const ref of refs) {
          if (typeof ref === 'string' && !knownIds.has(ref)) {
            A('unknown-id', `Step ${n} (${use}) points "${refKey}" at "${ref}", which was not created by an earlier step (known ids: ${[...knownIds].join(', ') || 'none'}).`);
          }
        }
      }
    }

    if (use.startsWith('camera/') || use === 'plate/camera') hasCamera = true;
    if (use.startsWith('light/') || use === 'plate/room-light' || use === 'text/sign-board') hasLight = true;
    const oid = st.id || `${use.split('/').pop()}${n}`;
    knownIds.add(oid);
    if (use === 'scene/script' && st.subject) knownIds.add(st.subject);
  }

  if (!hasCamera) E('no-camera', 'The shot has no camera step. Add one, for example {"use": "camera/still"}.');
  if (!hasLight) A('no-light', 'The shot has no light step, so only the world colour lights it. Add for example {"use": "light/three-point"}.');
  info.push(`${spec.steps.length} steps checked (${spec.render?.size ? spec.render.size.join('x') : '1920x1080'}, ${spec.render?.seconds ?? 3} s)`);
  return {ok: errors.length === 0, errors, advice, info};
}
