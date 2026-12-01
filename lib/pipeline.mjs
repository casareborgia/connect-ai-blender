// The two roads: (1) a shot rendered on its own, (2) a shot rendered into your own video (camera match).
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {execFileSync, spawnSync} from 'node:child_process';
import crypto from 'node:crypto';
import {KIT, runBlender, withLock, needBlender} from './blender.mjs';
import {findFfmpeg, encode, extract, probe, ffmpeg, BT709_OUT} from './ffmpeg.mjs';
import {check, report, loadFacts} from './check.mjs';

const KIT_VERSION = (() => { try { return JSON.parse(fs.readFileSync(path.join(KIT, 'package.json'), 'utf8')).version; } catch { return '0'; } })();   // a new kit version renders everything again
export const readJson = (p, d = null) => {
  try { return JSON.parse(fs.readFileSync(p, 'utf8')); } catch { return d; }
};
export const writeJson = (p, j) => {
  fs.mkdirSync(path.dirname(p), {recursive: true});
  fs.writeFileSync(p, JSON.stringify(j, null, 1) + '\n');
};

const gapsOf = (facts) => {
  const nums = (facts.frame_stats || []).map((s) => Number((/(\d+)\.png$/.exec(s.file) || [])[1] || 0));
  return nums.some((v, i) => i > 0 && v !== nums[i - 1] + 1);
};
// read the finished mp4 back with ffmpeg alone (no ffprobe needed): frame count, size, frame rate, colour tags
export function probeVideo(file) {
  const f = findFfmpeg();
  if (!f) return null;
  const r = spawnSync(f.path, ['-hide_banner', '-i', file, '-map', '0:v:0', '-c', 'copy', '-f', 'null', '-'], {encoding: 'utf8'});
  const t = String(r.stderr || '');
  if (!t) return null;
  const v = /Video: [^\n]*?, (yuv\w+|rgb\w+|\w+)(?:\(([^)]*)\))?, (\d+)x(\d+)[^\n]*?, ([\d.]+) fps/.exec(t);
  const fr = [...t.matchAll(/frame=\s*(\d+)/g)].pop();
  if (!v) return null;
  const inside = (v[2] || '').split(',').map((x) => x.trim());
  const range = inside.find((x) => x === 'tv' || x === 'pc') || 'unknown';
  const space = inside.find((x) => /bt|smpte|unknown/.test(x)) || 'unknown';
  const tags = `${v[1]} / ${range} / ${space}`;
  return {width: Number(v[3]), height: Number(v[4]), fps: Number(v[5]), frames: fr ? Number(fr[1]) : NaN, tags, bt709: v[1] === 'yuv420p' && range === 'tv' && space === 'bt709'};
}

// a shot is a .json file, or a folder with shot.json in it
export function resolveShot(arg) {
  if (!arg) throw new Error('Give a shot: a .json file or a folder with shot.json in it. "new my-shot" makes one.');
  let p = path.resolve(arg);
  if (fs.existsSync(p) && fs.statSync(p).isDirectory()) p = path.join(p, 'shot.json');
  if (!fs.existsSync(p)) throw new Error(`${arg} was not found. "new my-shot" makes a starter shot.`);
  const spec = readJson(p);
  if (!spec) throw new Error(`${p} is not valid JSON. Check for a missing comma or quote.`);
  return {file: p, dir: path.dirname(p), spec, name: spec.name || path.basename(path.dirname(p))};
}

// Blender ended without a result and without telling us why = it crashed (a shot mistake always comes back as a sentence).
// A GPU fault on Apple GPUs (Metal "Command buffer not completed" / "GPU Address Fault") comes back as a sentence too,
// but it is the GPU, not the shot: the same frame renders fine on the next run.
const GPU_FAULT = /Command buffer not completed|MTLCommandBufferErrorDomain|GPU Address Fault|kIOGPUCommandBufferCallback/;
const crashed = (r) => (!r.done && !r.said) || (!r.done && GPU_FAULT.test(r.error || ''));
const framesOn = (dir) => { try { return fs.readdirSync(dir).filter((f) => f.endsWith('.png')).length; } catch { return 0; } };

async function blenderJob(args, {log, logFile, tries = 3, before = null, frames = null}) {
  let r, misses = 0;
  for (let i = 1; i <= 30; i++) {
    const had = frames ? framesOn(frames) : 0;
    // `before` (clearing old frames) runs inside the lock, so two jobs aimed at the same folder cannot mix their frames
    r = await withLock(() => { if (before && i === 1) before(); return runBlender(args, {logFile, onLine: (l) => log && log(l)}); }, {log: (m) => log && log(m, true)});
    if (!crashed(r)) break;
    // Frames on disk are kept (resume), so run again and carry on. A run that finished new frames does not count as a miss.
    if (!(frames && framesOn(frames) > had)) misses++;
    if (misses >= tries) break;
    log && log(`  Blender stopped (${GPU_FAULT.test(r.error || '') ? 'GPU fault' : 'code ' + r.code}); starting it again, the frames already made are kept`, true);
  }
  return r;
}

export async function renderShot(shot, o = {}) {
  needBlender();
  const out = path.resolve(o.out || path.join(shot.dir, 'out'));
  fs.mkdirSync(out, {recursive: true});
  const args = ['render', shot.file, '--out', out];
  if (o.draft) args.push('--scale', String(o.scale || 0.5), '--samples', String(o.samples || 16));
  else {
    if (o.scale) args.push('--scale', String(o.scale));
    if (o.samples) args.push('--samples', String(o.samples));
  }
  if (o.still != null) args.push('--still', String(o.still === true ? 'mid' : o.still));
  if (o.frames) args.push('--frames', String(o.frames));
  if (o.every) args.push('--every', String(o.every));
  if (o.blend) args.push('--blend');
  if (o.fresh) args.push('--no-resume');
  if (o.engine) args.push('--engine', o.engine);
  if (o.device) args.push('--device', o.device);
  if (o.firstFrame) args.push('--first-frame', o.firstFrame);
  if (o.dir) args.push('--dir', o.dir);
  // Frames on disk are reused only if they were made from exactly this shot with exactly these settings.
  // the shot and every script it runs: a change in scene.py renders the frames again
  const scripts = (shot.spec.steps || []).filter((st) => st.use === 'scene/script').map((st) => path.resolve(o.dir || shot.dir, st.file || 'scene.py')).filter((f) => fs.existsSync(f));
  const finger = crypto.createHash('sha1').update(fs.readFileSync(shot.file)).update(scripts.map((f) => fs.readFileSync(f, 'utf8')).join('\n')).update(JSON.stringify([KIT_VERSION, !!o.draft, o.scale || null, o.samples || null, o.engine || null, o.device || null, o.firstFrame || null])).digest('hex');
  const fpFile = path.join(out, '.frames.json');
  const before = () => {
    if (o.fresh || readJson(fpFile, {}).finger !== finger) fs.rmSync(path.join(out, 'frames'), {recursive: true, force: true});
    writeJson(fpFile, {finger, draft: !!o.draft});
  };
  const t0 = Date.now();
  let last = 0;
  const r = await blenderJob(args, {before, frames: path.join(out, 'frames'), logFile: path.join(out, 'blender.log'), log: (line, force) => {
    if (force || Date.now() - last > 4000 || / 1\//.test(line)) { o.log && o.log('  ' + line.replace(/^frame /, 'frame ')); last = Date.now(); }
  }});
  if (r.error) return {ok: false, error: r.error, out};
  const {facts} = loadFacts(out);
  const partial = o.still != null || o.frames || o.every;
  const res = check(facts, {budget: shot.spec.render?.budget, planned: partial ? 0 : undefined});
  let mp4 = null;
  const frames = (facts.frame_stats || []).length;
  if (frames > 1 && !o.noVideo && !o.plate) {
    if (findFfmpeg()) {
      mp4 = path.join(out, `${shot.name}${o.draft ? '_draft' : ''}.mp4`);
      const nums = facts.frame_stats.map((s) => Number((/(\d+)\.png$/.exec(s.file) || [])[1] || 0));
      const gaps = nums.some((v, i) => i > 0 && v !== nums[i - 1] + 1);
      const fps = o.every ? Math.max(1, facts.fps / o.every) : facts.fps;
      if (gaps) { // picked frames (--every, --frames 1-24,48): play exactly the frames on disk, in order
        const list = path.join(out, 'frames.txt');
        fs.writeFileSync(list, facts.frame_stats.map((s) => `file '${path.join(out, 'frames', s.file).replace(/'/g, "'\\''")}'\nduration ${1 / fps}`).join('\n') + '\n');
        await ffmpeg(['-y', '-f', 'concat', '-safe', '0', '-i', list, '-vf', 'scale=trunc(iw/2)*2:trunc(ih/2)*2:out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709', '-r', String(fps), ...BT709_OUT(18), mp4]);
      } else {
        await encode({pattern: path.join(out, 'frames', 'f_%05d.png'), start: nums[0] || 1, fps, out: mp4, alphaBg: facts.transparent ? (shot.spec.render?.preview_bg || '0xEBE2D2') : null});
      }
    } else {
      res.advice.push({code: 'no-ffmpeg', msg: 'ffmpeg was not found, so there is no mp4. The frames are in out/frames as PNG files. Install ffmpeg or set FFMPEG=/path/to/ffmpeg, then run "render" again (it will only encode).'});
    }
  }
  if (mp4) {
    // the file itself: one frame in = one frame out, and the colour tags every editor and phone reads the same way
    const v = probeVideo(mp4);
    if (v) {
      if (!gapsOf(facts) && v.frames !== frames) res.errors.push({code: 'video-frames', msg: `The mp4 has ${v.frames} frames but ${frames} were rendered. Encode again: render <shot> (frames on disk are reused).`});
      if (!v.bt709) res.errors.push({code: 'video-colour', msg: `The mp4 colour tags are ${v.tags}, not yuv420p / tv / BT.709. Use the kit's encoder (render again).`});
      res.info.push(`video: ${v.width}x${v.height}, ${v.frames} frames at ${v.fps} fps, ${v.tags}`);
      res.ok = res.errors.length === 0;
    }
  }
  const extra = mp4 ? [`- video: ${path.basename(mp4)}`] : [];
  if (o.layer && facts.transparent && frames > 1 && !o.plate && findFfmpeg()) {
    const mov = path.join(out, `${shot.name}_layer.mov`);
    const first = Number((/(\d+)\.png$/.exec(facts.frame_stats[0].file) || [])[1] || 1);
    await ffmpeg(['-y', '-framerate', String(facts.fps), '-start_number', String(first), '-i', path.join(out, 'frames', 'f_%05d.png'), '-c:v', 'prores_ks', '-profile:v', '4444', '-pix_fmt', 'yuva444p10le', mov]);
    extra.push(`- transparent layer for an editor: ${path.basename(mov)}`);
  }
  fs.writeFileSync(path.join(out, 'report.md'), report(shot.name, res, facts, extra));
  return {ok: res.ok, out, facts, check: res, mp4, seconds: (Date.now() - t0) / 1000, frames};
}

// ------------------------------------------------------------------ camera match
function swiftBinary(name) {
  const src = path.join(KIT, 'lib', 'adapters', name + '.swift');
  const text = fs.readFileSync(src);
  let h = 0;
  for (const b of text) h = (h * 31 + b) >>> 0;
  const dir = path.join(os.homedir(), '.cache', 'connect-ai-blender');
  const bin = path.join(dir, `${name}-${h.toString(16)}`);
  if (fs.existsSync(bin)) return bin;
  const tmpBin = `${bin}.${process.pid}`;
  try {
    fs.mkdirSync(dir, {recursive: true});
    execFileSync('swiftc', ['-O', src, '-o', tmpBin], {stdio: 'ignore'});
    fs.renameSync(tmpBin, bin);
    return bin;
  } catch {
    try { fs.rmSync(tmpBin, {force: true}); } catch {}
    return null;
  }
}
const hasSwift = () => {
  if (process.platform !== 'darwin') return false;
  try { execFileSync('swift', ['--version'], {stdio: 'ignore'}); return true; } catch { return false; }
};

// person matte + face box with Apple Vision (macOS, nothing to download). Elsewhere: bring a matte folder and a face box.
export function visionPerson(clip, matteDir, width, log = () => {}) {
  const run = (name, args) => {
    const bin = swiftBinary(name);
    const out = bin ? execFileSync(bin, args, {encoding: 'utf8', maxBuffer: 256 << 20, stdio: ['ignore', 'pipe', 'ignore']})
      : execFileSync('swift', [path.join(KIT, 'lib', 'adapters', name + '.swift'), ...args], {encoding: 'utf8', maxBuffer: 256 << 20, stdio: ['ignore', 'pipe', 'ignore']});
    return JSON.parse(out.trim().split('\n').pop());
  };
  fs.rmSync(matteDir, {recursive: true, force: true});
  const body = run('vision-person', [clip, '0.2', matteDir, String(width), 'all']);
  let face = null;
  try {
    const f = run('vision-face', [clip, '0.1']);   // ten looks a second; the box below is every place the face was, plus a margin
    const boxes = f.samples.filter((s) => s.box && s.conf > 0).map((s) => s.box);
    if (boxes.length) {
      const x0 = Math.min(...boxes.map((b) => b[0])), y0 = Math.min(...boxes.map((b) => b[1]));
      const x1 = Math.max(...boxes.map((b) => b[0] + b[2])), y1 = Math.max(...boxes.map((b) => b[1] + b[3]));
      const mx = (x1 - x0) * 0.1, my = (y1 - y0) * 0.1; // every place the face was in this part, plus a margin
      face = [Math.max(0, x0 - mx), Math.max(0, y0 - my), x1 - x0 + 2 * mx, y1 - y0 + 2 * my].map((v) => Math.round(v));
    }
  } catch (e) {
    log(`  face: Vision did not find it (${String(e.message).split('\n')[0]})`);
  }
  return {matte: body.matte || null, face, person: body.samples?.length || 0};
}

export async function plateShot(shot, o = {}) {
  needBlender();
  const log = o.log || (() => {});
  const P = {...(shot.spec.plate || {})};
  if (o.video) P.video = o.video;
  if (o.start != null) P.start = Number(o.start);
  if (o.seconds != null) P.seconds = Number(o.seconds);
  if (o.matte) P.matte = o.matte;
  if (o.face) P.face = String(o.face).split(',').map(Number);
  if (!P.video) throw new Error('A camera-match shot needs your video: "plate": {"video": "input/my-clip.mp4"} in the shot, or --video <file>.');
  const video = path.isAbsolute(P.video) ? P.video : path.join(shot.dir, P.video);
  if (!fs.existsSync(video)) {
    if (/docs[\\/]sample[\\/]/.test(video)) throw new Error('This example uses a sample clip that is only in the GitHub repository (docs/sample), not in the npm package. Give your own tripod video: render <shot> --video my-clip.mp4');
    throw new Error(`The video ${P.video} was not found (looked in ${path.dirname(video)}).`);
  }
  const out = path.resolve(o.out || path.join(shot.dir, 'out'));
  const dPlate = path.join(out, 'plate'), dMatte = path.join(out, 'matte'), dComp = path.join(out, 'comp');
  fs.mkdirSync(out, {recursive: true});
  const meta = await probe(video);
  const fps = Math.round(meta.fps * 1000) / 1000;
  const seconds = P.seconds || Math.min(meta.duration - (P.start || 0), 6);
  const vst = fs.statSync(video);
  const stamp = JSON.stringify({video, size: vst.size, mtime: Math.round(vst.mtimeMs), start: P.start || 0, seconds, draft: !!o.draft});
  const prev = readJson(path.join(out, 'plate_src.json'), {});
  const notes = [];
  if (meta.hdr) notes.push('- Your video is HDR (HLG or PQ). The frames were read as they are, so colours may look washed out; convert it to SDR (Rec.709) first for a true match.');

  // 1. frames of your video (exact colours)
  const W = o.draft ? Math.round(meta.width / 2 / 2) * 2 : meta.width;
  const H = o.draft ? Math.round((W * meta.height) / meta.width / 2) * 2 : meta.height;
  let n = fs.existsSync(dPlate) ? fs.readdirSync(dPlate).filter((f) => f.endsWith('.png')).length : 0;
  if (prev.stamp !== stamp || !n) {
    fs.rmSync(dPlate, {recursive: true, force: true});
    fs.rmSync(dMatte, {recursive: true, force: true});
    fs.rmSync(path.join(out, 'frames'), {recursive: true, force: true});
    log(`  video: ${path.basename(video)} ${meta.width}x${meta.height} ${fps} fps, using ${seconds.toFixed(2)} s from ${P.start || 0} s`);
    n = await extract({video, dir: dPlate, start: P.start || 0, seconds, width: o.draft ? W : null, height: o.draft ? H : null});
    writeJson(path.join(out, 'plate_src.json'), {stamp, frames: n, fps, width: meta.width, height: meta.height});
  }
  const first = path.join(dPlate, 'p_00001.png');

  // 2. the person matte and the face box
  let matteDir = null, face = Array.isArray(P.face) ? P.face.map((v) => (o.draft ? v / (meta.width / W) : v)) : null;
  if (P.matte && P.matte !== 'auto' && P.matte !== true) {
    matteDir = path.isAbsolute(P.matte) ? P.matte : path.join(shot.dir, P.matte);
    if (!fs.existsSync(matteDir)) throw new Error(`The matte folder ${P.matte} was not found.`);
  } else if (P.person === false) {
    notes.push('- The shot says there is no person in this video ("person": false), so no matte was made and the face rule was not checked.');
  } else if (P.matte !== false && hasSwift()) {
    const have = fs.existsSync(dMatte) ? fs.readdirSync(dMatte).filter((f) => f.endsWith('.png')).length : 0;
    const vj = path.join(out, 'vision.json');
    if (!have || !fs.existsSync(vj)) {
      log('  person: making the matte and finding the face (Apple Vision)');
      const clip = path.join(out, 'plate_clip.mp4'); // the same frames as a small video, so matte frame k = plate frame k
      await ffmpeg(['-y', '-framerate', String(fps), '-start_number', '1', '-i', path.join(dPlate, 'p_%05d.png'), '-vf', 'format=yuv420p', '-c:v', 'libx264', '-crf', '12', '-preset', 'fast', clip]);
      const v = visionPerson(clip, dMatte, W, log);
      writeJson(vj, v);
      fs.rmSync(clip, {force: true});
    }
    const v = readJson(vj, {});
    if (fs.existsSync(dMatte) && fs.readdirSync(dMatte).some((f) => f.endsWith('.png'))) matteDir = dMatte;
    if (!face && v.face) face = v.face;
  }
  log(`  person: matte ${matteDir ? 'ready' : 'none (the render will lie on top of the person)'}, face box ${face ? face.map(Math.round).join(',') : 'unknown'}`);

  // 3. the render, through the matched camera, on a transparent layer
  const resolved = JSON.parse(JSON.stringify(shot.spec));
  resolved.render = {...(resolved.render || {}), size: [W, H], fps, seconds: n / fps, transparent: true};
  resolved.plate = {...P, first_frame: first};
  if (o.draft) { // pixel positions in the shot are written for the full-size video
    const k = W / meta.width;
    for (const s of resolved.steps || []) {
      if (Array.isArray(s.px)) s.px = s.px.map((v) => v * k);
      for (const L of s.lamps || []) if (Array.isArray(L.px)) L.px = L.px.map((v) => v * k);
    }
  }
  const rs = path.join(out, 'shot.resolved.json');
  writeJson(rs, resolved);
  const r = await renderShot({...shot, file: rs, spec: resolved}, {...o, out, plate: true, dir: shot.dir, scale: null, draft: false, samples: o.draft ? (o.samples || 24) : o.samples, firstFrame: first, noVideo: true});
  if (r.error) return r;

  // 4. layer: video, then render, then the person's own pixels back on top
  log('  layering the render into the video');
  fs.rmSync(dComp, {recursive: true, force: true});
  const args = ['comp', '--plate', dPlate, '--cg', path.join(out, 'frames'), '--out', dComp, '--report', path.join(out, 'plate.json'), '--sheet', path.join(out, 'sheet.jpg'),
    '--grain', String(P.grain ?? 0.012), '--gain', String(P.gain ?? 1), '--lift', String(P.lift ?? 0)];
  if (matteDir) args.push('--matte', matteDir);
  if (face) args.push('--face', face.join(','));
  const c = await blenderJob(args, {logFile: path.join(out, 'comp.log'), log: () => {}});
  if (c.error) return {ok: false, error: c.error, out};
  const {facts, plate} = loadFacts(out);
  if (plate) { plate.person = P.person !== false; writeJson(path.join(out, 'plate.json'), plate); }
  const res = check(facts, {plate, budget: shot.spec.render?.budget});
  let mp4 = null;
  if (findFfmpeg()) {
    mp4 = path.join(out, `${shot.name}${o.draft ? '_draft' : ''}.mp4`);
    notes.push('- The person pixels are identical to your video in the frames in out/comp (PNG). The mp4 is one H.264 encode of those frames (near-lossless, crf 15), like any export from an editor.');
    const tmpA = path.join(out, 'audio.m4a');
    let audio = null;
    if (meta.audio) {
      try {
        await ffmpeg(['-y', '-ss', String(P.start || 0), '-i', video, '-t', String(n / fps), '-vn', '-c:a', 'aac', '-b:a', '192k', tmpA]);
        audio = tmpA;
      } catch {}
    }
    await encode({pattern: path.join(dComp, 'c_%05d.png'), fps, out: mp4, audioFrom: audio, crf: 15});
    fs.rmSync(tmpA, {force: true});
    const v = probeVideo(mp4);
    if (v) {
      if (v.frames !== n) res.errors.push({code: 'video-frames', msg: `The mp4 has ${v.frames} frames but ${n} were composited. Render again (frames on disk are reused).`});
      if (!v.bt709) res.errors.push({code: 'video-colour', msg: `The mp4 colour tags are ${v.tags}, not yuv420p / tv / BT.709. Use the kit's encoder (render again).`});
      res.info.push(`video: ${v.width}x${v.height}, ${v.frames} frames at ${v.fps} fps, ${v.tags}`);
      res.ok = res.errors.length === 0;
    }
    if (o.layer) {
      const mov = path.join(out, `${shot.name}_layer.mov`);
      await ffmpeg(['-y', '-framerate', String(fps), '-start_number', '1', '-i', path.join(out, 'frames', 'f_%05d.png'), '-c:v', 'prores_ks', '-profile:v', '4444', '-pix_fmt', 'yuva444p10le', mov]);
      notes.push(`- transparent layer for an editor: ${path.basename(mov)} (it does NOT go behind you by itself; the mp4 does)`);
    }
  }
  fs.writeFileSync(path.join(out, 'report.md'), report(shot.name, res, facts, [...notes, mp4 ? `- video: ${path.basename(mp4)}` : '- no mp4 (ffmpeg not found); frames are in out/comp']));
  return {ok: res.ok, out, facts, plate, check: res, mp4, frames: n};
}
