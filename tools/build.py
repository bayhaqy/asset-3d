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

# ---------- 5. NVIDIA SimReady Central (OpenUSD, seluruh aset publik) ----------
# Aset simulasi OpenUSD (.usd/.usda) dari https://huggingface.co/spaces/nvidia/simready-central ;
# Daftar lengkap dibaca dari submissions/ repo NVIDIA-Omniverse/simready-central (satu baris
# per aset: URL packaging.json ter-pin commit dataset pemiliknya); lisensi dicek per dataset.
# 65 entri SIMREADY di bawah adalah override kurasi (nama Bahasa Indonesia + kategori + preview)
# untuk aset yang sama; sisanya dibuat otomatis dari nama foldernya.
# File utama sering hanya layer pembungkus yang mereferensikan payload/tekstur relatif;
# tools/ambil.mjs mengunduh seluruh paket folder asetnya (tanpa .thumbs) agar utuh.
# Format: (kategori, id, nama, url_blob, ukuran_file_utama, dataset, preview)
SIMREADY = [
    ('kendaraan/niaga', 'truk-jungkit-abu', 'Truk jungkit abu-abu (tilt truck)', 'https://huggingface.co/datasets/nvidia/simready-assets/blob/653d91e182011f357cf1644013cc94ddf194d349/tiltTruck_gray_a01/simready_usd/sm_tiltTruck_gray_a01_01.usd', 20903, 'nvidia/simready-assets', 'https://huggingface.co/datasets/nvidia/simready-assets/resolve/653d91e182011f357cf1644013cc94ddf194d349/tiltTruck_gray_a01/simready_usd/.thumbs/256x256/sm_tiltTruck_gray_a01_01.usd.png'),
    ('kendaraan/niaga', 'truk-jungkit-merah', 'Truk jungkit merah (tilt truck)', 'https://huggingface.co/datasets/nvidia/simready-assets/blob/653d91e182011f357cf1644013cc94ddf194d349/tiltTruck_red_a04/simready_usd/sm_tiltTruck_red_a04_01.usd', 22733, 'nvidia/simready-assets', 'https://huggingface.co/datasets/nvidia/simready-assets/resolve/653d91e182011f357cf1644013cc94ddf194d349/tiltTruck_red_a04/simready_usd/.thumbs/256x256/sm_tiltTruck_red_a04_01.usd.png'),
    ('kendaraan/niaga', 'forklift-biru', 'Forklift biru', 'https://huggingface.co/datasets/nvidia/simready-assets/blob/653d91e182011f357cf1644013cc94ddf194d349/vehicle_forklift_blue_c01/simready_usd/sm_vehicle_forklift_blue_c01_01.usd', 25116, 'nvidia/simready-assets', 'https://huggingface.co/datasets/nvidia/simready-assets/resolve/653d91e182011f357cf1644013cc94ddf194d349/vehicle_forklift_blue_c01/simready_usd/.thumbs/256x256/sm_vehicle_forklift_blue_c01_01.usd.png'),
    ('kendaraan/niaga', 'forklift-oranye', 'Forklift oranye', 'https://huggingface.co/datasets/nvidia/simready-assets/blob/653d91e182011f357cf1644013cc94ddf194d349/vehicle_forklift_orange_a01/simready_usd/sm_vehicle_forklift_orange_a01_01.usd', 21143, 'nvidia/simready-assets', 'https://huggingface.co/datasets/nvidia/simready-assets/resolve/653d91e182011f357cf1644013cc94ddf194d349/vehicle_forklift_orange_a01/simready_usd/.thumbs/256x256/sm_vehicle_forklift_orange_a01_01.usd.png'),
    ('kendaraan/angkutan-umum', 'bus-kota', 'Bus kota', 'https://huggingface.co/datasets/UCLA-VAIL/UrbanVerse-SimReady-Validated/blob/26a8a585e3b2a48e690d736a7ae3b11eafdab695/urbanverse_bus_1533810c/usd/urbanverse_bus_1533810c.usd', 670091, 'UCLA-VAIL/UrbanVerse-SimReady-Validated', 'https://huggingface.co/datasets/UCLA-VAIL/UrbanVerse-SimReady-Validated/resolve/26a8a585e3b2a48e690d736a7ae3b11eafdab695/urbanverse_bus_1533810c/usd/.thumbs/256x256/urbanverse_bus_1533810c.usd.png'),
    ('kendaraan/niaga', 'van', 'Van', 'https://huggingface.co/datasets/UCLA-VAIL/UrbanVerse-SimReady-Validated/blob/268bfef74d551bbeb196f3febd9d1274e2295150/urbanverse_van_68f87aff/usd/urbanverse_van_68f87aff.usd', 6350675, 'UCLA-VAIL/UrbanVerse-SimReady-Validated', 'https://huggingface.co/datasets/UCLA-VAIL/UrbanVerse-SimReady-Validated/resolve/268bfef74d551bbeb196f3febd9d1274e2295150/urbanverse_van_68f87aff/usd/.thumbs/256x256/urbanverse_van_68f87aff.usd.png'),
    ('kendaraan/mobil', 'suv-1', 'SUV 1', 'https://huggingface.co/datasets/UCLA-VAIL/UrbanVerse-SimReady-Validated/blob/920d08b96eeeaa600fb96a1278cb740760b68097/urbanverse_suv_6c2f647e/usd/urbanverse_suv_6c2f647e.usd', 24347811, 'UCLA-VAIL/UrbanVerse-SimReady-Validated', 'https://huggingface.co/datasets/UCLA-VAIL/UrbanVerse-SimReady-Validated/resolve/920d08b96eeeaa600fb96a1278cb740760b68097/urbanverse_suv_6c2f647e/usd/.thumbs/256x256/urbanverse_suv_6c2f647e.usd.png'),
    ('kendaraan/mobil', 'suv-2', 'SUV 2', 'https://huggingface.co/datasets/UCLA-VAIL/UrbanVerse-SimReady-Validated/blob/05540e3bb305dd6a1052b152ea3666a95d02e4db/urbanverse_suv_26f042fc/usd/urbanverse_suv_26f042fc.usd', 29181429, 'UCLA-VAIL/UrbanVerse-SimReady-Validated', 'https://huggingface.co/datasets/UCLA-VAIL/UrbanVerse-SimReady-Validated/resolve/05540e3bb305dd6a1052b152ea3666a95d02e4db/urbanverse_suv_26f042fc/usd/.thumbs/256x256/urbanverse_suv_26f042fc.usd.png'),
    ('kendaraan/mobil', 'hatchback', 'Mobil hatchback', 'https://huggingface.co/datasets/UCLA-VAIL/UrbanVerse-SimReady-Validated/blob/d9f49b627032dfc5b759c7d4087d355e85d134c9/urbanverse_hatchback_car_10ffc9f5/usd/urbanverse_hatchback_car_10ffc9f5.usd', 21691686, 'UCLA-VAIL/UrbanVerse-SimReady-Validated', 'https://huggingface.co/datasets/UCLA-VAIL/UrbanVerse-SimReady-Validated/resolve/d9f49b627032dfc5b759c7d4087d355e85d134c9/urbanverse_hatchback_car_10ffc9f5/usd/.thumbs/256x256/urbanverse_hatchback_car_10ffc9f5.usd.png'),
    ('kendaraan/sepeda', 'sepeda-1', 'Sepeda 1', 'https://huggingface.co/datasets/UCLA-VAIL/UrbanVerse-SimReady-Validated/blob/1e8e2642d339ee7f15c7f1f2c292051bebab9b72/urbanverse_bicycle_3bde1ab6/usd/urbanverse_bicycle_3bde1ab6.usd', 3181445, 'UCLA-VAIL/UrbanVerse-SimReady-Validated', 'https://huggingface.co/datasets/UCLA-VAIL/UrbanVerse-SimReady-Validated/resolve/1e8e2642d339ee7f15c7f1f2c292051bebab9b72/urbanverse_bicycle_3bde1ab6/usd/.thumbs/256x256/urbanverse_bicycle_3bde1ab6.usd.png'),
    ('kendaraan/sepeda', 'skuter-lipat', 'Skuter lipat', 'https://huggingface.co/datasets/projectsim/simready-assets/blob/00df61f5cd6c5b7430307506983c694006dd3400/folding_scooter/simready_usd/folding_scooter.usd', 10146271, 'projectsim/simready-assets', 'https://huggingface.co/datasets/projectsim/simready-assets/resolve/00df61f5cd6c5b7430307506983c694006dd3400/folding_scooter/simready_usd/.thumbs/256x256/folding_scooter.usd.png'),
    ('lingkungan/jalan-utilitas', 'kerucut-lalu-lintas-1', 'Kerucut lalu lintas garis ganda', 'https://huggingface.co/datasets/nvidia/simready-assets/blob/6096cec49ea707984376f554f4fb15b76fc1a7b0/construction_trafficCone_doubleBand_b01/simready_usd/sm_construction_trafficCone_doubleBand_b01_01.usda', 10492, 'nvidia/simready-assets', 'https://huggingface.co/datasets/nvidia/simready-assets/resolve/6096cec49ea707984376f554f4fb15b76fc1a7b0/construction_trafficCone_doubleBand_b01/simready_usd/.thumbs/256x256/sm_construction_trafficCone_doubleBand_b01_01.usda.png'),
    ('lingkungan/jalan-utilitas', 'kerucut-lalu-lintas-2', 'Kerucut lalu lintas 2', 'https://huggingface.co/datasets/NdotLight/SimReady_Assets/blob/f9cf9a977160a92f3f2d10a495f0297113724bba/traffic_cone/simready_usd/traffic_cone.usd', 575960, 'NdotLight/SimReady_Assets', 'https://huggingface.co/datasets/NdotLight/SimReady_Assets/resolve/f9cf9a977160a92f3f2d10a495f0297113724bba/traffic_cone/simready_usd/.thumbs/256x256/traffic_cone.usd.png'),
    ('lingkungan/jalan-utilitas', 'kerucut-dan-pembatas', 'Kerucut dan pembatas lalu lintas', 'https://huggingface.co/datasets/ForgeCAD/simready-assets/blob/11da4ca51b2bd4b44d2ba7a5f46bb37342615e42/traffic_cones_barriers/simready_usd/traffic_cones_barriers.usda', 8225, 'ForgeCAD/simready-assets', 'https://huggingface.co/datasets/ForgeCAD/simready-assets/resolve/11da4ca51b2bd4b44d2ba7a5f46bb37342615e42/traffic_cones_barriers/simready_usd/.thumbs/256x256/traffic_cones_barriers.usda.png'),
    ('lingkungan/jalan-utilitas', 'pembatas-jersey', 'Pembatas beton jersey', 'https://huggingface.co/datasets/UCLA-VAIL/UrbanVerse-SimReady-Validated/blob/aabec84139b62b7e68717589c56211ceb79e9615/urbanverse_jersey_barrier_3064d9fb/usd/urbanverse_jersey_barrier_3064d9fb.usd', 62557, 'UCLA-VAIL/UrbanVerse-SimReady-Validated', 'https://huggingface.co/datasets/UCLA-VAIL/UrbanVerse-SimReady-Validated/resolve/aabec84139b62b7e68717589c56211ceb79e9615/urbanverse_jersey_barrier_3064d9fb/usd/.thumbs/256x256/urbanverse_jersey_barrier_3064d9fb.usd.png'),
    ('lingkungan/jalan-utilitas', 'pembatas-beton', 'Pembatas beton', 'https://huggingface.co/datasets/NdotLight/SimReady_Assets/blob/7f0d3a260eda1fa929b8fd18137d52a192cd6b06/concrete_barrier/simready_usd/concrete_barrier.usd', 39578, 'NdotLight/SimReady_Assets', 'https://huggingface.co/datasets/NdotLight/SimReady_Assets/resolve/7f0d3a260eda1fa929b8fd18137d52a192cd6b06/concrete_barrier/simready_usd/.thumbs/256x256/concrete_barrier.usd.png'),
    ('lingkungan/jalan-utilitas', 'pembatas-keselamatan', 'Pembatas keselamatan jalan', 'https://huggingface.co/datasets/NdotLight/SimReady_Assets/blob/b5db8de3cdd9088cbc8ed8d22e3a721801fccb82/safety_barrier/simready_usd/safety_barrier.usd', 355781, 'NdotLight/SimReady_Assets', 'https://huggingface.co/datasets/NdotLight/SimReady_Assets/resolve/b5db8de3cdd9088cbc8ed8d22e3a721801fccb82/safety_barrier/simready_usd/.thumbs/256x256/safety_barrier.usd.png'),
    ('lingkungan/jalan-utilitas', 'pagar-pengaman-jalan', 'Pagar pengaman jalan (guard rail)', 'https://huggingface.co/datasets/nvidia/simready-assets/blob/653d91e182011f357cf1644013cc94ddf194d349/rail_guard_a09/simready_usd/sm_rail_guard_a09_01.usd', 24878, 'nvidia/simready-assets', 'https://huggingface.co/datasets/nvidia/simready-assets/resolve/653d91e182011f357cf1644013cc94ddf194d349/rail_guard_a09/simready_usd/.thumbs/256x256/sm_rail_guard_a09_01.usd.png'),
    ('lingkungan/jalan-utilitas', 'pagar-pembatas-logam', 'Pagar pembatas logam', 'https://huggingface.co/datasets/nvidia/simready-assets/blob/653d91e182011f357cf1644013cc94ddf194d349/barrier_fence_metal_a02/simready_usd/sm_barrier_fence_metal_a02_01.usd', 25011, 'nvidia/simready-assets', 'https://huggingface.co/datasets/nvidia/simready-assets/resolve/653d91e182011f357cf1644013cc94ddf194d349/barrier_fence_metal_a02/simready_usd/.thumbs/256x256/sm_barrier_fence_metal_a02_01.usd.png'),
    ('lingkungan/jalan-utilitas', 'lampu-jalan', 'Lampu jalan', 'https://huggingface.co/datasets/UCLA-VAIL/UrbanVerse-SimReady-Validated/blob/a6392e8a57f6aa193587ec0ded2c7926a1cd8dbf/urbanverse_street_light_28014931/usd/urbanverse_street_light_28014931.usd', 79976, 'UCLA-VAIL/UrbanVerse-SimReady-Validated', 'https://huggingface.co/datasets/UCLA-VAIL/UrbanVerse-SimReady-Validated/resolve/a6392e8a57f6aa193587ec0ded2c7926a1cd8dbf/urbanverse_street_light_28014931/usd/.thumbs/256x256/urbanverse_street_light_28014931.usd.png'),
    ('lingkungan/jalan-utilitas', 'tiang-lampu', 'Tiang lampu jalan', 'https://huggingface.co/datasets/UCLA-VAIL/UrbanVerse-SimReady-Validated/blob/d9f49b627032dfc5b759c7d4087d355e85d134c9/urbanverse_lamppost_16fc20d9/usd/urbanverse_lamppost_16fc20d9.usd', 10994927, 'UCLA-VAIL/UrbanVerse-SimReady-Validated', 'https://huggingface.co/datasets/UCLA-VAIL/UrbanVerse-SimReady-Validated/resolve/d9f49b627032dfc5b759c7d4087d355e85d134c9/urbanverse_lamppost_16fc20d9/usd/.thumbs/256x256/urbanverse_lamppost_16fc20d9.usd.png'),
    ('lingkungan/jalan-utilitas', 'rambu-stop', 'Rambu STOP', 'https://huggingface.co/datasets/UCLA-VAIL/UrbanVerse-SimReady-Validated/blob/d36338e9a0d3f07d217fefcfaaa9f462c306d8b2/urbanverse_stop_sign_adca408f/usd/urbanverse_stop_sign_adca408f.usd', 311318, 'UCLA-VAIL/UrbanVerse-SimReady-Validated', 'https://huggingface.co/datasets/UCLA-VAIL/UrbanVerse-SimReady-Validated/resolve/d36338e9a0d3f07d217fefcfaaa9f462c306d8b2/urbanverse_stop_sign_adca408f/usd/.thumbs/256x256/urbanverse_stop_sign_adca408f.usd.png'),
    ('lingkungan/jalan-utilitas', 'rambu-dilarang-masuk', 'Rambu dilarang masuk', 'https://huggingface.co/datasets/UCLA-VAIL/UrbanVerse-SimReady-Validated/blob/aabec84139b62b7e68717589c56211ceb79e9615/urbanverse_do_not_enter_sign_b3fe7a97/usd/urbanverse_do_not_enter_sign_b3fe7a97.usd', 71988, 'UCLA-VAIL/UrbanVerse-SimReady-Validated', 'https://huggingface.co/datasets/UCLA-VAIL/UrbanVerse-SimReady-Validated/resolve/aabec84139b62b7e68717589c56211ceb79e9615/urbanverse_do_not_enter_sign_b3fe7a97/usd/.thumbs/256x256/urbanverse_do_not_enter_sign_b3fe7a97.usd.png'),
    ('lingkungan/jalan-utilitas', 'meteran-parkir', 'Meteran parkir', 'https://huggingface.co/datasets/UCLA-VAIL/UrbanVerse-SimReady-Validated/blob/b6788f7162ff888336f29adc23f2b230efe36ed5/urbanverse_parking_meter_a1932b57/usd/urbanverse_parking_meter_a1932b57.usd', 2522198, 'UCLA-VAIL/UrbanVerse-SimReady-Validated', 'https://huggingface.co/datasets/UCLA-VAIL/UrbanVerse-SimReady-Validated/resolve/b6788f7162ff888336f29adc23f2b230efe36ed5/urbanverse_parking_meter_a1932b57/usd/.thumbs/256x256/urbanverse_parking_meter_a1932b57.usd.png'),
    ('lingkungan/jalan-utilitas', 'bolard', 'Bolard', 'https://huggingface.co/datasets/NdotLight/SimReady_Assets/blob/35e73f0d879624e8657cb449046add9e67709195/bollard/simready_usd/bollard.usd', 397294, 'NdotLight/SimReady_Assets', 'https://huggingface.co/datasets/NdotLight/SimReady_Assets/resolve/35e73f0d879624e8657cb449046add9e67709195/bollard/simready_usd/.thumbs/256x256/bollard.usd.png'),
    ('lingkungan/jalan-utilitas', 'penutup-gorong-gorong', 'Penutup gorong-gorong', 'https://huggingface.co/datasets/UCLA-VAIL/UrbanVerse-SimReady-Validated/blob/75062c78b7607258c9cee34189b4391bcef3d689/urbanverse_manhole_cover_4ccfb680/usd/urbanverse_manhole_cover_4ccfb680.usd', 591345, 'UCLA-VAIL/UrbanVerse-SimReady-Validated', 'https://huggingface.co/datasets/UCLA-VAIL/UrbanVerse-SimReady-Validated/resolve/75062c78b7607258c9cee34189b4391bcef3d689/urbanverse_manhole_cover_4ccfb680/usd/.thumbs/256x256/urbanverse_manhole_cover_4ccfb680.usd.png'),
    ('lingkungan/jalan-utilitas', 'rambu-jalan', 'Rambu jalan', 'https://huggingface.co/datasets/physicl/simready-assets/blob/7f093aba7523e6f727e4c4a9048ff14a9c9657bd/road_sign_2d27f234/usd/road_sign_2d27f234.usda', 1929, 'physicl/simready-assets', 'https://huggingface.co/datasets/physicl/simready-assets/resolve/7f093aba7523e6f727e4c4a9048ff14a9c9657bd/road_sign_2d27f234/usd/.thumbs/256x256/road_sign_2d27f234.usda.png'),
    ('lingkungan/jalan-utilitas', 'papan-nama-jalan', 'Papan nama jalan', 'https://huggingface.co/datasets/physicl/simready-assets/blob/7f093aba7523e6f727e4c4a9048ff14a9c9657bd/street_sign_6c4089d5/usd/street_sign_6c4089d5.usda', 1962, 'physicl/simready-assets', 'https://huggingface.co/datasets/physicl/simready-assets/resolve/7f093aba7523e6f727e4c4a9048ff14a9c9657bd/street_sign_6c4089d5/usd/.thumbs/256x256/street_sign_6c4089d5.usda.png'),
    ('lapak-usaha/reklame', 'papan-iklan-lipat', 'Papan iklan lipat A-frame', 'https://huggingface.co/datasets/NdotLight/SimReady_Assets/blob/545a31c3c3abdfc7dba3becc0e253db65f82e6b6/a_frame_sign/simready_usd/a_frame_sign.usd', 1522465, 'NdotLight/SimReady_Assets', 'https://huggingface.co/datasets/NdotLight/SimReady_Assets/resolve/545a31c3c3abdfc7dba3becc0e253db65f82e6b6/a_frame_sign/simready_usd/.thumbs/256x256/a_frame_sign.usd.png'),
    ('lingkungan/kota', 'perancah-h-frame', 'Perancah H-frame', 'https://huggingface.co/datasets/NdotLight/SimReady_Assets/blob/63fb6fcc4c91dd46a187eff94d69a4fb1c3b8e34/h_frame_scaffolding/simready_usd/h_frame_scaffolding.usd', 18363076, 'NdotLight/SimReady_Assets', 'https://huggingface.co/datasets/NdotLight/SimReady_Assets/resolve/63fb6fcc4c91dd46a187eff94d69a4fb1c3b8e34/h_frame_scaffolding/simready_usd/.thumbs/256x256/h_frame_scaffolding.usd.png'),
    ('lingkungan/kota', 'perancah-beroda', 'Perancah baja beroda', 'https://huggingface.co/datasets/nvidia/simready-assets/blob/653d91e182011f357cf1644013cc94ddf194d349/scaffold_rolling_steel_a03/simready_usd/sm_scaffold_rolling_steel_a03_01.usd', 22876, 'nvidia/simready-assets', 'https://huggingface.co/datasets/nvidia/simready-assets/resolve/653d91e182011f357cf1644013cc94ddf194d349/scaffold_rolling_steel_a03/simready_usd/.thumbs/256x256/sm_scaffold_rolling_steel_a03_01.usd.png'),
    ('lingkungan/kota', 'kontainer-sampah', 'Kontainer sampah besar (dumpster)', 'https://huggingface.co/datasets/UCLA-VAIL/UrbanVerse-SimReady-Validated/blob/d9f49b627032dfc5b759c7d4087d355e85d134c9/urbanverse_dumpster_16ec0aa9/usd/urbanverse_dumpster_16ec0aa9.usd', 1014784, 'UCLA-VAIL/UrbanVerse-SimReady-Validated', 'https://huggingface.co/datasets/UCLA-VAIL/UrbanVerse-SimReady-Validated/resolve/d9f49b627032dfc5b759c7d4087d355e85d134c9/urbanverse_dumpster_16ec0aa9/usd/.thumbs/256x256/urbanverse_dumpster_16ec0aa9.usd.png'),
    ('lingkungan/kota', 'bangku-taman-1', 'Bangku taman 1', 'https://huggingface.co/datasets/UCLA-VAIL/UrbanVerse-SimReady-Validated/blob/1e8e2642d339ee7f15c7f1f2c292051bebab9b72/urbanverse_bench_531b7f9d/usd/urbanverse_bench_531b7f9d.usd', 81751, 'UCLA-VAIL/UrbanVerse-SimReady-Validated', 'https://huggingface.co/datasets/UCLA-VAIL/UrbanVerse-SimReady-Validated/resolve/1e8e2642d339ee7f15c7f1f2c292051bebab9b72/urbanverse_bench_531b7f9d/usd/.thumbs/256x256/urbanverse_bench_531b7f9d.usd.png'),
    ('lingkungan/kota', 'bangku-taman-2', 'Bangku taman 2', 'https://huggingface.co/datasets/UCLA-VAIL/UrbanVerse-SimReady-Validated/blob/1e8e2642d339ee7f15c7f1f2c292051bebab9b72/urbanverse_bench_84426d65/usd/urbanverse_bench_84426d65.usd', 7221267, 'UCLA-VAIL/UrbanVerse-SimReady-Validated', 'https://huggingface.co/datasets/UCLA-VAIL/UrbanVerse-SimReady-Validated/resolve/1e8e2642d339ee7f15c7f1f2c292051bebab9b72/urbanverse_bench_84426d65/usd/.thumbs/256x256/urbanverse_bench_84426d65.usd.png'),
    ('lingkungan/kota', 'meja-piknik', 'Meja piknik', 'https://huggingface.co/datasets/UCLA-VAIL/UrbanVerse-SimReady-Validated/blob/b6788f7162ff888336f29adc23f2b230efe36ed5/urbanverse_picnic_table_629fd23c/usd/urbanverse_picnic_table_629fd23c.usd', 2013822, 'UCLA-VAIL/UrbanVerse-SimReady-Validated', 'https://huggingface.co/datasets/UCLA-VAIL/UrbanVerse-SimReady-Validated/resolve/b6788f7162ff888336f29adc23f2b230efe36ed5/urbanverse_picnic_table_629fd23c/usd/.thumbs/256x256/urbanverse_picnic_table_629fd23c.usd.png'),
    ('lingkungan/kota', 'lapak-koran', 'Lapak koran', 'https://huggingface.co/datasets/UCLA-VAIL/UrbanVerse-SimReady-Validated/blob/b6788f7162ff888336f29adc23f2b230efe36ed5/urbanverse_newspaper_stand_dabb692d/usd/urbanverse_newspaper_stand_dabb692d.usd', 2502019, 'UCLA-VAIL/UrbanVerse-SimReady-Validated', 'https://huggingface.co/datasets/UCLA-VAIL/UrbanVerse-SimReady-Validated/resolve/b6788f7162ff888336f29adc23f2b230efe36ed5/urbanverse_newspaper_stand_dabb692d/usd/.thumbs/256x256/urbanverse_newspaper_stand_dabb692d.usd.png'),
    ('lingkungan/kota', 'tempat-sampah-jalan', 'Tempat sampah jalan', 'https://huggingface.co/datasets/UCLA-VAIL/UrbanVerse-SimReady-Validated/blob/268bfef74d551bbeb196f3febd9d1274e2295150/urbanverse_trash_bin_79380cb7/usd/urbanverse_trash_bin_79380cb7.usd', 61257, 'UCLA-VAIL/UrbanVerse-SimReady-Validated', 'https://huggingface.co/datasets/UCLA-VAIL/UrbanVerse-SimReady-Validated/resolve/268bfef74d551bbeb196f3febd9d1274e2295150/urbanverse_trash_bin_79380cb7/usd/.thumbs/256x256/urbanverse_trash_bin_79380cb7.usd.png'),
    ('lingkungan/kota', 'tong-sampah-beroda', 'Tong sampah beroda', 'https://huggingface.co/datasets/ForgeCAD/simready-assets/blob/65920f9ea74b580e137ba9886964ca256256b421/wheelie_bin/simready_usd/wheelie_bin.usda', 6671, 'ForgeCAD/simready-assets', 'https://huggingface.co/datasets/ForgeCAD/simready-assets/resolve/65920f9ea74b580e137ba9886964ca256256b421/wheelie_bin/simready_usd/.thumbs/256x256/wheelie_bin.usda.png'),
    ('barang/perintilan', 'gerobak-dorong-1', 'Gerobak dorong (wheelbarrow) 1', 'https://huggingface.co/datasets/ForgeCAD/simready-assets/blob/b65c79c9d1adf7490b21d72bbf5a0f599bbd3fce/wheelbarrow/simready_usd/wheelbarrow.usda', 7086, 'ForgeCAD/simready-assets', 'https://huggingface.co/datasets/ForgeCAD/simready-assets/resolve/b65c79c9d1adf7490b21d72bbf5a0f599bbd3fce/wheelbarrow/simready_usd/.thumbs/256x256/wheelbarrow.usda.png'),
    ('barang/perintilan', 'gerobak-dorong-2', 'Gerobak dorong logam 2', 'https://huggingface.co/datasets/nvidia/simready-assets/blob/653d91e182011f357cf1644013cc94ddf194d349/construction_wheelbarrow_metal_a01/simready_usd/sm_construction_wheelbarrow_metal_a01_01.usd', 21365, 'nvidia/simready-assets', 'https://huggingface.co/datasets/nvidia/simready-assets/resolve/653d91e182011f357cf1644013cc94ddf194d349/construction_wheelbarrow_metal_a01/simready_usd/.thumbs/256x256/sm_construction_wheelbarrow_metal_a01_01.usd.png'),
    ('barang/perintilan', 'sekop', 'Sekop', 'https://huggingface.co/datasets/NdotLight/SimReady_Assets/blob/e1ed7dae3fb6ea1de2f55e10e1d77caa6a7c661c/shovel/simready_usd/shovel.usd', 3146045, 'NdotLight/SimReady_Assets', 'https://huggingface.co/datasets/NdotLight/SimReady_Assets/resolve/e1ed7dae3fb6ea1de2f55e10e1d77caa6a7c661c/shovel/simready_usd/.thumbs/256x256/shovel.usd.png'),
    ('barang/perintilan', 'tangga', 'Tangga', 'https://huggingface.co/datasets/NdotLight/SimReady_Assets/blob/d7d72c9f13ae45c18c95f58be4ea201b97a64f1b/ladder/simready_usd/ladder.usd', 3025948, 'NdotLight/SimReady_Assets', 'https://huggingface.co/datasets/NdotLight/SimReady_Assets/resolve/d7d72c9f13ae45c18c95f58be4ea201b97a64f1b/ladder/simready_usd/.thumbs/256x256/ladder.usd.png'),
    ('pakaian/aksesori', 'helm-keselamatan', 'Helm keselamatan', 'https://huggingface.co/datasets/NdotLight/SimReady_Assets/blob/84ed443bd818deed10b9416fe7134adb968df2c8/safety_helmet/simready_usd/safety_helmet.usd', 3247151, 'NdotLight/SimReady_Assets', 'https://huggingface.co/datasets/NdotLight/SimReady_Assets/resolve/84ed443bd818deed10b9416fe7134adb968df2c8/safety_helmet/simready_usd/.thumbs/256x256/safety_helmet.usd.png'),
    ('pakaian/aksesori', 'helm-proyek', 'Helm proyek (hard hat)', 'https://huggingface.co/datasets/nvidia/simready-assets/blob/653d91e182011f357cf1644013cc94ddf194d349/ppe_helmet_hardHat_a01/simready_usd/sm_ppe_helmet_hardHat_a01_01.usd', 21861, 'nvidia/simready-assets', 'https://huggingface.co/datasets/nvidia/simready-assets/resolve/653d91e182011f357cf1644013cc94ddf194d349/ppe_helmet_hardHat_a01/simready_usd/.thumbs/256x256/sm_ppe_helmet_hardHat_a01_01.usd.png'),
    ('barang/perintilan', 'alat-pemadam-api', 'Alat pemadam api ringan', 'https://huggingface.co/datasets/NdotLight/SimReady_Assets/blob/821750e8345f04111f54a567571182377890f6a9/fire_extinguisher/simready_usd/fire_extinguisher.usd', 3937823, 'NdotLight/SimReady_Assets', 'https://huggingface.co/datasets/NdotLight/SimReady_Assets/resolve/821750e8345f04111f54a567571182377890f6a9/fire_extinguisher/simready_usd/.thumbs/256x256/fire_extinguisher.usd.png'),
    ('barang/perintilan', 'alat-pemadam-api-portabel', 'Alat pemadam api portabel', 'https://huggingface.co/datasets/nvidia/simready-assets/blob/653d91e182011f357cf1644013cc94ddf194d349/fireProtection_extinguisher_portable_a01/simready_usd/sm_fireProtection_extinguisher_portable_a01_01.usd', 21395, 'nvidia/simready-assets', 'https://huggingface.co/datasets/nvidia/simready-assets/resolve/653d91e182011f357cf1644013cc94ddf194d349/fireProtection_extinguisher_portable_a01/simready_usd/.thumbs/256x256/sm_fireProtection_extinguisher_portable_a01_01.usd.png'),
    ('barang/perintilan', 'kompresor-udara', 'Kompresor udara', 'https://huggingface.co/datasets/nvidia/simready-assets/blob/653d91e182011f357cf1644013cc94ddf194d349/equipment_airCompressor_a01/simready_usd/sm_equipment_airCompressor_a01_01.usd', 21716, 'nvidia/simready-assets', 'https://huggingface.co/datasets/nvidia/simready-assets/resolve/653d91e182011f357cf1644013cc94ddf194d349/equipment_airCompressor_a01/simready_usd/.thumbs/256x256/sm_equipment_airCompressor_a01_01.usd.png'),
    ('barang/perintilan', 'tabung-gas', 'Tabung gas', 'https://huggingface.co/datasets/NdotLight/SimReady_Assets/blob/8e4d7bbbbb8e366108240d36537b6dccd276dd29/gas_cylinder/simready_usd/gas_cylinder.usd', 927793, 'NdotLight/SimReady_Assets', 'https://huggingface.co/datasets/NdotLight/SimReady_Assets/resolve/8e4d7bbbbb8e366108240d36537b6dccd276dd29/gas_cylinder/simready_usd/.thumbs/256x256/gas_cylinder.usd.png'),
    ('barang/perintilan', 'jeriken', 'Jeriken', 'https://huggingface.co/datasets/M-XR/marso-simready/blob/8d385b7a3caaff2262338fac0b6b4ee40e9e668e/plastic_jerrycan/usd/plastic_jerrycan.usda', 1926, 'M-XR/marso-simready', 'https://huggingface.co/datasets/M-XR/marso-simready/resolve/8d385b7a3caaff2262338fac0b6b4ee40e9e668e/plastic_jerrycan/usd/.thumbs/256x256/plastic_jerrycan.usda.png'),
    ('barang/perintilan', 'drum-baja', 'Drum baja', 'https://huggingface.co/datasets/NdotLight/SimReady_Assets/blob/1d04fac22ecd800cc94089572cca61e19b680157/steel_drum/simready_usd/steel_drum.usd', 3205607, 'NdotLight/SimReady_Assets', 'https://huggingface.co/datasets/NdotLight/SimReady_Assets/resolve/1d04fac22ecd800cc94089572cca61e19b680157/steel_drum/simready_usd/.thumbs/256x256/steel_drum.usd.png'),
    ('barang/perintilan', 'kotak-kontainer', 'Kotak kontainer', 'https://huggingface.co/datasets/NdotLight/SimReady_Assets/blob/fd36c11f49a793cebf2c2a8fdb41864c2a4e0acb/container_box/simready_usd/container_box.usd', 2324157, 'NdotLight/SimReady_Assets', 'https://huggingface.co/datasets/NdotLight/SimReady_Assets/resolve/fd36c11f49a793cebf2c2a8fdb41864c2a4e0acb/container_box/simready_usd/.thumbs/256x256/container_box.usd.png'),
    ('barang/perintilan', 'palet-1', 'Palet 1', 'https://huggingface.co/datasets/ForgeCAD/simready-assets/blob/0573053fa2c9174ca2a4678a462ec4dfd3035d59/pallet/simready_usd/pallet.usda', 26363, 'ForgeCAD/simready-assets', 'https://huggingface.co/datasets/ForgeCAD/simready-assets/resolve/0573053fa2c9174ca2a4678a462ec4dfd3035d59/pallet/simready_usd/.thumbs/256x256/pallet.usda.png'),
    ('barang/perintilan', 'palet-kayu', 'Palet kayu berkolar', 'https://huggingface.co/datasets/nvidia/simready-assets/blob/653d91e182011f357cf1644013cc94ddf194d349/pallet_collar_wood_a06/simready_usd/sm_pallet_collar_wood_a06_01.usd', 22852, 'nvidia/simready-assets', 'https://huggingface.co/datasets/nvidia/simready-assets/resolve/653d91e182011f357cf1644013cc94ddf194d349/pallet_collar_wood_a06/simready_usd/.thumbs/256x256/sm_pallet_collar_wood_a06_01.usd.png'),
    ('interior/furnitur', 'rak-gudang-panjang', 'Rak gudang panjang', 'https://huggingface.co/datasets/nvidia/simready-assets/blob/653d91e182011f357cf1644013cc94ddf194d349/rack_long_empty_a01/simready_usd/sm_rack_long_empty_a01_01.usd', 25811, 'nvidia/simready-assets', 'https://huggingface.co/datasets/nvidia/simready-assets/resolve/653d91e182011f357cf1644013cc94ddf194d349/rack_long_empty_a01/simready_usd/.thumbs/256x256/sm_rack_long_empty_a01_01.usd.png'),
    ('interior/furnitur', 'rak-gudang-besar', 'Rak gudang besar', 'https://huggingface.co/datasets/nvidia/simready-assets/blob/653d91e182011f357cf1644013cc94ddf194d349/rack_large_empty_a01/simready_usd/sm_rack_large_empty_a01_01.usd', 25823, 'nvidia/simready-assets', 'https://huggingface.co/datasets/nvidia/simready-assets/resolve/653d91e182011f357cf1644013cc94ddf194d349/rack_large_empty_a01/simready_usd/.thumbs/256x256/sm_rack_large_empty_a01_01.usd.png'),
    ('interior/furnitur', 'rak-penyimpanan-1', 'Rak penyimpanan 1', 'https://huggingface.co/datasets/nvidia/simready-assets/blob/653d91e182011f357cf1644013cc94ddf194d349/storage_shelf_basic_a01/simready_usd/sm_storage_shelf_basic_a01_01.usd', 22776, 'nvidia/simready-assets', 'https://huggingface.co/datasets/nvidia/simready-assets/resolve/653d91e182011f357cf1644013cc94ddf194d349/storage_shelf_basic_a01/simready_usd/.thumbs/256x256/sm_storage_shelf_basic_a01_01.usd.png'),
    ('interior/furnitur', 'rak-penyimpanan-2', 'Rak penyimpanan 2', 'https://huggingface.co/datasets/nvidia/simready-assets/blob/653d91e182011f357cf1644013cc94ddf194d349/storage_shelf_basic_b01/simready_usd/sm_storage_shelf_basic_b01_01.usd', 22918, 'nvidia/simready-assets', 'https://huggingface.co/datasets/nvidia/simready-assets/resolve/653d91e182011f357cf1644013cc94ddf194d349/storage_shelf_basic_b01/simready_usd/.thumbs/256x256/sm_storage_shelf_basic_b01_01.usd.png'),
    ('barang/perintilan', 'kardus-tertutup', 'Kardus tertutup gudang', 'https://huggingface.co/datasets/nvidia/simready-assets/blob/dd1221ce6cb796f5a62dc6534bf9e902c995bfb2/warehouse_cardboardBox_sealed_b01/simready_usd/sm_warehouse_cardboardBox_sealed_b01_01.usda', 10568, 'nvidia/simready-assets', 'https://huggingface.co/datasets/nvidia/simready-assets/resolve/dd1221ce6cb796f5a62dc6534bf9e902c995bfb2/warehouse_cardboardBox_sealed_b01/simready_usd/.thumbs/256x256/sm_warehouse_cardboardBox_sealed_b01_01.usda.png'),
    ('barang/perintilan', 'peti-biru', 'Peti gudang biru', 'https://huggingface.co/datasets/nvidia/simready-assets/blob/dd1221ce6cb796f5a62dc6534bf9e902c995bfb2/warehouse_crate_blue_a08/simready_usd/sm_warehouse_crate_blue_a08_01.usda', 10391, 'nvidia/simready-assets', 'https://huggingface.co/datasets/nvidia/simready-assets/resolve/dd1221ce6cb796f5a62dc6534bf9e902c995bfb2/warehouse_crate_blue_a08/simready_usd/.thumbs/256x256/sm_warehouse_crate_blue_a08_01.usda.png'),
    ('barang/perintilan', 'peti-kayu', 'Peti kayu penyimpanan', 'https://huggingface.co/datasets/nvidia/simready-assets/blob/21b045a878e13d4ca922f0f8ebc2ff1e84bb06d4/storage_crate_wooden_a01/simready_usd/sm_storage_crate_wooden_a01_01.usda', 10462, 'nvidia/simready-assets', 'https://huggingface.co/datasets/nvidia/simready-assets/resolve/21b045a878e13d4ca922f0f8ebc2ff1e84bb06d4/storage_crate_wooden_a01/simready_usd/.thumbs/256x256/sm_storage_crate_wooden_a01_01.usda.png'),
    ('interior/furnitur', 'meja-kayu-gelap', 'Meja kayu gelap rangka logam', 'https://huggingface.co/datasets/projectsim/simready-assets/blob/00df61f5cd6c5b7430307506983c694006dd3400/table_dark_wood_metal_frame/simready_usd/table_dark_wood_metal_frame.usd', 1348532, 'projectsim/simready-assets', 'https://huggingface.co/datasets/projectsim/simready-assets/resolve/00df61f5cd6c5b7430307506983c694006dd3400/table_dark_wood_metal_frame/simready_usd/.thumbs/256x256/table_dark_wood_metal_frame.usd.png'),
    ('interior/furnitur', 'kursi-lipat', 'Kursi lipat', 'https://huggingface.co/datasets/projectsim/simready-assets/blob/c980bea3bef5d0bb1afbf5cf5583b56504d5fb84/folding_chair/simready_usd/folding_chair.usd', 2497732, 'projectsim/simready-assets', 'https://huggingface.co/datasets/projectsim/simready-assets/resolve/c980bea3bef5d0bb1afbf5cf5583b56504d5fb84/folding_chair/simready_usd/.thumbs/256x256/folding_chair.usd.png'),
    ('komponen/mobil', 'ban-mobil', 'Ban mobil', 'https://huggingface.co/datasets/physicl/simready-assets/blob/7f093aba7523e6f727e4c4a9048ff14a9c9657bd/tire_16bd1fbc/usd/tire_16bd1fbc.usda', 1935, 'physicl/simready-assets', 'https://huggingface.co/datasets/physicl/simready-assets/resolve/7f093aba7523e6f727e4c4a9048ff14a9c9657bd/tire_16bd1fbc/usd/.thumbs/256x256/tire_16bd1fbc.usda.png'),
    ('barang/perintilan', 'troli-tangan', 'Troli tangan (hand truck)', 'https://huggingface.co/datasets/NdotLight/SimReady_Assets/blob/245601433084cdbbf5e7a4f381717d94d14819fb/handtruck/simready_usd/handtruck.usd', 20137077, 'NdotLight/SimReady_Assets', 'https://huggingface.co/datasets/NdotLight/SimReady_Assets/resolve/245601433084cdbbf5e7a4f381717d94d14819fb/handtruck/simready_usd/.thumbs/256x256/handtruck.usd.png'),
    ('barang/perintilan', 'doli-platform', 'Doli platform', 'https://huggingface.co/datasets/NdotLight/SimReady_Assets/blob/f50100784f783a9866d077437993150b316e5144/platform_dolly/simready_usd/platform_dolly.usd', 3106608, 'NdotLight/SimReady_Assets', 'https://huggingface.co/datasets/NdotLight/SimReady_Assets/resolve/f50100784f783a9866d077437993150b316e5144/platform_dolly/simready_usd/.thumbs/256x256/platform_dolly.usd.png'),
]
cur_keys, used_uid = set(), set()
for cat, nid, name, page, size, ds, pv in SIMREADY:
    add(cat, 'simready', nid, name, page.replace('/blob/', '/resolve/'), size, 'CC BY 4.0',
        f'{ds} (via NVIDIA SimReady Central)', pv, page, region='umum', tags=['openusd', 'simready', ds])
    m = re.match(r'https://huggingface\.co/datasets/([^/]+/[^/]+)/blob/([^/]+)/(.+)$', page)
    cur_keys.add((m.group(1), m.group(2), re.sub(r'/(simready_usd|usd)/[^/]+$', '', m.group(3))))
    used_uid.add('simready:' + nid)

ROBOT_DS = {'AGIBOT-X/simready-assets', 'AGIBOT-Yuanzheng/A3_Ultra_usd', 'Comau/N220-27', 'Comau/S18-17',
    'FANUC-CORPORATION/SimReady-Assets', 'Menlo/asimov-1-simready-usd', 'TeradyneRobotics/UniversalRobots',
    'agibot-assets/simready-assets', 'deeproboticslab/simready-assets', 'enactic/openarm-isaac-assets',
    'standardbots/simready-core', 'standardbots/simready-spark', 'standardbots/simready-thor'}
def simready_category(ds, n):
    if ds in ('Robotiq-Official/simready-assets', 'onrobot/simready-grippers'): return 'robotika/gripper'
    if ds == 'zeroerr/simready-erob': return 'robotika/komponen'
    if ds == 'frankarobotics/simready-assets': return 'robotika/gripper' if 'hand' in n else 'robotika/robot'
    if ds in ROBOT_DS: return 'robotika/robot'
    if ds == 'econsystems/simready-assets': return 'barang/produk-elektronik'
    if ds.startswith(('Vertiv/', 'TraneTechnologies/')) or ds in ('nvidia/simready-dsx', 'LGElectronics/simready-dsx'): return 'interior/elektronik'
    if re.fullmatch(r'D\d+', n): return 'barang/perintilan'
    return rules(n, [
        ('gripper robotiq schunk allegrohand', 'robotika/gripper'),
        ('fanuc yaskawa motoman universalrobots kinova humanoid quadruped robot*', 'robotika/robot'),
        ('forklift truck van pickup', 'kendaraan/niaga'), ('bus', 'kendaraan/angkutan-umum'),
        ('suv hatchback sedan coupe', 'kendaraan/mobil'), ('motorcycle scooter', 'kendaraan/motor'),
        ('bicycle bike', 'kendaraan/sepeda'), ('wheelchair', 'kendaraan/tradisional'),
        ('tire tyre brake engine carburetor drivetrain bodypart steering', 'komponen/mobil'),
        ('traffic cone barrier bollard lamppost manhole crosswalk', 'lingkungan/jalan-utilitas'),
        ('urbanverse bench dumpster postbox', 'lingkungan/kota'),
        ('helmet boot boots shoe shoes glove gloves vest sunglasses hat cap', 'pakaian/aksesori'),
        ('shirt jacket pants dress', 'pakaian/baju'),
        ('refrigerator dishwasher microwave laundry washer dryer television tv monitor laptop computer server camera display speaker printer', 'interior/elektronik'),
        ('food kitchenware utensil dishware beverage plate bowl mug cup kettle blender toaster oven wok pan pot knife spoon fork chopstick bottle jar can carton', 'barang/dapur-makanan'),
        ('table chair stool sofa armchair cabinet shelf shelving rack desk bed wardrobe drawer', 'interior/furnitur'),
        ('toy ball soccer football chess skate skateboard', 'barang/olahraga-hobi'),
        ('dog cat horse', 'hewan/peliharaan'), ('bird', 'hewan/burung'), ('fish', 'hewan/air'),
        ('plant tree flower planter', 'lingkungan/tanaman'),
        ('vase statue decor towel soap mirror lamp candle', 'barang/rumah-tangga'),
        ('hospital school building house warehouse', 'bangunan/fasilitas-publik')], 'barang/perintilan')

def slug(s): return re.sub(r'-+', '-', re.sub(r'[^a-z0-9]+', '-', s.lower())).strip('-')
def human(folder):
    if re.fullmatch(r'D\d+', folder): return f'Aset PalatialSim {folder}'
    s = re.sub(r'\s+', ' ', re.sub(r'([a-z0-9])([A-Z])', r'\1 \2', folder).replace('_', ' ').replace('-', ' ')).strip()
    return s[:1].upper() + s[1:]
def norm_lic(v):
    if not v: return 'Lihat lisensi di halaman dataset'
    if v.startswith('cc-by-4.0'): return 'CC BY 4.0'
    if v.startswith('cc-by-nc-2.0'): return 'CC BY-NC 2.0 (non-komersial)'
    if v.startswith('apache-2.0'): return 'Apache 2.0'
    if v == 'other': return 'Lisensi lain (other), lihat halaman dataset'
    return v

sc = os.path.join(TMP, 'simready-central')
git('clone', '-q', '--depth', '1', 'https://github.com/NVIDIA-Omniverse/simready-central.git', sc)
sim_assets = []
for org in sorted(os.listdir(os.path.join(sc, 'submissions'))):
    for dsname in sorted(os.listdir(os.path.join(sc, 'submissions', org))):
        for url in open(os.path.join(sc, 'submissions', org, dsname), encoding='utf-8'):
            url = url.strip()
            if not url: continue
            m = re.match(r'https://huggingface\.co/datasets/([^/]+/[^/]+)/resolve/([^/]+)/(.+)/com\.nvidia\.simready\.packaging\.json$', url)
            if m: sim_assets.append((m.group(1), m.group(2), m.group(3), url))
SIMREADY_PER_DS = defaultdict(int)
for ds, _, _, _ in sim_assets: SIMREADY_PER_DS[ds] += 1
SIMREADY_LIC = {}
for ds in sorted(SIMREADY_PER_DS):
    lic = (json.loads(get(f'https://huggingface.co/api/datasets/{ds}')).get('cardData') or {}).get('license')
    if not lic:  # ambil dari field license packaging.json aset pertama koleksi itu
        sample = next(u for d, _, _, u in sim_assets if d == ds)
        lic = json.loads(get(sample)).get('license')
    SIMREADY_LIC[ds] = norm_lic(lic and lic.lower())
dup = defaultdict(int)
for ds, _, folder, _ in sim_assets: dup[(ds, folder)] += 1
for ds, commit, folder, url in sim_assets:
    if (ds, commit, folder) in cur_keys: continue
    nid = f"{slug(ds.split('/')[0])}-{slug(folder)}"
    if dup[(ds, folder)] > 1: nid += f'-{commit[:8]}'
    base, i = nid, 2
    while 'simready:' + nid in used_uid: nid = f'{base}-{i}'; i += 1
    used_uid.add('simready:' + nid)
    add(simready_category(ds, folder), 'simready', nid, human(folder), url, None, SIMREADY_LIC[ds],
        f'{ds} (via NVIDIA SimReady Central)', None,
        f'https://huggingface.co/datasets/{ds}/tree/{commit}/{folder}',
        region='umum', tags=['openusd', 'simready', ds])
# ---------- tulis output ----------
# ---------- 6. hyp3rclaw/crayon-humans (editor karakter; GLB dibuat lewat Export di editor) ----------
CRAYON = [
    ('Athlete', 'male', 'Kai Moreno', 'Sprinter'),
    ('Athlete', 'female', 'Leo Reyes', 'Gymnast'),
    ('Survivor', 'male', 'Cole Brandt', 'Mountain scout'),
    ('Survivor', 'female', 'Wren Calloway', 'Archer and tracker'),
    ('Agent', 'male', 'Marcus Adeyemi', 'Field agent'),
    ('Agent', 'female', 'Yuna Seo', 'Infiltrator'),
    ('Mechanic', 'male', 'Gus Petrov', 'Garage owner'),
    ('Mechanic', 'female', 'Imani Brooks', 'Engine builder'),
]
for tpl, sex, n, role in CRAYON:
    add('karakter/warga', 'crayon', f'{tpl}-{sex}'.lower(), f'{n} ({role})', 'https://github.com/hyp3rclaw/crayon-humans', None, 'CC BY 4.0', 'Crayon (Crayon Humans)',
        'https://raw.githubusercontent.com/hyp3rclaw/crayon-humans/981ae1af7c30320dabbd6199372987884667cacc/docs/images/crew.jpg', 'https://github.com/hyp3rclaw/crayon-humans', region='global', manual_export=True)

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
        rows.append(f"| `{e['uid']}` | {e['name'].replace('|', '/')} | {e['source']} | {e['license']} | {mb} | {pv} | [{'editor' if e.get('manual_export') else 'unduh'}]({e['download_url']}) |")
    write(f'assets/{cat}/README.md', f'# {cat}\n\n{len(items)} aset.\n\n| id | Nama | Sumber | Lisensi | Ukuran | Gambar | File |\n|---|---|---|---|---|---|---|\n' + '\n'.join(rows) + '\n')
    write(f'assets/{cat}/catalog.json', json.dumps(items, ensure_ascii=False, indent=1))
lama = [e for e in entries if e['source'] != 'simready']
sim = [e for e in entries if e['source'] == 'simready']
write('catalog.json', json.dumps(lama, ensure_ascii=False, separators=(',', ':')))
chunks, cur, size = [], [], 2
for e in sim:
    s = len(json.dumps(e, ensure_ascii=False, separators=(',', ':')).encode()) + 1
    if cur and size + s > 2_300_000:
        chunks.append(cur); cur, size = [], 2
    cur.append(e); size += s
if cur: chunks.append(cur)
for n, c in enumerate(chunks, 1):
    write(f'catalog-simready-{n}.json', json.dumps(c, ensure_ascii=False, separators=(',', ':')))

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
Katalog utama terpecah menjadi `catalog.json` (sumber lama) dan `catalog-simready-1.json`, `catalog-simready-2.json`, dan seterusnya (SimReady); `tools/ambil.mjs` menggabungkannya otomatis.
Sumber `simready` berisi seluruh {count['simready']} aset publik NVIDIA SimReady Central (OpenUSD untuk simulasi).

## Pakai (Node 18+)

    node tools/ambil.mjs --cari angkot
    node tools/ambil.mjs --kategori kendaraan
    node tools/ambil.mjs chalidade:becak pandhu:angkot --ke downloads
    node tools/ambil.mjs --cari simready
    node tools/ambil.mjs simready:truk-jungkit-abu --ke downloads

Hasil unduhan tersusun per kategori/sub-kategori, disertai ATTRIBUTION.md.
Aset dengan nama mirip dari sumber berbeda sengaja dipertahankan sebagai alternatif.
Aset `simready:` berformat OpenUSD (.usd/.usda) untuk simulasi (mis. Isaac Sim/Omniverse), bukan GLB game browser; pengunduh mengambil seluruh paket foldernya karena file utama mereferensikan payload/tekstur relatif.

## Sumber dan lisensi

Lihat [SOURCES.md](SOURCES.md). Lisensi mengikuti sumber masing-masing, baca sebelum dipakai.

## Kategori
{idx}""")
src = [('chalidade', 'https://github.com/chalidade/character-3d', 'Lisensi sendiri', 'Gratis termasuk komersial. Wajib kredit: "Aset 3D oleh chalidade, https://github.com/chalidade/character-3d". Aset tidak boleh dijual ulang.'),
    ('pandhu', 'https://github.com/PandhuWibowo/asia-3d-assets', 'CC BY 4.0 (skrip MIT)', 'Boleh komersial, wajib kredit dan sebutkan perubahan. Sebagian turunan Rocketbox/ICT-FaceKit (MIT), tekstur Poly Haven (CC0), bentuk landmark dari OpenStreetMap (ODbL).'),
    ('kaykit', 'https://github.com/KayKit-Game-Assets', 'CC0 1.0', 'Bebas dipakai, kredit tidak wajib. Gaya low poly, bukan khas Indonesia.'),
    ('toxsam', 'https://github.com/ToxSam/open-source-3D-assets', 'CC0 1.0', 'Bebas dipakai. Model oleh Polygonal Mind, untuk dunia virtual, bukan khas Indonesia.'),
    ('crayon', 'https://github.com/hyp3rclaw/crayon-humans', 'CC BY 4.0', 'Delapan karakter siap pakai dari editor karakter. Bukan file siap unduh: jalankan editornya lalu Export (GLB). Wajib kredit: "Made with Crayon Humans by Crayon".'),
    ('simready', 'https://huggingface.co/spaces/nvidia/simready-central', 'Per koleksi (lihat tabel di bawah)', 'Seluruh aset publik NVIDIA SimReady Central, format OpenUSD (.usd/.usda) untuk simulasi, bukan GLB game browser. Katalog hanya menyimpan metadata dan tautan ke dataset pemiliknya, bukan menyalin file model. Kredit pemilik koleksi wajib sesuai lisensinya (tercantum di author dan license tiap entri). File utama sering layer pembungkus; ambil.mjs mengunduh seluruh paket folder aset (payload, tekstur, lisensi; tanpa .thumbs) agar referensi relatifnya utuh. Ukuran di katalog, bila ada, adalah file utama saja; paket lengkap bisa jauh lebih besar.')]
write('SOURCES.md', '# Sumber aset\n\n| Sumber | Repo | Jumlah | Lisensi | Catatan |\n|---|---|---|---|---|\n' +
    '\n'.join(f'| {a} | {b} | {count[a]} | {c} | {d} |' for a, b, c, d in src) +
    '\n\n## Koleksi simready (NVIDIA SimReady Central)\n\n' +
    'Daftar paket publik diambil dari https://github.com/NVIDIA-Omniverse/simready-central/tree/main/submissions (satu baris per aset, URL packaging.json ter-pin commit dataset pemiliknya). Lisensi dicek per dataset; untuk AGIBOT-X/simready-assets dan nvidia/isaacsim-assets lisensi dataset kosong di API Hugging Face sehingga diambil dari field license di packaging.json sampel asetnya. TeradyneRobotics/UniversalRobots berlisensi "other", baca halaman datasetnya sebelum memakai. Style3D-AI/Style3D_Household CC BY-NC 2.0, non-komersial saja.\n\n' +
    '| Koleksi (dataset Hugging Face) | Jumlah | Lisensi |\n|---|---|---|\n' +
    '\n'.join(f'| https://huggingface.co/datasets/{ds} | {SIMREADY_PER_DS[ds]} | {SIMREADY_LIC[ds]} |' for ds in sorted(SIMREADY_PER_DS)) + '\n')
shutil.rmtree(TMP, ignore_errors=True)
print(len(entries), dict(count), len(groups), 'sub-kategori')
