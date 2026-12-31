#!/usr/bin/env python3
"""Bangun ulang katalog asset-3d dari semua sumber (akses publik, tanpa login). Jalankan: python tools/build.py"""
import json, os, re, shutil, subprocess, tempfile, urllib.request, concurrent.futures as cf
from collections import defaultdict
from urllib.parse import quote
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = 'https://raw.githubusercontent.com/'
ENV = dict(os.environ, GIT_TERMINAL_PROMPT='0')
TMP = tempfile.mkdtemp(prefix='asset3d-')

def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'asset-3d'})
    return urllib.request.urlopen(req, timeout=90).read().decode('utf-8')

def git(*a):
    return subprocess.run(['git', '-c', 'credential.helper=', *a], env=ENV, capture_output=True, text=True, encoding='utf-8', timeout=300, check=True).stdout

def tree(repo):
    d = os.path.join(TMP, repo.split('/')[1])
    git('clone', '-q', '--depth', '1', '--filter=blob:none', '--no-checkout', f'https://github.com/{repo}.git', d)
    return set(git('-C', d, 'ls-tree', '-r', '--name-only', 'HEAD').split('\n')), git('-C', d, 'rev-parse', 'HEAD').strip()

def has(name, words):
    """True kalau salah satu kata (utuh, atau awalan bila diakhiri *) ada di nama."""
    t = re.sub(r'([a-z])([A-Z])', r'\1 \2', name).lower()
    t = ' ' + re.sub(r'[^a-z]+', ' ', t) + ' '
    return any((' ' + w[:-1] in t) if w.endswith('*') else (f' {w} ' in t or f' {w}s ' in t) for w in words.split())

def rules(name, table, default):
    return next((cat for words, cat in table if has(name, words)), default)

def vehicle(n):
    return rules(n, [('yacht boat ship', 'kendaraan/air'), ('motor* scooter underbone moto', 'kendaraan/motor'), ('sepeda* bike', 'kendaraan/sepeda'),
        ('becak delman', 'kendaraan/tradisional'), ('angkot* bus', 'kendaraan/angkutan-umum'),
        ('polisi ambulans damkar police ambulance firetruck', 'kendaraan/layanan-darurat'),
        ('bakso* cart', 'lapak-usaha/gerobak'), ('pikap pickup boks truck horeg', 'kendaraan/niaga')], 'kendaraan/mobil')

def building(n):
    return rules(n, [('borobudur monas sate ampera blenduk gbk sewu marba spiegel tower_kl kl', 'bangunan/landmark'),
        ('ruang kamar toilet', 'interior/ruangan'), ('kanal', 'lingkungan/air'),
        ('lapangan stadion', 'bangunan/olahraga'), ('restoran kafe warteg makan', 'bangunan/kuliner'), ('masjid mosque kuburan makam gapura gate', 'bangunan/ibadah-gerbang-makam'),
        ('rumah house kos joglo paddy_hut hut pool apartment markas', 'bangunan/hunian'),
        ('warung warteg restoran kafe kedai coffee tea makan pecel', 'bangunan/kuliner'),
        ('minimarket toko ruko market kiosk dealer shophouse trading koperasi rental', 'bangunan/toko-usaha'),
        ('bengkel cuci barbershop pangkas', 'bangunan/jasa'),
        ('menara kantor tower colonial', 'bangunan/kantor-gedung')], 'bangunan/fasilitas-publik')

def stall(n):
    return rules(n, [('gerobak pikulan sepeda', 'lapak-usaha/gerobak'), ('tenda angkringan warkop', 'lapak-usaha/tenda-angkringan'),
        ('reklame banner', 'lapak-usaha/reklame')], 'lapak-usaha/stand-kios')

def clothing(n):
    return rules(n, [('belt* cap beret songkok boots shoes sandals card badges helmet', 'pakaian/aksesori')], 'pakaian/baju')

entries = []
def add(cat, source, id, name, url, size, license, author, preview=None, page=None, region='indonesia', **extra):
    entries.append(dict(uid=f'{source}:{id}', id=id, name=name, category=cat, region=region, source=source,
        author=author, license=license, size=size, download_url=url, preview=preview, page=page, **extra))

# ---------- 1. chalidade/character-3d ----------
ch = json.loads(get(RAW + 'chalidade/character-3d/main/katalog.json'))
for a in ch['aset']:
    n, j = a['id'], a['jenis']
    if j == 'karakter':
        cat = rules(n, [('anak bayi adik dodi', 'karakter/anak'),
            ('preman* copet* pencopet maling* perampok bandit bandar bos mafia', 'karakter/antagonis'),
            ('polisi pegawai karyawan* hansip satpam mandor tukang penjaga pengemudi pengantar kru spg spb pekerja ranger pemulung kuli petani jamu', 'karakter/profesi')], 'karakter/warga')
    elif j == 'hantu': cat = 'karakter/hantu'
    elif j == 'hewan':
        cat = rules(n, [('kucing anjing', 'hewan/peliharaan'), ('sapi kambing ayam bebek', 'hewan/ternak'), ('burung', 'hewan/burung'), ('penyu', 'hewan/air')], 'hewan/reptil')
    elif j == 'kendaraan': cat = vehicle(n)
    elif j == 'bangunan': cat = building(n)
    elif j == 'lapak': cat = stall(n)
    elif j == 'baju': cat = 'pakaian/baju'
    elif j == 'perabot':
        cat = rules(n, [('pintu', 'interior/pintu'), ('kipas ac blower remote televisi elektronik* cooker', 'interior/elektronik')], 'interior/furnitur')
    elif j == 'properti':
        cat = rules(n, [('pohon angsana ketapang lidah bougenville paku sirih rumpun', 'lingkungan/tanaman'), ('makam kijing nisan', 'bangunan/ibadah-gerbang-makam'),
            ('lampu tiang toren sumur', 'lingkungan/jalan-utilitas'), ('pintu gembok', 'interior/pintu'), ('kursi', 'interior/furnitur'), ('sepeda', 'kendaraan/sepeda')], 'barang/rumah-tangga')
    else:
        cat = rules(n, [('ikan', 'hewan/air'), ('bola gawang lapangan pancing joran', 'barang/olahraga-hobi')], 'barang/perintilan')
    extra = {'controller_class': a['kelas'], 'module': ch['modul'][a['kelas']]}
    if a.get('gerak'): extra['animation_file'] = a['gerak']
    add(cat, 'chalidade', n, a['nama'], a['unduh'], a['ukuran'], 'Lisensi chalidade (kredit wajib, dilarang jual aset)', 'chalidade', a.get('gambar'), a.get('coba'), **extra)

# ---------- 2. PandhuWibowo/asia-3d-assets ----------
pfiles, psha = tree('PandhuWibowo/asia-3d-assets')
base = RAW + 'PandhuWibowo/asia-3d-assets/main/'
for a in json.loads(get(base + 'assets/catalog.json')):
    n, c, folder = a['name'], a['category'], a['folder']
    if c == 'vehicles': cat = vehicle(n)
    elif c in ('buildings', 'landmarks'):
        cat = 'bangunan/landmark' if c == 'landmarks' else ('lapak-usaha/gerobak' if n.startswith('bakso') else 'lapak-usaha/tenda-angkringan' if n.endswith('tent') else building(n))
    elif c == 'characters':
        cat = 'karakter/warga' if has(n, 'villager balinese batak javanese melayu minang simalungun') else 'karakter/profesi'
    elif c == 'parts':
        cat = 'komponen/' + rules(n, [('angkot', 'angkot'), ('bike', 'sepeda'), ('motor* scooter underbone', 'motor'), ('becak', 'becak'), ('bakso cart', 'gerobak'), ('bus', 'bus'), ('pickup mpv suv', 'mobil'), ('yacht', 'kapal'), ('delman', 'delman')], 'lain-lain')
    else:
        cat = {'clothing': clothing(n), 'furniture': 'interior/furnitur', 'gear': 'barang/tas-perlengkapan', 'hair': 'karakter/bagian-rambut',
            'heads': 'karakter/bagian-kepala', 'instruments': 'barang/alat-musik', 'interiors': 'interior/ruangan-lantai', 'market': 'lapak-usaha/perlengkapan',
            'nature': 'lingkungan/alam', 'products': 'barang/produk-elektronik', 'street': 'lingkungan/jalan-utilitas', 'water': 'lingkungan/air'}.get(c, 'barang/perintilan')
    main = f'{n}.glb' if f'{n}.glb' in a['files'] else next((f for f in a['files'] if f.endswith('.glb')), None)
    if not main: continue
    pv = sorted(f for f in pfiles if f.startswith(folder + '/') and f.endswith(('.webp', '.png')) and 'preview' in f)
    extra = {'triangles': a.get('triangles'), 'size_m': a.get('size_m'), 'lod_files': [base + folder + '/' + f for f in a['files'] if '_lod' in f]}
    if a.get('hero'): extra['hero_url_template'] = a['hero'].get('url')
    note = 'CC BY 4.0'
    if c == 'landmarks': note += ' (data OpenStreetMap: ODbL)'
    if c in ('characters', 'heads'): note += ' (turunan Microsoft Rocketbox: MIT)'
    add(cat, 'pandhu', n, a['title'], base + folder + '/' + main, a['files'][main], note, 'PandhuWibowo / asia-3d-assets',
        base + pv[0] if pv else None, f'https://pandhuwibowo.github.io/asia-3d-assets/#{n}', **extra)

# ---------- 3. KayKit (CC0) ----------
kaykit = {'City-Builder-Bits': 'lingkungan/kota', 'Restaurant-Bits': 'barang/dapur-makanan', 'Furniture-Bits': 'interior/furnitur',
    'Prototype-Bits': 'barang/prototipe', 'Character-Pack-Adventures': 'fantasi/karakter-senjata', 'Character-Pack-Skeletons': 'fantasi/karakter-senjata',
    'Dungeon-Remastered': 'fantasi/dungeon', 'Halloween-Bits': 'fantasi/halloween', 'Medieval-Hexagon-Pack': 'fantasi/medieval', 'Space-Base-Bits': 'fantasi/luar-angkasa'}
for pack, cat in kaykit.items():
    repo = f'KayKit-Game-Assets/KayKit-{pack}-1.0'
    files, sha = tree(repo)
    seen = set()
    for f in sorted(files):
        if not f.lower().endswith(('.glb', '.gltf')): continue
        stem = re.sub(r'(\.gltf)?\.(glb|gltf)$', '', f.split('/')[-1])
        nid = f'{pack.lower()}-{stem}'
        if nid in seen: nid += '-' + f.split('/')[-2].lower()
        seen.add(nid)
        add(cat, 'kaykit', nid, stem.replace('_', ' '), f'{RAW}{repo}/{sha}/{quote(f)}', None, 'CC0 1.0', 'Kay Lousberg (kaylousberg.com)',
            page=f'https://github.com/{repo}', region='global')

# ---------- 4. ToxSam/open-source-3D-assets (CC0) ----------
tb = RAW + 'ToxSam/open-source-3D-assets/main/data/'
def load(p): return p, json.loads(get(tb + p['asset_data_file']))
with cf.ThreadPoolExecutor(8) as ex:
    for p, assets in ex.map(load, [p for p in json.loads(get(tb + 'projects.json')) if p['license'] == 'CC0']):
        for a in assets:
            attr = {x['trait_type']: x['value'] for x in a.get('metadata', {}).get('attributes', [])}
            cat = 'dunia-virtual/' + p['id'][3:]
            add(cat, 'toxsam', a['id'], a['name'].replace('_', ' '), quote(a['model_file_url'], safe=':/%'), a.get('metadata', {}).get('file_size'), 'CC0 1.0',
                p['creator_id'] + ' (registry ToxSam)', a.get('thumbnail_url'), p.get('github_url'), region='global', tags=sorted(set(map(str, attr.values()))))

# ---------- tulis output ----------
entries.sort(key=lambda e: (e['category'], e['name'].lower(), e['source']))
shutil.rmtree(os.path.join(ROOT, 'assets'), ignore_errors=True)
def write(path, text):
    full = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, 'w', encoding='utf-8', newline='\n') as f: f.write(text)

groups = defaultdict(list)
for e in entries: groups[e['category']].append(e)
for cat, items in groups.items():
    rows = []
    for e in items:
        pv = f"[lihat]({e['preview']})" if e['preview'] else (f"[galeri]({e['page']})" if e['page'] else '-')
        mb = f"{e['size']/1e6:.1f} MB" if e['size'] else '-'
        rows.append(f"| `{e['uid']}` | {e['name'].replace('|', '/')} | {e['source']} | {e['license']} | {mb} | {pv} | [unduh]({e['download_url']}) |")
    write(f'assets/{cat}/README.md', f'# {cat}\n\n{len(items)} aset.\n\n| id | Nama | Sumber | Lisensi | Ukuran | Gambar | File |\n|---|---|---|---|---|---|---|\n' + '\n'.join(rows) + '\n')
    write(f'assets/{cat}/catalog.json', json.dumps(items, ensure_ascii=False, indent=1))
write('catalog.json', json.dumps(entries, ensure_ascii=False, separators=(',', ':')))

top = defaultdict(list)
for cat in sorted(groups): top[cat.split('/')[0]].append(cat)
count = defaultdict(int)
for e in entries: count[e['source']] += 1
idx = ''
for t, subs in top.items():
    idx += f'\n### {t} ({sum(len(groups[s]) for s in subs)})\n\n' + '\n'.join(f"- [{s.split('/')[1]}](assets/{s}/) ({len(groups[s])})" for s in subs) + '\n'
write('README.md', f"""# asset-3d

Katalog {len(entries)} model 3D dari {len(count)} sumber, dikelompokkan per kategori dan sub-kategori.
Repo ini menyimpan katalog dan pengunduh, bukan file modelnya (totalnya beberapa GB). File diambil langsung dari repo pembuatnya.

## Pakai (Node 18+)

    node tools/ambil.mjs --cari angkot
    node tools/ambil.mjs --kategori kendaraan
    node tools/ambil.mjs chalidade:becak pandhu:angkot --ke downloads

Hasil unduhan tersusun per kategori/sub-kategori, disertai ATTRIBUTION.md.
Aset dengan nama mirip dari sumber berbeda sengaja dipertahankan sebagai alternatif.

## Sumber dan lisensi

Lihat [SOURCES.md](SOURCES.md). Lisensi mengikuti sumber masing-masing, baca sebelum dipakai.

## Kategori
{idx}""")
src = [('chalidade', 'https://github.com/chalidade/character-3d', 'Lisensi sendiri', 'Gratis termasuk komersial. Wajib kredit: "Aset 3D oleh chalidade, https://github.com/chalidade/character-3d". Aset tidak boleh dijual ulang.'),
    ('pandhu', 'https://github.com/PandhuWibowo/asia-3d-assets', 'CC BY 4.0 (skrip MIT)', 'Boleh komersial, wajib kredit dan sebutkan perubahan. Sebagian turunan Rocketbox/ICT-FaceKit (MIT), tekstur Poly Haven (CC0), bentuk landmark dari OpenStreetMap (ODbL).'),
    ('kaykit', 'https://github.com/KayKit-Game-Assets', 'CC0 1.0', 'Bebas dipakai, kredit tidak wajib. Gaya low poly, bukan khas Indonesia.'),
    ('toxsam', 'https://github.com/ToxSam/open-source-3D-assets', 'CC0 1.0', 'Bebas dipakai. Model oleh Polygonal Mind, untuk dunia virtual, bukan khas Indonesia.')]
write('SOURCES.md', '# Sumber aset\n\n| Sumber | Repo | Jumlah | Lisensi | Catatan |\n|---|---|---|---|---|\n' +
    '\n'.join(f'| {a} | {b} | {count[a]} | {c} | {d} |' for a, b, c, d in src) + '\n')
shutil.rmtree(TMP, ignore_errors=True)
print(len(entries), dict(count), len(groups), 'sub-kategori')
