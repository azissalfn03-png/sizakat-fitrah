"""Flask app - SiZakat: Sistem Pendataan & Penyaluran Zakat Fitrah.

Alur kerja app:
  - request masuk -> route (v_*) menangkap parameter GET/POST
  - route memanggil "bangun_*": membaca data dari SistemZakat lalu
    menyisipkan hasilnya ke template HTML (Styled through templates/)
  - operasi tulis (tambah/hapus/salurkan) melalui route POST (p_*)
  - logika & struktur data (Array/Struct/Queue) ada di struktur_data.py
"""
import webbrowser, threading
from flask import Flask, request, redirect, Response, render_template_string

from struktur_data import SistemZakat, DAFTAR_ASNAF, ANGGOTA_KELOMPOK, FILE_DATA
import os

app = Flask(__name__)
# Satu objek SistemZakat global: memuat data dari file JSON saat start.
sistem = SistemZakat()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(BASE_DIR, "templates")


def baca(nama):
    """Membaca file HTML template dari folder templates/."""
    with open(os.path.join(FRONTEND_DIR, nama), encoding="utf-8") as f:
        return f.read()


def e(t):
    """Escape teks agar aman ditampilkan di HTML (cegah XSS)."""
    from markupsafe import escape
    return escape(str(t))


def rp(n):
    """Format angka jadi Rupiah, contoh: 45000 -> Rp 45.000."""
    return f"Rp {int(n):,}".replace(",", ".")


def kg(n):
    """Format angka jadi kilogram, buang desimal tak perlu: 2.50 -> 2.5 kg."""
    n = float(n)
    if n == int(n):
        return f"{int(n)} kg"
    return f"{n:.2f}".rstrip("0").rstrip(".") + " kg"


def halaman(aktif, judul, konten, pesan=""):
    """Membungkus konten halaman ke kerangka layout.html + menu sidebar."""
    r = sistem.hitung_ringkasan()
    # Menu dibentuk dari ARRAY; angka di kiri = jumlah item per halaman.
    menu = [
        ("ringkasan", "/", "Ringkasan Zakat", None),
        ("muzakki", "/muzakki", "Data Muzakki", r["total_muzakki"]),
        ("mustahik", "/mustahik", "Data Mustahik", r["total_mustahik"]),
        ("antrean", "/antrean", "Antrean Penyaluran", r["jumlah_antrean"]),
        ("laporan", "/laporan", "Laporan Zakat", None),
                ("pengaturan", "/pengaturan", "Pengaturan", None),
    ]
    nav = ""
    for kunci, url, label, n in menu:
        kelas = "nav-link active" if aktif == kunci else "nav-link"
        angka = f'<span class="num" style="font-size:12px;">{n}</span>' if n is not None else ""
        nav += f'<a href="{url}" class="{kelas}"><span>{e(label)}</span>{angka}</a>\n'
    pesan_html = f'<div class="flash">{e(pesan)}</div>' if pesan else ""
    layout = baca("layout.html")
    # layout.html hanya punya JUDUL, NAMA_MASJID, NAVIGASI, PESAN, KONTEN
    return layout.replace("{{JUDUL}}", e(judul)).replace("{{NAMA_MASJID}}", e(sistem.nama_masjid)) \
                 .replace("{{NAVIGASI}}", nav).replace("{{PESAN}}", pesan_html).replace("{{KONTEN}}", konten)


def render(nama_file, data: dict, **_):
    """Mengganti placeholder {{KUNCI}} di template dengan nilai dari dict data."""
    teks = baca(nama_file)
    import re
    def ganti(m):
        k = m.group(1)
        v = data.get(k)
        return "" if v is None else str(v)
    return re.sub(r"\{\{([A-Z_0-9]+)\}\}", ganti, teks)


# ---------- pembangun halaman: ambil data dari SistemZakat lalu isi template ----------

def bangun_ringkasan():
    r = sistem.hitung_ringkasan()
    front = sistem.antrean.peek()
    fm = sistem.cari_mustahik_by_id(front.mustahik_id) if front else None
    if front and fm:
        jatah = kg(front.jatah_beras_kg) if front.jenis_jatah == "beras" else rp(front.jatah_uang_rp)
        blok_antrean = f"""
        <div style="padding:16px; background:var(--bg); border:1px solid var(--border); border-radius:10px; display:flex; justify-content:space-between; align-items:center; gap:16px; flex-wrap:wrap;">
          <div>
            <div class="mono" style="font-size:12px; color:var(--accent); font-weight:600;">Menunggu dilayani · Antrean #{front.nomor_antrean} · Masuk {e(front.waktu_masuk)}</div>
            <div style="font-size:18px; font-weight:700; margin-top:4px;">{e(fm.nama)}</div>
            <div class="subtext">{e(fm.kategori)} · {e(fm.alamat)}</div>
          </div>
          <div style="text-align:right;">
            <div class="kpi-label">Jatah Penyaluran</div>
            <div class="num" style="font-size:16px; font-weight:600; margin-top:2px;">{e(jatah)}</div>
          </div>
        </div>"""
    else:
        blok_antrean = '<div class="empty-box">Antrean penyaluran saat ini kosong. Tambahkan mustahik terverifikasi pada menu Antrean Penyaluran.</div>'

    baris_asnaf = ""
    for kat in DAFTAR_ASNAF:
        anggota = [m for m in sistem.daftar_mustahik if m.kategori == kat]
        if not anggota:
            continue
        selesai = sum(1 for m in anggota if m.status_penyaluran == "Sudah Menerima")
        persen = int(selesai / len(anggota) * 100)
        baris_asnaf += f"""
        <div class="progress-row">
          <div class="progress-top"><span>{e(kat)}</span>
          <span class="num" style="font-size:12px; color:var(--text-soft);">{selesai} / {len(anggota)} tersalurkan ({persen}%)</span></div>
          <div class="progress-bar"><div class="progress-fill" style="width:{persen}%;"></div></div>
        </div>"""

    baris_anggota = "".join(
        f'<div class="kv-row"><span>0{i}. <strong>{e(nama)}</strong></span></div>'
        for i, nama in enumerate(ANGGOTA_KELOMPOK, 1))

    return render("ringkasan.html", {
        "NAMA_MASJID": e(sistem.nama_masjid),
        "STANDAR_BERAS": kg(sistem.standar_beras_kg),
        "STANDAR_UANG": rp(sistem.standar_uang_rp),
        "TOTAL_MUZAKKI": r["total_muzakki"], "TOTAL_JIWA": r["total_jiwa"],
        "BERAS_MASUK": kg(r["beras_masuk"]), "BERAS_KELUAR": kg(r["beras_keluar"]),
        "SISA_BERAS": kg(r["sisa_beras"]),
        "UANG_MASUK": rp(r["uang_masuk"]), "UANG_KELUAR": rp(r["uang_keluar"]),
        "SISA_UANG": rp(r["sisa_uang"]),
        "MUSTAHIK_SELESAI": r["mustahik_sudah_terima"], "TOTAL_MUSTAHIK": r["total_mustahik"],
        "MUSTAHIK_VERIF": r["mustahik_terverifikasi"], "JUMLAH_ANTREAN": r["jumlah_antrean"],
        "BLOK_ANTREAN": blok_antrean,
        "BARIS_ASNAF": baris_asnaf or '<p class="subtext">Belum ada data mustahik.</p>',
        "BARIS_ANGGOTA": baris_anggota,
    })


def bangun_muzakki(cari="", jenis="semua"):
    hasil = sistem.cari_muzakki(cari, jenis)
    baris = ""
    tot_jiwa = tot_beras = tot_uang = 0
    tot_beras = 0.0
    for idx, m in hasil:
        tot_jiwa += m.jumlah_anggota
        tot_beras += m.jumlah_beras_kg
        tot_uang += m.jumlah_uang_rp
        nominal = kg(m.jumlah_beras_kg) if m.jenis_zakat == "beras" else rp(m.jumlah_uang_rp)
        catatan = f" · {e(m.catatan)}" if m.catatan else ""
        baris += f"""<tr>
          <td class="mono" style="color:var(--text-soft);">[{idx}]</td>
          <td class="mono">{e(m.id)}</td>
          <td><strong>{e(m.nama)}</strong><div class="subtext">{e(m.alamat)}{catatan}</div></td>
          <td class="text-right num">{m.jumlah_anggota}</td>
          <td style="text-transform:capitalize;">{e(m.jenis_zakat)}</td>
          <td class="text-right num"><strong>{e(nominal)}</strong></td>
          <td class="mono" style="color:var(--text-soft);">{e(m.tanggal_bayar)}</td>
          <td class="text-right"><form method="POST" action="/muzakki/hapus" style="display:inline;">
            <input type="hidden" name="id" value="{e(m.id)}" />
            <button type="submit" class="btn btn-danger btn-sm">Hapus</button></form></td>
        </tr>"""
    if not baris:
        baris = '<tr><td colspan="8" style="text-align:center; padding:28px; color:var(--text-soft);">Tidak ada data muzakki yang sesuai pencarian.</td></tr>'
    return render("muzakki.html", {
        "TOTAL_RECORD": len(sistem.daftar_muzakki),
        "STANDAR_BERAS": kg(sistem.standar_beras_kg), "STANDAR_UANG": rp(sistem.standar_uang_rp),
        "CARI": e(cari),
        "SEL_SEMUA": "selected" if jenis == "semua" else "",
        "SEL_BERAS": "selected" if jenis == "beras" else "",
        "SEL_UANG": "selected" if jenis == "uang" else "",
        "BARIS_TABEL": baris,
        "JUMLAH_TAMPIL": len(hasil), "TOTAL_JIWA": tot_jiwa,
        "TOTAL_BERAS": kg(tot_beras), "TOTAL_UANG": rp(tot_uang),
    })


def bangun_mustahik(cari="", status="semua"):
    hasil = sistem.cari_mustahik(cari, status)
    opsi = "".join(f'<option value="{e(k)}">{e(k)}</option>' for k in DAFTAR_ASNAF)
    baris = ""
    for idx, m in hasil:
        verif = '<span class="status-ok">Terverifikasi</span>' if m.terverifikasi else '<span class="status-wait">Belum Verifikasi</span>'
        st = {"Sudah Menerima": '<span class="status-ok">Sudah Menerima</span>',
              "Dalam Antrean": '<span class="status-wait">Dalam Antrean</span>'}.get(
              m.status_penyaluran, '<span class="status-idle">Belum Menerima</span>')
        diterima = []
        if m.diterima_beras_kg > 0: diterima.append(kg(m.diterima_beras_kg))
        if m.diterima_uang_rp > 0: diterima.append(rp(m.diterima_uang_rp))
        diterima_teks = " · ".join(diterima) if diterima else "—"

        tombol_antre = ""
        if m.terverifikasi and m.status_penyaluran == "Belum Menerima":
            tombol_antre = f"""<form method="POST" action="/antrean/enqueue" style="display:inline;">
              <input type="hidden" name="mustahik_id" value="{e(m.id)}" />
              <input type="hidden" name="jenis_jatah" value="beras" />
              <input type="hidden" name="jatah_beras_kg" value="{sistem.standar_beras_kg}" />
              <input type="hidden" name="jatah_uang_rp" value="0" />
              <input type="hidden" name="kembali" value="/mustahik" />
              <button type="submit" class="btn btn-soft btn-sm">Antrekan</button></form>"""
        tombol_verif = ""
        if m.status_penyaluran == "Belum Menerima":
            tombol_verif = f"""<form method="POST" action="/mustahik/verifikasi" style="display:inline;">
              <input type="hidden" name="id" value="{e(m.id)}" />
              <button type="submit" class="btn btn-sm">Ubah Verifikasi</button></form>"""

        baris += f"""<tr>
          <td class="mono" style="color:var(--text-soft);">[{idx}]</td>
          <td class="mono">{e(m.id)}</td>
          <td><strong>{e(m.nama)}</strong><div class="subtext">{e(m.alamat)}</div></td>
          <td>{e(m.kategori)}</td><td>{verif}</td><td>{st}</td>
          <td class="text-right num">{e(diterima_teks)}</td>
          <td class="text-right"><div class="actions-inline">{tombol_antre}{tombol_verif}
            <form method="POST" action="/mustahik/hapus" style="display:inline;">
              <input type="hidden" name="id" value="{e(m.id)}" />
              <button type="submit" class="btn btn-danger btn-sm">Hapus</button></form>
          </div></td></tr>"""
    if not baris:
        baris = '<tr><td colspan="8" style="text-align:center; padding:28px; color:var(--text-soft);">Tidak ada data mustahik yang sesuai filter.</td></tr>'
    return render("mustahik.html", {
        "TOTAL_RECORD": len(sistem.daftar_mustahik),
        "OPSI_ASNAF": opsi, "CARI": e(cari),
        "SEL_SEMUA": "selected" if status == "semua" else "",
        "SEL_BELUM": "selected" if status == "Belum Menerima" else "",
        "SEL_ANTREAN": "selected" if status == "Dalam Antrean" else "",
        "SEL_SUDAH": "selected" if status == "Sudah Menerima" else "",
        "BARIS_TABEL": baris,
    })


def bangun_antrean():
    r = sistem.hitung_ringkasan()
    items = sistem.antrean.items
    if items:
        kartu = ""
        for idx, item in enumerate(items):
            m = sistem.cari_mustahik_by_id(item.mustahik_id)
            is_front, is_rear = idx == 0, idx == len(items) - 1
            posisi = "Paling Depan" if is_front else f"Urutan Ke-{idx + 1}"
            jatah = kg(item.jatah_beras_kg) if item.jenis_jatah == "beras" else rp(item.jatah_uang_rp)
            panah = '<div class="queue-arrow">&rarr;</div>' if idx < len(items) - 1 else ""
            kartu += f"""
            <div class="queue-node {'front' if is_front else ''}">
              <div>
                <div style="display:flex; justify-content:space-between; align-items:center;">
                  <span class="mono" style="font-size:12px; font-weight:600; color:{'var(--accent)' if is_front else 'var(--text-soft)'};">{posisi}</span>
                  <form method="POST" action="/antrean/batal" style="display:inline;">
                    <input type="hidden" name="mustahik_id" value="{e(item.mustahik_id)}" />
                    <button type="submit" class="btn btn-sm" style="padding:2px 8px;">Batal</button>
                  </form>
                </div>
                <div style="font-weight:700; margin-top:8px;">#{item.nomor_antrean} · {e(m.nama if m else item.mustahik_id)}</div>
                <div class="subtext">{e(m.kategori if m else '-')} · Masuk {e(item.waktu_masuk)}</div>
              </div>
              <div class="mono" style="font-size:12px; padding-top:8px; border-top:1px solid var(--border);">Jatah: {e(jatah)}</div>
            </div>
            {panah}"""
        blok_jalur = f'<div class="queue-lane">{kartu}</div>'
    else:
        blok_jalur = '<div class="empty-box">Antrean saat ini kosong. Tambahkan warga melalui panel Tambah ke Antrean di bawah.</div>'

    front = sistem.antrean.peek()
    fm = sistem.cari_mustahik_by_id(front.mustahik_id) if front else None
    if front and fm:
        panel_dequeue = f"""
        <div style="padding:14px; background:var(--bg); border:1px solid var(--border); border-radius:10px; margin-bottom:14px;">
          <div class="mono" style="font-size:12px; color:var(--accent); font-weight:600;">SEDANG DILAYANI · Antrean #{front.nomor_antrean}</div>
          <div style="font-size:16px; font-weight:700; margin-top:4px;">{e(fm.nama)}</div>
          <div class="subtext">{e(fm.kategori)} · {e(fm.alamat)}</div>
        </div>
        <form method="POST" action="/antrean/dequeue" class="form-grid">
          <div class="field"><label for="srv-beras">Salurkan Beras (kg)</label>
            <input id="srv-beras" name="beras_kg" type="number" step="0.5" min="0" value="{front.jatah_beras_kg}" /></div>
          <div class="field"><label for="srv-uang">Salurkan Uang (Rp)</label>
            <input id="srv-uang" name="uang_rp" type="number" step="1000" min="0" value="{front.jatah_uang_rp}" /></div>
          <div class="form-full"><button type="submit" class="btn btn-primary" style="width:100%;">Selesaikan Penyaluran</button></div>
        </form>"""
    else:
        panel_dequeue = '<div class="empty-box">Tidak ada warga di urutan terdepan untuk dilayani.</div>'

    kandidat = [m for m in sistem.daftar_mustahik if m.terverifikasi and m.status_penyaluran == "Belum Menerima"]
    if kandidat:
        opsi = "".join(f'<option value="{e(m.id)}">{e(m.id)} — {e(m.nama)} ({e(m.kategori)})</option>' for m in kandidat)
        panel_enqueue = f"""
        <form method="POST" action="/antrean/enqueue" class="form-grid">
          <div class="field form-full"><label for="enq-id">Pilih Mustahik Terverifikasi</label>
            <select id="enq-id" name="mustahik_id">{opsi}</select></div>
          <div class="field"><label for="enq-jenis">Jenis Jatah</label>
            <select id="enq-jenis" name="jenis_jatah"><option value="beras">Beras</option><option value="uang">Uang Tunai</option></select></div>
          <div class="field"><label for="enq-beras">Jatah Beras (kg)</label>
            <input id="enq-beras" name="jatah_beras_kg" type="number" step="0.5" min="0" value="{sistem.standar_beras_kg}" /></div>
          <div class="field form-full"><label for="enq-uang">Jatah Uang (Rp) — dipakai jika pilih Uang Tunai</label>
            <input id="enq-uang" name="jatah_uang_rp" type="number" step="5000" min="0" value="{sistem.standar_uang_rp}" /></div>
          <div class="form-full"><button type="submit" class="btn btn-soft" style="width:100%;">Masukkan ke Antrean</button></div>
        </form>"""
    else:
        panel_enqueue = '<div class="empty-box">Semua mustahik terverifikasi sudah masuk antrean atau telah menerima zakat.</div>'

    log = "".join(
        f'<div class="kv-row"><span><strong class="mono" style="margin-right:10px;">{e(x.operasi)}</strong> {e(x.keterangan)}</span><span class="mono" style="color:var(--text-soft);">{e(x.waktu)}</span></div>'
        for x in sistem.riwayat_queue)
    return render("antrean.html", {
        "SISA_BERAS": kg(r["sisa_beras"]), "SISA_UANG": rp(r["sisa_uang"]),
        "QUEUE_SIZE": sistem.antrean.size(),
        "FRONT_IDX": sistem.antrean.front_index(), "REAR_IDX": sistem.antrean.rear_index(),
        "BLOK_JALUR": blok_jalur, "PANEL_DEQUEUE": panel_dequeue, "PANEL_ENQUEUE": panel_enqueue,
        "BARIS_LOG": log or '<p class="subtext">Belum ada aktivitas antrean.</p>',
    })


def bangun_laporan():
    r = sistem.hitung_ringkasan()
    bm = "".join(
        f"<tr><td class='mono'>{e(m.id)}</td><td><strong>{e(m.nama)}</strong></td><td>{e(m.alamat)}</td><td class='text-right num'>{m.jumlah_anggota}</td><td style='text-transform:capitalize;'>{e(m.jenis_zakat)}</td><td class='text-right num'>{e(kg(m.jumlah_beras_kg) if m.jenis_zakat == 'beras' else rp(m.jumlah_uang_rp))}</td><td class='mono'>{e(m.tanggal_bayar)}</td></tr>"
        for m in sistem.daftar_muzakki) or '<tr><td colspan="7" style="text-align:center; padding:20px; color:var(--text-soft);">Belum ada data.</td></tr>'
    bst = "".join(
        f"<tr><td class='mono'>{e(m.id)}</td><td><strong>{e(m.nama)}</strong></td><td>{e(m.kategori)}</td><td>{'Terverifikasi' if m.terverifikasi else 'Belum'}</td><td><strong>{e(m.status_penyaluran)}</strong></td><td class='text-right num'>{e(kg(m.diterima_beras_kg)) if m.diterima_beras_kg > 0 else '—'}</td><td class='text-right num'>{e(rp(m.diterima_uang_rp)) if m.diterima_uang_rp > 0 else '—'}</td><td class='mono'>{e(m.waktu_penyaluran or '—')}</td></tr>"
        for m in sistem.daftar_mustahik) or '<tr><td colspan="8" style="text-align:center; padding:20px; color:var(--text-soft);">Belum ada data.</td></tr>'
    return render("laporan.html", {
        "NAMA_MASJID": e(sistem.nama_masjid), "TANGGAL": e(sistem._tanggal_sekarang()),
        "NAMA_PANITIA": e(", ".join(ANGGOTA_KELOMPOK)),
        "TOTAL_MUZAKKI": r["total_muzakki"], "TOTAL_JIWA": r["total_jiwa"],
        "BERAS_MASUK": kg(r["beras_masuk"]), "BERAS_KELUAR": kg(r["beras_keluar"]), "SISA_BERAS": kg(r["sisa_beras"]),
        "UANG_MASUK": rp(r["uang_masuk"]), "UANG_KELUAR": rp(r["uang_keluar"]), "SISA_UANG": rp(r["sisa_uang"]),
        "MUSTAHIK_SELESAI": r["mustahik_sudah_terima"], "TOTAL_MUSTAHIK": r["total_mustahik"],
        "BARIS_MUZAKKI": bm, "BARIS_MUSTAHIK": bst,
    })


def bangun_struktur(tipe="muzakki", idx_str="0"):
    tipe = "mustahik" if tipe == "mustahik" else "muzakki"
    daftar = sistem.daftar_muzakki if tipe == "muzakki" else sistem.daftar_mustahik
    try:
        idx = int(idx_str)
    except ValueError:
        idx = 0
    if daftar:
        idx = max(0, min(idx, len(daftar) - 1))
        terpilih = daftar[idx]
    else:
        idx, terpilih = 0, None

    slot = ""
    for i, item in enumerate(daftar):
        cls = "selected" if i == idx else ""
        slot += f"""<a href="/struktur?tipe={tipe}&amp;idx={i}" class="slot-item {cls}">
          <div style="display:flex; justify-content:space-between; font-size:11px;" class="mono">
            <span>idx [{i}]</span><span style="color:var(--text-soft);">{e(item.id)}</span></div>
          <div style="font-size:13px; font-weight:600; margin-top:4px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">{e(item.nama)}</div>
        </a>"""

    if terpilih is not None:
        field = "".join(
            f'<div class="kv-row mono"><span style="color:var(--text-soft);">{e(f)} <small>({e(type(v).__name__)})</small></span><span>{e(v if v != "" else "\x22\x22")}</span></div>'
            for f, v in terpilih.__dict__.items())
    else:
        field = '<p class="subtext">Belum ada data.</p>'

    q = sistem.antrean.items
    bq = "".join(
        f'<tr><td class="mono" style="color:var(--accent); font-weight:600;">{"Terdepan" if p == 0 else "Urutan %d" % (p + 1)}</td><td class="mono">#{x.nomor_antrean}</td><td class="mono">{e(x.mustahik_id)}</td><td>{e(sistem.cari_mustahik_by_id(x.mustahik_id).nama if sistem.cari_mustahik_by_id(x.mustahik_id) else "-")}</td><td class="mono">{e(x.waktu_masuk)}</td></tr>'
        for p, x in enumerate(q))

    return render("struktur.html", {
        "CLS_MUZAKKI": "btn-soft" if tipe == "muzakki" else "",
        "CLS_MUSTAHIK": "btn-soft" if tipe == "mustahik" else "",
        "LEN_MUZAKKI": len(sistem.daftar_muzakki), "LEN_MUSTAHIK": len(sistem.daftar_mustahik),
        "SLOT_HTML": slot or '<p class="subtext">List kosong.</p>',
        "TIPE": tipe, "IDX": idx, "FIELD_HTML": field,
        "FRONT_IDX": sistem.antrean.front_index(), "REAR_IDX": sistem.antrean.rear_index(),
        "QUEUE_SIZE": sistem.antrean.size(), "IS_EMPTY": sistem.antrean.is_empty(),
        "BARIS_QUEUE": bq or '<tr><td colspan="5" style="text-align:center; color:var(--text-soft);">Queue kosong.</td></tr>',
    })


# ==================== Routes GET (menampilkan halaman) ====================

@app.route("/")
def v_ringkasan():
    return Response(halaman("ringkasan", "Ringkasan Zakat", bangun_ringkasan(), request.args.get("pesan", "")), mimetype="text/html")

@app.route("/muzakki")
def v_muzakki():
    html = halaman("muzakki", "Pendataan Muzakki", bangun_muzakki(request.args.get("cari", ""), request.args.get("jenis", "semua")), request.args.get("pesan", ""))
    return Response(html, mimetype="text/html")

@app.route("/mustahik")
def v_mustahik():
    html = halaman("mustahik", "Pendataan Mustahik", bangun_mustahik(request.args.get("cari", ""), request.args.get("status", "semua")), request.args.get("pesan", ""))
    return Response(html, mimetype="text/html")

@app.route("/antrean")
def v_antrean():
    return Response(halaman("antrean", "Antrean Penyaluran", bangun_antrean(), request.args.get("pesan", "")), mimetype="text/html")

@app.route("/laporan")
def v_laporan():
    return Response(halaman("laporan", "Laporan Zakat", bangun_laporan(), request.args.get("pesan", "")), mimetype="text/html")

@app.route("/struktur")
def v_struktur():
    html = halaman("struktur", "Kode Program", bangun_struktur(request.args.get("tipe", "muzakki"), request.args.get("idx", "0")), request.args.get("pesan", ""))
    return Response(html, mimetype="text/html")

@app.route("/pengaturan")
def v_pengaturan():
    html = halaman("pengaturan", "Pengaturan Zakat", render("pengaturan.html", {
        "NAMA_MASJID": e(sistem.nama_masjid),
        "STANDAR_BERAS": sistem.standar_beras_kg,
        "STANDAR_UANG": sistem.standar_uang_rp,
    }), request.args.get("pesan", ""))
    return Response(html, mimetype="text/html")

@app.route("/static/style.css")
def v_css():
    with open(os.path.join(BASE_DIR, "static", "style.css"), "rb") as f:
        return Response(f.read(), mimetype="text/css")

@app.route("/unduh/csv")
def v_csv():
    data = sistem.ekspor_csv().encode("utf-8")
    return Response(data, mimetype="text/csv",
                    headers={"Content-Disposition": 'attachment; filename="laporan-zakat-fitrah.csv"'})

@app.route("/unduh/xlsx")
def v_xlsx():
    try:
        data = sistem.ekspor_xlsx()
    except ImportError:
        return redirect("/laporan?pesan=openpyxl belum terpasang. Jalankan: pip install openpyxl")
    from urllib.parse import quote
    nama = quote("laporan-zakat-fitrah.xlsx")
    return Response(data, mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": f'attachment; filename*=UTF-8\'\'{nama}'})


@app.route("/health")
def v_health():
    return '{"ok":true}'

# ==================== Routes POST (operasi tulis / aksi) ====================

@app.route("/muzakki/tambah", methods=["POST"])
def p_muzakki_tambah():
    # Ambil isi form, panggil ARRAY append di SistemZakat, lalu kembali ke halaman.
    f = request.form
    ok, pesan = sistem.tambah_muzakki(
        nama=f.get("nama", ""), alamat=f.get("alamat", ""),
        jumlah_anggota=int(f.get("jumlah_anggota", "1") or 1),
        jenis_zakat=f.get("jenis_zakat", "beras"),
        nominal_manual=float(f.get("nominal_manual", "0") or 0),
        catatan=f.get("catatan", ""))
    return redirect(f"/muzakki?pesan={pesan}")

@app.route("/muzakki/hapus", methods=["POST"])
def p_muzakki_hapus():
    return redirect("/muzakki?pesan=" + sistem.hapus_muzakki(request.form.get("id", "")))

@app.route("/mustahik/tambah", methods=["POST"])
def p_mustahik_tambah():
    f = request.form
    ok, pesan = sistem.tambah_mustahik(f.get("nama", ""), f.get("alamat", ""),
                                       f.get("kategori", "Fakir"),
                                       f.get("terverifikasi") == "1")
    return redirect(f"/mustahik?pesan={pesan}")

@app.route("/mustahik/verifikasi", methods=["POST"])
def p_mustahik_verif():
    return redirect("/mustahik?pesan=" + sistem.ubah_verifikasi_mustahik(request.form.get("id", "")))

@app.route("/mustahik/hapus", methods=["POST"])
def p_mustahik_hapus():
    return redirect("/mustahik?pesan=" + sistem.hapus_mustahik(request.form.get("id", "")))

@app.route("/antrean/enqueue", methods=["POST"])
def p_enqueue():
    f = request.form
    ok, pesan = sistem.enqueue_mustahik(
        mustahik_id=f.get("mustahik_id", ""),
        jenis_jatah=f.get("jenis_jatah", "beras"),
        jatah_beras_kg=float(f.get("jatah_beras_kg", "2.5") or 0),
        jatah_uang_rp=int(f.get("jatah_uang_rp", "0") or 0))
    tujuan = f.get("kembali", "/antrean")
    if tujuan not in ("/antrean", "/mustahik"):
        tujuan = "/antrean"
    return redirect(f"{tujuan}?pesan={pesan}")

@app.route("/antrean/dequeue", methods=["POST"])
def p_dequeue():
    f = request.form
    ok, pesan = sistem.dequeue_dan_salurkan(
        beras_kg=float(f.get("beras_kg", "0") or 0),
        uang_rp=int(f.get("uang_rp", "0") or 0))
    return redirect(f"/antrean?pesan={pesan}")

@app.route("/antrean/peek", methods=["POST"])
def p_peek():
    return redirect("/antrean?pesan=" + sistem.peek_antrean())

@app.route("/antrean/batal", methods=["POST"])
def p_batal():
    return redirect("/antrean?pesan=" + sistem.batalkan_antrean(request.form.get("mustahik_id", "")))

@app.route("/pengaturan", methods=["POST"])
def p_pengaturan():
    f = request.form
    pesan = sistem.atur_standar(
        nama_masjid=f.get("nama_masjid", ""),
        standar_beras_kg=float(f.get("standar_beras_kg", "2.5") or 2.5),
        standar_uang_rp=int(f.get("standar_uang_rp", "45000") or 45000))
    return redirect(f"/?pesan={pesan}")

@app.route("/reset", methods=["POST"])
def p_reset():
    # Kembalikan seluruh data ke contoh awal (reset_data_contoh di struktur_data.py)
    sistem.reset_data_contoh()
    return redirect("/?pesan=Data dikembalikan ke data contoh awal.")

@app.route("/bersihkan", methods=["POST"])
def p_bersihkan():
    # Kosongkan semua data (muzakki, mustahik, antrean, riwayat) tanpa data contoh
    return redirect("/pengaturan?pesan=" + sistem.bersihkan_data())


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    if os.environ.get("NO_BROWSER") != "1":
        threading.Timer(1.0, lambda: webbrowser.open(f"http://127.0.0.1:{port}")).start()
    app.run(debug=False, host="0.0.0.0", port=port)
