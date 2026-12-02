// Find Blender and run it as a program (headless: blender -b). The kit never links to Blender and ships none of its code.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {spawn, spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';

export const KIT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
export const KIT_NAME = 'connect-ai-blender';
export const REPO = 'casareborgia/connect-ai-blender';
export const RUN_PY = path.join(KIT, 'blender', 'run.py');
export const MIN_BLENDER = [4, 2];
export const TESTED_BLENDER = '5.2 LTS';

const exists = (p) => {
  try { return fs.statSync(p).isFile(); } catch { return false; }
};

function macAppBins(appsDir) {
  const found = [];
  try {
    for (const d of fs.readdirSync(appsDir)) {
      if (!/^Blender.*\.app$/i.test(d)) continue;
      const p = path.join(appsDir, d, 'Contents/MacOS/Blender');
      if (exists(p)) found.push(p);
    }
  } catch {}
  return found.sort().reverse();
}

function candidates(env = process.env, home = os.homedir()) {
  const c = [];
  if (env.BLENDER) c.push(env.BLENDER);
  if (env.CAB_BLENDER) c.push(env.CAB_BLENDER);
  if (process.platform === 'darwin') {
    c.push('/Applications/Blender.app/Contents/MacOS/Blender', path.join(home, 'Applications/Blender.app/Contents/MacOS/Blender'));
    c.push(...macAppBins('/Applications'), ...macAppBins(path.join(home, 'Applications')));
    c.push(path.join(home, 'Library/Application Support/Steam/steamapps/common/Blender/Blender.app/Contents/MacOS/Blender'));
  } else if (process.platform === 'win32') {
    for (const base of [env['ProgramFiles'], env['ProgramFiles(x86)'], path.join(env.LOCALAPPDATA || '', 'Programs')].filter(Boolean)) {
      const dir = path.join(base, 'Blender Foundation');
      try {
        for (const d of fs.readdirSync(dir).sort().reverse()) c.push(path.join(dir, d, 'blender.exe'));
      } catch {}
    }
    c.push('C:\\Program Files (x86)\\Steam\\steamapps\\common\\Blender\\blender.exe');
  } else {
    c.push('/usr/bin/blender', '/usr/local/bin/blender', '/snap/bin/blender', path.join(home, 'blender/blender'), '/var/lib/flatpak/exports/bin/org.blender.Blender');
  }
  return c;
}

// on PATH last: a "blender" on PATH can be a wrapper script, which is fine, but a known app path is the surer thing
function onPath(env = process.env) {
  const names = process.platform === 'win32' ? ['blender.exe', 'blender.cmd'] : ['blender'];
  for (const dir of String(env.PATH || '').split(path.delimiter)) {
    for (const n of names) {
      const p = path.join(dir, n);
      if (exists(p)) return p;
    }
  }
  return null;
}

const cmpVer = (a, b) => (a[0] - b[0]) || (a[1] - b[1]) || ((a[2] || 0) - (b[2] || 0));
const meetsMin = (v) => v[0] > MIN_BLENDER[0] || (v[0] === MIN_BLENDER[0] && v[1] >= MIN_BLENDER[1]);

let FOUND;
export function findBlender({env = process.env, fresh = false} = {}) {
  if (FOUND !== undefined && !fresh) return FOUND;
  // explicit BLENDER / CAB_BLENDER override always wins if valid
  const explicit = [env.BLENDER, env.CAB_BLENDER].filter(Boolean);
  const list = [...new Set([...candidates(env), onPath(env)].filter(Boolean))];
  let best = null, fallback = null;
  for (const p of list) {
    if (!exists(p)) continue;
    const r = spawnSync(p, ['--version'], {encoding: 'utf8', timeout: 30000});
    const m = /Blender\s+(\d+)\.(\d+)(?:\.(\d+))?/.exec((r.stdout || '') + (r.stderr || ''));
    if (!m) continue;
    const hit = {path: p, version: [Number(m[1]), Number(m[2]), Number(m[3] || 0)], label: m[0]};
    if (explicit.includes(p)) return (FOUND = hit);
    if (!fallback) fallback = hit;
    if (meetsMin(hit.version) && (!best || cmpVer(hit.version, best.version) > 0)) best = hit;
  }
  return (FOUND = best || fallback);
}

export function needBlender() {
  const b = findBlender();
  if (!b) {
    throw new Error('Blender was not found. Install it from https://www.blender.org/download/ (free), or point to it: BLENDER=/path/to/blender. Then run "doctor".');
  }
  if (b.version[0] < MIN_BLENDER[0] || (b.version[0] === MIN_BLENDER[0] && b.version[1] < MIN_BLENDER[1])) {
    throw new Error(`Blender ${b.version.join('.')} is too old for this kit. It needs ${MIN_BLENDER.join('.')} or newer and is tested on ${TESTED_BLENDER}.`);
  }
  return b;
}

// One render at a time on one computer. Two GPU renders at once can reset the GPU and leave black frames without any error.
export function lockPath(env = process.env) {
  return env.CAB_LOCK || path.join(os.tmpdir(), 'connect-ai-blender.lock');
}
const alive = (pid) => {
  try { process.kill(pid, 0); return true; } catch (e) { return e.code === 'EPERM'; }
};
const CHILDREN = new Set();   // Blender processes we started: on Ctrl-C they are stopped before the lock is given back

// Only one process at a time may decide that a lock is stale and remove it (otherwise two could each remove the other's new lock).
function breakStale(lp) {
  const br = lp + '.break';
  try {
    const st = fs.statSync(br);
    if (Date.now() - st.mtimeMs > 15000) fs.unlinkSync(br);   // a breaker that died
  } catch {}
  try {
    fs.writeFileSync(br, String(process.pid), {flag: 'wx'});
  } catch {
    return false;
  }
  try {
    const owner = fs.readFileSync(lp, 'utf8').trim();
    const pid = Number((/^connect-ai-blender (\d+)/.exec(owner) || [])[1]);
    if (pid && !alive(pid)) { fs.unlinkSync(lp); return true; }
  } catch {} finally {
    try { fs.unlinkSync(br); } catch {}
  }
  return false;
}

export async function withLock(fn, {log = () => {}, env = process.env, waitMs = 6 * 3600 * 1000} = {}) {
  if (env.CAB_NO_LOCK) return fn();
  const lp = lockPath(env);
  const t0 = Date.now();
  let told = false;
  for (;;) {
    try {
      fs.writeFileSync(lp, `${KIT_NAME} ${process.pid} ${new Date().toISOString()}\n`, {flag: 'wx'});
      break;
    } catch (e) {
      if (e.code !== 'EEXIST') throw e;
      let owner = '';
      try { owner = fs.readFileSync(lp, 'utf8').trim(); } catch {}
      const pid = Number((/^connect-ai-blender (\d+)/.exec(owner) || [])[1]);
      if (pid && !alive(pid) && breakStale(lp)) continue;   // our own stale lock: the render that wrote it is gone
      if (!told) { log(`  waiting: another render holds the lock (${owner || lp})`); told = true; }
      if (Date.now() - t0 > waitMs) throw new Error(`Another render has held ${lp} for hours. If nothing is rendering, delete that file.`);
      await new Promise((r) => setTimeout(r, 1000));
    }
  }
  const release = () => {
    try {
      if (fs.readFileSync(lp, 'utf8').startsWith(`${KIT_NAME} ${process.pid} `)) fs.unlinkSync(lp);
    } catch {}
  };
  const onSig = async () => {
    // stop Blender first and wait for it: giving the lock back while it still renders is how two renders overlap
    const waits = [...CHILDREN].map((c) => new Promise((r) => { c.once('close', r); try { c.kill('SIGTERM'); } catch { r(); } setTimeout(() => { try { c.kill('SIGKILL'); } catch {} r(); }, 5000); }));
    await Promise.all(waits);
    release();
    process.exit(130);
  };
  process.once('SIGINT', onSig);
  process.once('SIGTERM', onSig);
  try {
    return await fn();
  } finally {
    release();
    process.removeListener('SIGINT', onSig);
    process.removeListener('SIGTERM', onSig);
  }
}

// Run run.py inside Blender. Lines that start with CAB_ are ours; everything else is Blender's own chatter (kept in the log file).
export function runBlender(args, {onLine = () => {}, logFile = null, env = process.env} = {}) {
  const b = needBlender();
  return new Promise((resolve, reject) => {
    const p = spawn(b.path, ['-b', '--factory-startup', '-P', RUN_PY, '--', ...args], {stdio: ['ignore', 'pipe', 'pipe'], env});
    CHILDREN.add(p);
    let done = null, error = null, buf = '', stalled = false, heard = Date.now();
    const log = logFile ? fs.createWriteStream(logFile) : null;
    // After some GPU faults Blender stays open and does nothing. Rendering prints a line every few seconds,
    // so a long silence means it hangs: stop it (the caller starts it again; frames on disk are kept).
    const quiet = Number(process.env.CAB_STALL_SECONDS || 300) * 1000;
    const watch = setInterval(() => { if (Date.now() - heard > quiet) { stalled = true; try { p.kill('SIGKILL'); } catch {} } }, 5000);
    const feed = (d) => {
      heard = Date.now();
      if (log) log.write(d);
      buf += d.toString();
      let i;
      while ((i = buf.indexOf('\n')) >= 0) {
        const line = buf.slice(0, i).trimEnd();
        buf = buf.slice(i + 1);
        if (line.startsWith('CAB_DONE ')) {
          try { done = JSON.parse(line.slice(9)); } catch { done = {}; }
        } else if (line.startsWith('CAB_ERROR ')) error = line.slice(10);
        else if (line.startsWith('CAB ')) onLine(line.slice(4));
      }
    };
    p.stdout.on('data', feed);
    p.stderr.on('data', (d) => { heard = Date.now(); if (log) log.write(d); });
    p.on('error', (e) => { clearInterval(watch); reject(e); });
    p.on('close', (code) => {
      clearInterval(watch);
      CHILDREN.delete(p);
      if (stalled) { if (log) log.end(); return resolve({code, done: null, said: false, error: `Blender went quiet for ${quiet / 1000} s (a GPU hang) and was stopped.`}); }
      if (log) log.end();
      resolve({code, done, said: !!error, error: error || (code !== 0 && !done ? `Blender stopped with code ${code}.${logFile ? ' The full log is in ' + logFile : ''}` : null)});
    });
  });
}
