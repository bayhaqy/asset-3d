#!/usr/bin/env node
// Cari dan unduh aset dari catalog.json + catalog-simready-*.json. Contoh: node tools/ambil.mjs --cari becak | chalidade:becak --ke downloads
import { readFile, writeFile, mkdir, readdir } from 'node:fs/promises';
import { dirname, join, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const berkas = (await readdir(root)).filter((f) => /^catalog(-simready-\d+)?\.json$/.test(f)).sort();
const all = [];
for (const f of berkas) all.push(...JSON.parse(await readFile(join(root, f), 'utf8')));
const args = process.argv.slice(2), ids = [];
let out = 'downloads', find = null, cat = null;
for (let i = 0; i < args.length; i++) {
  if (args[i] === '--ke') out = args[++i]; else if (args[i] === '--cari') find = (args[++i] ?? '').toLowerCase();
  else if (args[i] === '--kategori') cat = args[++i] ?? ''; else ids.push(args[i]);
}
if (!ids.length) {
  const hit = all.filter((a) => (!cat || a.category.startsWith(cat)) && (!find || `${a.uid} ${a.name} ${a.source} ${(a.tags ?? []).join(' ')}`.toLowerCase().includes(find)));
  for (const a of hit) console.log(`${a.uid.padEnd(46)} ${a.category.padEnd(34)} ${a.name}`);
  console.log(`\n${hit.length} aset`);
  process.exit(0);
}
const base = resolve(out);
const inside = (p) => { const f = resolve(base, p); if (!f.startsWith(base + sep)) throw new Error('path di luar folder tujuan: ' + p); return f; };
async function save(url, to) {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${url}: ${r.status}`);
  const buf = Buffer.from(await r.arrayBuffer());
  const file = inside(to);
  await mkdir(dirname(file), { recursive: true });
  await writeFile(file, buf);
  console.log(`OK ${file} (${(buf.length / 1e6).toFixed(2)} MB)`);
  return buf;
}
const credits = [];
for (const id of ids) {
  const a = all.find((x) => x.uid === id);
  if (!a) { console.error(`Tidak ada "${id}". Format sumber:id, cari dengan --cari`); process.exit(1); }
  if (a.manual_export) {
    console.log(`${a.uid}: tidak bisa diunduh langsung. Jalankan editor di ${a.page} lalu Export GLB. Kredit: Made with Crayon Humans by Crayon`);
    continue;
  }
  const dir = `${a.category}/${a.source}`;
  const file = decodeURIComponent(a.download_url.split('/').pop());
  let buf;
  if (a.source === 'simready') {
    // OpenUSD: file utama sering layer pembungkus; unduh seluruh paket folder aset
    // (payload, tekstur, lisensi) agar referensi relatif utuh, kecuali pratinjau .thumbs.
    const m = a.download_url.match(/^https:\/\/huggingface\.co\/datasets\/([^/]+\/[^/]+)\/resolve\/([^/]+)\/(.+)$/);
    if (!m) throw new Error('URL simready tidak dikenal: ' + a.download_url);
    const [, ds, commit, path] = m;
    // download_url entri umum menunjuk packaging.json di root folder aset;
    // entri kurasi menunjuk file USD utama di subfolder simready_usd/usd.
    const root = path.endsWith('/com.nvidia.simready.packaging.json')
      ? path.slice(0, -'/com.nvidia.simready.packaging.json'.length)
      : path.replace(/\/(simready_usd|usd)\/[^/]+$/, '');
    const tree = await (await fetch(`https://huggingface.co/api/datasets/${ds}/tree/${commit}/${root}?recursive=true`)).json();
    if (!Array.isArray(tree)) throw new Error('Daftar file paket gagal diambil: ' + root);
    for (const f of tree.filter((x) => x.type === 'file' && !x.path.includes('/.thumbs/'))) {
      const rel = f.path.slice(root.length + 1);
      const got = await save(`https://huggingface.co/datasets/${ds}/resolve/${commit}/${f.path.split('/').map(encodeURIComponent).join('/')}`, `${dir}/${a.id}/${rel}`);
      if (f.path === path) buf = got;
    }
    if (!buf) throw new Error('File utama tidak ada di paket: ' + path);
  } else buf = await save(a.download_url, `${dir}/${file}`);
  if (file.endsWith('.gltf')) {
    const g = JSON.parse(buf.toString('utf8'));
    for (const r of [...(g.buffers ?? []), ...(g.images ?? [])]) {
      if (r.uri && !r.uri.startsWith('data:')) await save(new URL(r.uri, a.download_url).href, `${dir}/${decodeURIComponent(r.uri)}`);
    }
  }
  if (a.source === 'chalidade') {
    const raw = 'https://raw.githubusercontent.com/chalidade/character-3d/main/';
    const mods = [a.module];
    if (a.controller_class === 'Character') mods.push('src/materials.js');
    if (a.controller_class === 'Furniture') mods.push('src/building.js');
    for (const f of [...mods, 'LICENSE.md', 'CREDITS.md']) await save(raw + f, `${dir}/${f}`);
    if (a.animation_file) await save(raw + a.animation_file, `${dir}/${a.animation_file.split('/').pop()}`);
  }
  credits.push(`- ${a.name} (${a.uid}): ${a.author}, ${a.license}. ${a.page ?? a.download_url}`);
}
if (!credits.length) process.exit(0);
const att = inside('ATTRIBUTION.md');
const old = await readFile(att, 'utf8').catch(() => '# Kredit aset\n\n');
await writeFile(att, old + credits.filter((c) => !old.includes(c)).join('\n') + '\n');
console.log('Kredit dicatat di', att);
