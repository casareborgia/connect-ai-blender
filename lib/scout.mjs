// The scout: for one sentence, rank what we already have (our examples, the community library of Blender works) and
// what is out there now (GitHub, read through its API), and say which one to start from. Video first: a thing that
// looks good filmed (light, motion, a camera path) ranks above a tool that is only good to click (UI panels, pipelines).
// Blender add-ons are almost always GPL: those are the "install" lane (the user installs them; we never copy their code).
//
// Browser mode (X and Threads through ELDO or Ego Lite) lives in the skill, because it needs the user's own login and
// a human hand-off; this file is the part that runs anywhere: the library and GitHub-only mode, plus `fetch`, which
// copies only licence-cleared code into a new folder with the licence text and a SOURCES.md note.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {spawnSync, execFileSync} from 'node:child_process';
import {KIT} from './blender.mjs';
import {listExamples} from './examples.mjs';

export const LIBRARY = path.join(KIT, 'catalog', 'community.json');
export const loadLibrary = () => JSON.parse(fs.readFileSync(LIBRARY, 'utf8'));

// --- licences -------------------------------------------------------------------------------------------------------
// read from the licence TEXT, not only the GitHub label (it says NOASSERTION for some real MIT files and for some
// non-commercial ones)
export function spdxFromText(t = '') {
  const s = String(t).replace(/\s+/g, ' ');
  if (!s.trim()) return 'NONE';
  const head = s.slice(0, 400);   // GPL-3.0 mentions "GNU Affero" in section 13: read the title first
  if (/GNU AFFERO GENERAL PUBLIC LICENSE/i.test(head)) return 'AGPL-3.0';
  if (/GNU LESSER GENERAL PUBLIC LICENSE/i.test(head)) return 'LGPL';
  if (/GNU GENERAL PUBLIC LICENSE/i.test(head)) return 'GPL';
  if (/GNU AFFERO GENERAL PUBLIC LICENSE/i.test(s)) return 'AGPL-3.0';
  if (/GNU LESSER GENERAL PUBLIC LICENSE/i.test(s)) return 'LGPL';
  if (/GNU GENERAL PUBLIC LICENSE/i.test(s)) return 'GPL';
  if (/PolyForm Noncommercial/i.test(s)) return 'PolyForm-Noncommercial';
  if (/Source[- ]Available|View[- ]Only/i.test(s)) return 'View-Only';
  if (/NonCommercial|Non-Commercial|not for commercial/i.test(s)) return 'NC';
  if (/CC0 1\.0|Creative Commons Zero|CC0-1\.0|Creative Commons Legal Code\s+CC0/i.test(s)) return 'CC0-1.0';
  if (/Apache License,? Version 2\.0|Apache License\s+Version 2\.0/i.test(s)) return 'Apache-2.0';
  if (/Permission is hereby granted, free of charge, to any person obtaining a copy/i.test(s)) return 'MIT';
  if (/Permission to use, copy, modify, and\/or distribute this software for any purpose with or without fee/i.test(s)) return 'ISC';
  if (/This software is provided 'as-is', without any express or implied warranty/i.test(s) && /altered source versions must be plainly marked/i.test(s)) return 'Zlib';
  if (/Redistribution and use in source and binary forms/i.test(s)) return /Neither the name/i.test(s) ? 'BSD-3-Clause' : 'BSD-2-Clause';
  if (/This is free and unencumbered software released into the public domain/i.test(s)) return 'Unlicense';
  return 'UNKNOWN';
}
export const OK_LICENCES = ['MIT', 'Apache-2.0', 'CC0-1.0', 'ISC', 'Zlib', 'BSD-2-Clause', 'BSD-3-Clause', 'Unlicense'];
// the stop rules: skip, never adapt
export function licenceVerdict(spdx) {
  if (OK_LICENCES.includes(spdx)) return {ok: true};
  const why = {NONE: 'no licence: all rights reserved (you may ask the author)', UNKNOWN: 'licence text not recognised: read it yourself or skip', GPL: 'GPL: install it in Blender yourself and use it; its code is not copied into your project', LGPL: 'LGPL: install it yourself; not copied', 'AGPL-3.0': 'AGPL: skipped', 'PolyForm-Noncommercial': 'non-commercial: skipped', NC: 'non-commercial: skipped', 'View-Only': 'view-only source: skipped'}[spdx];
  return {ok: false, why: why || `${spdx}: not on our list, skipped`};
}
const MEDIA = /\.(blend\d?|glb|gltf|fbx|obj|usdz?|abc|stl|vrm|bin|hdr|exr|ktx2|tiff?|png|jpe?g|webp|avif|gif|mp3|ogg|wav|m4a|flac|mp4|webm|mov|ply|spz|splat|ttf|otf|woff2?)$/i;
const AUDIO = /\.(mp3|ogg|wav|m4a|flac)$/i;
const MODEL = /\.(blend\d?|glb|gltf|fbx|obj|usdz?|abc|stl|vrm|ply|spz|splat)$/i;
const CREDITS = /(^|\/)(CREDITS|NOTICE|ATTRIBUTION|ASSET[-_]?LICENSES?|THIRD[-_]PARTY[^/]*|LICENSING)[^/]*$/i;
const AGENT_FILES = /^(CLAUDE|AGENTS|GEMINI|CODEX)(\.local)?\.md$|^\.(claude|cursor|codex|gemini|windsurf|agents|claude-plugin)$|^\.cursorrules$|^\.windsurfrules$|^copilot-instructions\.md$/i;
// macOS links /tmp and /var into /private; those are the system's, not the repository's
const SYSTEM_LINKS = new Set(['/tmp', '/var', '/etc']);
const IP_WORDS = /non-?commercial|fan (project|game|made)|not affiliated|trademark of|unofficial (remake|port)/i;

// --- words ----------------------------------------------------------------------------------------------------------
// Korean phrases (matched before splitting on spaces) and words -> English Blender terms
const KO_PHRASE = {
  '내 영상': 'camera match video',
  '카메라 매치': 'camera match video',
  '네온 사인': 'neon sign',
  '로우 폴리': 'lowpoly',
  '로우폴리': 'lowpoly',
  '지오메트리 노드': 'geometry nodes',
  '제품 영상': 'product turntable commercial',
};
const KO = {
  '가게': 'shop store diorama', '카페': 'cafe shop diorama', '커피': 'coffee cafe shop', '빵집': 'bakery shop', '편의점': 'shop store night', '상점': 'shop store', '미니어처': 'miniature diorama', '디오라마': 'diorama miniature',
  '비': 'rain', '눈': 'snow winter', '안개': 'haze fog volume', '구름': 'cloud sky', '밤': 'night', '야경': 'night city', '네온': 'neon', '간판': 'sign neon text', '도시': 'city procedural', '건물': 'building architecture', '건축': 'architecture building', '인테리어': 'interior room', '집': 'house building', '방': 'room interior', '마을': 'town village', '부동산': 'house architecture interior',
  '로고': 'logo text', '글자': 'text letters type', '타이포': 'text typography letters', '한글': 'text letters', '이름': 'name text', '인트로': 'intro logo', '오프닝': 'opening intro logo', '채널': 'channel intro logo', '타이틀': 'title text',
  '금': 'gold', '금색': 'gold', '골드': 'gold', '금속': 'metal gold', '유리': 'glass', '대리석': 'marble', '보석': 'jewel gem', '반지': 'ring jewel product', '향수': 'perfume bottle product', '화장품': 'cosmetic bottle product', '시계': 'watch clock product', '제품': 'product turntable', '상품': 'product turntable', '광고': 'product commercial', '병': 'bottle product', '보틀': 'bottle product', '캔': 'can bottle product',
  '프랙탈': 'fractal', '무한': 'fractal infinite', '수학': 'math fractal', '패턴': 'pattern', '추상': 'abstract procedural', '돔': 'dome', '모스크': 'dome islamic',
  '나무': 'tree forest', '숲': 'forest tree', '꽃': 'flower plant', '식물': 'plant nature', '지형': 'terrain landscape', '산': 'mountain terrain', '바다': 'ocean water', '파도': 'wave ocean water', '물': 'water fluid', '섬': 'island', '행성': 'planet space', '우주': 'space planet', '지구': 'earth globe',
  '물리': 'physics simulation', '떨어지는': 'physics drop', '도미노': 'domino physics', '천': 'cloth', '연기': 'smoke fire', '불': 'fire', '폭발': 'explosion physics', '파티클': 'particle',
  '카메라': 'camera', '조명': 'light lighting', '스튜디오': 'studio light', '영화': 'cinematic film', '필름': 'film cinematic', '영상': 'film video', '애니메이션': 'animation', '사이버펑크': 'cyberpunk neon night',
  '캐릭터': 'character', '로봇': 'robot', '자동차': 'car vehicle', '우주선': 'spaceship', '기차': 'train',
  '내영상': 'camera match video', '카메라매치': 'camera match video', '합성': 'composite camera match', '데이터': 'data', '그래프': 'data chart', '지도': 'map',
};
const STOP = new Set('a an the and or of in on at to for with my our your me us it is be make made film show give put let like as by from into over under that this then when every one two'.split(' '));
function stem(w) {
  if (w.length <= 3) return w;
  if (/(ss|us|is|ics|ens)$/.test(w)) return w;
  if (w.endsWith('ies')) return w.slice(0, -3) + 'y';
  if (w.endsWith('oes')) return w.slice(0, -2);
  if (w.endsWith('s')) return w.slice(0, -1);
  return w;
}
export function words(sentence) {
  const s = String(sentence || '').toLowerCase();
  const out = new Set();
  for (const [phrase, en] of Object.entries(KO_PHRASE)) {
    if (s.includes(phrase)) en.split(' ').forEach((e) => out.add(stem(e)));
  }
  for (const w of s.split(/[^a-z0-9가-힣]+/)) {
    if (!w || STOP.has(w)) continue;
    if (/^[a-z0-9]+$/.test(w)) { if (w.length > 2) out.add(stem(w)); continue; }
    // a one-letter word (비, 섬, 밤) only counts at the start of a short word, so 나비 is not rain
    const long = Object.keys(KO).filter((ko) => ko.length > 1 && w.includes(ko));
    const hit = (ko) => (ko.length === 1 ? w.startsWith(ko) && w.length <= 2 && !long.some((l) => l.startsWith(ko)) : long.includes(ko));
    for (const [ko, en] of Object.entries(KO)) if (hit(ko)) en.split(' ').forEach((e) => out.add(stem(e)));
  }
  return [...out];
}
const VIDEO_WORDS = /film|cinematic|render|animation|diorama|ocean|water|particle|world|landscape|forest|planet|space|sunset|night|neon|glass|gold|fire|smoke|cloud|terrain|city|town|building|fractal|camera|shot|trailer|logo|product|procedural/i;
const CLICK_WORDS = /\bui\b|panel|pie menu|hotkey|keymap|exporter|importer|pipeline|batch rename|naming|uv tool|retopo|addon manager/i;

// words that say little about WHAT to make (every request is a film, most are for a shop or brand)
const WEAK = new Set(['film', 'video', 'cinematic', 'shop', 'store', 'brand', 'product', 'text', 'name', 'opening', 'intro', 'light', 'glow', 'ai', 'ad', 'blender', 'render', '3d', 'scene', 'make', 'animation']);
function textScore(want, hay) {
  const h = hay.toLowerCase();
  let s = 0;
  for (const w of want) if (new RegExp(`\\b${w}`).test(h)) s += WEAK.has(w) ? 0.4 : w.length > 4 ? 2 : 1.4;
  return s;
}

// --- 1. what we have ------------------------------------------------------------------------------------------------
export function rankLibrary(sentence, {limit = 8} = {}) {
  const want = words(sentence);
  const ours = listExamples().map((e) => ({
    source: 'ours', id: e.name, title: e.title, what: e.about, license: 'MIT', video: 3,
    hay: [e.name, e.title, e.prompt, e.promptKo, e.tags.join(' ')].join(' '),
    next: `example ${e.name} --copy <folder>  then  render <folder> (and --9x16)`, example: e.folder,
  }));
  const lib = loadLibrary().map((c) => ({
    source: c.use === 'inspired' ? 'prompt' : c.use === 'install' ? 'install' : c.use === 'assets' ? 'assets' : 'library', id: c.id, title: c.title, what: c.what, license: c.use === 'inspired' ? 'idea only' : c.license, assets: c.assets === 'to check' ? 'check' : c.assets, video: c.videoFit || 2,
    hay: [c.title, c.what, c.whatKo, c.say, c.sayKo, c.category, c.categoryTitle, c.prompt || ''].join(' '), viral: c.viral, repo: c.repo, example: c.example,
    next: c.use === 'inspired' ? `write your own from the idea (${c.url || c.repo || c.post || ''}); credit "inspired by ${c.author}"`
      : c.use === 'install' ? `install it in Blender yourself (${c.url || c.repo}), then use it in a scene/script step; never copy its code`
      : c.use === 'assets' ? `get the files from ${c.url || c.repo} (${c.license}); then assets / asset/model`
      : c.repo ? `fetch ${c.repo.replace('https://github.com/', '')} --to <folder>` : `see ${c.url}`,
  }));
  const all = [...ours, ...lib].map((x) => {
    const match = textScore(want, x.hay);
    const assetsPenalty = x.assets === 'check' ? 1 : x.assets === 'strip' ? 0.5 : 0;
    const lane = x.source === 'ours' ? 1.5 : x.source === 'install' ? -0.6 : 0;
    return {...x, match, score: match * 1.0 + (match >= 1.4 ? x.video * 0.8 + lane - assetsPenalty : 0)};
  });
  return all.filter((x) => x.match >= 1.4).sort((a, b) => b.score - a.score).slice(0, limit).map(({hay, ...x}) => x);
}

// --- 2. GitHub-only mode --------------------------------------------------------------------------------------------
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
function hasGh() {
  try { execFileSync('gh', ['auth', 'status'], {stdio: 'ignore'}); return true; } catch { return false; }
}
// one GitHub API GET: through `gh` when it is logged in (5,000 core / 30 search per minute), else plain https
// (60 per hour without a token; set GITHUB_TOKEN for more). Rate limits come back as {limited: seconds}.
async function gh(pathAndQuery, {useGh} = {}) {
  if (useGh) {
    const r = spawnSync('gh', ['api', '-i', pathAndQuery], {maxBuffer: 1 << 27});
    const out = String(r.stdout || '');
    const head = out.split(/\r?\n\r?\n/)[0];
    const body = out.slice(head.length).trim();
    const status = Number((head.match(/^HTTP\/\S+ (\d+)/) || [])[1] || (r.status === 0 ? 200 : 0));
    if (status === 403 || status === 429) {
      const reset = Number((head.match(/x-ratelimit-reset: (\d+)/i) || [])[1] || 0);
      return {limited: reset ? Math.max(1, reset - Math.floor(Date.now() / 1000)) : 60};
    }
    if (status === 404 || status === 422) return {missing: true};
    try { return {data: JSON.parse(body)}; } catch { return {error: String(r.stderr || body).slice(0, 200)}; }
  }
  const headers = {accept: 'application/vnd.github+json', 'user-agent': 'connect-ai-blender-scout'};
  if (process.env.GITHUB_TOKEN) headers.authorization = `Bearer ${process.env.GITHUB_TOKEN}`;
  try {
    const res = await fetch(`https://api.github.com/${pathAndQuery}`, {headers});
    if (res.status === 403 || res.status === 429) {
      const reset = Number(res.headers.get('x-ratelimit-reset') || 0);
      return {limited: reset ? Math.max(1, reset - Math.floor(Date.now() / 1000)) : 60};
    }
    if (res.status === 404 || res.status === 422) return {missing: true};
    return {data: await res.json()};
  } catch (e) {
    return {error: String(e.message || e)};
  }
}
const since = (months) => new Date(Date.now() - months * 30 * 864e5).toISOString().slice(0, 10);
// targeted Blender queries: topics, recent activity, sorted by stars
export function githubQueries(sentence) {
  const w = words(sentence).filter((x) => /^[a-z0-9]+$/.test(x));
  const kw1 = w[0] || '', kw2 = w.slice(0, 2).join(' ');
  return [
    `blender ${kw2} in:name,description,readme stars:>5 pushed:>${since(12)}`,
    `bpy ${kw1} in:name,description,readme pushed:>${since(12)}`,
    `topic:geometry-nodes ${kw1}`,
  ].map((q) => q.replace(/\s+/g, ' ').trim());
}

export async function searchGithub(sentence, {limit = 6, maxQueries = 3, onNote = () => {}} = {}) {
  const useGh = hasGh();
  const notes = [];
  const note = (m) => (notes.push(m), onNote(m));
  const seen = new Map();
  const qs = githubQueries(sentence).slice(0, maxQueries);
  for (const [i, q] of qs.entries()) {
    if (i) await sleep(2100); // search API: 30 a minute with a login, 10 without
    const r = await gh(`search/repositories?q=${encodeURIComponent(q)}&sort=stars&order=desc&per_page=15`, {useGh});
    if (r.limited) { note(`GitHub search rate limit reached: try again in about ${r.limited} s (the library results below still count)`); break; }
    if (r.error) { note(`GitHub search failed: ${r.error}`); break; }
    for (const it of (r.data && r.data.items) || []) if (!seen.has(it.full_name)) seen.set(it.full_name, it);
  }
  const want = words(sentence);
  const pre = [...seen.values()].filter((it) => !it.fork && !it.archived).map((it) => {
    const hay = `${it.name} ${it.description || ''} ${(it.topics || []).join(' ')}`;
    const recency = Math.max(0, 1 - (Date.now() - Date.parse(it.pushed_at)) / (365 * 864e5));
    const video = VIDEO_WORDS.test(hay) ? 3 : CLICK_WORDS.test(hay) ? 1 : 2;
    return {it, hay, video, score: textScore(want, hay) * 1.0 + Math.log10(1 + it.stargazers_count) * 0.5 + recency * 0.5 + video * 0.6};
  }).filter((x) => textScore(want, x.hay) >= 1.4 && !/awesome|prompt|collection|list/i.test(x.it.name)).sort((a, b) => b.score - a.score).slice(0, limit * 2);
  const out = [];
  for (const {it, video, score} of pre) {
    if (out.length >= limit) break;
    const repo = it.full_name;
    // the licence text, not the label
    const lic = await gh(`repos/${repo}/license`, {useGh});
    if (lic.limited) { note(`GitHub API rate limit reached while checking licences: try again in about ${lic.limited} s`); break; }
    const text = lic.data && lic.data.content ? Buffer.from(lic.data.content, 'base64').toString('utf8') : '';
    const spdx = spdxFromText(text);
    const verdict = licenceVerdict(spdx);
    const row = {source: 'found', lane: verdict.ok ? 'adapt' : /^L?GPL/.test(spdx) ? 'install' : 'skip', id: repo, title: it.name, what: (it.description || '').slice(0, 140), license: spdx, licenseOnGitHub: it.license ? it.license.spdx_id : null, stars: it.stargazers_count, pushed: it.pushed_at.slice(0, 10), repo: it.html_url, demo: it.homepage || null, video, score};
    if (!verdict.ok && /^L?GPL$/.test(spdx)) { out.push({...row, source: 'install', score: score - 0.6, next: `install it in Blender yourself (${it.html_url}); its code stays out of your project`}); continue; }
    if (!verdict.ok) { out.push({...row, skip: verdict.why}); continue; }
    // files: build or static, media to check, credits files
    const tree = await gh(`repos/${repo}/git/trees/${it.default_branch}?recursive=1`, {useGh});
    const files = ((tree.data && tree.data.tree) || []).filter((x) => x.type === 'blob' && !/node_modules/.test(x.path)).map((x) => x.path);
    const models = files.filter((f) => MODEL.test(f)).length, audio = files.filter((f) => AUDIO.test(f)).length;
    const media = files.filter((f) => MEDIA.test(f) && !/^(docs?|media|screenshots?)\//i.test(f)).length;
    const credits = files.filter((f) => CREDITS.test(f));
    const readme = await gh(`repos/${repo}/readme`, {useGh});
    const rtext = readme.data && readme.data.content ? Buffer.from(readme.data.content, 'base64').toString('utf8') : '';
    if (IP_WORDS.test(rtext)) { out.push({...row, skip: 'README says non-commercial / fan project / trademark: skipped'}); continue; }
    const assets = !media ? 'none' : 'check';
    out.push({...row, blend: files.filter((f) => /\.blend\d?$/.test(f)).length, assets, assetsNote: media ? `${media} media files (${models} models, ${audio} audio)${credits.length ? ', read ' + credits.slice(0, 3).join(', ') : ', no credits file'}: leave out unless CC0 or own (a .blend can hold textures under other licences)` : 'code only',
      next: `fetch ${repo} --to <folder>`});
  }
  return {mode: useGh ? 'gh' : process.env.GITHUB_TOKEN ? 'https+token' : 'https', queries: qs, results: out, notes};
}

// --- the answer -----------------------------------------------------------------------------------------------------
export async function find(sentence, {offline = false, limit = 6, onNote} = {}) {
  const library = rankLibrary(sentence, {limit});
  const github = offline ? {mode: 'offline', queries: [], results: [], notes: ['offline: library only']} : await searchGithub(sentence, {limit, onNote});
  const usable = github.results.filter((r) => !r.skip && r.source !== 'install');
  const install = github.results.filter((r) => r.source === 'install');
  const ranked = [...library, ...usable].sort((a, b) => b.score - a.score);
  return {sentence, words: words(sentence), library, github, install, best: ranked.find((x) => x.source !== 'install' && x.source !== 'assets') || ranked[0] || null, ranked: ranked.slice(0, limit * 2)};
}

export function formatFind(r) {
  const L = [];
  const cell = (s, n) => String(s ?? '').replace(/\|/g, '/').slice(0, n);
  L.push(`scout: "${r.sentence}"`);
  L.push(`  words: ${r.words.join(', ') || '(none matched: add an English word or two)'}`);
  L.push('');
  L.push('| # | from | what | licence | video | why / next |');
  L.push('|---|---|---|---|---|---|');
  r.ranked.forEach((x, i) => L.push(`| ${i + 1} | ${x.source} | ${cell(x.title, 34)} | ${cell(x.license, 12)}${x.assets && x.assets !== 'none' ? ' (assets: ' + x.assets + ')' : ''} | ${'*'.repeat(x.video || 1)} | ${cell(x.next, 90)} |`));
  if (r.install && r.install.length) {
    L.push('');
    L.push('add-ons to install yourself (GPL: use them in Blender, their code is not copied):');
    for (const s of r.install) L.push(`  - ${s.id} (${s.stars} stars): ${s.repo}`);
  }
  const skipped = r.github.results.filter((x) => x.skip);
  if (skipped.length) {
    L.push('');
    L.push('skipped (stop rules):');
    for (const s of skipped) L.push(`  - ${s.id}: ${s.skip}`);
  }
  for (const n of r.github.notes) L.push(`note: ${n}`);
  L.push('');
  if (r.best) {
    L.push(`start from: ${r.best.title} (${r.best.source})`);
    L.push(`  1. ${r.best.next}`);
    L.push('  2. adapt it to the sentence: the user\'s name, colours, product; keep the author\'s structure and comments');
    L.push('  3. credit it: author, repo or post link, licence in NOTICE.md / SOURCES.md, licence text next to the code');
    L.push('  4. film it: render <folder> --draft, then render <folder> (16:9) and render <folder> --9x16');
    L.push('  5. check: the sheet, then frames / black / framing / colour PASS, then show the video');
  } else L.push('nothing matched: try other words, or browser mode (X / Threads through ELDO or Ego Lite) in the skill');
  return L.join('\n');
}

// --- fetch: copy only licence-cleared code ---------------------------------------------------------------------------
const CODE = /\.(py|osl|json|toml|cfg|ini|md|txt|glsl|m?js|html?)$/i;
export async function fetchRepo(spec, dest, {withAssets = false} = {}) {
  const m = String(spec).replace(/^https?:\/\/github\.com\//, '').replace(/\.git$/, '').match(/^([\w.-]+)\/([\w.-]+)/);
  if (!m) throw new Error(`not a GitHub repo: ${spec} (owner/name or https://github.com/owner/name)`);
  const repo = `${m[1]}/${m[2]}`;
  const to = path.resolve(dest || m[2]);
  // never write through a symbolic link: the target and every folder above it must be real folders
  for (let d = to; d !== path.dirname(d); d = path.dirname(d)) {
    if (fs.existsSync(d) && fs.lstatSync(d).isSymbolicLink() && !SYSTEM_LINKS.has(d)) throw new Error(`${d} is a symbolic link: pick a real folder`);
  }
  if (fs.existsSync(to) && fs.readdirSync(to).length) throw new Error(`${to} is not empty: pick a new folder`);
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'cab-fetch-'));
  try {
    // a shallow clone WITHOUT checkout: files are read straight from the git tree, so no checkout filter, hook or
    // symbolic link in the repository ever acts on this computer. Nothing in it is run.
    const src = path.join(tmp, 'src');
    const git = (args, o = {}) => spawnSync('git', ['-c', 'core.hooksPath=/dev/null', '-C', src, ...args], {maxBuffer: 64e6, timeout: 60000, ...o});
    const c = spawnSync('git', ['-c', 'core.hooksPath=/dev/null', 'clone', '-q', '--depth', '1', '--no-checkout', `https://github.com/${repo}.git`, src], {stdio: ['ignore', 'ignore', 'pipe'], timeout: 120000});
    if (c.error?.code === 'ENOENT') throw new Error('git was not found on this computer. Install git to use "fetch".');
    if (c.status !== 0) throw new Error(`git clone failed: ${String(c.stderr || c.error?.message || '').slice(0, 300)}`);
    const sha = String(git(['rev-parse', 'HEAD']).stdout || '').trim();
    // mode type hash size<TAB>path, for every entry of the tree
    const tree = String(git(['ls-tree', '-r', '-l', '-z', 'HEAD']).stdout || '').split('\0').filter(Boolean).map((line) => {
      const [meta, file] = line.split('\t');
      const [mode, type, hash, size] = meta.trim().split(/\s+/);
      return {mode, type, hash, size: Number(size) || 0, file};
    });
    const blob = (e) => git(['cat-file', 'blob', e.hash]).stdout;
    const top = (re) => tree.find((e) => !e.file.includes('/') && e.type === 'blob' && e.mode !== '120000' && re.test(e.file) && e.size < 2e6);
    const licEntry = top(/^(LICEN[CS]E|COPYING)(\.|$)/i);
    const licFile = licEntry && licEntry.file;
    const text = licEntry ? blob(licEntry).toString('utf8') : '';
    const spdx = spdxFromText(text);
    const v = licenceVerdict(spdx);
    if (!v.ok) throw new Error(`${repo}: ${v.why}. Nothing copied.`);
    const readme = top(/^readme/i);
    if (readme && IP_WORDS.test(blob(readme).toString('utf8'))) throw new Error(`${repo}: README says non-commercial / fan project / trademark. Nothing copied.`);
    const copied = [], left = [];
    const skipDirs = new Set(['.git', 'node_modules', '.github', 'dist', 'build', '__pycache__']);
    for (const e of tree) {
      const r = e.file;
      const parts = r.split('/');
      const n = parts[parts.length - 1];
      if (parts.some((x) => x === '..' || x === '') || path.isAbsolute(r)) { left.push([r, 'unsafe path']); continue; }
      // someone else's instructions for coding agents would be read by YOUR agent as if you wrote them (at any depth)
      if (parts.some((x) => AGENT_FILES.test(x))) { left.push([r, 'instructions for coding agents (your agent would follow them): read them on GitHub instead']); continue; }
      if (parts.slice(0, -1).some((x) => skipDirs.has(x))) { left.push([r, 'build output or tooling']); continue; }
      if (e.mode === '120000') { left.push([r, 'symbolic link']); continue; }
      if (e.type !== 'blob') { left.push([r, 'submodule']); continue; }
      if (MEDIA.test(n) && !withAssets) { left.push([r, 'media: leave out unless it is CC0 or yours (read the credits)']); continue; }
      if (!CODE.test(n) && !MEDIA.test(n)) { left.push([r, 'not code']); continue; }
      if (e.size > 2e6) { left.push([r, 'over 2 MB']); continue; }
      const out = path.join(to, ...parts);
      if (!out.startsWith(to + path.sep)) { left.push([r, 'unsafe path']); continue; }
      fs.mkdirSync(path.dirname(out), {recursive: true});
      fs.writeFileSync(out, blob(e), {flag: 'wx'});
      copied.push(r);
    }
    fs.mkdirSync(to, {recursive: true});
    const licName = `LICENSE-${m[2]}.txt`;
    fs.writeFileSync(path.join(to, licName), text);
    const credits = copied.filter((f) => CREDITS.test(f));
    const lib = (() => { try { return loadLibrary().find((c) => c.repo && c.repo.toLowerCase() === `https://github.com/${repo}`.toLowerCase()); } catch { return null; } })();
    fs.writeFileSync(path.join(to, 'SOURCES.md'), `# Sources

Started from **${repo}** (https://github.com/${repo}), commit ${sha.slice(0, 12)}, fetched ${new Date().toISOString().slice(0, 10)}.

- Licence: ${spdx} (read from the licence text${licFile ? ` \`${licFile}\`` : ''}), copied to \`${licName}\`.
- ${(text.match(/Copyright[^\n]*/i) || ['Copyright line: see the licence'])[0].trim()}
${lib && lib.viral ? `- Viral post: ${lib.viral.url} (${lib.viral.numbers}, recorded ${lib.viral.recorded})\n` : ''}- Keep this file and the licence text with the code. Credit the author in your NOTICE or video description.

## Copied (${copied.length} files)

${copied.map((f) => `- ${f}`).join('\n') || '- (none)'}

## Left out (${left.length})

${left.map(([f, why]) => `- ${f}: ${why}`).join('\n') || '- (none)'}
${credits.length ? `\nRead these before you add any asset back: ${credits.join(', ')}\n` : ''}
Replace left-out models, textures and sounds with your own or CC0 ones (Poly Haven, ambientCG, Kenney, Quaternius), or
with code. Nothing from the repository was run. Read the Python before you run it in Blender: it can do anything
Python can do. Then call it from a scene/script step (see the kit's examples).
`);
    return {repo, sha, license: spdx, to, copied: copied.length, left: left.length};
  } finally {
    fs.rmSync(tmp, {recursive: true, force: true});
  }
}
