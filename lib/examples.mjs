// Our working examples: examples/<NN-name>/shot.json (+ scene.py when the scene is more than a few recipes).
// Each one is a sentence that became a finished video, with the base it started from and its credit.
import fs from 'node:fs';
import path from 'node:path';
import {KIT} from './blender.mjs';

export const EXAMPLES = path.join(KIT, 'examples');
const readJson = (p) => { try { return JSON.parse(fs.readFileSync(p, 'utf8')); } catch { return null; } };

export function listExamples() {
  if (!fs.existsSync(EXAMPLES)) return [];
  return fs.readdirSync(EXAMPLES).filter((d) => /^\d\d-/.test(d) && fs.existsSync(path.join(EXAMPLES, d, 'shot.json'))).sort().map((d) => {
    const s = readJson(path.join(EXAMPLES, d, 'shot.json')) || {};
    return {
      folder: d, name: d.replace(/^\d\d-/, ''), dir: path.join(EXAMPLES, d), title: s.title || d, titleKo: s.titleKo || '',
      prompt: s.prompt || '', promptKo: s.promptKo || '', tags: s.tags || [], base: s.base || null, asset: s.asset || null,
      about: s.title || '', size: s.render?.size || [1920, 1080], seconds: s.render?.seconds || 0,
      needs: needs(s, path.join(EXAMPLES, d)),
    };
  });
}

// files the example points at that are not in the kit (a CC0 model you download once)
export function needs(spec, dir) {
  const out = [];
  for (const st of spec.steps || []) {
    if (st.use === 'asset/model' && st.file && !fs.existsSync(path.resolve(dir, st.file))) out.push({file: st.file, from: spec.asset?.source || '', license: st.license || spec.asset?.license || ''});
  }
  return out;
}

export function findExample(name) {
  const all = listExamples();
  return all.find((e) => e.name === name || e.folder === name || e.folder.startsWith(String(name).padStart(2, '0') + '-')) || null;
}

// copy an example into a folder of your own: the shot, its script, a README with the credit
export function copyExample(ex, to) {
  const dest = path.resolve(to);
  if (fs.existsSync(path.join(dest, 'shot.json'))) throw new Error(`${dest}/shot.json is already there: pick a new folder`);
  fs.mkdirSync(dest, {recursive: true});
  for (const f of fs.readdirSync(ex.dir)) {
    if (/^(preview|out)/.test(f) || f === 'models') continue;
    const p = path.join(ex.dir, f);
    if (fs.statSync(p).isFile()) fs.copyFileSync(p, path.join(dest, f));
  }
  return dest;
}

export function formatExamples(list = listExamples(), ko = false) {
  const L = [];
  for (const e of list) {
    L.push(`  ${e.folder.padEnd(18)} ${ko && e.titleKo ? e.titleKo : e.title}`);
    L.push(`      say: "${ko && e.promptKo ? e.promptKo : e.prompt}"`);
    if (e.base) L.push(`      base: ${e.base.what} · ${e.base.license}${e.base.url ? ' · ' + e.base.url : ''}`);
    if (e.needs.length) L.push(`      needs: ${e.needs.map((n) => `${n.file} (${n.license}, ${n.from})`).join(', ')}`);
  }
  return L.join('\n');
}
