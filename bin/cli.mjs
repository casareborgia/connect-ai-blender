#!/usr/bin/env node
// connect-ai-blender: say it, and Blender builds and renders it.
// Blender is called as a program (blender -b). Nothing is installed, downloaded or changed in your open Blender.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {KIT, KIT_NAME, findBlender, needBlender, runBlender, withLock, lockPath, TESTED_BLENDER} from '../lib/blender.mjs';
import {findFfmpeg} from '../lib/ffmpeg.mjs';
import {resolveShot, renderShot, plateShot, readJson, writeJson} from '../lib/pipeline.mjs';
import {check, report, loadFacts} from '../lib/check.mjs';
import {validateShot} from '../lib/validate.mjs';
import {searchAssets, libraryPaths} from '../lib/assets.mjs';
import {installSkill, removeSkill} from '../lib/install.mjs';
import {banner, lang} from '../lib/banner.mjs';
import {listExamples, findExample, copyExample, formatExamples} from '../lib/examples.mjs';
import {find, formatFind, fetchRepo, loadLibrary} from '../lib/scout.mjs';

const rawArgv = process.argv.slice(2);
// expand --key=value while keeping standalone flags intact
const VAL = new Set(['copy', 'video', 'to', 'limit', 'category', 'lane', 'out', 'frames', 'samples', 'scale', 'every', 'start', 'seconds', 'matte', 'face', 'from', 'agent', 'dir', 'library', 'engine', 'device', 'only']);
const flags = new Set();
const opts = new Map();
const pos = [];
for (let i = 0; i < rawArgv.length; i++) {
  const a = rawArgv[i];
  if (a === '-h' || a === '--help') { flags.add('help'); continue; }
  if (a === '-v' || a === '-V' || a === '--version') { flags.add('version'); continue; }
  if (a.startsWith('--')) {
    const eq = a.indexOf('=');
    if (eq > 2) {
      const k = a.slice(2, eq), v = a.slice(eq + 1);
      flags.add(k);
      opts.set(k, v);
      continue;
    }
    const k = a.slice(2);
    flags.add(k);
    const next = rawArgv[i + 1];
    if (k === 'still') {
      // --still takes an optional frame number or "mid", never a shot path
      if (next && /^(mid|\d+)$/i.test(next)) { opts.set(k, next); i++; }
    } else if (VAL.has(k) && next && !next.startsWith('--')) {
      opts.set(k, next);
      i++;
    }
    continue;
  }
  pos.push(a);
}
const flag = (n) => flags.has(n);
const opt = (n, d = null) => (opts.has(n) ? opts.get(n) : d);
const numOpt = (n, {min = null, def = null} = {}) => {
  if (!opts.has(n)) return def;
  const v = Number(opts.get(n));
  if (!Number.isFinite(v) || (min !== null && v < min)) {
    throw new Error(`--${n} must be a number${min !== null ? ` >= ${min}` : ''}, got "${opts.get(n)}".`);
  }
  return v;
};
const cmd = flag('help') ? 'help' : (pos[0] || (flag('version') ? 'version' : 'help'));
const log = (...a) => console.log(...a);
const version = readJson(path.join(KIT, 'package.json'), {}).version;

const catalog = () => readJson(path.join(KIT, 'catalog', 'catalog.json'), {items: []});
const exampleOf = (kind) => path.join(KIT, 'catalog', ...kind.split('/'), 'shot.json');

function printResult(r) {
  if (r.error) {
    log(`\n  could not finish: ${r.error}`);
    process.exitCode = 1;
    return;
  }
  const c = r.check;
  log(`  check: ${c.ok ? 'PASS' : 'FAIL'}  ${c.errors.length} error, ${c.advice.length} advice`);
  for (const e of c.errors) log(`    ERROR  ${e.msg}`);
  for (const a of c.advice) log(`    advice ${a.msg}`);
  for (const i of c.info) log(`    ${i}`);
  log(`  out: ${r.out}`);
  if (r.mp4) log(`  video: ${r.mp4}`);
  log(`  look at: ${path.join(r.out, 'sheet.jpg')} and ${path.join(r.out, 'report.md')}`);
  if (!c.ok) process.exitCode = 1;
}

// --9x16: the same shot as a vertical video (1080x1920). Cameras refit by themselves; the shot file is not changed.
function vertical(shot, into) {
  if (!flag('9x16')) return shot;
  if (shot.spec.plate) {
    log('  note: --9x16 does not apply to camera-match shots (they match the size of your video).');
    return shot;
  }
  const [w, h] = shot.spec.render?.size || [1920, 1080];
  const H = Math.max(w, h), W = Math.round(H * 9 / 16 / 2) * 2;   // a real 9:16 canvas, whatever the source shape
  // "vertical": {"fill": 1.3} in a shot makes its cameras frame the subject closer in the tall frame
  const k = Number(shot.spec.vertical?.fill) || 1;
  const steps = (shot.spec.steps || []).map((st) => (k !== 1 && /^camera\//.test(st.use || '') ? {...st, ...(st.fill ? {fill: +(st.fill * k).toFixed(3)} : {}), ...(st.start_fill ? {start_fill: +(st.start_fill * k).toFixed(3)} : {})} : st));
  const spec = {...shot.spec, steps, name: `${shot.name}-9x16`, render: {...(shot.spec.render || {}), size: [W, H]}};
  const out = path.resolve(into || opt('out') || path.join(shot.dir, 'out-9x16'));
  fs.mkdirSync(out, {recursive: true});
  const file = path.join(out, 'shot-9x16.json');
  writeJson(file, spec);
  return {file, dir: shot.dir, spec, name: spec.name, srcDir: shot.dir, out};
}

function renderOpts() {
  return {
    out: opt('out'), draft: flag('draft'), still: flag('still') ? (opt('still') ?? true) : null,
    frames: opt('frames'), every: numOpt('every', {min: 1}),
    samples: numOpt('samples', {min: 1}), scale: numOpt('scale', {min: 0.05}),
    blend: flag('blend'), fresh: flag('fresh'),
    engine: opt('engine'), device: opt('device'), layer: flag('layer'), log,
  };
}

// rewrite relative paths into the kit's sample assets/docs recursively when copying a catalog example into a new folder
function fixKitPaths(v) {
  if (typeof v === 'string') {
    if (v.startsWith('../../../assets/')) return path.join(KIT, v.replace('../../../', ''));
    if (v.startsWith('../../../docs/')) {
      const p = path.join(KIT, v.replace('../../../', ''));
      if (fs.existsSync(p)) return p;
    }
    return v;
  }
  if (Array.isArray(v)) return v.map(fixKitPaths);
  if (v && typeof v === 'object') {
    const out = {};
    for (const [k, val] of Object.entries(v)) out[k] = fixKitPaths(val);
    return out;
  }
  return v;
}

async function main() {
  switch (cmd) {
    case 'version': {
      log(`connect-ai-blender ${version}`);
      break;
    }
    case 'doctor': {
      log(`${KIT_NAME} ${version}`);
      const b = findBlender();
      log(b ? `  Blender: ${b.label} at ${b.path}${b.version[0] < 5 ? `  (works from 4.2; tested on ${TESTED_BLENDER})` : ''}` : '  Blender: NOT FOUND. Install it from https://www.blender.org/download/ or set BLENDER=/path/to/blender');
      const f = findFfmpeg();
      log(f ? `  ffmpeg: ${f.path}` : '  ffmpeg: not found (frames still render as PNG; mp4 and camera match need it). Set FFMPEG=/path/to/ffmpeg');
      log(`  node: ${process.version}`);
      log(`  catalog: ${catalog().items.length} recipes`);
      log(`  asset folders: ${libraryPaths().join(', ') || 'none'}`);
      log(`  one render at a time: lock file ${lockPath()}${fs.existsSync(lockPath()) ? ' (held now: ' + fs.readFileSync(lockPath(), 'utf8').trim() + ')' : ''}`);
      log(`  person matte for camera match: ${process.platform === 'darwin' ? 'Apple Vision (built in)' : 'bring your own matte folder (--matte)'}`);
      if (b && flag('gpu')) {
        const tmpOut = fs.mkdtempSync(path.join(os.tmpdir(), 'cab-doctor-'));
        try {
          const r = await withLock(() => runBlender(['render', exampleOf('object/shader-ball'), '--out', tmpOut, '--still', '1', '--scale', '0.25', '--samples', '8']));
          const facts = readJson(path.join(tmpOut, 'facts.json'), {});
          log(r.error ? `  test render: FAILED: ${r.error}` : `  test render: ok on ${facts.device} (${facts.render_total_s} s)`);
          if (r.error) process.exitCode = 1;
        } finally {
          fs.rmSync(tmpOut, {recursive: true, force: true});
        }
      }
      if (!b) process.exitCode = 1;
      break;
    }
    case 'catalog': {
      const items = catalog().items;
      const kind = pos[1];
      if (kind && items.find((i) => i.kind === kind)) {
        const it = items.find((i) => i.kind === kind);
        log(`${it.kind}\n  ${it.about}\n  built on: ${it.wraps}\n  fields:`);
        for (const [k, v] of Object.entries(it.params)) log(`    ${k.padEnd(14)} ${JSON.stringify(v.default).padEnd(22)} ${v.about}`);
        const ex = readJson(exampleOf(kind));
        if (ex) log(`  example (${path.relative(process.cwd(), exampleOf(kind))}):\n    say: "${ex.prompt}"\n` + ex.steps.map((s) => '    ' + JSON.stringify(s)).join('\n'));
        break;
      }
      if (flag('json')) { log(JSON.stringify(items, null, 1)); break; }
      const fam = [...new Set(items.map((i) => i.family))];
      for (const f of fam) {
        if (kind && f !== kind) continue;
        log(`\n${f}`);
        for (const it of items.filter((i) => i.family === f)) log(`  ${it.kind.padEnd(26)} ${it.about}`);
      }
      log(`\n${items.length} recipes. "catalog <kind>" shows the fields and an example shot. Every example is in catalog/<kind>/shot.json.`);
      const more = readJson(path.join(KIT, 'catalog', 'more.json'), []);
      if (more.length && !kind) {
        log('\nnot in this kit (and why):');
        for (const m of more) log(`  ${m.kind.padEnd(32)} ${m.status}: ${m.reasons[0]}`);
      }
      break;
    }
    case 'validate': {
      const shot = resolveShot(pos[1]);
      const res = validateShot(shot);
      if (flag('json')) {
        log(JSON.stringify({name: shot.name, file: shot.file, ...res}, null, 1));
      } else {
        log(`${shot.name}: ${res.ok ? 'VALID' : 'INVALID'}  ${res.errors.length} error, ${res.advice.length} advice`);
        for (const e of res.errors) log(`  ERROR  ${e.msg}`);
        for (const a of res.advice) log(`  advice ${a.msg}`);
        for (const i of res.info) log(`  ${i}`);
      }
      if (!res.ok) process.exitCode = 1;
      break;
    }
    case 'new': {
      const name = pos[1];
      if (!name) throw new Error('Give the new shot a name: new my-logo [--from text/extruded]');
      const dir = path.resolve(name);
      if (fs.existsSync(path.join(dir, 'shot.json')) && !flag('force')) throw new Error(`${name}/shot.json is already there. Use another name or --force.`);
      const from = opt('from', 'stage/gloss-floor');
      const srcFile = exampleOf(from);
      const rawEx = readJson(srcFile);
      if (!rawEx) throw new Error(`"${from}" is not a recipe. Run "catalog" to see them.`);
      const ex = fixKitPaths(rawEx);
      ex.name = path.basename(dir);
      writeJson(path.join(dir, 'shot.json'), ex);
      // copy sibling scripts/files (e.g. scene.py for scene/script)
      const srcDir = path.dirname(srcFile);
      const copied = [];
      for (const f of fs.readdirSync(srcDir)) {
        if (f === 'shot.json' || f === 'meta.json' || f.startsWith('.')) continue;
        const sp = path.join(srcDir, f);
        if (fs.statSync(sp).isFile()) { fs.copyFileSync(sp, path.join(dir, f)); copied.push(f); }
      }
      log(`  made ${path.join(name, 'shot.json')}${copied.length ? ` (+ ${copied.join(', ')})` : ''} (copied from the ${from} example)\n  next: ${KIT_NAME} render ${name} --draft`);
      break;
    }
    case 'render': {
      const shot = vertical(resolveShot(pos[1]));
      if (shot.spec.plate?.video || opt('video')) {
        log(`${shot.name}: camera match into ${shot.spec.plate?.video || opt('video')}${flag('draft') ? ' (draft: half size)' : ''}`);
        const abs = (p) => (p ? path.resolve(p) : null); // paths typed on the command line are relative to where you stand, not to the shot
        printResult(await plateShot(shot, {...renderOpts(), video: abs(opt('video')), start: opt('start'), seconds: opt('seconds'), matte: abs(opt('matte')), face: opt('face')}));
      } else {
        log(`${shot.name}: ${shot.spec.steps?.length || 0} steps${flag('draft') ? ' (draft: half size, 16 samples)' : ''}`);
        printResult(await renderShot(shot, {...renderOpts(), ...(shot.srcDir ? {dir: shot.srcDir, out: shot.out} : {})}));
      }
      break;
    }
    case 'export': {
      // the scene as a .glb (for a web page, three.js, AR) and/or a .blend to open in Blender
      const shot = resolveShot(pos[1]);
      const out = path.resolve(opt('out') || path.join(shot.dir, 'out'));
      fs.mkdirSync(out, {recursive: true});
      const r = await withLock(() => runBlender(['export', shot.file, '--out', out, ...(flag('blend') ? ['--blend'] : []), ...(flag('no-glb') ? ['--no-glb'] : [])], {logFile: path.join(out, 'export.log')}));
      if (r.error) throw new Error(r.error);
      for (const f of r.done.files || []) log(`  wrote ${f}`);
      for (const n of r.done.notes || []) log(`  note: ${n}`);
      break;
    }
    case 'gallery': {
      // one small still of every catalog example, side by side: a quick way to see that everything renders on this computer
      needBlender();
      const dir = path.resolve(pos[1] || 'cab-gallery');
      const items = catalog().items.filter((i) => i.family !== 'plate' && (!opt('only') || i.kind.startsWith(opt('only'))));
      fs.mkdirSync(path.join(dir, 'stills'), {recursive: true});
      let n = 0, failed = [];
      for (const it of items) {
        const o = path.join(dir, it.kind.replace('/', '-'));
        const r = await renderShot(resolveShot(exampleOf(it.kind)), {out: o, still: true, scale: numOpt('scale', {min: 0.05, def: 0.25}), samples: numOpt('samples', {min: 1, def: 16}), noVideo: true, log: () => {}});
        const f = r.error ? null : fs.readdirSync(path.join(o, 'frames')).find((x) => x.endsWith('.png'));
        if (!f) { failed.push(`${it.kind}: ${r.error || 'no frame'}`); log(`  FAILED ${it.kind}`); continue; }
        fs.copyFileSync(path.join(o, 'frames', f), path.join(dir, 'stills', `s_${String(++n).padStart(4, '0')}.png`));
        log(`  ${String(n).padStart(2)}/${items.length} ${it.kind}`);
      }
      const r = await runBlender(['sheet', '--dir', path.join(dir, 'stills'), '--out', path.join(dir, 'gallery_sheet.jpg'), '--n', String(n), '--cols', '6']);
      log(r.error ? `  sheet failed: ${r.error}` : `  ${n} stills in ${path.join(dir, 'gallery_sheet.jpg')} (in catalog order)`);
      for (const f of failed) log(`  ${f}`);
      if (failed.length) process.exitCode = 1;
      break;
    }
    case 'check': {
      const shot = resolveShot(pos[1]);
      const out = path.resolve(opt('out') || path.join(shot.dir, 'out'));
      const {facts, plate} = loadFacts(out);
      const res = check(facts, {plate, budget: shot.spec.render?.budget});
      fs.writeFileSync(path.join(out, 'report.md'), report(shot.name, res, facts));
      printResult({check: res, out});
      break;
    }
    case 'assets': {
      const kinds = ['model', 'hdri', 'material'];
      const kind = kinds.includes(pos[1]) ? pos[1] : null;
      const words = pos.slice(kind ? 2 : 1);
      const r = searchAssets({kind, words, any: flag('any'), libraries: opt('library') ? [opt('library')] : [], limit: numOpt('limit', {min: 1, def: 20})});
      log(`  looked in: ${r.libraries.join(', ')}`);
      for (const a of r.items) log(`  ${a.kind.padEnd(8)} ${a.license.padEnd(10)} ${a.name}\n           ${a.path}`);
      log(`  ${r.count} match${r.count === 1 ? '' : 'es'}${r.count > r.items.length ? ` (showing ${r.items.length}; --limit 50 for more)` : ''}${r.hidden ? `. ${r.hidden} more need a credit line or have no licence written; --any shows them` : ''}`);
      log('  use: {"use": "asset/model", "file": "<path>", "license": "CC0"} · {"use": "light/hdri", "file": "<path>"} · {"use": "material/pbr-textures", "folder": "<path>", "to": "<id>"}');
      break;
    }
    case 'live': {
      // For an agent connected to an open Blender through MCP for Blender: the same shot, built into the open scene.
      // It adds objects, lights and a camera. It does not render, delete, or change render and colour settings; sky and HDRI recipes do replace the world.
      const shot = resolveShot(pos[1]);
      const code = [
        'import sys, json',
        `sys.path.insert(0, ${JSON.stringify(path.join(KIT, 'blender'))})`,
        'import cab',
        `spec = json.load(open(${JSON.stringify(shot.file)}, encoding="utf-8"))`,
        `spec["_dir"] = ${JSON.stringify(shot.dir)}`,
        `ctx = cab.build(spec, live=${flag('reset') ? 'False' : 'True'})`,
        'print("built", ctx.facts["recipes"], "notes:", ctx.notes)',
      ].join('\n');
      log(code);
      break;
    }
    case 'examples': {
      const ko = lang() === 'ko' || flag('ko');
      log(banner());
      log(`${listExamples().length} examples. Each is a sentence that became a finished video, with the base it started from.\n`);
      log(formatExamples(listExamples(), ko));
      log(`\n  see one: example <name>   copy it: example <name> --copy <folder>   film it: example <name> --video out.mp4 [--9x16] [--draft]`);
      break;
    }
    case 'example': {
      const ex = findExample(pos[1]);
      if (!ex) throw new Error(`No example "${pos[1] || ''}". Run "examples" to see them: ${listExamples().map((e) => e.name).join(', ')}`);
      if (opt('copy')) {
        const d = copyExample(ex, opt('copy'));
        log(`  copied ${ex.folder} to ${d}\n  next: ${KIT_NAME} render ${path.relative(process.cwd(), d) || '.'} --draft`);
        for (const n of ex.needs) log(`  needs: ${n.file} (${n.license}) from ${n.from}: put it at ${path.join(d, n.file)}`);
        break;
      }
      if (opt('video') || flag('video')) {
        if (ex.needs.length) throw new Error(`${ex.name} needs ${ex.needs.map((n) => `${n.file} (${n.license}, ${n.from})`).join(', ')}. Copy the example (--copy <folder>), put the file there, then render the copy.`);
        const out = path.resolve(opt('video', `${ex.name}${flag('9x16') ? '-9x16' : ''}.mp4`));
        const work = path.join(path.dirname(out), `.${path.basename(out, '.mp4')}-frames`);
        const shot = vertical(resolveShot(ex.dir), work);
        const r = await renderShot(shot, {...renderOpts(), out: work, ...(shot.srcDir ? {dir: shot.srcDir} : {})});
        if (r.mp4) { fs.copyFileSync(r.mp4, out); r.mp4 = out; }
        printResult(r);
        break;
      }
      log(`${ex.folder}  ${ex.title}${ex.titleKo ? '  ·  ' + ex.titleKo : ''}`);
      log(`  say:  ${ex.prompt}`);
      if (ex.promptKo) log(`  말:   ${ex.promptKo}`);
      if (ex.base) log(`  base: ${ex.base.what}\n        ${ex.base.license}${ex.base.url ? ' · ' + ex.base.url : ''}`);
      log(`  ${ex.size[0]}x${ex.size[1]}, ${ex.seconds} s · files: ${fs.readdirSync(ex.dir).filter((f) => !f.startsWith('.')).join(', ')}`);
      for (const n of ex.needs) log(`  needs: ${n.file} (${n.license}) from ${n.from}`);
      log(`  film it: example ${ex.name} --video ${ex.name}.mp4  (add --9x16 for a vertical one, --draft for a quick look)`);
      break;
    }
    case 'library': {
      const lib = loadLibrary();
      const ko = lang() === 'ko' || flag('ko');
      const lane = opt('lane');
      const items = lib.filter((c) => (!lane || c.use === lane) && (!opt('category') || (c.category + ' ' + c.categoryTitle).toLowerCase().includes(opt('category').toLowerCase())));
      if (flag('json')) { log(JSON.stringify(items, null, 1)); break; }
      const cats = [...new Set(items.map((c) => c.categoryTitle))];
      for (const cat of cats) {
        const rows = items.filter((c) => c.categoryTitle === cat);
        log(`\n${ko ? rows[0].categoryKo || cat : cat} (${rows.length})`);
        for (const c of rows) log(`  ${c.id.padEnd(4)} ${c.use.padEnd(8)} ${(c.license || '').padEnd(12)} ${c.title}${c.stars ? ` · ${c.stars} stars` : ''}\n       ${ko ? c.whatKo || c.what : c.what}`);
      }
      const rej = readJson(path.join(KIT, 'catalog', 'rejected.json'), []);
      log(`\n${items.length} works (${['adapt', 'install', 'assets', 'inspired'].map((l) => `${items.filter((c) => c.use === l).length} ${l}`).join(', ')}), licences read from the licence text on ${lib[0]?.verified || ''}. ${rej.length} more were checked and left out: catalog/rejected.json.`);
      log('  adapt = permissive code you may change, with credit · install = GPL add-on you install in Blender yourself (its code is never copied) · assets = CC0 files · inspired = an idea or prompt, we write our own');
      break;
    }
    case 'find': {
      const sentence = pos.slice(1).join(' ');
      if (!sentence) throw new Error('find "<one sentence>", for example: find "a rainy night shop with a gold sign"');
      const r = await find(sentence, {offline: flag('offline'), limit: numOpt('limit', {min: 1, def: 6}), onNote: () => {}});
      if (flag('json')) log(JSON.stringify(r, null, 1)); else log(formatFind(r));
      break;
    }
    case 'fetch': {
      const r = await fetchRepo(pos[1], opt('to'), {withAssets: flag('with-assets')});
      log(`  ${r.repo} @ ${r.sha.slice(0, 12)}, ${r.license}: ${r.copied} files copied to ${r.to}, ${r.left} left out (see SOURCES.md). Nothing was run.`);
      break;
    }
    case 'install':
    case 'install-skill': {
      log(banner());
      installSkill({agent: opt('agent', 'all'), dir: opt('dir'), project: flag('project'), dryRun: flag('dry-run')});
      const b = findBlender();
      const f = findFfmpeg();
      log(`  ready: ${b ? b.label : 'Blender NOT FOUND (install from https://www.blender.org/download/)'} · ffmpeg ${f ? 'ok' : 'not found (optional for PNG, needed for mp4)'}`);
      log(`  then open a new chat and ask your agent: "make a 3D logo intro for my channel in Blender"`);
      break;
    }
    case 'uninstall':
    case 'remove-skill':
      removeSkill({agent: opt('agent', 'all'), dir: opt('dir'), project: flag('project'), dryRun: flag('dry-run')});
      break;
    case 'demo': {
      needBlender();
      const dir = path.resolve(opt('dir', 'cab-demo'));
      const ex = readJson(path.join(KIT, 'shots', 'logo-hero', 'shot.json'));
      ex.name = 'logo-hero';
      writeJson(path.join(dir, 'shot.json'), ex);
      log(banner());
      log(`demo: the CONNECT AI LAB logo shot, as a quick draft, in ${dir}`);
      printResult(await renderShot(resolveShot(dir), {...renderOpts(), draft: !flag('final')}));
      log(`  change a word or a colour in ${path.join(dir, 'shot.json')} and run: ${KIT_NAME} render ${path.relative(process.cwd(), dir) || '.'} --draft`);
      break;
    }
    default:
      log(banner());
      log(`${KIT_NAME} ${version}  ·  Open source by CONNECT AI LAB
The AI Blender Agent: one sentence becomes a finished Blender video (16:9 and 9:16, H.264 BT.709), starting from the
best base it can find (our examples, a licence-checked community library, or a fresh GitHub find), always with credit.

  doctor [--gpu]                 is Blender found, is ffmpeg found, does a test frame render
  demo                           render the built-in logo shot as a draft
  catalog [family | kind]        every recipe; with a kind: its fields and an example shot
  new <name> [--from <kind>]     start a shot from a catalog example
  validate <shot> [--json]       check shot.json instantly (no Blender needed): recipes, fields, colours, files, ids
  render <shot> [--draft]        build and render; then the self-check, a contact sheet and an mp4
         --still [frame]         one frame only          --frames 1-24,48   only these frames
         --samples N --scale 0.5 quality overrides       --blend            also save scene.blend
         --video clip.mp4        camera match: render into your own video, behind you (--start, --seconds, --matte, --face)
         --9x16                  the same shot as a vertical 1080x1920 video (cameras refit)
         --layer                 also write a transparent ProRes 4444 .mov for an editor
  check <shot>                   run the self-check again on what is on disk
  export <shot> [--blend]        the scene as out/<name>.glb (web, three.js, AR), and a .blend with --blend
  gallery [dir]                  a small still of every catalog example on one sheet
  assets [model|hdri|material] [words]   search the 3D files you already have (CC0 / your own by default)
  live <shot>                    print the Python to build this shot inside an open Blender (for MCP for Blender)
  examples                       our working examples: each one a sentence, its base and its credit
  example <name> [--video out.mp4] [--9x16] [--draft] [--copy <folder>]   see, film or copy one
  library [--lane adapt|install|assets|inspired] [--category words]   community Blender works, licence-checked
  find "<one sentence>" [--offline]   rank our examples, the library and fresh GitHub finds for that sentence
  fetch <owner/repo> --to <folder>    copy licence-cleared code only, with the licence text and SOURCES.md (nothing is run)
  install [--agent claude|codex|cursor|antigravity|gemini]   install runtime + teach your coding agent this kit
  remove-skill [--agent ...]     remove the installed skill from your agent

A shot is one JSON file: {"render": {...}, "steps": [{"use": "text/extruded", "text": "HELLO"}, {"use": "light/rim-gold"}, {"use": "camera/dolly-in"}]}
YouTube: https://www.youtube.com/@CONNECT-AI-LAB  ·  Courses: https://www.aicitybuilders.com`);
  }
}

main().catch((e) => {
  console.error(`\n  ${e.message}`);
  process.exit(1);
});
