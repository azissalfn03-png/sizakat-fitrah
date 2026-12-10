"""
Membangun versi STATIC (client-side) SiZakat untuk GitHub Pages.

Semua logika struktur data (Array, Struct/Record, Queue FIFO) diimplementasikan
ulang 1:1 dalam JavaScript murni (static/app.js) dan data disimpan di
localStorage browser — GitHub Pages hanya melayani file statis, jadi seluruh
"backend" berjalan di browser. Python asli (struktur_data.py + Flask) tetap
ada di repo untuk penilaian/demo lokal.
"""
import os
import re

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "docs")
TPL = os.path.join(BASE, "templates")

os.makedirs(OUT, exist_ok=True)
os.makedirs(os.path.join(OUT, "static"), exist_ok=True)

with open(os.path.join(BASE, "static", "style.css"), encoding="utf-8") as f:
    CSS = f.read()
with open(os.path.join(TPL, "layout.html"), encoding="utf-8") as f:
    LAYOUT = f.read()

NAV = """
<a href="./" class="nav-link" data-page="ringkasan"><span>Ringkasan Zakat</span></a>
<a href="./muzakki.html" class="nav-link" data-page="muzakki"><span>Data Muzakki</span><span class="num nav-count" data-count="muzakki"></span></a>
<a href="./mustahik.html" class="nav-link" data-page="mustahik"><span>Data Mustahik</span><span class="num nav-count" data-count="mustahik"></span></a>
<a href="./antrean.html" class="nav-link" data-page="antrean"><span>Antrean FIFO</span><span class="num nav-count" data-count="antrean"></span></a>
<a href="./laporan.html" class="nav-link" data-page="laporan"><span>Laporan Zakat</span></a>
<a href="./struktur.html" class="nav-link" data-page="struktur"><span>Struktur Data &amp; Kode</span></a>
<a href="./pengaturan.html" class="nav-link" data-page="pengaturan"><span>Pengaturan</span></a>
"""

PAGES = {
    "ringkasan":  ("Ringkasan Zakat", "ringkasan.html",  "index.html"),
    "muzakki":    ("Pendataan Muzakki", "muzakki.html",  "muzakki.html"),
    "mustahik":   ("Pendataan Mustahik", "mustahik.html", "mustahik.html"),
    "antrean":    ("Antrean Penyaluran FIFO", "antrean.html", "antrean.html"),
    "laporan":    ("Laporan Zakat", "laporan.html", "laporan.html"),
    "struktur":   ("Struktur Data & Kode Python", "struktur.html", "struktur.html"),
    "pengaturan": ("Pengaturan Zakat", "pengaturan.html", "pengaturan.html"),
}

for aktif, (judul, src, dst) in PAGES.items():
    with open(os.path.join(TPL, src), encoding="utf-8") as f:
        konten = f.read()
    html = (LAYOUT
            .replace("{{JUDUL}}", judul)
            .replace("{{NAMA_MASJID}}", "Masjid Al-Falah Muhammadiyah")
            .replace("{{NAVIGASI}}", NAV)
            .replace("{{PESAN}}", '<div class="flash" id="flash" style="display:none;"></div>')
            .replace("{{KONTEN}}", konten))
    # placeholder konten tidak terisi saat build -> biarkan untuk diisi app.js runtime
    with open(os.path.join(OUT, dst), "w", encoding="utf-8") as f:
        f.write(html)

with open(os.path.join(OUT, "static", "style.css"), "w", encoding="utf-8") as f:
    f.write(CSS)

print("pages built:", sorted(os.listdir(OUT)))


# ============================================================================
# PATCH: tambahkan id/data-aksi/app.js ke halaman hasil build
# ============================================================================
import shutil

DEFAULTS = {
    "NAMA_MASJID": "Masjid Al-Falah Muhammadiyah", "STANDAR_BERAS": "2.5 kg", "STANDAR_UANG": "Rp 45.000",
    "TOTAL_MUZAKKI": "6", "TOTAL_JIWA": "21", "BERAS_MASUK": "32.5 kg", "BERAS_KELUAR": "7.5 kg",
    "SISA_BERAS": "25 kg", "UANG_MASUK": "Rp 360.000", "UANG_KELUAR": "Rp 45.000", "SISA_UANG": "Rp 315.000",
    "MUSTAHIK_SELESAI": "2", "TOTAL_MUSTAHIK": "7", "MUSTAHIK_VERIF": "6", "JUMLAH_ANTREAN": "3",
    "QUEUE_SIZE": "3", "FRONT_IDX": "0", "REAR_IDX": "2", "IS_EMPTY": "False",
    "LEN_MUZAKKI": "6", "LEN_MUSTAHIK": "7", "TOTAL_RECORD": "6", "JUMLAH_TAMPIL": "6",
    "TOTAL_BERAS": "32.5 kg", "TOTAL_UANG": "Rp 360.000",
    "CARI": "", "SEL_SEMUA": "selected", "SEL_BERAS": "", "SEL_UANG": "",
    "SEL_BELUM": "", "SEL_ANTREAN": "", "SEL_SUDAH": "",
    "CLS_MUZAKKI": "btn-soft", "CLS_MUSTAHIK": "", "TIPE": "muzakki", "IDX": "0",
    "BLOK_ANTREAN": "", "BARIS_ASNAF": "", "BARIS_ANGGOTA": "",
    "BARIS_TABEL": "", "BARIS_LOG": "", "BLOK_JALUR": "", "PANEL_DEQUEUE": "", "PANEL_ENQUEUE": "",
    "BARIS_QUEUE": "", "SLOT_HTML": "", "FIELD_HTML": "", "KODE_PYTHON": "Memuat kode…",
    "NAMA_PANITIA": "Adesta Eka Saputra, Ariyoga Dwi Ahmad, Alfan Azis Herdiansyah, Akhmad Hanifudin Arsyad",
    "TANGGAL": "2026-12-10", "BARIS_MUZAKKI": "", "BARIS_MUSTAHIK": "", "OPSI_ASNAF": "",
}

PAGES_IDS = {
    "index.html": "ringkasan", "muzakki.html": "muzakki", "mustahik.html": "mustahik",
    "antrean.html": "antrean", "laporan.html": "laporan", "struktur.html": "struktur",
    "pengaturan.html": "pengaturan",
}
for nama, page in PAGES_IDS.items():
    fp = os.path.join(OUT, nama)
    h = open(fp, encoding="utf-8").read()
    h = h.replace("<body>", f'<body data-page="{page}">')
    h = h.replace('<link rel="stylesheet" href="/static/style.css" />',
                  '<link rel="icon" href="./favicon.svg" type="image/svg+xml" />\n  '
                  '<link rel="stylesheet" href="./static/style.css" />\n  '
                  '<script defer src="./static/app.js"></script>')
    h = re.sub(r"\{\{([A-Z_0-9]+)\}\}", lambda m: DEFAULTS.get(m.group(1), ""), h)
    open(fp, "w", encoding="utf-8").write(h)

shutil.copy(os.path.join(BASE, "struktur_data.py"), os.path.join(OUT, "struktur_data.py.txt"))
print("patched static pages")
