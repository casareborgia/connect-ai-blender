#!/usr/bin/env node
// connect-ai-blender: say it, and Blender builds and renders it.
// Blender is called as a program (blender -b). Nothing is installed, downloaded or changed in your open Blender.
import fs from 'node:fs';
import path from 'node:path';
import {KIT, KIT_NAME, findBlender, needBlender, runBlender, withLock, lockPath, TESTED_BLENDER} from '../lib/blender.mjs';
import {findFfmpeg} from '../lib/ffmpeg.mjs';
import {resolveShot, renderShot, plateShot, readJson, writeJson} from '../lib/pipeline.mjs';
import {check, report, loadFacts} from '../lib/check.mjs';
import {searchAssets, libraryPaths} from '../lib/assets.mjs';
import {installSkill, removeSkill} from '../lib/install.mjs';
import {banner} from '../lib/banner.mjs';

const argv = process.argv.slice(2);
const VAL = ['out', 'frames', 'still', 'samples', 'scale', 'every', 'video', 'start', 'seconds', 'matte', 'face', 'from', 'agent', 'dir', 'library', 'engine', 'device', 'limit', 'only'];
const flag = (n) => argv.includes('--' + n);
const opt = (n, d = null) => {
  const i = argv.indexOf('--' + n);
  return i >= 0 && argv[i + 1] && !argv[i + 1].startsWith('--') ? argv[i + 1] : d;
};
const pos = argv.filter((a, i) => !a.startsWith('--') && !(i > 0 && argv[i - 1].startsWith('--') && VAL.includes(argv[i - 1].slice(2))));
const cmd = pos[0] || 'help';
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

function renderOpts() {
  return {out: opt('out'), draft: flag('draft'), still: flag('still') ? (opt('still') ?? true) : null, frames: opt('frames'), every: opt('every') ? Number(opt('every')) : null,
    samples: opt('samples') ? Number(opt('samples')) : null, scale: opt('scale') ? Number(opt('scale')) : null, blend: flag('blend'), fresh: flag('fresh'),
    engine: opt('engine'), device: opt('device'), layer: flag('layer'), log};
}

async function main() {
  switch (cmd) {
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
        const r = await runBlender(['render', exampleOf('object/shader-ball'), '--out', path.join(KIT, 'out-doctor'), '--still', '1', '--scale', '0.25', '--samples', '8']);
        const facts = readJson(path.join(KIT, 'out-doctor', 'facts.json'), {});
        log(r.error ? `  test render: FAILED: ${r.error}` : `  test render: ok on ${facts.device} (${facts.render_total_s} s)`);
        fs.rmSync(path.join(KIT, 'out-doctor'), {recursive: true, force: true});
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
    case 'new': {
      const name = pos[1];
      if (!name) throw new Error('Give the new shot a name: new my-logo [--from text/extruded]');
      const dir = path.resolve(name);
      if (fs.existsSync(path.join(dir, 'shot.json')) && !flag('force')) throw new Error(`${name}/shot.json is already there. Use another name or --force.`);
      const from = opt('from', 'stage/gloss-floor');
      const ex = readJson(exampleOf(from));
      if (!ex) throw new Error(`"${from}" is not a recipe. Run "catalog" to see them.`);
      ex.name = path.basename(dir);
      // examples point at the kit's sample files with a relative path: make those absolute for a shot that lives elsewhere
      const fix = (v) => (typeof v === 'string' && v.startsWith('../../../assets/') ? path.join(KIT, v.replace('../../../', '')) : v);
      for (const s of ex.steps) for (const k of Object.keys(s)) s[k] = fix(s[k]);
      writeJson(path.join(dir, 'shot.json'), ex);
      log(`  made ${path.join(name, 'shot.json')} (copied from the ${from} example)\n  next: ${KIT_NAME} render ${name} --draft`);
      break;
    }
    case 'render': {
      const shot = resolveShot(pos[1]);
      if (shot.spec.plate?.video || opt('video')) {
        log(`${shot.name}: camera match into ${shot.spec.plate?.video || opt('video')}${flag('draft') ? ' (draft: half size)' : ''}`);
        const abs = (p) => (p ? path.resolve(p) : null); // paths typed on the command line are relative to where you stand, not to the shot
        printResult(await plateShot(shot, {...renderOpts(), video: abs(opt('video')), start: opt('start'), seconds: opt('seconds'), matte: abs(opt('matte')), face: opt('face')}));
      } else {
        log(`${shot.name}: ${shot.spec.steps?.length || 0} steps${flag('draft') ? ' (draft: half size, 16 samples)' : ''}`);
        printResult(await renderShot(shot, renderOpts()));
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
        const r = await renderShot(resolveShot(exampleOf(it.kind)), {out: o, still: true, scale: Number(opt('scale', 0.25)), samples: Number(opt('samples', 16)), noVideo: true, log: () => {}});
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
      const r = searchAssets({kind, words, any: flag('any'), libraries: opt('library') ? [opt('library')] : [], limit: Number(opt('limit', 20))});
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
        'import importlib, cab',
        `spec = json.load(open(${JSON.stringify(shot.file)}, encoding="utf-8"))`,
        `spec["_dir"] = ${JSON.stringify(shot.dir)}`,
        `ctx = cab.build(spec, live=${flag('reset') ? 'False' : 'True'})`,
        'print("built", ctx.facts["recipes"], "notes:", ctx.notes)',
      ].join('\n');
      log(code);
      break;
    }
    case 'install-skill':
      log(banner());
      installSkill({agent: opt('agent', 'all'), dir: opt('dir'), project: flag('project'), dryRun: flag('dry-run')});
      log(`  then ask your agent: "make a 3D logo intro for my channel in Blender"`);
      break;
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
    case 'version':
      log(version);
      break;
    default:
      log(banner());
      log(`${KIT_NAME} ${version}  ·  Open source by CONNECT AI LAB
Say it, and Blender builds and renders it: lights, camera moves, materials, geometry nodes, 3D text, physics, your own video.

  doctor [--gpu]                 is Blender found, is ffmpeg found, does a test frame render
  demo                           render the built-in logo shot as a draft
  catalog [family | kind]        every recipe; with a kind: its fields and an example shot
  new <name> [--from <kind>]     start a shot from a catalog example
  render <shot> [--draft]        build and render; then the self-check, a contact sheet and an mp4
         --still [frame]         one frame only          --frames 1-24,48   only these frames
         --samples N --scale 0.5 quality overrides       --blend            also save scene.blend
         --video clip.mp4        camera match: render into your own video, behind you (--start, --seconds, --matte, --face)
         --layer                 also write a transparent ProRes 4444 .mov for an editor
  check <shot>                   run the self-check again on what is on disk
  export <shot> [--blend]        the scene as out/<name>.glb (web, three.js, AR), and a .blend with --blend
  gallery [dir]                  a small still of every catalog example on one sheet
  assets [model|hdri|material] [words]   search the 3D files you already have (CC0 / your own by default)
  live <shot>                    print the Python to build this shot inside an open Blender (for MCP for Blender)
  install-skill [--agent claude|codex|antigravity]   teach your coding agent this kit

A shot is one JSON file: {"render": {...}, "steps": [{"use": "text/extruded", "text": "HELLO"}, {"use": "light/rim-gold"}, {"use": "camera/dolly-in"}]}
YouTube: https://www.youtube.com/@CONNECT-AI-LAB  ·  Courses: https://www.aicitybuilders.com`);
  }
}

main().catch((e) => {
  console.error(`\n  ${e.message}`);
  process.exit(1);
});
