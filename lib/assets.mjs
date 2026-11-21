// Search the 3D files you already have. Nothing is downloaded. By default only files that need no credit line are shown
// (CC0, public domain, your own); --any shows the rest too.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {KIT} from './blender.mjs';

const FREE = /^(cc0|cc-0|public domain|pd|pd-nasa|own|mine|cmu-free)$/i;
const MODEL = /\.(glb|gltf|obj|fbx|stl|ply|usd[acz]?|blend)$/i;
const HDRI = /\.(hdr|exr)$/i;
const TEX = /(diff|albedo|basecolor|base_color|_col)[^/\\]*\.(png|jpe?g|exr|tif)$/i;

export function libraryPaths({env = process.env, extra = []} = {}) {
  const list = [...extra];
  if (env.CAB_LIBRARY) list.push(...env.CAB_LIBRARY.split(path.delimiter));
  try {
    const cfg = JSON.parse(fs.readFileSync(path.join(os.homedir(), '.connect-ai-blender.json'), 'utf8'));
    for (const p of cfg.libraries || []) list.push(p);
  } catch {}
  list.push(path.join(KIT, 'assets'));
  return [...new Set(list.filter(Boolean).map((p) => path.resolve(p)))].filter((p) => fs.existsSync(p));
}

// (a) a library with an index.json: {"assets": [{name, kind, license, paths, tags, credit, source}]}
function fromIndex(file) {
  const j = JSON.parse(fs.readFileSync(file, 'utf8'));
  const base = path.dirname(file);
  return (j.assets || j.items || []).map((a) => {
    const paths = (a.paths || (a.path ? [a.path] : [])).map((p) => (path.isAbsolute(p) ? p : path.join(base, p)));
    // the smaller file first: 1k/2k before 4k/8k
    paths.sort((x, y) => (/_(4|8|16)k/i.test(x) ? 1 : 0) - (/_(4|8|16)k/i.test(y) ? 1 : 0));
    return {name: a.name || path.basename(paths[0] || ''), kind: a.kind === 'material' ? 'material' : a.kind === 'hdri' ? 'hdri' : a.kind === 'model' ? 'model' : a.kind,
      license: a.license || 'not stated', source: a.source || '', credit: a.credit || '', tags: [...(a.tags || []), ...(a.tags_ko || []), a.category || ''].join(' '),
      path: a.kind === 'material' ? path.dirname(paths[0] || '') : paths[0]};
  }).filter((a) => a.path && ['model', 'hdri', 'material'].includes(a.kind));
}

// (b) a plain folder: walk it; the licence comes from a LICENSE/CREDITS file beside the files if it names CC0
function fromFolder(dir, depth = 5) {
  const out = [];
  const lic = (d) => {
    for (let i = 0, p = d; i < 4; i++, p = path.dirname(p)) {
      for (const n of ['LICENSE', 'LICENSE.txt', 'CREDITS.md', 'license.txt']) {
        try {
          const t = fs.readFileSync(path.join(p, n), 'utf8');
          if (/CC0|public domain/i.test(t)) return 'CC0';
          if (/CC[- ]BY/i.test(t)) return 'CC-BY';
        } catch {}
      }
      if (p === dir) break;
    }
    return 'not stated';
  };
  const walk = (d, n) => {
    let ents = [];
    try { ents = fs.readdirSync(d, {withFileTypes: true}); } catch { return; }
    let tex = false;
    for (const e of ents) {
      if (e.name.startsWith('.') || e.name === 'node_modules') continue;
      const p = path.join(d, e.name);
      if (e.isDirectory()) { if (n > 0) walk(p, n - 1); continue; }
      if (MODEL.test(e.name)) out.push({name: e.name.replace(MODEL, ''), kind: 'model', license: lic(d), source: '', credit: '', tags: d, path: p});
      else if (HDRI.test(e.name) && !/(diff|rough|nor|disp|arm|ao)_/i.test(e.name)) out.push({name: e.name.replace(HDRI, ''), kind: 'hdri', license: lic(d), source: '', credit: '', tags: d, path: p});
      else if (TEX.test(e.name)) tex = true;
    }
    if (tex && !ents.some((e) => MODEL.test(e.name)) && !/textures$/i.test(d)) out.push({name: path.basename(d), kind: 'material', license: lic(d), source: '', credit: '', tags: d, path: d});
  };
  walk(dir, depth);
  return out;
}

export function loadLibrary(dir) {
  const idx = path.join(dir, 'index.json');
  if (fs.existsSync(idx)) {
    try { return fromIndex(idx); } catch {}
  }
  return fromFolder(dir);
}

export function searchAssets({kind = null, words = [], any = false, libraries = [], limit = 20} = {}) {
  const libs = libraryPaths({extra: libraries});
  let all = [];
  for (const l of libs) all.push(...loadLibrary(l).map((a) => ({...a, library: l})));
  const total = all.length;
  if (kind) all = all.filter((a) => a.kind === kind);
  const hidden = all.filter((a) => !FREE.test(a.license)).length;
  if (!any) all = all.filter((a) => FREE.test(a.license));
  const ws = words.map((w) => w.toLowerCase());
  const score = (a) => {
    const hay = `${a.name} ${a.tags}`.toLowerCase();
    let s = 0;
    for (const w of ws) {
      if (a.name.toLowerCase().includes(w)) s += 3;
      else if (hay.includes(w)) s += 1;
      else return -1;
    }
    return s;
  };
  const hits = all.map((a) => ({a, s: score(a)})).filter((x) => x.s >= 0).sort((x, y) => y.s - x.s || x.a.name.localeCompare(y.a.name));
  return {libraries: libs, total, hidden: any ? 0 : hidden, count: hits.length, items: hits.slice(0, limit).map((x) => x.a)};
}
