"""
Membangun versi STATIC (client-side) SiZakat untuk GitHub Pages.

Alur:
  1. Baca template HTML dari templates/ + CSS dari static/.
  2. Ganti placeholder {{KUNCI}} dengan isi DEFAULTS agar halaman
     jadi mandiri (tanpa server Python).
  3. Pasang patch tertentu: href relatif, id untuk app.js, data-aksi untuk form.
  4. Tulis hasil ke folder docs/ -> di-deploy GitHub Pages.
  Logika data diimplementasikan dalam JavaScript murni (static/app.js) dan data
  disimpan di localStorage browser. Python asli (struktur_data.py + Flask) tetap
  ada di repo untuk demo lokal.
"""
import os
import re

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "docs")       # folder hasil build untuk GitHub Pages
TPL = os.path.join(BASE, "templates")  # sumber template HTML

os.makedirs(OUT, exist_ok=True)
os.makedirs(os.path.join(OUT, "static"), exist_ok=True)
open(os.path.join(OUT, ".nojekyll"), "w").close()  # beri tahu GitHub Pages: jangan pakai Jekyll

with open(os.path.join(BASE, "static", "style.css"), encoding="utf-8") as f:
    CSS = f.read()
with open(os.path.join(TPL, "layout.html"), encoding="utf-8") as f:
    LAYOUT = f.read()

# Menu sidebar versi statis (link memakai path relatif ./)
NAV = """
<a href="./" class="nav-link" data-page="ringkasan"><span>Ringkasan Zakat</span></a>
<a href="./muzakki.html" class="nav-link" data-page="muzakki"><span>Data Muzakki</span><span class="num nav-count" data-count="muzakki"></span></a>
<a href="./mustahik.html" class="nav-link" data-page="mustahik"><span>Data Mustahik</span><span class="num nav-count" data-count="mustahik"></span></a>
<a href="./antrean.html" class="nav-link" data-page="antrean"><span>Antrean Penyaluran</span><span class="num nav-count" data-count="antrean"></span></a>
<a href="./laporan.html" class="nav-link" data-page="laporan"><span>Laporan Zakat</span></a>
<a href="./pengaturan.html" class="nav-link" data-page="pengaturan"><span>Pengaturan</span></a>
"""

# ARRAY dari tiap halaman: (judul, file sumber template, file hasil di docs/)
PAGES = {
    "ringkasan":  ("Ringkasan Zakat", "ringkasan.html",  "index.html"),
    "muzakki":    ("Pendataan Muzakki", "muzakki.html",  "muzakki.html"),
    "mustahik":   ("Pendataan Mustahik", "mustahik.html", "mustahik.html"),
    "antrean":    ("Antrean Penyaluran", "antrean.html", "antrean.html"),
    "laporan":    ("Laporan Zakat", "laporan.html", "laporan.html"),
    "pengaturan": ("Pengaturan Zakat", "pengaturan.html", "pengaturan.html"),
}

# Nilai placeholder statis (data contoh awal, sama dengan reset_data_contoh)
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
    "TANGGAL": "2026-12-10",
    # Blok dinamis: app.js mengisi lewat id pembungkus di bawah
    "BLOK_ANTREAN": "", "BARIS_ASNAF": "", "BARIS_TABEL": "", "BARIS_LOG": "",
    "BLOK_JALUR": "", "PANEL_DEQUEUE": "", "PANEL_ENQUEUE": "",
    "BARIS_MUZAKKI": "", "BARIS_MUSTAHIK": "", "OPSI_ASNAF": '<option value="Fakir">Fakir</option>',
}

# id/data-aksi yang dipasang app.js — dipertahankan di halaman hasil build
PATCHES = {
    "index.html": [
        ('{{BLOK_ANTREAN}}', '<div id="blok-antrean"></div>'),
        ('{{BARIS_ASNAF}}', '<div id="baris-asnaf"></div>'),
        # KPI ids
        ('<div class="kpi-value">{{TOTAL_MUZAKKI}} KK</div>', '<div class="kpi-value" id="kpi-muzakki">{{TOTAL_MUZAKKI}} KK</div>'),
        ('<div class="kpi-sub">{{TOTAL_JIWA}} jiwa tercatat</div>', '<div class="kpi-sub" id="kpi-jiwa">{{TOTAL_JIWA}} jiwa tercatat</div>'),
        ('<div class="kpi-value">{{BERAS_MASUK}}</div>', '<div class="kpi-value" id="kpi-beras">{{BERAS_MASUK}}</div>'),
        ('<div class="kpi-sub">Disalurkan {{BERAS_KELUAR}} · Sisa {{SISA_BERAS}}</div>', '<div class="kpi-sub" id="kpi-beras-sub">Disalurkan {{BERAS_KELUAR}} · Sisa {{SISA_BERAS}}</div>'),
        ('<div class="kpi-value">{{UANG_MASUK}}</div>', '<div class="kpi-value" id="kpi-uang">{{UANG_MASUK}}</div>'),
        ('<div class="kpi-sub">Disalurkan {{UANG_KELUAR}} · Sisa {{SISA_UANG}}</div>', '<div class="kpi-sub" id="kpi-uang-sub">Disalurkan {{UANG_KELUAR}} · Sisa {{SISA_UANG}}</div>'),
        ('<div class="kpi-value" style="color:var(--accent);">{{MUSTAHIK_SELESAI}} / {{TOTAL_MUSTAHIK}}</div>', '<div class="kpi-value" style="color:var(--accent);" id="kpi-realisasi">{{MUSTAHIK_SELESAI}} / {{TOTAL_MUSTAHIK}}</div>'),
        ('<div class="kpi-sub">{{MUSTAHIK_VERIF}} terverifikasi · {{JUMLAH_ANTREAN}} dalam antrean</div>', '<div class="kpi-sub" id="kpi-realisasi-sub">{{MUSTAHIK_VERIF}} terverifikasi · {{JUMLAH_ANTREAN}} dalam antrean</div>'),
        # reset form
        ('<form method="POST" action="/reset" style="display:inline;">', '<form data-aksi="reset" style="display:inline;">'),
# absolute hrefs -> relative
        ('href="/pengaturan"', 'href="./pengaturan.html"'),
        ('href="/antrean"', 'href="./antrean.html"'),
        ('href="/mustahik"', 'href="./mustahik.html"'),
        ('href="/muzakki"', 'href="./muzakki.html"'),
        ('href="/muzakki#tambah"', 'href="./muzakki.html#tambah"'),
    ],
    "muzakki.html": [
        ('<p>Total {{TOTAL_RECORD}} muzakki tercatat</p>', '<p><span id="mzk-total-kata">{{TOTAL_RECORD}} muzakki</span></p>'),
        ('<span class="mono">{{STANDAR_BERAS}}</span> atau <span class="mono">{{STANDAR_UANG}}</span>',
         '<span class="mono" id="mzk-std-beras">{{STANDAR_BERAS}}</span> atau <span class="mono" id="mzk-std-uang">{{STANDAR_UANG}}</span>'),
        ('<form method="POST" action="/muzakki/tambah" class="form-grid">', '<form data-aksi="muzakki-tambah" class="form-grid">'),
        ('<form method="GET" action="/muzakki" class="toolbar-form">', '<form method="GET" action="muzakki.html" class="toolbar-form" data-reload="no">'),
        ('<a href="/muzakki" class="btn">Reset</a>', '<a href="muzakki.html" class="btn">Reset</a>'),
        ('<table>', '<table id="tabel-muzakki">'),
        ('<tbody>\n      {{BARIS_TABEL}}\n    </tbody>', '<tbody id="tabel-muzakki-body"></tbody>'),
        ('Total Ditampilkan ({{JUMLAH_TAMPIL}} Muzakki)', 'Total Ditampilkan (<span id="foot-jumlah">{{JUMLAH_TAMPIL}}</span> Muzakki)'),
        ('<td class="text-right num">{{TOTAL_JIWA}} jiwa</td>', '<td class="text-right num" id="foot-jiwa">{{TOTAL_JIWA}} jiwa</td>'),
        ('<td class="text-right num">{{TOTAL_BERAS}} · {{TOTAL_UANG}}</td>', '<td class="text-right num" id="foot-total">{{TOTAL_BERAS}} · {{TOTAL_UANG}}</td>'),
        ('<input type="search" name="cari" value="{{CARI}}" placeholder="Cari nama, alamat, atau kode Muzakki..." />',
         '<input type="search" name="cari" value="" placeholder="Cari nama, alamat, atau kode Muzakki..." />'),
        ('<option value="semua" {{SEL_SEMUA}}>', '<option value="semua" selected>'),
        ('<option value="beras" {{SEL_BERAS}}>', '<option value="beras" >'),
        ('<option value="uang" {{SEL_UANG}}>', '<option value="uang" >'),
    ],
    "mustahik.html": [
        ('<p>Total {{TOTAL_RECORD}} warga tercatat</p>', '<p><span id="mst-total-kata">{{TOTAL_RECORD}} warga</span></p>'),
        ('<form method="POST" action="/mustahik/tambah" class="form-grid">', '<form data-aksi="mustahik-tambah" class="form-grid">'),
        ('<form method="GET" action="/mustahik" class="toolbar-form">', '<form method="GET" action="mustahik.html" class="toolbar-form" data-reload="no">'),
        ('<a href="/mustahik" class="btn">Reset</a>', '<a href="mustahik.html" class="btn">Reset</a>'),
        ('<table>', '<table id="tabel-mustahik">'),
        ('<tbody>{{BARIS_TABEL}}</tbody>', '<tbody id="tabel-mustahik-body"></tbody>'),
        ('{{OPSI_ASNAF}}', '<option value="Fakir">Fakir</option>'),
        ('<input type="search" name="cari" value="{{CARI}}" placeholder="Cari nama, alamat, atau kode Mustahik..." />',
         '<input type="search" name="cari" value="" placeholder="Cari nama, alamat, atau kode Mustahik..." />'),
        ('<option value="semua" {{SEL_SEMUA}}>', '<option value="semua" selected>'),
        ('<option value="Belum Menerima" {{SEL_BELUM}}>', '<option value="Belum Menerima" >'),
        ('<option value="Dalam Antrean" {{SEL_ANTREAN}}>', '<option value="Dalam Antrean" >'),
        ('<option value="Sudah Menerima" {{SEL_SUDAH}}>', '<option value="Sudah Menerima" >'),
    ],
    "antrean.html": [
        ('Jumlah antrean: {{QUEUE_SIZE}}', 'Jumlah antrean: <span id="q-size">{{QUEUE_SIZE}}</span>'),
        ('<span class="mono">{{SISA_BERAS}}</span>', '<span class="mono" id="q-sisa-beras">{{SISA_BERAS}}</span>'),
        ('<span class="mono">{{SISA_UANG}}</span>', '<span class="mono" id="q-sisa-uang">{{SISA_UANG}}</span>'),
        ('<form method="POST" action="/antrean/peek">', '<form data-aksi="antrean-peek">'),
        ('{{BLOK_JALUR}}', '<div id="blok-jalur"></div>'),
        ('{{PANEL_DEQUEUE}}', '<div id="panel-dequeue"></div>'),
        ('{{PANEL_ENQUEUE}}', '<div id="panel-enqueue"></div>'),
        ('<div class="kv-list">{{BARIS_LOG}}</div>', '<div class="kv-list"><div id="baris-log"></div></div>'),
    ],
    "laporan.html": [
        ('<a href="/unduh/xlsx" class="btn btn-primary">Unduh Excel (.xlsx)</a>', '<button type="button" class="btn btn-primary" id="btn-unduh-xls">Unduh Excel</button>'),
        ('<h2 style="font-size:22px; margin-top:4px;">{{NAMA_MASJID}}</h2>', '<h2 style="font-size:22px; margin-top:4px;" id="lp-masjid">{{NAMA_MASJID}}</h2>'),
        ('<span>Tanggal Laporan: {{TANGGAL}}</span>', '<span id="lp-tanggal">{{TANGGAL}}</span>'),
        ('<div class="num" style="font-size:16px; font-weight:600; margin-top:4px;">{{TOTAL_MUZAKKI}} KK ({{TOTAL_JIWA}} jiwa)</div>', '<div class="num" style="font-size:16px; font-weight:600; margin-top:4px;" id="lp-total-muzakki">{{TOTAL_MUZAKKI}} KK ({{TOTAL_JIWA}} jiwa)</div>'),
        ('<div class="num" style="font-size:14px; font-weight:600; margin-top:4px;">{{BERAS_MASUK}} / {{BERAS_KELUAR}} / {{SISA_BERAS}}</div>', '<div class="num" style="font-size:14px; font-weight:600; margin-top:4px;" id="lp-beras">{{BERAS_MASUK}} / {{BERAS_KELUAR}} / {{SISA_BERAS}}</div>'),
        ('<div class="num" style="font-size:13px; font-weight:600; margin-top:4px;">{{UANG_MASUK}} / {{UANG_KELUAR}}</div>', '<div class="num" style="font-size:13px; font-weight:600; margin-top:4px;" id="lp-uang">{{UANG_MASUK}} / {{UANG_KELUAR}}</div>'),
        ('<span class="subtext num">Sisa: {{SISA_UANG}}</span>', '<span class="subtext num">Sisa: <span id="lp-uang-sisa">{{SISA_UANG}}</span></span>'),
        ('<div class="num" style="font-size:16px; font-weight:600; margin-top:4px; color:var(--accent);">{{MUSTAHIK_SELESAI}} / {{TOTAL_MUSTAHIK}} selesai</div>', '<div class="num" style="font-size:16px; font-weight:600; margin-top:4px; color:var(--accent);" id="lp-selesai">{{MUSTAHIK_SELESAI}} / {{TOTAL_MUSTAHIK}} selesai</div>'),
        ('<tbody>{{BARIS_MUZAKKI}}</tbody>', '<tbody id="lp-baris-muzakki"></tbody>'),
        ('<tbody>{{BARIS_MUSTAHIK}}</tbody>', '<tbody id="lp-baris-mustahik"></tbody>'),
    ],
    "pengaturan.html": [
        ('<form method="POST" action="/pengaturan" class="form-grid">', '<form data-aksi="pengaturan" class="form-grid">'),
        ('<form method="POST" action="/reset" class="form-grid"', '<form data-aksi="reset" class="form-grid"'),
        ("onsubmit=\"return confirm('Yakin kembalikan seluruh data ke data default? Data yang ada sekarang akan hilang.');\"", ''),
        ('<form method="POST" action="/bersihkan" class="form-grid"', '<form data-aksi="bersihkan" class="form-grid"'),
        ('onsubmit="return confirm(\'Yakin kosongkan semua data? Tindakan ini tidak bisa dibatalkan.\');"', ''),
        ('<input id="cfg-masjid" name="nama_masjid" type="text" required value="{{NAMA_MASJID}}" />',
         '<input id="cfg-masjid" name="nama_masjid" type="text" required value="{{NAMA_MASJID}}" />'),
        ('value="{{STANDAR_BERAS}}"', 'value="2.5"'),
        ('value="{{STANDAR_UANG}}"', 'value="45000"'),
        ('href="/" class="btn">Kembali</a>', 'href="./" class="btn">Kembali</a>'),
    ],
}

for aktif, (judul, src, dst) in PAGES.items():
    with open(os.path.join(TPL, src), encoding="utf-8") as f:
        konten = f.read()
    for a, b in PATCHES.get(dst, []):
        if a in konten:
            konten = konten.replace(a, b)
    html = (LAYOUT
            .replace("{{JUDUL}}", judul)
            .replace("{{NAMA_MASJID}}", "Masjid Al-Falah Muhammadiyah")
            .replace("{{NAVIGASI}}", NAV)
            .replace("{{PESAN}}", '<div class="flash" id="flash" style="display:none;"></div>')
            .replace("{{KONTEN}}", konten))
    with open(os.path.join(OUT, dst), "w", encoding="utf-8") as f:
        f.write(html)

with open(os.path.join(OUT, "static", "style.css"), "w", encoding="utf-8") as f:
    f.write(CSS)

print("pages built:", sorted(os.listdir(OUT)))

# ============================================================================
# PATCH tahap 2: data-page, aset, sisa placeholder
# ============================================================================
PAGES_IDS = {dst: aktif for aktif, (_, _, dst) in PAGES.items()}
for nama, page in PAGES_IDS.items():
    fp = os.path.join(OUT, nama)
    h = open(fp, encoding="utf-8").read()
    h = h.replace("<body>", f'<body data-page="{page}">')
    h = h.replace('<link rel="stylesheet" href="/static/style.css" />',
                  '<link rel="icon" href="./favicon.svg" type="image/svg+xml" />\n  '
                  '<link rel="stylesheet" href="./static/style.css" />\n  '
                  '<script defer src="./static/app.js"></script>')
    h = re.sub(r"\{\{([A-Z_0-9]+)\}\}", lambda m: DEFAULTS.get(m.group(1), ""), h)
    h = h.replace('href="/muzakki#tambah"', 'href="./muzakki.html#tambah"')
    h = h.replace('href="/muzakki"', 'href="./muzakki.html"')
    h = h.replace('href="/pengaturan"', 'href="./pengaturan.html"')
    h = h.replace('href="/antrean"', 'href="./antrean.html"')
    h = h.replace('href="/mustahik"', 'href="./mustahik.html"')
    h = h.replace('href="/"', 'href="./"')
    open(fp, "w", encoding="utf-8").write(h)

print("patched static pages")
