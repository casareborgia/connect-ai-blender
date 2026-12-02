// Tests. `node tests/run.mjs` needs no Blender. `node tests/run.mjs --blender` also builds and renders tiny frames with your Blender.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {spawnSync} from 'node:child_process';
import zlib from 'node:zlib';
import {KIT, withLock, lockPath, findBlender} from '../lib/blender.mjs';
import {check, LIMITS} from '../lib/check.mjs';
import {searchAssets, loadLibrary} from '../lib/assets.mjs';
import {installSkill, removeSkill, runtimeRoot} from '../lib/install.mjs';
import {validateShot as checkShotSpec} from '../lib/validate.mjs';
import {resolveShot} from '../lib/pipeline.mjs';
import {listExamples, findExample, copyExample} from '../lib/examples.mjs';
import {loadLibrary as loadCommunity, spdxFromText, licenceVerdict, rankLibrary, words} from '../lib/scout.mjs';
import {probeVideo} from '../lib/pipeline.mjs';
import {findFfmpeg, BT709_OUT} from '../lib/ffmpeg.mjs';

let pass = 0, fail = 0;
const t = async (name, fn) => {
  try {
    await fn();
    pass++;
    console.log(`  ok    ${name}`);
  } catch (e) {
    fail++;
    console.log(`  FAIL  ${name}\n        ${e.message}`);
  }
};
const eq = (a, b, m = '') => {
  if (JSON.stringify(a) !== JSON.stringify(b)) throw new Error(`${m} expected ${JSON.stringify(b)}, got ${JSON.stringify(a)}`);
};
const ok = (v, m) => {
  if (!v) throw new Error(m);
};
const read = (p) => JSON.parse(fs.readFileSync(p, 'utf8'));
const cli = (args, env = {}) => spawnSync(process.execPath, [path.join(KIT, 'bin', 'cli.mjs'), ...args], {encoding: 'utf8', env: {...process.env, ...env}});
const tmp = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), 'cab-test-')));

const cat = read(path.join(KIT, 'catalog', 'catalog.json'));
const kinds = new Map(cat.items.map((i) => [i.kind, i]));
const COMMON = new Set(['use', 'id', 'material', 'why']);

function validateShot(file) {
  const s = read(file);
  ok(Array.isArray(s.steps) && s.steps.length, `${file}: no steps`);
  for (const [n, st] of s.steps.entries()) {
    const it = kinds.get(st.use);
    ok(it, `${file}: step ${n + 1} uses unknown recipe ${st.use}`);
    for (const k of Object.keys(st)) ok(COMMON.has(k) || k in it.params, `${file}: step ${n + 1} (${st.use}) has unknown field "${k}"`);
    const m = st.material;
    if (m) {
      const mk = typeof m === 'string' ? m : m.use;
      ok(kinds.has(mk) && mk.startsWith('material/'), `${file}: step ${n + 1} material ${mk} unknown`);
      if (typeof m === 'object') for (const k of Object.keys(m)) ok(k === 'use' || k in kinds.get(mk).params, `${file}: material field "${k}" unknown`);
    }
  }
  return s;
}

const frames = (n, f = {}) => Array.from({length: n}, (_, i) => ({file: `f_${String(i + 1).padStart(5, '0')}.png`, mean: 0.2, std: 0.1, max: 0.9, clipped: 0.01, dark: 0.3, coverage: 1, has_alpha: false, nan: false, ...f}));
const base = (over = {}) => ({size: [1920, 1080], fps: 24, frames: [1, 10], engine: 'CYCLES', samples: 96, device: 'METAL: test GPU', transparent: false, recipes: [], notes: [],
  frame_stats: frames(10), render_times: frames(10).map((_, i) => ({frame: i + 1, s: 2})), render_total_s: 20,
  screen: [{frame: 1, subjects: {logo: {box: [400, 300, 1500, 800], behind: false}}, brand: {logo: {box: [400, 300, 1500, 800], behind: false}}}], ...over});
const codes = (r) => [...r.errors, ...r.advice].map((e) => e.code);

console.log('catalog');
await t('60 recipes, every one described', () => {
  eq(cat.items.length, 60);
  for (const i of cat.items) ok(i.about.length > 20 && i.wraps && i.params, `${i.kind} is missing its description`);
});
await t('every recipe has an example shot that uses only real recipes and fields', () => {
  for (const i of cat.items) {
    const f = path.join(KIT, 'catalog', ...i.kind.split('/'), 'shot.json');
    ok(fs.existsSync(f), `${i.kind} has no example shot`);
    const s = validateShot(f);
    ok(s.steps.some((st) => st.use === i.kind || st.material === i.kind || st.material?.use === i.kind), `${f} does not use ${i.kind}`);
    ok(typeof s.prompt === 'string' && s.prompt.length > 15, `${f} has no "say it" line`);
  }
});
await t('the three finished shots are valid', () => {
  for (const d of ['logo-hero', 'gold-product', 'in-my-video']) validateShot(path.join(KIT, 'shots', d, 'shot.json'));
});
await t('every recipe has a meta.json in the shared format, with a license from the allow-list', () => {
  const allow = /^(MIT|Apache-2\.0|ISC|BSD-[23]-Clause|Zlib|0BSD|CC0|yours)$/;
  for (const i of cat.items) {
    const m = read(path.join(KIT, 'catalog', ...i.kind.split('/'), 'meta.json'));
    for (const k of ['kind', 'title', 'description', 'source', 'license', 'use', 'props', 'example', 'family', 'dur', 'status']) ok(m[k] !== undefined, `${i.kind}/meta.json has no "${k}"`);
    ok(allow.test(m.license) && m.status === 'ok' && m.kind === i.kind, `${i.kind}/meta.json license or status`);
    eq(Object.keys(m.props).sort(), Object.keys(i.params).sort(), `${i.kind} meta props`);
  }
  for (const m of read(path.join(KIT, 'catalog', 'more.json'))) ok(['unsupported', 'needs-download'].includes(m.status) && m.reasons?.[0]?.length > 20, `${m.kind} needs a reason`);
});
await t('twelve families', () => {
  eq([...new Set(cat.items.map((i) => i.family))].sort(), ['asset', 'camera', 'geo', 'light', 'look', 'material', 'object', 'physics', 'plate', 'scene', 'stage', 'text']);
});

console.log('agent: examples, library, find');
await t('four examples, each a sentence (EN and KO), a base with a licence, and valid steps', () => {
  const ex = listExamples();
  eq(ex.map((e) => e.name), ['logo-film', 'night-shop', 'gold-fractal', 'pocket-watch']);
  for (const e of ex) {
    ok(e.prompt.length > 40 && e.promptKo.length > 20, `${e.name}: say lines`);
    ok(e.base && e.base.what && e.base.license, `${e.name}: base and licence`);
    const s = read(path.join(e.dir, 'shot.json'));
    for (const st of s.steps) ok(kinds.has(st.use), `${e.name}: unknown recipe ${st.use}`);
    for (const st of s.steps.filter((x) => x.use === 'scene/script')) ok(fs.existsSync(path.join(e.dir, st.file || 'scene.py')), `${e.name}: ${st.file} missing`);
    eq(s.render.size, [1920, 1080], `${e.name} size`);
  }
  ok(findExample('night-shop') && findExample('02') && !findExample('nope'), 'findExample');
  eq(listExamples().find((e) => e.name === 'pocket-watch').needs.length > 0 || fs.existsSync(path.join(KIT, 'examples', '04-pocket-watch', 'models')), true, 'the watch model is reported as needed');
});
await t('example --copy copies the shot and its script, refuses to overwrite', () => {
  const d = path.join(tmp, 'my-shop');
  copyExample(findExample('night-shop'), d);
  ok(fs.existsSync(path.join(d, 'shot.json')) && fs.existsSync(path.join(d, 'scene.py')), 'copied');
  let threw = false;
  try { copyExample(findExample('night-shop'), d); } catch { threw = true; }
  ok(threw, 'overwrote an existing shot');
  ok(/night-shop/.test(cli(['examples']).stdout), 'examples command');
});
await t('the library: 122 works, every lane allowed for its licence, rejected list with reasons', () => {
  const lib = loadCommunity();
  eq(lib.length, 122);
  const ok1 = /^(MIT|Apache-2\.0|BSD-[23]-Clause|ISC|Zlib|Unlicense|CC0(-1\.0)?)$/;
  for (const c of lib) {
    ok(['adapt', 'install', 'assets', 'inspired'].includes(c.use), `${c.id}: lane ${c.use}`);
    if (c.use === 'adapt') ok(ok1.test(c.license), `${c.id}: ${c.license} in the adapt lane`);
    if (/GPL/.test(c.license || '')) ok(c.use === 'install', `${c.id}: GPL outside the install lane`);
    ok(c.title && c.what && (c.repo || c.post || c.url), `${c.id}: title, what, link`);
  }
  const rej = read(path.join(KIT, 'catalog', 'rejected.json'));
  eq(rej.length, 117);
  for (const r of rej) ok((r.reason || r.why || '').length > 5, `rejected ${r.title || r.repo}: no reason`);
});
await t('licence text: the GPL title wins over an AGPL mention, MIT / CC0 / NC are read, GPL is never adapted', () => {
  eq(spdxFromText('GNU GENERAL PUBLIC LICENSE Version 3 ' + 'terms '.repeat(120) + '13. Use with the GNU Affero General Public License'), 'GPL');
  eq(spdxFromText('Permission is hereby granted, free of charge, to any person obtaining a copy'), 'MIT');
  eq(spdxFromText('Creative Commons Legal Code CC0 1.0 Universal'), 'CC0-1.0');
  eq(spdxFromText('Attribution-NonCommercial 4.0'), 'NC');
  eq(spdxFromText(''), 'NONE');
  ok(!licenceVerdict('GPL').ok && licenceVerdict('MIT').ok, 'verdicts');
});
await t('find (offline): Korean words become Blender words; a rainy cafe sign ranks our night shop first', () => {
  ok(words('비 오는 밤 우리 카페 간판').includes('rain'), 'words');
  ok(words('내 영상에 금색 로고').includes('camera') && words('내 영상에 금색 로고').includes('match'), 'multi-word Korean phrase');
  const en = words('glass bottle physics lens focus');
  for (const w of ['glass', 'bottle', 'physics', 'lens', 'focus']) ok(en.includes(w), `stemmer mangled "${w}": ${JSON.stringify(en)}`);
  const r = cli(['find', '비 오는 밤 우리 카페 간판', '--offline']);
  ok(r.status === 0, r.stderr);
  ok(/start from: Rainy night shop diorama \(ours\)/.test(r.stdout), r.stdout.slice(0, 400));
  ok(rankLibrary('gold logo intro').length > 0, 'rankLibrary');
  ok(/122 works/.test(cli(['library']).stdout), 'library command');
});
await t('--9x16 makes a vertical copy of the shot next to the output, never inside the kit', () => {
  const d = path.join(tmp, 'vert');
  const r = cli(['render', path.join(KIT, 'examples', '01-logo-film'), '--9x16', '--out', d, '--still', '--scale', '0.1', '--samples', '1'], {BLENDER: '/nonexistent/blender', HOME: tmp, PATH: '/usr/bin:/bin'});
  ok(/Blender was not found/.test(r.stderr), 'this test must not start Blender: ' + r.stderr.slice(0, 200));
  const f = path.join(d, 'shot-9x16.json');
  ok(fs.existsSync(f), (r.stdout + r.stderr).slice(0, 300));
  eq(read(f).render.size, [1080, 1920]);
  ok(!fs.existsSync(path.join(KIT, 'examples', '01-logo-film', 'out-9x16')), 'wrote inside the kit');
});
await t('a shot can ask for a closer camera in 9:16 ("vertical": {"fill": 1.3})', () => {
  const d = path.join(tmp, 'vert2');
  cli(['render', path.join(KIT, 'examples', '02-night-shop'), '--9x16', '--out', d, '--still', '--scale', '0.1', '--samples', '1'], {BLENDER: '/nonexistent/blender', HOME: tmp, PATH: '/usr/bin:/bin'});
  const cam = read(path.join(d, 'shot-9x16.json')).steps.find((s) => s.use === 'camera/orbit');
  eq(cam.fill, +(0.86 * 1.3).toFixed(3));
});
const ff = findFfmpeg();
if (ff) await t('the mp4 check: BT.709 limited-range tags and the frame count are read from the file', () => {
  const f = path.join(tmp, 'c.mp4');
  const g = spawnSync(ff.path, ['-v', 'error', '-y', '-f', 'lavfi', '-i', 'testsrc2=s=320x180:r=30:d=1', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709', '-r', '30', ...BT709_OUT(30), f]);
  ok(g.status === 0, String(g.stderr));
  const v = probeVideo(f);
  ok(v && v.bt709 && v.frames === 30 && v.width === 320, JSON.stringify(v));
  const h = path.join(tmp, 'srgb.mp4');
  spawnSync(ff.path, ['-v', 'error', '-y', '-f', 'lavfi', '-i', 'testsrc2=s=320x180:r=30:d=1', '-pix_fmt', 'yuv420p', '-color_trc', 'iec61966-2-1', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_range', 'tv', h]);
  ok(probeVideo(h) && !probeVideo(h).bt709, 'an sRGB transfer tag must not pass');
});

console.log('self-check');
await t('a subject sunk into the floor is advice', () => {
  ok(codes(check(base({ground: {logo: -0.12}}))).includes('sunk') && !codes(check(base({ground: {logo: 0.0}}))).includes('sunk'), 'sunk');
});
await t('a clean render passes', () => {
  const r = check(base());
  ok(r.ok && r.errors.length === 0, JSON.stringify(r.errors));
});
await t('a black frame is an error and names the frame', () => {
  const f = base();
  f.frame_stats[4] = {...f.frame_stats[4], mean: 0.001, max: 0.004};
  const r = check(f);
  ok(!r.ok && r.errors[0].code === 'black-frame' && /Frame 5 /.test(r.errors[0].msg) && /--frames 5/.test(r.errors[0].msg), r.errors[0]?.msg);
});
await t('a slow start from black is a reveal (advice); an abrupt drop to black at the end is a failed GPU (error)', () => {
  const f = base();
  f.frame_stats = frames(10).map((s, i) => (i < 3 ? {...s, mean: 0, max: 0} : i === 3 ? {...s, mean: 0.03} : s));
  const r = check(f);
  ok(r.ok && codes(r).includes('black-edge'), JSON.stringify(codes(r)));
  const g = base();
  g.frame_stats = frames(10).map((s, i) => (i >= 7 ? {...s, mean: 0, max: 0} : s));
  const q = check(g);
  ok(!q.ok && /8-10/.test(q.errors[0].msg), JSON.stringify(q.errors));
});
await t('black frames in a row are reported as a range', () => {
  const f = base();
  for (const i of [5, 6, 7]) f.frame_stats[i] = {...f.frame_stats[i], mean: 0, max: 0};
  ok(/6-8/.test(check(f).errors[0].msg), check(f).errors[0].msg);
});
await t('an empty transparent frame is an error', () => {
  const f = base({transparent: true});
  f.frame_stats[2] = {...f.frame_stats[2], coverage: 0, has_alpha: true};
  eq(check(f).errors[0].code, 'empty-frame');
});
await t('one frame far darker than its neighbours is an error', () => {
  const f = base();
  f.frame_stats[6] = {...f.frame_stats[6], mean: 0.05, max: 0.5};
  ok(codes(check(f)).includes('flicker'), 'no flicker error');
});
await t('a picture that is dark everywhere is advice; a small lit subject on a black stage is fine', () => {
  const r = check(base({frame_stats: frames(10, {mean: 0.02, max: 0.7, dark: 0.3})}));
  ok(r.ok && codes(r).includes('dim'), JSON.stringify(codes(r)));
  ok(!codes(check(base({frame_stats: frames(10, {mean: 0.02, max: 0.9, dark: 0.9})}))).includes('dim'), 'a black stage was called dim');
});
await t('several subjects are judged together; falling things are judged on the last frame', () => {
  const four = {a: {box: [300, 400, 560, 660], behind: false}, b: {box: [700, 400, 960, 660], behind: false}, c: {box: [1100, 400, 1360, 660], behind: false}};
  ok(!codes(check(base({screen: [{frame: 1, subjects: four, brand: {}}]}))).includes('small'), 'a row of objects was called small');
  const fall = [{frame: 1, subjects: {pile: {box: [800, -900, 1100, -100], behind: false}}, brand: {}}, {frame: 96, subjects: {pile: {box: [500, 300, 1400, 900], behind: false}}, brand: {}}];
  ok(!check(base({screen: fall})).ok, 'without the flag, starting outside the frame is an error');
  ok(check(base({screen: fall, ends_matter: true})).ok, 'with the flag only the last frame counts');
});
await t('blown-out white is advice', () => ok(codes(check(base({frame_stats: frames(10, {clipped: 0.2})}))).includes('blown-out'), 'no advice'));
await t('a subject outside the frame is an error', () => {
  const r = check(base({screen: [{frame: 1, subjects: {logo: {box: [2100, 300, 2600, 800], behind: false}}, brand: {}}]}));
  eq(r.errors[0].code, 'out-of-frame');
});
await t('a subject cut by the edge is advice', () => {
  ok(codes(check(base({screen: [{frame: 1, subjects: {logo: {box: [1500, 300, 2700, 800], behind: false}}, brand: {}}]}))).includes('cut-off'), 'no advice');
});
await t('a tiny subject is advice (small reads as unfinished)', () => {
  ok(codes(check(base({screen: [{frame: 1, subjects: {logo: {box: [900, 500, 1000, 560], behind: false}}, brand: {}}]}))).includes('small'), 'no advice');
});
await t(`brand text under ${LIMITS.brandPx1080} px is advice`, () => {
  ok(codes(check(base({screen: [{frame: 1, subjects: {}, brand: {tag: {box: [900, 500, 1100, 512], behind: false}}}]}))).includes('brand-small'), 'no advice');
});
await t('slow frames get a concrete suggestion', () => {
  const r = check(base({render_times: frames(10).map((_, i) => ({frame: i + 1, s: 90}))}));
  const a = r.advice.find((x) => x.code === 'slow');
  ok(a && /from 96 to 48/.test(a.msg), a?.msg);
});
await t('your own time budget is used', () => {
  ok(!codes(check(base({render_times: frames(10).map((_, i) => ({frame: i + 1, s: 90}))}), {budget: 120})).includes('slow'), 'budget ignored');
});
await t('CPU render and draft samples are advice', () => {
  const c = codes(check(base({device: 'cpu (no GPU device found)', samples: 8})));
  ok(c.includes('cpu') && c.includes('samples-low'), JSON.stringify(c));
});
await t('missing frames are advice, not an error', () => {
  const r = check(base({frame_stats: frames(6)}));
  ok(r.ok && codes(r).includes('partial'), JSON.stringify(codes(r)));
});
await t('camera match: render seen inside the face area is an error', () => {
  const r = check(base({transparent: true}), {plate: {frames: 10, matte_frames: 10, face: [1, 1, 5, 5], face_overlap_px_max: 40, face_overlap_frames: 3, face_behind_px_max: 0, person_changed_px_max: 0, cg_visible_min: 0.05, cg_visible_max: 0.06, cg_hidden_frames: 0, cg_behind_person_share_max: 0.1}});
  ok(!r.ok && r.errors[0].code === 'face', JSON.stringify(r.errors));
});
await t('camera match: one changed person pixel is an error', () => {
  const r = check(base({transparent: true}), {plate: {frames: 10, matte_frames: 10, face: [1, 1, 5, 5], face_overlap_px_max: 0, face_behind_px_max: 0, person_changed_px_max: 1, cg_visible_min: 0.05, cg_visible_max: 0.06, cg_hidden_frames: 0, cg_behind_person_share_max: 0.1}});
  ok(r.errors.some((e) => e.code === 'person-pixels'), JSON.stringify(r.errors));
});
await t('camera match: behind the body passes; no matte, hidden render and passing behind the face are advice', () => {
  const p = {frames: 10, matte_frames: 10, face: [1, 1, 5, 5], face_overlap_px_max: 0, face_behind_px_max: 0, person_changed_px_max: 0, cg_visible_min: 0.05, cg_visible_max: 0.06, cg_hidden_frames: 0, cg_behind_person_share_max: 0.2};
  ok(check(base({transparent: true}), {plate: p}).ok, 'should pass');
  ok(codes(check(base({transparent: true}), {plate: {...p, matte_frames: 0}})).includes('no-matte'), 'no-matte');
  ok(codes(check(base({transparent: true}), {plate: {...p, cg_hidden_frames: 4}})).includes('hidden'), 'hidden');
  ok(codes(check(base({transparent: true}), {plate: {...p, face_behind_px_max: 90}})).includes('behind-face'), 'behind-face');
});

console.log('assets');
await t('the sample files are found and are CC0', () => {
  const r = searchAssets({libraries: []});
  ok(r.items.length >= 3 && r.items.every((a) => a.license === 'CC0'), JSON.stringify(r.items.map((a) => [a.name, a.license])));
});
await t('files that need a credit line are hidden unless --any', () => {
  const lib = path.join(tmp, 'lib');
  fs.mkdirSync(lib, {recursive: true});
  fs.writeFileSync(path.join(lib, 'index.json'), JSON.stringify({assets: [
    {name: 'Free Chair', kind: 'model', license: 'CC0', paths: ['a/chair.glb'], tags: ['chair']},
    {name: 'Credit Chair', kind: 'model', license: 'CC-BY-4.0', paths: ['b/chair.glb'], tags: ['chair']},
    {name: 'My Chair', kind: 'model', license: 'own', paths: ['c/chair.glb'], tags: ['chair']}]}));
  eq(loadLibrary(lib).length, 3);
  const a = searchAssets({kind: 'model', words: ['chair'], libraries: [lib]});
  eq(a.items.map((x) => x.name).sort(), ['Free Chair', 'My Chair']);
  eq(a.hidden, 1);
  eq(searchAssets({kind: 'model', words: ['chair'], libraries: [lib], any: true}).items.length, 3);
});

console.log('one render at a time');
await t('two jobs never overlap', async () => {
  const env = {...process.env, CAB_LOCK: path.join(tmp, 'lock1')};
  let inside = 0, worst = 0;
  const job = () => withLock(async () => {
    inside++;
    worst = Math.max(worst, inside);
    await new Promise((r) => setTimeout(r, 300));
    inside--;
  }, {env});
  await Promise.all([job(), job()]);
  eq(worst, 1);
  ok(!fs.existsSync(env.CAB_LOCK), 'lock left behind');
});
await t('a lock left by a dead process is cleared, a foreign lock is respected', async () => {
  const env = {...process.env, CAB_LOCK: path.join(tmp, 'lock2')};
  fs.writeFileSync(env.CAB_LOCK, 'connect-ai-blender 999999 2026-01-01T00:00:00Z\n');
  let ran = false;
  await withLock(async () => { ran = true; }, {env});
  ok(ran, 'stale lock blocked the job');
  fs.writeFileSync(env.CAB_LOCK, 'someone else\n');
  let err = null;
  await withLock(async () => {}, {env, waitMs: 1200}).catch((e) => { err = e; });
  ok(err && /held/.test(err.message), 'foreign lock was ignored');
  ok(fs.existsSync(env.CAB_LOCK), 'foreign lock was deleted');
});

console.log('skill');
await t('install copies a persistent runtime and pins SKILL.md; remove-skill removes only ours', () => {
  const fakeHome = path.join(tmp, 'home1');
  fs.mkdirSync(fakeHome, {recursive: true});
  const dir = path.join(tmp, 'skills');
  installSkill({dir, home: fakeHome, env: {}, log: () => {}});
  const d = path.join(dir, 'connect-ai-blender');
  ok(fs.existsSync(path.join(d, 'SKILL.md')), 'SKILL.md missing');
  ok(fs.existsSync(path.join(d, 'catalog.json')) && fs.existsSync(path.join(d, 'community.json')), 'catalog/community missing');
  const marker = read(path.join(d, '.connect-ai-blender.json'));
  eq(marker.package, 'connect-ai-blender');
  const rtDir = path.join(runtimeRoot({home: fakeHome, env: {}}), marker.version);
  eq(marker.kit, rtDir, 'marker kit points to persistent runtime');
  ok(fs.existsSync(path.join(rtDir, 'bin', 'cli.mjs')) && fs.existsSync(path.join(rtDir, '.runtime.json')), 'runtime files copied');
  const pinned = fs.readFileSync(path.join(d, 'SKILL.md'), 'utf8');
  ok(pinned.includes(path.join(rtDir, 'bin', 'cli.mjs').replace(/\\/g, '/')) && pinned.includes('npx github:casareborgia/connect-ai-blender#'), 'SKILL.md runtime pinned');
  fs.mkdirSync(path.join(dir, 'other'), {recursive: true});
  removeSkill({dir, home: fakeHome, env: {}, log: () => {}});
  ok(!fs.existsSync(d) && fs.existsSync(path.join(dir, 'other')), 'remove was wrong');
});
await t('install handles fresh computers and rejects unknown --agent', () => {
  const emptyHome = path.join(tmp, 'home2');
  fs.mkdirSync(emptyHome, {recursive: true});
  const list = installSkill({agent: 'all', home: emptyHome, env: {}, dryRun: true, log: () => {}});
  ok(list.length >= 3, 'fresh computer defaults to main agents');
  let threw = false;
  try { installSkill({agent: 'nope', home: emptyHome, env: {}, dryRun: true, log: () => {}}); } catch { threw = true; }
  ok(threw, 'unknown agent should throw');
});
await t('SKILL.md front matter names the skill, recipe count, and runtime block', () => {
  const s = fs.readFileSync(path.join(KIT, 'skill', 'SKILL.md'), 'utf8');
  ok(/^---\r?\nname: connect-ai-blender\r?\n/.test(s) && s.includes(`${cat.items.length} recipes`), 'front matter');
  ok(s.includes('<!-- connect-ai-blender:runtime -->') && s.includes('<!-- /connect-ai-blender:runtime -->'), 'runtime markers');
});

console.log('command line');
await t('help, version, catalog, catalog <kind>, new (including scene/script), validate, live', () => {
  ok(/Open source by CONNECT AI LAB/.test(cli([]).stdout), 'help');
  ok(/Open source by CONNECT AI LAB/.test(cli(['--help']).stdout), '--help');
  ok(/connect-ai-blender \d+\.\d+/.test(cli(['-v']).stdout), '-v');
  ok(/60 recipes/.test(cli(['catalog']).stdout), 'catalog');
  ok(/start_fill/.test(cli(['catalog', 'camera/dolly-in']).stdout), 'catalog kind');
  const p = path.join(tmp, 'my-shot');
  const r = cli(['new', p, '--from', 'light/hdri']);
  ok(r.status === 0, r.stderr);
  const s = validateShot(path.join(p, 'shot.json'));
  const h = s.steps.find((x) => x.use === 'light/hdri');
  ok(path.isAbsolute(h.file) && fs.existsSync(h.file), 'sample file path was not made absolute');
  ok(/VALID/.test(cli(['validate', p]).stdout), 'validate passes on new shot');
  const p2 = path.join(tmp, 'my-script');
  ok(cli(['new', p2, '--from', 'scene/script']).status === 0, 'new --from scene/script');
  ok(fs.existsSync(path.join(p2, 'scene.py')), 'new --from scene/script copied scene.py');
  ok(/VALID/.test(cli(['validate', p2]).stdout), 'validate passes on copied scene/script');
  ok(/cab\.build\(spec, live=True\)/.test(cli(['live', p]).stdout), 'live');
});
await t('validate catches typos, bad colours, missing files, and missing cameras without Blender', () => {
  for (const i of cat.items) {
    const res = checkShotSpec(resolveShot(path.join(KIT, 'catalog', ...i.kind.split('/'))));
    ok(res.ok, `catalog/${i.kind}: ${JSON.stringify(res.errors)}`);
  }
  for (const d of ['logo-hero', 'gold-product', 'in-my-video']) {
    const res = checkShotSpec(resolveShot(path.join(KIT, 'shots', d)));
    ok(res.ok, `shots/${d}: ${JSON.stringify(res.errors)}`);
  }
  const badDir = path.join(tmp, 'bad-spec');
  fs.mkdirSync(badDir, {recursive: true});
  fs.writeFileSync(path.join(badDir, 'shot.json'), JSON.stringify({
    steps: [
      {use: 'object/primitive', id: 'box1', unknown_knob: 1},
      {use: 'light/three-points'},
      {use: 'material/brushed-gold', to: 'missing_id', color: 'not-hex'},
    ],
  }));
  const r = cli(['validate', badDir, '--json']);
  eq(r.status, 1, 'validate exit code');
  const j = JSON.parse(r.stdout);
  ok(!j.ok, 'should be invalid');
  ok(j.errors.some((e) => e.code === 'unknown-recipe' && /light\/three-point/.test(e.msg)), 'recipe suggestion');
  ok(j.errors.some((e) => e.code === 'bad-color'), 'bad color');
  ok(j.errors.some((e) => e.code === 'no-camera'), 'no camera');
  ok(j.advice.some((a) => a.code === 'unknown-field'), 'unknown field');
  ok(j.advice.some((a) => a.code === 'unknown-id'), 'unknown id');
});
await t('CLI parses --key=value, --still before shot path, and rejects bad numeric flags', () => {
  const d = path.join(tmp, 'still-arg');
  const r = cli(['render', '--still', path.join(KIT, 'examples', '01-logo-film'), '--out=' + d, '--scale=0.1', '--samples=1'], {BLENDER: '/nonexistent/blender', HOME: tmp, PATH: '/usr/bin:/bin'});
  ok(/Blender was not found/.test(r.stderr), 'render --still <shot> parsed shot path: ' + r.stderr);
  const badNum = cli(['render', path.join(KIT, 'examples', '01-logo-film'), '--samples', 'abc']);
  ok(badNum.status === 1 && /--samples must be a number/.test(badNum.stderr), badNum.stderr);
});
await t('mistakes come back as a sentence, exit code 1', () => {
  const r = cli(['render', path.join(tmp, 'nope')]);
  ok(r.status === 1 && /was not found/.test(r.stderr), r.stderr);
  fs.mkdirSync(path.join(tmp, 'bad'), {recursive: true});
  fs.writeFileSync(path.join(tmp, 'bad', 'shot.json'), '{"steps": [');
  ok(/not valid JSON/.test(cli(['render', path.join(tmp, 'bad')]).stderr), 'bad json');
});

console.log('the package');
const walk = (d, out = []) => {
  for (const e of fs.readdirSync(d, {withFileTypes: true})) {
    if (['node_modules', 'out', '.git', 'docs'].includes(e.name)) continue;
    const p = path.join(d, e.name);
    if (e.isDirectory()) walk(p, out);
    else out.push(p);
  }
  return out;
};
await t('no personal paths, keys, e-mail addresses or co-author lines in any shipped text file', () => {
  for (const f of walk(KIT)) {
    if (!/\.(mjs|js|py|json|md|txt|swift)$/.test(f) || f.endsWith(path.join('tests', 'run.mjs'))) continue;
    const s = fs.readFileSync(f, 'utf8');
    const bad = /\/Users\/[a-z]|\/home\/[a-z]+\/|[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[a-z]{2,}(?!\/)|sk-[A-Za-z0-9]{20,}|AIza[0-9A-Za-z_-]{20,}|Co-Authored-By|Generated with/.exec(s);
    ok(!bad, `${path.relative(KIT, f)} contains "${bad?.[0]}"`);
  }
});
await t('every Python file carries its license line, every .mjs parses', () => {
  for (const f of walk(KIT)) {
    if (f.endsWith('.py')) ok(fs.readFileSync(f, 'utf8').startsWith('# SPDX-License-Identifier: MIT'), `${path.relative(KIT, f)} has no SPDX line`);
    if (f.endsWith('.mjs')) ok(spawnSync(process.execPath, ['--check', f]).status === 0, `${path.relative(KIT, f)} does not parse`);
  }
});
await t('no dependencies to install, MIT, bin points at the CLI', () => {
  const p = read(path.join(KIT, 'package.json'));
  ok(!p.dependencies && !p.devDependencies, 'has dependencies');
  eq(p.license, 'MIT');
  eq(p.bin['connect-ai-blender'], 'bin/cli.mjs');
  ok(fs.readFileSync(path.join(KIT, 'LICENSE'), 'utf8').includes('CONNECT AI LAB'), 'LICENSE');
});
await t('no compiled Python ships (it carries the folder path of whoever ran it)', () => {
  const p = read(path.join(KIT, 'package.json'));
  ok(p.files.includes('!**/__pycache__') && p.files.includes('!**/*.pyc'), 'package.json files must leave out __pycache__');
  ok(/sys\.dont_write_bytecode = True/.test(fs.readFileSync(path.join(KIT, 'blender', 'run.py'), 'utf8')), 'run.py must not write .pyc');
  ok(fs.readFileSync(path.join(KIT, '.gitignore'), 'utf8').includes('__pycache__/'), '.gitignore');
});
await t('sample assets are small and listed in NOTICE', () => {
  const n = fs.readFileSync(path.join(KIT, 'NOTICE.md'), 'utf8');
  let bytes = 0;
  for (const f of walk(path.join(KIT, 'assets'))) bytes += fs.statSync(f).size;
  ok(bytes < 12e6, `assets are ${(bytes / 1e6).toFixed(1)} MB`);
  for (const w of ['marble_bust_01', 'photo_studio_loft_hall', 'marble_01', 'talking_head_night']) ok(n.includes(w), `${w} not in NOTICE`);
  // the npm package carries no person: videos live in docs/ (repository only), and docs/ is not in package.json "files"
  ok(!walk(path.join(KIT, 'assets')).some((f) => /\.(mp4|mov|m4a|wav|mp3)$/i.test(f)), 'a video or sound file is inside assets/');
  ok(!read(path.join(KIT, 'package.json')).files.some((f) => f.startsWith('docs')), 'docs/ must stay out of the npm package');
});

if (process.argv.includes('--blender')) {
  console.log('with Blender (tiny frames)');
  const b = findBlender();
  await t('Blender is found', () => ok(b, 'Blender not found; set BLENDER=/path/to/blender'));
  if (b) {
    const env = {CAB_LOCK: process.env.CAB_LOCK || path.join(tmp, 'render-lock')};
    const only = (process.argv.find((a) => a.startsWith('--only=')) || '').slice(7);
    const list = cat.items.filter((i) => i.family !== 'plate' && (!only || i.kind.startsWith(only)));
    for (const i of list) {
      await t(`builds and renders: ${i.kind}`, () => {
        const out = path.join(tmp, 'r', i.kind.replace('/', '-'));
        const r = cli(['render', path.join(KIT, 'catalog', ...i.kind.split('/')), '--out', out, '--still', '--scale', '0.15', '--samples', '4'], env);
        const facts = fs.existsSync(path.join(out, 'facts.json')) ? read(path.join(out, 'facts.json')) : null;
        ok(facts && facts.frame_stats?.length === 1, (r.stdout + r.stderr).split('\n').filter((l) => /could not|ERROR|error/i.test(l)).join(' | ') || 'no frame');
        ok(!facts.frame_stats[0].nan && (facts.transparent || facts.frame_stats[0].max > 0.03), 'the frame is black');
      });
    }
    // ---- layering into a video, with known pixels (no GPU: this only reads and writes PNG files)
    const CRC = (() => { const t = []; for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; } return (b) => { let c = 0xffffffff; for (const x of b) c = t[(c ^ x) & 255] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; }; })();
    const png = (file, w, h, px) => { // px(x, y) -> [r, g, b, a] 0..255
      const raw = Buffer.alloc((w * 4 + 1) * h);
      for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) raw.set(px(x, y), y * (w * 4 + 1) + 1 + x * 4);
      const chunk = (type, data) => { const len = Buffer.alloc(4); len.writeUInt32BE(data.length); const td = Buffer.concat([Buffer.from(type), data]); const crc = Buffer.alloc(4); crc.writeUInt32BE(CRC(td)); return Buffer.concat([len, td, crc]); };
      const ihdr = Buffer.alloc(13); ihdr.writeUInt32BE(w, 0); ihdr.writeUInt32BE(h, 4); ihdr.set([8, 6, 0, 0, 0], 8);
      fs.mkdirSync(path.dirname(file), {recursive: true});
      fs.writeFileSync(file, Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk('IHDR', ihdr), chunk('IDAT', zlib.deflateSync(raw)), chunk('IEND', Buffer.alloc(0))]));
    };
    const W = 64, H = 36, fx = path.join(tmp, 'fx');
    const person = (x, y) => x >= 20 && x < 44 && y >= 6;                    // the "person": a block in the middle
    for (const k of [1, 2, 3]) {
      png(path.join(fx, 'plate', `p_0000${k}.png`), W, H, (x, y) => [(x * 4 + k) & 255, (y * 7) & 255, (x * y) & 255, 255]);
      png(path.join(fx, 'matte', `m_00000${k - 1}.png`), W, H, (x, y) => (person(x, y) ? [255, 255, 255, 255] : [255, 255, 255, 0]));
      png(path.join(fx, 'cgA', `f_0000${k}.png`), W, H, (x, y) => (x >= 36 && x < 60 && y >= 10 && y < 30 ? [255, 0, 0, 255] : [0, 0, 0, 0]));   // overlaps the person's right side
    }
    const comp = (name, extra) => {
      const r = spawnSync(b.path, ['-b', '--factory-startup', '-P', path.join(KIT, 'blender', 'run.py'), '--', 'comp', '--plate', path.join(fx, 'plate'), '--out', path.join(fx, 'out_' + name), '--report', path.join(fx, name + '.json'), '--grain', '0', ...extra], {encoding: 'utf8'});
      return fs.existsSync(path.join(fx, name + '.json')) ? read(path.join(fx, name + '.json')) : {error: (/CAB_ERROR (.*)/.exec(r.stdout) || [])[1] || 'no report'};
    };
    await t('layering: behind the person, the person stays pixel-identical in the written PNG', () => {
      const r = comp('a', ['--cg', path.join(fx, 'cgA'), '--matte', path.join(fx, 'matte'), '--face', '26,8,12,10']);
      ok(!r.error, r.error);
      eq([r.person_changed_px_max, r.face_overlap_px_max, r.matte_missing_frames], [0, 0, 0], 'changed / on face / matte missing');
      eq(r.person_px_min, 24 * 30, 'person pixels counted');
      ok(r.face_behind_px_max > 0, 'the render does pass behind the face box here and that must be counted');
      ok(Math.abs(r.cg_visible_max - (16 * 20) / (W * H)) < 0.002, `visible share ${r.cg_visible_max}`);   // only the part right of the person shows
      ok(check(base({transparent: true}), {plate: r}).ok, 'this layering should pass the check');
    });
    await t('layering: without a matte the render lies on the person and the check fails', () => {
      const r = comp('b', ['--cg', path.join(fx, 'cgA'), '--face', '26,8,12,10']);
      ok(r.face_overlap_px_max > 0, 'render on the face was not measured');
      const c = check(base({transparent: true}), {plate: r});
      ok(!c.ok && c.errors.some((e) => e.code === 'face') && c.errors.some((e) => e.code === 'no-matte'), JSON.stringify(c.errors.map((e) => e.code)));
    });
    await t('layering: a missing render frame is refused, a missing matte frame is counted', () => {
      fs.cpSync(path.join(fx, 'cgA'), path.join(fx, 'cgGap'), {recursive: true});
      fs.rmSync(path.join(fx, 'cgGap', 'f_00002.png'));
      ok(/no frame 2/.test(comp('c', ['--cg', path.join(fx, 'cgGap'), '--matte', path.join(fx, 'matte')]).error || ''), 'a gap in the render was not refused');
      fs.cpSync(path.join(fx, 'matte'), path.join(fx, 'matteGap'), {recursive: true});
      fs.rmSync(path.join(fx, 'matteGap', 'm_000001.png'));
      const r = comp('d', ['--cg', path.join(fx, 'cgA'), '--matte', path.join(fx, 'matteGap'), '--face', '26,8,12,10']);
      eq(r.matte_missing_frames, 1);
      ok(check(base({transparent: true}), {plate: r}).errors.some((e) => e.code === 'matte-short'), 'matte-short error');
    });
    await t('a frame asked for by number is rendered again; an out-of-range number is a sentence', () => {
      const d = path.join(tmp, 'again');
      fs.mkdirSync(d, {recursive: true});
      fs.copyFileSync(path.join(KIT, 'catalog', 'object', 'primitive', 'shot.json'), path.join(d, 'shot.json'));
      const run = (extra) => cli(['render', d, '--scale', '0.1', '--samples', '2', ...extra], env);
      run(['--frames', '3']);
      const f = path.join(d, 'out', 'frames', 'f_00003.png');
      const t1 = fs.statSync(f).mtimeMs;
      run(['--frames', '3']);
      ok(fs.statSync(f).mtimeMs > t1, 'the frame was not rendered again');
      ok(/picks no frame/.test(run(['--frames', '9999']).stdout), 'no sentence for an out-of-range frame');
    });
    await t('a wrong recipe name comes back as a sentence with a suggestion', () => {
      const d = path.join(tmp, 'typo');
      fs.mkdirSync(d, {recursive: true});
      fs.writeFileSync(path.join(d, 'shot.json'), JSON.stringify({steps: [{use: 'light/three-points'}]}));
      const r = cli(['render', d, '--still'], env);
      ok(/not in the catalog/.test(r.stdout) && /light\/three-point/.test(r.stdout), r.stdout);
    });
    await t('Korean 3D text renders cleanly with automatic system CJK font', () => {
      const d = path.join(tmp, 'ko-text');
      fs.mkdirSync(d, {recursive: true});
      fs.writeFileSync(path.join(d, 'shot.json'), JSON.stringify({
        name: 'ko-text',
        font: 'brand',
        render: {size: [1280, 720], fps: 24, seconds: 2, samples: 4},
        steps: [
          {use: 'stage/gloss-floor'},
          {use: 'text/build-reveal', id: 'ko', text: '커넥트 AI', size: 0.4, material: 'material/brushed-gold'},
          {use: 'light/rim-gold', target: 'ko'},
          {use: 'camera/still', target: 'ko', fill: 0.7, el: 8},
        ],
      }));
      const r = cli(['render', d, '--still', '48', '--scale', '0.2', '--samples', '4'], env);
      const facts = read(path.join(d, 'out', 'facts.json'));
      ok(facts.frame_stats?.length === 1 && !facts.frame_stats[0].nan && facts.frame_stats[0].max > 0.05, r.stdout + r.stderr);
      const box = facts.screen?.slice(-1)[0]?.subjects?.ko?.box;
      ok(box && (box[2] - box[0]) > 20, `Korean text had empty bounds: ${JSON.stringify(box)}`);
    });
    await t('doctor --gpu renders a test frame in tmpdir without writing inside the kit', () => {
      const r = cli(['doctor', '--gpu'], env);
      ok(r.status === 0 && /test render: ok/.test(r.stdout), r.stdout + r.stderr);
      ok(!fs.existsSync(path.join(KIT, 'out-doctor')), 'doctor wrote out-doctor inside the kit');
    });
  }
}

fs.rmSync(tmp, {recursive: true, force: true});
console.log(`\n${pass} passed, ${fail} failed`);
process.exit(fail ? 1 : 0);
