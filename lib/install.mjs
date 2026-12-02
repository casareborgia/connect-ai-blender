// Skill installer: copies the kit to a permanent runtime folder (~/.connect-ai/connect-ai-blender/<version>/)
// and installs skill/ into each agent's skills folder with the runtime path pinned in SKILL.md.
// Same pattern as CONNECT AI LAB kits (MIT): marker file, no symlinks on the path, remove only our own folder.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {spawnSync} from 'node:child_process';
import {KIT, KIT_NAME, REPO} from './blender.mjs';

const MARKER = '.connect-ai-blender.json';
const VERSION = (() => {
  try { return JSON.parse(fs.readFileSync(path.join(KIT, 'package.json'), 'utf8')).version; } catch { return '0.0.0'; }
})();

// ---------- the runtime: a copy of the kit that stays ----------
// npx keeps its download in a cache folder that npm may clean at any time. The skill must not point there.
// install copies the kit to ~/.connect-ai/connect-ai-blender/<version>/ (or $CONNECT_AI_HOME/...),
// and the installed skill calls that folder's bin/cli.mjs by its full path.
export const runtimeRoot = ({home = os.homedir(), env = process.env} = {}) => path.join(env.CONNECT_AI_HOME || path.join(home, '.connect-ai'), KIT_NAME);
export const inNpxCache = (dir) => /[\\/]_npx[\\/]/.test(dir);

// which commit this copy came from: the npx lock (github install), a git checkout, or the version tag
export function sourceRef(kit = KIT) {
  for (const lf of [path.join(kit, '..', '.package-lock.json'), path.join(kit, '..', '..', 'package-lock.json')]) {
    try {
      const lock = JSON.parse(fs.readFileSync(lf, 'utf8'));
      const r = lock.packages?.['node_modules/' + KIT_NAME]?.resolved || '';
      const m = r.match(/#([0-9a-f]{40})$/);
      if (m) return m[1];
    } catch {}
  }
  try {
    if (fs.existsSync(path.join(kit, '.git'))) {
      const r = spawnSync('git', ['-C', kit, 'rev-parse', 'HEAD'], {encoding: 'utf8', timeout: 5000});
      if (r.status === 0 && /^[0-9a-f]{40}$/.test(r.stdout.trim())) return r.stdout.trim();
    }
  } catch {}
  return 'v' + VERSION;
}

export function agentTable({home = os.homedir(), env = process.env} = {}) {
  const claude = env.CLAUDE_CONFIG_DIR || path.join(home, '.claude');
  const codex = env.CODEX_HOME || path.join(home, '.codex');
  const shared = path.join(home, '.agents', 'skills');
  return [
    {key: 'claude', label: 'Claude Code', detect: [claude], skills: path.join(claude, 'skills')},
    {key: 'codex', label: 'Codex', detect: [codex], skills: shared},
    {key: 'codex-home', label: 'Codex (~/.codex)', detect: [codex], skills: path.join(codex, 'skills')},
    {key: 'cursor', label: 'Cursor', detect: [path.join(home, '.cursor')], skills: path.join(home, '.cursor', 'skills')},
    {key: 'antigravity', label: 'Antigravity', detect: [path.join(home, '.gemini', 'config'), path.join(home, '.gemini', 'antigravity'), path.join(home, '.antigravity')], skills: path.join(home, '.gemini', 'config', 'skills')},
    {key: 'gemini', label: 'Gemini CLI', detect: [path.join(home, '.gemini', 'settings.json')], skills: shared},
  ];
}
const exists = (p) => {
  try { fs.lstatSync(p); return true; } catch { return false; }
};
const isLink = (p) => {
  try { return fs.lstatSync(p).isSymbolicLink(); } catch { return false; }
};
function linkOnPath(dest, home) {
  let p = path.resolve(dest);
  const stop = path.resolve(home);
  for (let i = 0; i < 12 && p !== stop && p !== path.dirname(p); i++) {
    if (isLink(p)) return p;
    p = path.dirname(p);
  }
  return '';
}
const mine = (dir) => {
  try { return JSON.parse(fs.readFileSync(path.join(dir, MARKER), 'utf8')).package === KIT_NAME; } catch { return false; }
};
const SKIP_DIRS = new Set(['__pycache__', 'node_modules', '.git']);
const SKIP_EXAMPLE_DIRS = new Set(['models', 'out', 'out-9x16']);
function copyDir(src, dst, {skipExampleOutputs = false} = {}) {
  fs.mkdirSync(dst, {recursive: true});
  let n = 0;
  for (const e of fs.readdirSync(src, {withFileTypes: true})) {
    if (e.name === '.DS_Store' || e.name.endsWith('.pyc')) continue;
    const s = path.join(src, e.name), d = path.join(dst, e.name);
    if (e.isDirectory()) {
      if (SKIP_DIRS.has(e.name)) continue;
      if (skipExampleOutputs && SKIP_EXAMPLE_DIRS.has(e.name)) continue;
      n += copyDir(s, d, {skipExampleOutputs});
    } else if (e.isFile()) {
      fs.copyFileSync(s, d);
      n++;
    }
  }
  return n;
}

export function installRuntime({home = os.homedir(), env = process.env, kit = KIT, log = console.log, dryRun = false} = {}) {
  const pkg = JSON.parse(fs.readFileSync(path.join(kit, 'package.json'), 'utf8'));
  const ver = pkg.version || VERSION;
  const dir = path.join(runtimeRoot({home, env}), ver);
  const bin = path.join(dir, 'bin', 'cli.mjs');
  const ref = sourceRef(kit);
  if (linkOnPath(dir, home)) throw new Error(`${dir} has a symbolic link on its path: refusing to write there.`);
  if (dryRun) { log(`  runtime: ${dir}  (dry run)`); return {dir, bin, ref, dry: true}; }
  if (path.resolve(kit) !== path.resolve(dir)) {
    fs.rmSync(dir, {recursive: true, force: true});
    fs.mkdirSync(dir, {recursive: true});
    const entries = [...new Set([...(pkg.files || []), 'package.json'])].filter((f) => f && !f.startsWith('!'));
    for (const f of entries) {
      const rel = f.replace(/\/$/, '');
      const s = path.join(kit, rel);
      if (!fs.existsSync(s)) continue;
      const d = path.join(dir, rel);
      if (fs.statSync(s).isDirectory()) copyDir(s, d, {skipExampleOutputs: rel === 'examples'});
      else { fs.mkdirSync(path.dirname(d), {recursive: true}); fs.copyFileSync(s, d); }
    }
    log(`  runtime: ${dir}`);
  } else {
    log(`  runtime: ${dir}  (already there)`);
  }
  fs.writeFileSync(path.join(dir, '.runtime.json'), JSON.stringify({package: KIT_NAME, version: ver, ref, from: inNpxCache(kit) ? 'npx' : 'folder', made: new Date().toISOString()}, null, 2) + '\n');
  return {dir, bin, ref};
}

function targets({agent = 'all', dir = null, project = false, home = os.homedir(), env = process.env} = {}) {
  const table = agentTable({home, env});
  let picked = [];
  if (dir) picked.push({label: 'folder you gave', skills: path.resolve(dir)});
  if (project) picked.push({label: 'this project', skills: path.join(process.cwd(), '.claude', 'skills')});
  if (!picked.length) {
    let keys = agent === 'all' ? table.filter((a) => a.detect.some(exists)).map((a) => a.key) : agent.split(',').map((k) => k.trim().toLowerCase()).filter(Boolean);
    const unknown = agent === 'all' ? [] : keys.filter((k) => !table.some((a) => a.key === k));
    if (unknown.length) throw new Error(`unknown agent: ${unknown.join(', ')}. Use ${table.map((a) => a.key).join(', ')}, or --dir <folder>.`);
    if (agent === 'all' && !keys.length) {
      // Fresh computer: no agent folder yet. Detect caller env or install for the three main agents.
      const caller = env.CLAUDECODE ? 'claude' : Object.keys(env).some((k) => k.startsWith('CODEX_')) ? 'codex'
        : Object.keys(env).some((k) => /^ANTIGRAVITY|^GEMINI_CLI/.test(k)) ? 'antigravity' : '';
      keys = caller ? [caller] : ['antigravity', 'claude', 'codex'];
    }
    picked = keys.map((k) => table.find((a) => a.key === k)).filter(Boolean);
  }
  const merged = [];
  for (const p of picked) {
    const hit = merged.find((m) => m.skills === p.skills);
    if (hit) hit.label += ', ' + p.label;
    else merged.push({...p});
  }
  return merged.map((m) => ({...m, dest: path.join(m.skills, KIT_NAME)}));
}

// Pin the permanent runtime path right inside SKILL.md so the agent never depends on npm's ephemeral _npx cache.
export function pinSkill(skillMd, {bin, fallback, kit}) {
  const cleanBin = String(bin).replace(/\\/g, '/');
  const cleanKit = kit ? String(kit).replace(/\\/g, '/') : '';
  const where = cleanKit ? ` The kit folder (\`<kit>\` below) is \`${cleanKit}\`.` : '';
  const block = `<!-- connect-ai-blender:runtime -->\nOn this computer the kit runs as: \`node "${cleanBin}"\`. If that file is gone, use \`${fallback}\`.${where}\n<!-- /connect-ai-blender:runtime -->`;
  return /<!-- connect-ai-blender:runtime -->[\s\S]*?<!-- \/connect-ai-blender:runtime -->/.test(skillMd)
    ? skillMd.replace(/<!-- connect-ai-blender:runtime -->[\s\S]*?<!-- \/connect-ai-blender:runtime -->/, block)
    : skillMd;
}

export function installSkill({agent, dir, project, dryRun, log = console.log, home = os.homedir(), env = process.env, runtime = true, kit = KIT} = {}) {
  const ver = JSON.parse(fs.readFileSync(path.join(kit, 'package.json'), 'utf8')).version;
  const list = targets({agent, dir, project, home, env});
  if (!list.length) { log('No agent found. Use --agent claude|codex|cursor|antigravity|gemini or --dir <folder>.'); return list; }
  const rt = runtime ? installRuntime({home, env, kit, log, dryRun}) : {dir: kit, bin: path.join(kit, 'bin', 'cli.mjs'), ref: sourceRef(kit)};
  const fallback = `npx github:${REPO}#${rt.ref}`;
  for (const t of list) {
    let action = !exists(t.dest) ? 'install' : mine(t.dest) ? 'update' : 'skip';
    if (linkOnPath(t.dest, home)) action = 'blocked';
    log(`  ${t.label}: ${t.dest}  ${action}${action === 'skip' ? ' (another folder with this name is there)' : action === 'blocked' ? ' (symbolic link on the path, not touched)' : ''}`);
    t.action = action;
    if (dryRun || action === 'skip' || action === 'blocked') continue;
    if (action === 'update') fs.rmSync(t.dest, {recursive: true, force: true});
    let n = copyDir(path.join(kit, 'skill'), t.dest);
    // the recipe catalog, the community library and NOTICE travel with the skill so the agent can read them without running anything
    for (const [from, name] of [
      [path.join(kit, 'catalog', 'catalog.json'), 'catalog.json'],
      [path.join(kit, 'catalog', 'community.json'), 'community.json'],
      [path.join(kit, 'NOTICE.md'), 'NOTICE.md'],
    ]) {
      if (fs.existsSync(from)) { fs.copyFileSync(from, path.join(t.dest, name)); n++; }
    }
    const skillMd = path.join(t.dest, 'SKILL.md');
    if (fs.existsSync(skillMd)) {
      fs.writeFileSync(skillMd, pinSkill(fs.readFileSync(skillMd, 'utf8'), {bin: rt.bin, fallback, kit: rt.dir}));
    }
    fs.writeFileSync(path.join(t.dest, MARKER), JSON.stringify({
      package: KIT_NAME,
      version: ver,
      kit: rt.dir,
      bin: rt.bin,
      run: `node ${JSON.stringify(rt.bin)}`,
      fallback,
      installedAt: new Date().toISOString(),
    }, null, 2) + '\n');
    log(`    ${n} files`);
    t.done = true;
  }
  return list;
}

export function removeSkill({agent, dir, project, dryRun, log = console.log, home = os.homedir(), env = process.env} = {}) {
  for (const t of targets({agent, dir, project, home, env})) {
    if (!exists(t.dest)) continue;
    const ok = mine(t.dest) && !linkOnPath(t.dest, home);
    log(`  ${t.dest}  ${ok ? 'remove' : 'keep (not ours)'}`);
    if (ok && !dryRun) fs.rmSync(t.dest, {recursive: true, force: true});
  }
}
