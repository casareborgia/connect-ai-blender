// Self-check. Reads what Blender measured (out/facts.json, and out/plate.json for camera-match shots) and says every problem
// as a sentence someone can act on. ERROR = do not ship this render. advice = look at it once.
import fs from 'node:fs';
import path from 'node:path';

const pct = (v) => (v * 100).toFixed(v < 0.1 ? 1 : 0) + '%';
const frameNo = (file) => Number((/(\d+)\D*$/.exec(file || '') || [])[1] || 0);
const ranges = (nums) => {
  const s = [...new Set(nums)].sort((a, b) => a - b);
  const out = [];
  for (let i = 0; i < s.length; i++) {
    let j = i;
    while (j + 1 < s.length && s[j + 1] === s[j] + 1) j++;
    out.push(i === j ? `${s[i]}` : `${s[i]}-${s[j]}`);
    i = j;
  }
  return out.join(', ');
};

export const LIMITS = {
  black: 0.012,        // mean brightness under this = a black frame
  emptyCover: 0.001,   // a transparent render covering less than this = an empty frame
  clipped: 0.08,       // more than this share of pure white pixels = blown out
  dim: 0.035,          // whole picture darker than this (but not black) = hard to see
  small: 0.04,         // subject smaller than this share of the frame = reads as unfinished
  jump: 0.55,          // brightness dropping by more than this from one frame to the next = suspicious
  brandPx1080: 18,     // in-scene brand text lower than this (at 1080p) cannot be read
  secPerFrame: 30,     // default time budget per frame
  samplesLow: 16, samplesHigh: 512,
};

export function check(facts, {plate = null, budget = null, planned = null} = {}) {
  const errors = [], advice = [], info = [];
  const E = (code, msg) => errors.push({code, msg});
  const A = (code, msg) => advice.push({code, msg});
  if (!facts) {
    E('no-facts', 'There is no out/facts.json yet. Run "render" first.');
    return {ok: false, errors, advice, info};
  }
  const [W, H] = facts.size || [1920, 1080];
  const stats = (facts.frame_stats || []).filter((s) => !s.error);
  const broken = (facts.frame_stats || []).filter((s) => s.error);
  if (broken.length) E('unreadable', `${broken.length} frame file(s) cannot be read (${broken.slice(0, 3).map((b) => b.file).join(', ')}). Render them again: render --frames ${ranges(broken.map((b) => frameNo(b.file)))}.`);

  // ---- frames that are simply wrong
  const transparent = !!facts.transparent;
  const black = [], empty = [], nan = [];
  const isBlack = (s) => (transparent ? s.coverage < LIMITS.emptyCover : s.mean < LIMITS.black && s.max < 0.06);
  for (const s of stats) {
    if (s.nan) nan.push(frameNo(s.file));
    if (isBlack(s)) (transparent ? empty : black).push(frameNo(s.file));
  }
  // A shot may open or close on black on purpose (letters rising out of the floor, a build from nothing). That looks like a slow
  // start: the first lit frame is still dim. A failed GPU looks different: full brightness, then black in one step.
  const lit = stats.filter((s) => !isBlack(s)).map((s) => (transparent ? s.coverage : s.mean)).sort((a, b) => a - b);
  const med = lit.length ? lit[Math.floor(lit.length / 2)] : 0;
  const val = (s) => (transparent ? s.coverage : s.mean);
  const soft = [];
  if (lit.length && (black.length || empty.length)) {
    let a = 0;
    while (a < stats.length && isBlack(stats[a])) a++;
    if (a > 0 && a < stats.length && val(stats[a]) < med * 0.4) soft.push(...stats.slice(0, a).map((s) => frameNo(s.file)));
    let b = stats.length - 1;
    while (b >= 0 && isBlack(stats[b])) b--;
    if (b < stats.length - 1 && b >= 0 && val(stats[b]) < med * 0.4) soft.push(...stats.slice(b + 1).map((s) => frameNo(s.file)));
  }
  if (soft.length) {
    for (const list of [black, empty]) for (const f of soft) { const i = list.indexOf(f); if (i >= 0) list.splice(i, 1); }
    if (!plate) A('black-edge', `Frame ${ranges(soft)} ${soft.length > 1 ? 'are' : 'is'} ${transparent ? 'empty' : 'black'}, and the picture comes in slowly after that, so this looks like a reveal. If it is not on purpose, start the move earlier.`);
  }
  if (black.length) E('black-frame', `Frame ${ranges(black)} ${black.length > 1 ? 'are' : 'is'} black. On Apple GPUs this happens when two renders run at once and the GPU resets without an error. Render again, alone: render --frames ${ranges(black)}.`);
  if (empty.length && !plate) E('empty-frame', `Frame ${ranges(empty)} ${empty.length > 1 ? 'are' : 'is'} empty: nothing of the render is in the picture. Check the camera target, or render again: render --frames ${ranges(empty)}.`);
  if (nan.length) E('nan', `Frame ${ranges(nan)} has broken pixel values (NaN). Render again with --frames ${ranges(nan)}; if it repeats, a material has a division by zero.`);

  // ---- frames missing
  const want = planned ?? (facts.frames ? facts.frames[1] - facts.frames[0] + 1 : stats.length);
  if (planned !== 0 && stats.length < want) A('partial', `${stats.length} of ${want} frames are on disk. Run "render" again to finish; frames already rendered are kept.`);

  // ---- sudden jumps (a frame much darker than both neighbours)
  const jumps = [];
  for (let i = 1; i + 1 < stats.length; i++) {
    const a = stats[i - 1].mean, b = stats[i].mean, c = stats[i + 1].mean;
    if (a > 0.02 && c > 0.02 && b < a * (1 - LIMITS.jump) && b < c * (1 - LIMITS.jump)) jumps.push(frameNo(stats[i].file));
  }
  if (jumps.length) E('flicker', `Frame ${ranges(jumps)} is far darker than the frames before and after it. That is a failed frame, not a lighting choice. Render again: render --frames ${ranges(jumps)}.`);

  // ---- exposure
  if (stats.length && !black.length) {
    const mean = stats.reduce((a, s) => a + s.mean, 0) / stats.length;
    const clip = Math.max(...stats.map((s) => s.clipped));
    if (clip > LIMITS.clipped) A('blown-out', `${pct(clip)} of the brightest frame is pure white. Lower the light "power", or add {"use": "look/color", "exposure": -0.7}.`);
    const litMean = stats.reduce((a, s) => a + s.mean / Math.max(0.02, 1 - (s.dark ?? 0)), 0) / stats.length;   // a dark stage is fine if what is lit is lit
    if (litMean < LIMITS.dim * 2 && !transparent) A('dim', `What is lit in the picture is still very dark (${pct(litMean)} brightness there). If the subject is hard to see, raise the light "power" or add a fill.`);
    info.push(`average brightness ${pct(mean)}, brightest frame ${pct(clip)} pure white`);
  }

  // ---- the subject on screen
  const rows = facts.ends_matter ? (facts.screen || []).slice(-1) : facts.screen || [];   // falling and rising things are judged where they end up
  let smallest = null;
  for (const row of rows) {
    let ux0 = Infinity, uy0 = Infinity, ux1 = -Infinity, uy1 = -Infinity, any = false;
    for (const [id, s] of Object.entries(row.subjects || {})) {
      const [x0, y0, x1, y1] = s.box;
      const w = Math.max(0, Math.min(W, x1) - Math.max(0, x0)), h = Math.max(0, Math.min(H, y1) - Math.max(0, y0));
      const full = Math.max(1, (x1 - x0) * (y1 - y0));
      if (w * h === 0) E('out-of-frame', `"${id}" is not in the picture at frame ${row.frame}. Point the camera at it ("target": "${id}") or move it.`);
      else if (!s.behind && (w * h) / full < 0.6) A('cut-off', `"${id}" is cut by the edge of the frame at frame ${row.frame} (${pct((w * h) / full)} of it is inside). If that is not on purpose, lower the camera "fill".`);
      if (w * h > 0) { ux0 = Math.min(ux0, Math.max(0, x0)); uy0 = Math.min(uy0, Math.max(0, y0)); ux1 = Math.max(ux1, Math.min(W, x1)); uy1 = Math.max(uy1, Math.min(H, y1)); any = true; }
    }
    // "small" is about everything the shot is about, taken together: four objects in a row fill the frame even if each is small
    if (any) {
      const area = ((ux1 - ux0) * (uy1 - uy0)) / (W * H), span = Math.max((ux1 - ux0) / W, (uy1 - uy0) / H);
      if (area < LIMITS.small && span < 0.3 && (!smallest || area < smallest.area)) smallest = {area, frame: row.frame, ids: Object.keys(row.subjects)};
    }
    for (const [id, s] of Object.entries(row.brand || {})) {
      const hpx = (s.box[3] - s.box[1]) * (1080 / H);
      const inside = s.box[2] > 0 && s.box[0] < W && s.box[3] > 0 && s.box[1] < H;
      if (inside && hpx < LIMITS.brandPx1080) A('brand-small', `The text "${id}" is ${hpx.toFixed(0)} px tall at frame ${row.frame} (measured for 1080p). Under ${LIMITS.brandPx1080} px it cannot be read: make it larger or bring the camera closer.`);
    }
  }
  if (smallest) {
    const what = smallest.ids.length === 1 ? `"${smallest.ids[0]}" takes` : 'The subjects together take';
    // in your own video a far, small object can be the point (a prop on a shelf): name the right knob
    if (plate) A('small', `${what} only ${pct(smallest.area)} of the frame. If it should read as a main object, make it larger with plate/place "size" or bring it closer with "depth".`);
    else A('small', `${what} only ${pct(smallest.area)} of the frame at frame ${smallest.frame}. Small reads as unfinished: raise the camera "fill" (0.6 to 0.8 for a hero object).`);
  }

  // ---- standing in the floor
  for (const [id, z] of Object.entries(facts.ground || {})) {
    if (z < -0.03) A('sunk', `"${id}" reaches ${(-z * 100).toFixed(0)} cm below the floor on the last frame. Lift it ("at": [x, y, ${(-z).toFixed(2)}]) unless that is on purpose.`);
  }

  // ---- time and settings
  const times = (facts.render_times || []).filter((t) => !t.skipped);
  if (times.length) {
    const sorted = times.map((t) => t.s).sort((a, b) => a - b);
    const med = sorted[Math.floor(sorted.length / 2)];
    const lim = budget ?? LIMITS.secPerFrame;
    info.push(`render time ${med.toFixed(1)} s per frame (median), ${facts.render_total_s} s in all, on ${facts.device}`);
    if (med > lim) {
      const s = facts.samples || 96;
      A('slow', `A frame takes ${med.toFixed(0)} s (your budget is ${lim} s). ${s > 48 ? `Lower "samples" from ${s} to ${Math.max(32, Math.round(s / 2))}` : 'Render at "scale": 0.5 for drafts'}${facts.volume ? ', or lower the haze density (air is slow to render)' : ''}.`);
    }
  }
  if (/^cpu/.test(facts.device || '') && facts.engine === 'CYCLES') A('cpu', `This was rendered on the CPU (${facts.device}). With a GPU the same frame is many times faster; on a Mac use Blender for Apple Silicon.`);
  if (facts.engine === 'CYCLES') {
    if (facts.samples < LIMITS.samplesLow) A('samples-low', `"samples": ${facts.samples} is draft quality: expect grain and blotches. Use 64 to 128 for a final.`);
    if (facts.samples > LIMITS.samplesHigh) A('samples-high', `"samples": ${facts.samples} is more than the denoiser needs. 128 to 256 looks the same and renders faster.`);
  }
  for (const n of facts.notes || []) A('note', n);
  if (facts.physics?.still_moving_at_end > 0 === false && facts.physics?.fallen_at_end != null) info.push(`${facts.physics.fallen_at_end} of ${facts.physics.pieces} dominoes down at the end`);
  const noLic = (facts.assets || []).filter((a) => a.use === 'model' && (!a.license || a.license === 'not stated'));
  if (noLic.length && !(facts.notes || []).some((n) => /license/.test(n))) A('license', `${noLic.map((a) => a.file).join(', ')}: no licence is written in the shot. Use only files you may use (CC0, your own) and write "license".`);

  // ---- camera match: the person in the video
  if (plate) {
    if (plate.face_overlap_px_max > 0) E('face', `The render shows inside the face area in ${plate.face_overlap_frames} frame(s) (up to ${plate.face_overlap_px_max} px). Nothing may lie on the face: move the object with plate/place "px", or make it smaller.`);
    else if (plate.face_behind_px_max > 0) A('behind-face', `The render passes behind the face (${plate.face_behind_px_max} px are hidden there). It is not on the face, but hair edges are where a matte is weakest: beside the head is safer.`);
    if (plate.person_changed_px_max > 0) E('person-pixels', `${plate.person_changed_px_max} pixels of the person differ from the original video. The person must be copied untouched; this is a bug in the layering, please report it.`);
    const person = plate.person !== false;   // "person": false in the shot = a video with nobody in it
    if (person && !plate.matte_frames) E('no-matte', 'There is no person matte, so the render lies on top of everything, the person too, and nothing protects them. On a Mac the matte is made for you; elsewhere give one with --matte <folder>. If nobody is in the video, say so in the shot: "plate": {"person": false}.');
    else if (plate.matte_missing_frames > 0) E('matte-short', `${plate.matte_missing_frames} frame(s) have no matte, so the person is not protected there. Make the matte for the whole part (it has ${plate.matte_frames} frames, the video part has ${plate.frames}).`);
    if (plate.cg_hidden_frames > 0) A('hidden', `In ${plate.cg_hidden_frames} frame(s) the render is completely hidden (behind the person, or outside the frame). Move it with plate/place "px".`);
    if (plate.cg_behind_person_share_max > 0.6) A('mostly-hidden', `Up to ${pct(plate.cg_behind_person_share_max)} of the render is behind the person. Move it further to the side so it reads.`);
    if (person && plate.face == null) E('no-face-box', 'No face box was given, so the rule "nothing on the face" could not be checked. On a Mac it is measured for you; elsewhere pass --face x,y,w,h (the area the face stays in, in video pixels).');
    info.push(`render visible on ${pct(plate.cg_visible_min)} to ${pct(plate.cg_visible_max)} of the frame; person pixels changed: ${plate.person_changed_px_max}; render seen inside the face area: ${plate.face_overlap_px_max} px`);
  }
  return {ok: errors.length === 0, errors, advice, info};
}

export function report(name, r, facts, extra = []) {
  const L = [`# ${name}: ${r.ok ? 'PASS' : 'FAIL'}`, ''];
  L.push(`${r.errors.length} error, ${r.advice.length} advice`, '');
  if (r.errors.length) L.push('## Errors (fix these)', ...r.errors.map((e) => `- ${e.msg}`), '');
  if (r.advice.length) L.push('## Advice (look once)', ...r.advice.map((e) => `- ${e.msg}`), '');
  L.push('## Measured', ...r.info.map((i) => `- ${i}`));
  if (facts) {
    L.push(`- ${facts.size?.join(' x ')} px, ${facts.fps} fps, frames ${facts.frames?.join(' to ')}, ${facts.engine} ${facts.samples} samples, Blender ${facts.blender}`);
    L.push(`- recipes: ${(facts.recipes || []).join(', ')}`);
    if (facts.assets?.length) L.push(`- files used: ${facts.assets.map((a) => `${a.file} (${a.use}${a.license ? ', ' + a.license : ''})`).join('; ')}`);
  }
  L.push(...extra, '');
  return L.join('\n');
}

export function loadFacts(outDir) {
  const read = (f) => {
    try { return JSON.parse(fs.readFileSync(path.join(outDir, f), 'utf8')); } catch { return null; }
  };
  return {facts: read('facts.json'), plate: read('plate.json')};
}
