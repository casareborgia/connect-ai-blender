// Writes catalog/<family>/<name>/meta.json for every recipe, in the meta format the CONNECT AI LAB kits share.
// The recipe list itself (catalog/catalog.json) comes out of Blender:  blender -b -P blender/run.py -- catalog --out catalog/catalog.json
// usage: node tools/build-catalog.mjs
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const KIT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const read = (p) => JSON.parse(fs.readFileSync(p, 'utf8'));
const cat = read(path.join(KIT, 'catalog', 'catalog.json'));
const title = (k) => k.split('/')[1].split('-').map((w) => w[0].toUpperCase() + w.slice(1)).join(' ');
let n = 0;
for (const it of cat.items) {
  const dir = path.join(KIT, 'catalog', ...it.kind.split('/'));
  const shot = read(path.join(dir, 'shot.json'));
  const step = shot.steps.find((s) => s.use === it.kind) || shot.steps.map((s) => (typeof s.material === 'object' ? s.material : s.material ? {use: s.material} : null)).find((m) => m && m.use === it.kind);
  const assets = JSON.stringify(shot).includes('assets/cc0');
  const meta = {
    kind: it.kind,
    title: title(it.kind),
    description: it.about,
    source: {type: 'blender-python', package: 'blender', version: '>=4.2 (tested on 5.2 LTS)', api: it.wraps},
    license: 'MIT',
    use: shot.prompt,
    props: Object.fromEntries(Object.entries(it.params).map(([k, v]) => [k, `${v.about} (default ${JSON.stringify(v.default)})`])),
    example: step || {use: it.kind},
    family: it.family,
    dur: shot.plate ? shot.plate.seconds : shot.render?.seconds ?? 3,
    status: 'ok',
    ...(assets ? {assets: 'CC0 sample files from assets/cc0 (Poly Haven)'} : {}),
    ...(shot.plate ? {needs: 'your own tripod video (the sample clip is in the GitHub repository only)'} : {}),
  };
  fs.writeFileSync(path.join(dir, 'meta.json'), JSON.stringify(meta, null, 1) + '\n');
  n++;
}
// things people ask for that this kit does not do: kept in the list with the reason (the reason is part of the lesson)
const more = [
  {kind: 'plate/track-camera', title: 'Moving camera', family: 'plate', status: 'unsupported', license: 'MIT',
    reasons: ['A moving camera needs a camera solve (3D tracking). This version only matches a camera that stands still: use a tripod shot.']},
  {kind: 'asset/generate', title: 'Generate a model', family: 'asset', status: 'unsupported', license: 'MIT',
    reasons: ['Text-to-3D and image-to-3D generators cost credits or need large model downloads. This kit only uses files you already have: asset/model.']},
  {kind: 'object/character', title: 'Characters and rigs', family: 'object', status: 'unsupported', license: 'MIT',
    reasons: ['The kit lights, shoots and places things; it does not sculpt or rig them. Bring a finished model with asset/model.']},
  {kind: 'plate/auto-matte-windows-linux', title: 'Automatic person matte outside macOS', family: 'plate', status: 'needs-download', license: 'MIT',
    reasons: ['Outside macOS a person matte needs a segmentation model you download yourself (for example rembg, MIT, about 170 MB). Until then: render --matte <folder of grey PNGs>.']},
];
fs.writeFileSync(path.join(KIT, 'catalog', 'more.json'), JSON.stringify(more, null, 1) + '\n');
console.log(`${n} meta.json written, ${more.length} listed as not available (with reasons)`);
