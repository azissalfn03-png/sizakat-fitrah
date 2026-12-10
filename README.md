# SiZakat — Sistem Pendataan & Penyaluran Zakat Fitrah

Tugas Besar **Struktur Data** — "Sistem Pendataan dan Penyaluran Zakat Fitrah
Berbasis Struktur Data" untuk panitia masjid: pencatatan muzakki (pembayar),
mustahik (penerima), antrean penyaluran **FIFO**, laporan rekapitulasi, dan
ekspor CSV.

**Live demo (GitHub Pages):** <https://azissalfn03-png.github.io/sizakat-fitrah/>
— versi statis (JavaScript + `localStorage`), data tersimpan di browser masing-masing.

## Anggota Kelompok

| Nama | NIM |
|---|---|
| Adesta Eka Saputra | 25533955 |
| Ariyoga Dwi Ahmad | 25533972 |
| Alfan Azis Herdiansyah | 25533977 |
| Akhmad Hanifudin Arsyad | 25534003 |

## Struktur Data yang Digunakan

| Struktur | Implementasi | Peran |
|---|---|---|
| **Array** | `list` Python (`daftar_muzakki`, `daftar_mustahik`) | Menyimpan kumpulan data pembayar & penerima zakat |
| **Record / Struct** | `@dataclass Muzakki`, `Mustahik`, `ItemAntrean`, `CatatanQueue` | Menggabungkan beberapa informasi satu orang dalam satu objek |
| **Queue (FIFO)** | Class `QueueAntrean` (`enqueue` REAR, `dequeue` FRONT, `peek`, `is_empty`, `size`) | Mengatur giliran penyaluran: yang lebih dulu masuk antrean dilayani lebih dulu |

## Fitur

- **A. Pendataan Muzakki** — nama, alamat, jumlah jiwa, jenis zakat (beras/uang), nominal (otomatis sesuai standar bila kosong), catatan, hapus.
- **B. Pendataan Mustahik** — 8 asnaf, verifikasi panitia wajib sebelum bisa masuk antrean.
- **C. Pencatatan Zakat Terkumpul** — KPI beras (kg) & uang (Rp) masuk / tersalurkan / sisa.
- **D. Antrean Penyaluran (Queue FIFO)** — visualisasi FRONT → REAR, enqueue, dequeue, peek, batal, plus riwayat operasi queue.
- **E. Pencatatan Penyaluran** — status mustahik: *Belum Menerima / Dalam Antrean / Sudah Menerima*.
- **F. Laporan Zakat** — rekapitulasi resmi + unduh **CSV**.
- **Inspektor Struktur Data** — melihat isi array per indeks (field `@dataclass`) dan isi queue secara langsung.
- **Pengaturan** — nama masjid, standar beras/uang per jiwa.

## Teknologi

- **Backend:** Python 3 + Flask (`app.py`) dan modul struktur data murni Python (`struktur_data.py`).
- **Frontend:** HTML + CSS murni (tanpa framework JS) di folder `templates/` & `static/`.
- **Penyimpanan:** JSON (`data_zakat.json` lokal; di Render memakai persistent disk `/opt/data`).
- **Versi statis (GitHub Pages):** folder `docs/` — port JavaScript dari modul yang sama
  (`docs/static/app.js`), penyimpanan `localStorage`, dibangun ulang dengan `python build_static.py`.

## Menjalankan Lokal

```bash
pip install -r requirements.txt
python app.py            # buka http://127.0.0.1:5000
```

Data contoh (6 muzakki, 7 mustahik, 3 antrean) otomatis diisi saat pertama kali
dijalankan. Tombol **Reset Data Contoh** tersedia di halaman Ringkasan.

## Deploy

### GitHub Pages (demo statis — yang sedang aktif)

GitHub Pages tidak bisa menjalankan Python, jadi demo online memakai port
JavaScript murni di folder `docs/` (struktur data & logika sama persis):

1. Build ulang bila template berubah: `python build_static.py`.
2. Commit & push — Pages mem-publish folder `docs/` dari branch `master`
   (`.nojekyll` sudah disertakan).

### Render (versi Flask penuh — opsional)

Repo ini juga siap deploy lewat [Render Blueprint](https://render.com/docs/blueprints):

1. Push repo ini ke GitHub.
2. Di [Render Dashboard](https://dashboard.render.com): **New → Blueprint**,
   pilih repo — `render.yaml` akan otomatis membuat web service + persistent disk.
3. Selesai. Health check memakai `/health`.

> Catatan: pada free plan Render, service tidur setelah ±15 menit tanpa trafik;
> request pertama berikutnya perlu waktu pemanasan ±1 menit.
