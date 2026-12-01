// ffmpeg is only needed to turn frames into an mp4 and to read frames out of your own video.
// Looked for in: FFMPEG env, PATH, and the copy that ships inside Remotion if this project has it. Never downloaded by the kit.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {spawn, spawnSync} from 'node:child_process';

const exe = (n) => (process.platform === 'win32' ? n + '.exe' : n);

function libEnv(binPath, env = process.env) {
  const dir = path.dirname(binPath);
  try {
    const hasLib = fs.readdirSync(dir).some((f) => /\.(dylib|so(\.\d+)*)$/.test(f));
    if (hasLib) return {...env, DYLD_LIBRARY_PATH: dir, LD_LIBRARY_PATH: dir};
  } catch {}
  return env;
}

function fromRemotion(start) {
  let d = path.resolve(start);
  for (let i = 0; i < 8; i++) {
    const nm = path.join(d, 'node_modules', '@remotion');
    try {
      for (const pkg of fs.readdirSync(nm)) {
        if (!pkg.startsWith('compositor-')) continue;
        const p = path.join(nm, pkg, exe('ffmpeg'));
        if (fs.existsSync(p)) return p;
      }
    } catch {}
    if (d === path.dirname(d)) break;
    d = path.dirname(d);
  }
  return null;
}

let FOUND;
export function findFfmpeg({env = process.env, cwd = process.cwd(), fresh = false} = {}) {
  if (FOUND !== undefined && !fresh) return FOUND;
  const list = [env.FFMPEG, env.CAB_FFMPEG];
  for (const dir of String(env.PATH || '').split(path.delimiter)) list.push(path.join(dir, exe('ffmpeg')));
  if (process.platform !== 'win32') {
    list.push('/opt/homebrew/bin/ffmpeg', '/usr/local/bin/ffmpeg', path.join(os.homedir(), '.local/bin/ffmpeg'), '/usr/bin/ffmpeg');
  }
  list.push(fromRemotion(cwd));
  for (const p of [...new Set(list.filter(Boolean))]) {
    try {
      if (!fs.statSync(p).isFile()) continue;
    } catch { continue; }
    const r = spawnSync(p, ['-version'], {encoding: 'utf8', timeout: 20000, env: libEnv(p, env)});
    if (r.status === 0) return (FOUND = {path: p, label: (r.stdout || '').split('\n')[0]});
  }
  return (FOUND = null);
}

export function needFfmpeg(what = 'this step') {
  const f = findFfmpeg();
  if (!f) throw new Error(`ffmpeg was not found, and ${what} needs it. Install ffmpeg (https://ffmpeg.org/download.html) or set FFMPEG=/path/to/ffmpeg. Your rendered frames are still there as PNG files.`);
  return f;
}

export function ffmpeg(args, {capture = false} = {}) {
  const f = needFfmpeg();
  return new Promise((resolve, reject) => {
    const p = spawn(f.path, ['-hide_banner', '-loglevel', capture ? 'info' : 'error', '-nostdin', ...args],
      {stdio: ['ignore', 'pipe', 'pipe'], env: libEnv(f.path, process.env)});
    const err = [];
    p.stderr.on('data', (d) => err.push(d));
    p.stdout.on('data', () => {});
    p.on('error', reject);
    p.on('close', (code) => {
      const text = Buffer.concat(err).toString();
      if (code !== 0 && !capture) return reject(new Error('ffmpeg failed: ' + text.slice(-500)));
      resolve(text);
    });
  });
}

// width, height, fps, duration read from ffmpeg's own banner (no ffprobe needed)
export async function probe(file) {
  const t = await ffmpeg(['-i', file], {capture: true});
  const v = /Stream #.*Video:.*?(\d{2,5})x(\d{2,5})[^\n]*?([\d.]+) fps/.exec(t) || /Stream #.*Video:.*?(\d{2,5})x(\d{2,5})[^\n]*?([\d.]+) tbr/.exec(t);
  if (!v) throw new Error(`${path.basename(file)} has no video that ffmpeg can read.`);
  const d = /Duration: (\d+):(\d+):([\d.]+)/.exec(t);
  const rot = /rotate\s*:\s*(-?\d+)|rotation of (-?[\d.]+)/.exec(t);
  let w = Number(v[1]), h = Number(v[2]);
  const r = rot ? Math.abs(Number(rot[1] || rot[2])) % 180 : 0;
  if (r === 90) [w, h] = [h, w];
  return {width: w, height: h, fps: Number(v[3]), duration: d ? Number(d[1]) * 3600 + Number(d[2]) * 60 + Number(d[3]) : 0,
    hdr: /smpte2084|arib-std-b67|bt2020/.test(t), audio: /Stream #.*Audio:/.test(t)};
}

// Every video the kit writes: H.264, yuv420p, limited range, BT.709 tags, one frame in = one frame out (constant rate).
export const BT709_OUT = (crf = 16) => ['-c:v', 'libx264', '-crf', String(crf), '-preset', 'medium', '-pix_fmt', 'yuv420p', '-color_range', 'tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-fps_mode', 'cfr'];

// PNG frames -> mp4. A transparent render is laid over `bg` so the preview shows what the alpha keeps.
export async function encode({pattern, start = 1, fps, out, audioFrom = null, alphaBg = null, crf = 16}) {
  const args = ['-y', '-framerate', String(fps), '-start_number', String(start), '-i', pattern];
  if (audioFrom) args.push('-i', audioFrom);
  const vf = [];
  if (alphaBg) {
    args.push('-f', 'lavfi', '-i', `color=c=${alphaBg}:s=16x16:r=${fps}`);
    const bgIdx = audioFrom ? 2 : 1;
    args.push('-filter_complex', `[${bgIdx}:v][0:v]scale2ref[bg][fg];[bg][fg]overlay=shortest=1:format=auto,scale=trunc(iw/2)*2:trunc(ih/2)*2:flags=lanczos:out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709[v]`, '-map', '[v]');
  } else {
    vf.push('scale=trunc(iw/2)*2:trunc(ih/2)*2:flags=lanczos+accurate_rnd+full_chroma_int:out_color_matrix=bt709:out_range=tv', 'format=yuv420p', 'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709');
    args.push('-vf', vf.join(','), '-map', '0:v');
  }
  if (audioFrom) args.push('-map', `1:a?`, '-c:a', 'aac', '-b:a', '192k', '-shortest');
  args.push('-r', String(fps), ...BT709_OUT(crf), '-movflags', '+faststart', out);
  await ffmpeg(args);
  return out;
}

// your video -> PNG frames (exact colours: the usual quick conversion reads about 2 levels dark)
export async function extract({video, dir, fps = null, start = 0, seconds = null, width = null, height = null}) {
  fs.mkdirSync(dir, {recursive: true});
  const args = ['-y'];
  if (start) args.push('-ss', String(start));
  args.push('-i', video);
  if (seconds) args.push('-t', String(seconds));
  const vf = [];
  if (fps) vf.push(`fps=${fps}`);
  const scale = width ? `scale=${width}:${height || -2}:flags=lanczos+accurate_rnd+full_chroma_int` : 'scale=iw:ih:flags=accurate_rnd+full_chroma_int';
  vf.push(scale, 'format=rgb24');
  args.push('-vf', vf.join(','), '-start_number', '1', path.join(dir, 'p_%05d.png'));
  await ffmpeg(args);
  return fs.readdirSync(dir).filter((f) => /^p_\d+\.png$/.test(f)).length;
}
