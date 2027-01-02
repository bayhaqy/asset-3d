# asset-3d

Katalog 9245 model 3D dari 6 sumber, dikelompokkan per kategori dan sub-kategori.
Repo ini menyimpan katalog dan pengunduh, bukan file modelnya (totalnya beberapa GB). File diambil langsung dari repo pembuatnya.
Katalog utama terpecah menjadi `catalog.json` (sumber lama) dan `catalog-simready-1.json`, `catalog-simready-2.json`, dan seterusnya (SimReady); `tools/ambil.mjs` menggabungkannya otomatis.
Sumber `simready` berisi seluruh 6483 aset publik NVIDIA SimReady Central (OpenUSD untuk simulasi).

## Pakai (Node 18+)

    node tools/ambil.mjs --cari angkot
    node tools/ambil.mjs --kategori kendaraan
    node tools/ambil.mjs chalidade:becak pandhu:angkot --ke downloads
    node tools/ambil.mjs --cari simready
    node tools/ambil.mjs simready:truk-jungkit-abu --ke downloads

Hasil unduhan tersusun per kategori/sub-kategori, disertai ATTRIBUTION.md.
Aset dengan nama mirip dari sumber berbeda sengaja dipertahankan sebagai alternatif.
Aset `simready:` berformat OpenUSD (.usd/.usda) untuk simulasi (mis. Isaac Sim/Omniverse), bukan GLB game browser; pengunduh mengambil seluruh paket foldernya karena file utama mereferensikan payload/tekstur relatif. Ukuran paket bisa jauh lebih besar dari ukuran file utama; sebagian entri simready ukuran file utamanya tidak dicatat di katalog.

## Sumber dan lisensi

Lihat [SOURCES.md](SOURCES.md). Lisensi mengikuti sumber masing-masing, baca sebelum dipakai.

## Kategori

### bangunan (251)

- [fasilitas-publik](assets/bangunan/fasilitas-publik/) (126)
- [hunian](assets/bangunan/hunian/) (26)
- [ibadah-gerbang-makam](assets/bangunan/ibadah-gerbang-makam/) (12)
- [jasa](assets/bangunan/jasa/) (8)
- [kantor-gedung](assets/bangunan/kantor-gedung/) (9)
- [kuliner](assets/bangunan/kuliner/) (29)
- [landmark](assets/bangunan/landmark/) (12)
- [olahraga](assets/bangunan/olahraga/) (3)
- [toko-usaha](assets/bangunan/toko-usaha/) (26)

### barang (5594)

- [alat-musik](assets/barang/alat-musik/) (8)
- [dapur-makanan](assets/barang/dapur-makanan/) (1481)
- [olahraga-hobi](assets/barang/olahraga-hobi/) (60)
- [perintilan](assets/barang/perintilan/) (3571)
- [produk-elektronik](assets/barang/produk-elektronik/) (29)
- [prototipe](assets/barang/prototipe/) (72)
- [rumah-tangga](assets/barang/rumah-tangga/) (358)
- [tas-perlengkapan](assets/barang/tas-perlengkapan/) (15)

### dunia-virtual (991)

- [abm](assets/dunia-virtual/abm/) (54)
- [aero-system](assets/dunia-virtual/aero-system/) (15)
- [avatar-garden](assets/dunia-virtual/avatar-garden/) (126)
- [avatar-show](assets/dunia-virtual/avatar-show/) (48)
- [ca-world](assets/dunia-virtual/ca-world/) (68)
- [christmas](assets/dunia-virtual/christmas/) (40)
- [chromatic-chaos](assets/dunia-virtual/chromatic-chaos/) (56)
- [cryptoavatars-retro-booth](assets/dunia-virtual/cryptoavatars-retro-booth/) (54)
- [crystal-crossroads](assets/dunia-virtual/crystal-crossroads/) (64)
- [lunar-year](assets/dunia-virtual/lunar-year/) (52)
- [medieval-fair](assets/dunia-virtual/medieval-fair/) (35)
- [momuspark](assets/dunia-virtual/momuspark/) (72)
- [tomb-chaser-1](assets/dunia-virtual/tomb-chaser-1/) (55)
- [tomb-chaser-2](assets/dunia-virtual/tomb-chaser-2/) (50)
- [towers](assets/dunia-virtual/towers/) (89)
- [transit](assets/dunia-virtual/transit/) (23)
- [trash-polka](assets/dunia-virtual/trash-polka/) (30)
- [xyz](assets/dunia-virtual/xyz/) (60)

### fantasi (593)

- [dungeon](assets/fantasi/dungeon/) (203)
- [halloween](assets/fantasi/halloween/) (63)
- [karakter-senjata](assets/fantasi/karakter-senjata/) (49)
- [luar-angkasa](assets/fantasi/luar-angkasa/) (57)
- [medieval](assets/fantasi/medieval/) (221)

### hewan (49)

- [air](assets/hewan/air/) (6)
- [burung](assets/hewan/burung/) (4)
- [peliharaan](assets/hewan/peliharaan/) (9)
- [reptil](assets/hewan/reptil/) (16)
- [ternak](assets/hewan/ternak/) (14)

### interior (548)

- [elektronik](assets/interior/elektronik/) (220)
- [furnitur](assets/interior/furnitur/) (295)
- [pintu](assets/interior/pintu/) (6)
- [ruangan](assets/interior/ruangan/) (15)
- [ruangan-lantai](assets/interior/ruangan-lantai/) (12)

### karakter (173)

- [anak](assets/karakter/anak/) (9)
- [antagonis](assets/karakter/antagonis/) (14)
- [bagian-kepala](assets/karakter/bagian-kepala/) (10)
- [bagian-rambut](assets/karakter/bagian-rambut/) (11)
- [hantu](assets/karakter/hantu/) (33)
- [profesi](assets/karakter/profesi/) (32)
- [warga](assets/karakter/warga/) (64)

### kendaraan (87)

- [air](assets/kendaraan/air/) (1)
- [angkutan-umum](assets/kendaraan/angkutan-umum/) (10)
- [layanan-darurat](assets/kendaraan/layanan-darurat/) (3)
- [mobil](assets/kendaraan/mobil/) (17)
- [motor](assets/kendaraan/motor/) (15)
- [niaga](assets/kendaraan/niaga/) (22)
- [sepeda](assets/kendaraan/sepeda/) (15)
- [tradisional](assets/kendaraan/tradisional/) (4)

### komponen (257)

- [angkot](assets/komponen/angkot/) (19)
- [bus](assets/komponen/bus/) (44)
- [mobil](assets/komponen/mobil/) (152)
- [motor](assets/komponen/motor/) (22)
- [sepeda](assets/komponen/sepeda/) (20)

### lapak-usaha (52)

- [gerobak](assets/lapak-usaha/gerobak/) (18)
- [perlengkapan](assets/lapak-usaha/perlengkapan/) (3)
- [reklame](assets/lapak-usaha/reklame/) (2)
- [stand-kios](assets/lapak-usaha/stand-kios/) (18)
- [tenda-angkringan](assets/lapak-usaha/tenda-angkringan/) (11)

### lingkungan (282)

- [air](assets/lingkungan/air/) (13)
- [alam](assets/lingkungan/alam/) (18)
- [jalan-utilitas](assets/lingkungan/jalan-utilitas/) (74)
- [kota](assets/lingkungan/kota/) (131)
- [tanaman](assets/lingkungan/tanaman/) (46)

### pakaian (65)

- [aksesori](assets/pakaian/aksesori/) (49)
- [baju](assets/pakaian/baju/) (16)

### robotika (303)

- [gripper](assets/robotika/gripper/) (35)
- [komponen](assets/robotika/komponen/) (4)
- [robot](assets/robotika/robot/) (264)
