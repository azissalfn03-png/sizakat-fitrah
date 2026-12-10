"""
==============================================================================
MODUL STRUKTUR DATA - SISTEM PENDATAAN & PENYALURAN ZAKAT FITRAH
==============================================================================
Tugas Besar Struktur Data:
1. Adesta Eka Saputra       (25533955)
2. Ariyoga Dwi Ahmad        (25533972)
3. Alfan Azis Herdiansyah   (25533977)
4. Akhmad Hanifudin Arsyad  (25534003)

Struktur Data yang Digunakan:
A. Record / Struct -> @dataclass (Muzakki, Mustahik, ItemAntrean)
B. Array           -> Python list (daftar_muzakki, daftar_mustahik)
C. Queue (FIFO)    -> Class QueueAntrean (enqueue di REAR, dequeue di FRONT)
==============================================================================
"""

import csv
import io
import json
import os
import tempfile
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Optional

FILE_DATA = os.environ.get(
    "SIZAKAT_DATA",
    os.path.join(tempfile.gettempdir(), "sizakat_data.json"),
)

DAFTAR_ASNAF = [
    "Fakir",
    "Miskin",
    "Amil",
    "Muallaf",
    "Riqab",
    "Gharim",
    "Fisabilillah",
    "Ibnu Sabil",
]

ANGGOTA_KELOMPOK = [
    ("Adesta Eka Saputra", "25533955"),
    ("Ariyoga Dwi Ahmad", "25533972"),
    ("Alfan Azis Herdiansyah", "25533977"),
    ("Akhmad Hanifudin Arsyad", "25534003"),
]


# ==============================================================================
# 1. RECORD / STRUCT (Wajib) - Menggabungkan data satu orang dalam satu struktur
# ==============================================================================
@dataclass
class Muzakki:
    id: str
    nama: str
    alamat: str
    jumlah_anggota: int
    jenis_zakat: str       # "beras" atau "uang"
    jumlah_beras_kg: float
    jumlah_uang_rp: int
    tanggal_bayar: str
    catatan: str = ""


@dataclass
class Mustahik:
    id: str
    nama: str
    alamat: str
    kategori: str          # Salah satu dari 8 Asnaf
    terverifikasi: bool
    status_penyaluran: str # "Belum Menerima", "Dalam Antrean", "Sudah Menerima"
    diterima_beras_kg: float = 0.0
    diterima_uang_rp: int = 0
    waktu_penyaluran: str = ""


@dataclass
class ItemAntrean:
    nomor_antrean: int
    mustahik_id: str
    jenis_jatah: str       # "beras" atau "uang"
    jatah_beras_kg: float
    jatah_uang_rp: int
    waktu_masuk: str


@dataclass
class CatatanQueue:
    operasi: str           # "ENQUEUE", "DEQUEUE", "PEEK", "BATAL"
    keterangan: str
    waktu: str


# ==============================================================================
# 2. QUEUE (FIFO) - Prinsip First In, First Out untuk Antrean Penyaluran
# ==============================================================================
class QueueAntrean:
    """Antrean penyaluran zakat dengan prinsip First In, First Out (FIFO)."""

    def __init__(self) -> None:
        self.items: list[ItemAntrean] = []

    def is_empty(self) -> bool:
        """Mengembalikan True jika antrean kosong."""
        return len(self.items) == 0

    def size(self) -> int:
        """Mengembalikan jumlah warga di dalam antrean."""
        return len(self.items)

    def front_index(self) -> int:
        """Indeks elemen paling depan (0 jika ada isi, -1 jika kosong)."""
        return 0 if self.items else -1

    def rear_index(self) -> int:
        """Indeks elemen paling belakang."""
        return len(self.items) - 1

    def enqueue(self, item: ItemAntrean) -> None:
        """Menambahkan warga ke posisi paling belakang (REAR)."""
        self.items.append(item)

    def dequeue(self) -> Optional[ItemAntrean]:
        """Mengambil dan mengeluarkan warga paling depan (FRONT)."""
        if self.is_empty():
            return None
        return self.items.pop(0)

    def peek(self) -> Optional[ItemAntrean]:
        """Melihat warga paling depan (FRONT) tanpa mengeluarkannya."""
        if self.is_empty():
            return None
        return self.items[0]

    def ada_di_antrean(self, mustahik_id: str) -> bool:
        """Mengecek apakah mustahik sudah berada di dalam antrean."""
        for item in self.items:
            if item.mustahik_id == mustahik_id:
                return True
        return False

    def hapus(self, mustahik_id: str) -> Optional[ItemAntrean]:
        """Menghapus mustahik dari antrean jika dibatalkan."""
        for indeks, item in enumerate(self.items):
            if item.mustahik_id == mustahik_id:
                return self.items.pop(indeks)
        return None


# ==============================================================================
# 3. PENGELOLA DATA (Menggunakan Array/List + Queue + Penyimpanan JSON)
# ==============================================================================
class SistemZakat:
    def __init__(self, file_penyimpanan: str = FILE_DATA) -> None:
        self.file_penyimpanan = file_penyimpanan
        self.nama_masjid: str = "Masjid Al-Falah Muhammadiyah"
        self.standar_beras_kg: float = 2.5
        self.standar_uang_rp: int = 45000

        # ARRAY (Wajib): Menyimpan kumpulan data Muzakki dan Mustahik
        self.daftar_muzakki: list[Muzakki] = []
        self.daftar_mustahik: list[Mustahik] = []

        # QUEUE (FIFO): Menyimpan urutan antrean penerima zakat
        self.antrean: QueueAntrean = QueueAntrean()
        self.nomor_antrean_berikutnya: int = 1
        self.riwayat_queue: list[CatatanQueue] = []

        self.muat_atau_inisialisasi()

    # --- Helper Waktu & Kode ---
    def _jam_sekarang(self) -> str:
        return datetime.now().strftime("%H:%M")

    def _tanggal_sekarang(self) -> str:
        return datetime.now().strftime("%Y-%m-%d")

    def _buat_kode_baru(self, awalan: str, daftar_id: list[str]) -> str:
        angka_terbesar = 0
        for kode in daftar_id:
            bagian = kode.split("-")
            if len(bagian) == 2 and bagian[1].isdigit():
                angka = int(bagian[1])
                if angka > angka_terbesar:
                    angka_terbesar = angka
        return f"{awalan}-{angka_terbesar + 1:03d}"

    # --- Simpan & Muat Data ---
    def simpan(self) -> None:
        data = {
            "nama_masjid": self.nama_masjid,
            "standar_beras_kg": self.standar_beras_kg,
            "standar_uang_rp": self.standar_uang_rp,
            "nomor_antrean_berikutnya": self.nomor_antrean_berikutnya,
            "daftar_muzakki": [asdict(m) for m in self.daftar_muzakki],
            "daftar_mustahik": [asdict(m) for m in self.daftar_mustahik],
            "antrean": [asdict(q) for q in self.antrean.items],
            "riwayat_queue": [asdict(r) for r in self.riwayat_queue],
        }
        with open(self.file_penyimpanan, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def muat_atau_inisialisasi(self) -> None:
        if os.path.exists(self.file_penyimpanan):
            try:
                with open(self.file_penyimpanan, "r", encoding="utf-8") as f:
                    data = json.load(f)
                self.nama_masjid = data["nama_masjid"]
                self.standar_beras_kg = float(data["standar_beras_kg"])
                self.standar_uang_rp = int(data["standar_uang_rp"])
                self.nomor_antrean_berikutnya = int(data["nomor_antrean_berikutnya"])
                self.daftar_muzakki = [Muzakki(**x) for x in data["daftar_muzakki"]]
                self.daftar_mustahik = [Mustahik(**x) for x in data["daftar_mustahik"]]
                self.antrean = QueueAntrean()
                for x in data["antrean"]:
                    self.antrean.enqueue(ItemAntrean(**x))
                self.riwayat_queue = [CatatanQueue(**x) for x in data["riwayat_queue"]]
                return
            except Exception:
                pass
        self.reset_data_contoh()

    def reset_data_contoh(self) -> None:
        """Mengisi data contoh awal agar aplikasi siap langsung digunakan/diuji."""
        self.nama_masjid = "Masjid Al-Falah Muhammadiyah"
        self.standar_beras_kg = 2.5
        self.standar_uang_rp = 45000

        self.daftar_muzakki = [
            Muzakki("MZK-001", "H. Ahmad Sudirman", "Jl. Melati No. 12, RT 02/RW 04", 4, "beras", 10.0, 0, "2026-03-15", "Pembayaran sekeluarga"),
            Muzakki("MZK-002", "Budi Santoso", "Jl. Kenanga No. 05, RT 01/RW 04", 3, "uang", 0.0, 135000, "2026-03-16", "Tunai di posko masjid"),
            Muzakki("MZK-003", "Siti Aminah", "Gang Cempaka II No. 08, RT 03/RW 04", 5, "beras", 12.5, 0, "2026-03-16", "Beras kualitas premium"),
            Muzakki("MZK-004", "Rahmat Hidayat", "Perum Surya Asri Blok B4", 2, "uang", 0.0, 90000, "2026-03-17"),
            Muzakki("MZK-005", "Dewi Kartika Sari", "Jl. Ahmad Dahlan No. 21, RT 02/RW 05", 4, "beras", 10.0, 0, "2026-03-17"),
            Muzakki("MZK-006", "Fajar Nugroho", "Jl. Kamboja No. 14, RT 04/RW 04", 3, "uang", 0.0, 135000, "2026-03-18"),
        ]

        self.daftar_mustahik = [
            Mustahik("MST-001", "Mbah Karto Pawiro", "Gang Mawar RT 01/RW 04", "Fakir", True, "Sudah Menerima", 5.0, 0, "2026-03-17 09:15"),
            Mustahik("MST-002", "Ibu Tukinem", "Gang Mawar RT 02/RW 04", "Miskin", True, "Sudah Menerima", 2.5, 45000, "2026-03-17 09:28"),
            Mustahik("MST-003", "Pak Slamet Riyadi", "Jl. Flamboyan Ujung RT 03/RW 04", "Miskin", True, "Dalam Antrean"),
            Mustahik("MST-004", "Ibu Maryam", "Kampung Baru RT 04/RW 04", "Fakir", True, "Dalam Antrean"),
            Mustahik("MST-005", "Ustadz Ridwan (Amil)", "Kompleks Masjid Al-Falah", "Amil", True, "Dalam Antrean"),
            Mustahik("MST-006", "Hendro Wijaya", "Jl. Veteran No. 19, RT 02/RW 05", "Gharim", True, "Belum Menerima"),
            Mustahik("MST-007", "Saudara Yusuf (Muallaf)", "Kontrakan Pak Jaya No. 3", "Muallaf", False, "Belum Menerima"),
        ]

        self.antrean = QueueAntrean()
        self.antrean.enqueue(ItemAntrean(3, "MST-003", "beras", 5.0, 0, "09:35"))
        self.antrean.enqueue(ItemAntrean(4, "MST-004", "uang", 0.0, 90000, "09:41"))
        self.antrean.enqueue(ItemAntrean(5, "MST-005", "beras", 2.5, 0, "09:47"))
        self.nomor_antrean_berikutnya = 6

        self.riwayat_queue = [
            CatatanQueue("ENQUEUE", "Antrean #5 (Ustadz Ridwan) masuk ke posisi REAR", "09:47"),
            CatatanQueue("ENQUEUE", "Antrean #4 (Ibu Maryam) masuk ke posisi REAR", "09:41"),
            CatatanQueue("ENQUEUE", "Antrean #3 (Pak Slamet Riyadi) masuk ke posisi REAR", "09:35"),
            CatatanQueue("DEQUEUE", "Antrean #2 (Ibu Tukinem) dilayani - 2.5 kg beras & Rp 45.000", "09:28"),
            CatatanQueue("DEQUEUE", "Antrean #1 (Mbah Karto Pawiro) dilayani - 5 kg beras", "09:15"),
        ]
        self.simpan()

    # --- Fitur A: Pendataan Muzakki ---
    def tambah_muzakki(
        self,
        nama: str,
        alamat: str,
        jumlah_anggota: int,
        jenis_zakat: str,
        nominal_manual: Optional[float] = None,
        tanggal_bayar: str = "",
        catatan: str = "",
    ) -> tuple[bool, str]:
        nama = nama.strip()
        alamat = alamat.strip()
        if not nama or not alamat:
            return False, "Nama dan alamat pembayar zakat wajib diisi."

        anggota = max(1, jumlah_anggota)
        jenis = "uang" if jenis_zakat == "uang" else "beras"

        if jenis == "beras":
            beras_kg = float(nominal_manual) if nominal_manual and nominal_manual > 0 else round(anggota * self.standar_beras_kg, 2)
            uang_rp = 0
        else:
            beras_kg = 0.0
            uang_rp = int(nominal_manual) if nominal_manual and nominal_manual > 0 else anggota * self.standar_uang_rp

        # Cek potensi data ganda sebelum menambah ke Array
        peringatan_ganda = ""
        for m in self.daftar_muzakki:
            if m.nama.lower() == nama.lower():
                peringatan_ganda = f" (Catatan: ditemukan nama serupa pada {m.id})"
                break

        kode = self._buat_kode_baru("MZK", [m.id for m in self.daftar_muzakki])
        muzakki_baru = Muzakki(
            id=kode,
            nama=nama,
            alamat=alamat,
            jumlah_anggota=anggota,
            jenis_zakat=jenis,
            jumlah_beras_kg=beras_kg,
            jumlah_uang_rp=uang_rp,
            tanggal_bayar=tanggal_bayar or self._tanggal_sekarang(),
            catatan=catatan.strip(),
        )
        self.daftar_muzakki.append(muzakki_baru)
        self.simpan()
        return True, f"Muzakki {nama} ({kode}) berhasil disimpan ke array.{peringatan_ganda}"

    def hapus_muzakki(self, muzakki_id: str) -> str:
        self.daftar_muzakki = [m for m in self.daftar_muzakki if m.id != muzakki_id]
        self.simpan()
        return f"Data Muzakki {muzakki_id} telah dihapus dari array."

    def cari_muzakki(self, kata_kunci: str = "", filter_jenis: str = "semua") -> list[tuple[int, Muzakki]]:
        hasil: list[tuple[int, Muzakki]] = []
        q = kata_kunci.strip().lower()
        for indeks, m in enumerate(self.daftar_muzakki):
            if filter_jenis != "semua" and m.jenis_zakat != filter_jenis:
                continue
            if q and (q not in m.nama.lower() and q not in m.alamat.lower() and q not in m.id.lower()):
                continue
            hasil.append((indeks, m))
        return hasil

    # --- Fitur B: Pendataan Mustahik ---
    def tambah_mustahik(self, nama: str, alamat: str, kategori: str, terverifikasi: bool) -> tuple[bool, str]:
        nama = nama.strip()
        alamat = alamat.strip()
        if not nama or not alamat:
            return False, "Nama dan alamat penerima zakat wajib diisi."

        kode = self._buat_kode_baru("MST", [m.id for m in self.daftar_mustahik])
        mustahik_baru = Mustahik(
            id=kode,
            nama=nama,
            alamat=alamat,
            kategori=kategori if kategori in DAFTAR_ASNAF else "Fakir",
            terverifikasi=terverifikasi,
            status_penyaluran="Belum Menerima",
        )
        self.daftar_mustahik.append(mustahik_baru)
        self.simpan()
        return True, f"Mustahik {nama} ({kode}) berhasil disimpan ke array."

    def ubah_verifikasi_mustahik(self, mustahik_id: str) -> str:
        for m in self.daftar_mustahik:
            if m.id == mustahik_id:
                if m.status_penyaluran != "Belum Menerima":
                    return "Status verifikasi tidak bisa diubah saat sudah di antrean/menerima."
                m.terverifikasi = not m.terverifikasi
                self.simpan()
                status_teks = "Terverifikasi" if m.terverifikasi else "Belum Verifikasi"
                return f"Verifikasi {m.nama} diubah menjadi: {status_teks}."
        return "Mustahik tidak ditemukan."

    def hapus_mustahik(self, mustahik_id: str) -> str:
        self.daftar_mustahik = [m for m in self.daftar_mustahik if m.id != mustahik_id]
        self.antrean.hapus(mustahik_id)
        self.simpan()
        return f"Data Mustahik {mustahik_id} telah dihapus."

    def cari_mustahik_by_id(self, mustahik_id: str) -> Optional[Mustahik]:
        for m in self.daftar_mustahik:
            if m.id == mustahik_id:
                return m
        return None

    def cari_mustahik(self, kata_kunci: str = "", filter_status: str = "semua") -> list[tuple[int, Mustahik]]:
        hasil: list[tuple[int, Mustahik]] = []
        q = kata_kunci.strip().lower()
        for indeks, m in enumerate(self.daftar_mustahik):
            if filter_status != "semua" and m.status_penyaluran != filter_status:
                continue
            if q and (q not in m.nama.lower() and q not in m.alamat.lower() and q not in m.id.lower()):
                continue
            hasil.append((indeks, m))
        return hasil

    # --- Fitur C: Hitung Total Zakat Terkumpul & Penyaluran ---
    def hitung_ringkasan(self) -> dict:
        total_jiwa = sum(m.jumlah_anggota for m in self.daftar_muzakki)
        beras_masuk = sum(m.jumlah_beras_kg for m in self.daftar_muzakki)
        uang_masuk = sum(m.jumlah_uang_rp for m in self.daftar_muzakki)

        beras_keluar = sum(m.diterima_beras_kg for m in self.daftar_mustahik if m.status_penyaluran == "Sudah Menerima")
        uang_keluar = sum(m.diterima_uang_rp for m in self.daftar_mustahik if m.status_penyaluran == "Sudah Menerima")

        sudah_terima = sum(1 for m in self.daftar_mustahik if m.status_penyaluran == "Sudah Menerima")
        terverifikasi = sum(1 for m in self.daftar_mustahik if m.terverifikasi)

        return {
            "total_muzakki": len(self.daftar_muzakki),
            "total_jiwa": total_jiwa,
            "beras_masuk": beras_masuk,
            "uang_masuk": uang_masuk,
            "beras_keluar": beras_keluar,
            "uang_keluar": uang_keluar,
            "sisa_beras": max(0.0, beras_masuk - beras_keluar),
            "sisa_uang": max(0, uang_masuk - uang_keluar),
            "total_mustahik": len(self.daftar_mustahik),
            "mustahik_terverifikasi": terverifikasi,
            "mustahik_sudah_terima": sudah_terima,
            "jumlah_antrean": self.antrean.size(),
        }

    # --- Fitur D & E: Operasi Queue FIFO (Enqueue, Dequeue, Peek, Batal) ---
    def enqueue_mustahik(self, mustahik_id: str, jenis_jatah: str, jatah_beras_kg: float, jatah_uang_rp: int) -> tuple[bool, str]:
        target = self.cari_mustahik_by_id(mustahik_id)
        if target is None:
            return False, "Mustahik tidak ditemukan."
        if not target.terverifikasi:
            return False, "Ditolak: Mustahik belum diverifikasi panitia."
        if target.status_penyaluran != "Belum Menerima" or self.antrean.ada_di_antrean(mustahik_id):
            return False, "Ditolak: Mustahik sudah di antrean atau sudah menerima."

        jenis = "uang" if jenis_jatah == "uang" else "beras"
        beras = float(jatah_beras_kg) if jenis == "beras" else 0.0
        uang = int(jatah_uang_rp) if jenis == "uang" else 0
        jam = self._jam_sekarang()
        nomor = self.nomor_antrean_berikutnya
        self.nomor_antrean_berikutnya += 1

        item = ItemAntrean(
            nomor_antrean=nomor,
            mustahik_id=mustahik_id,
            jenis_jatah=jenis,
            jatah_beras_kg=beras,
            jatah_uang_rp=uang,
            waktu_masuk=jam,
        )
        self.antrean.enqueue(item)
        target.status_penyaluran = "Dalam Antrean"
        self.riwayat_queue.insert(0, CatatanQueue("ENQUEUE", f"Antrean #{nomor} ({target.nama}) masuk ke posisi REAR", jam))
        self.simpan()
        return True, f"{target.nama} berhasil masuk antrean #{nomor} (REAR)."

    def dequeue_dan_salurkan(self, beras_kg: float, uang_rp: int) -> tuple[bool, str]:
        front_item = self.antrean.dequeue()
        if front_item is None:
            return False, "Antrean kosong, tidak ada warga untuk disalurkan."

        target = self.cari_mustahik_by_id(front_item.mustahik_id)
        jam = self._jam_sekarang()
        waktu_lengkap = f"{self._tanggal_sekarang()} {jam}"

        if target is not None:
            target.status_penyaluran = "Sudah Menerima"
            target.diterima_beras_kg = max(0.0, float(beras_kg))
            target.diterima_uang_rp = max(0, int(uang_rp))
            target.waktu_penyaluran = waktu_lengkap

        rincian = []
        if beras_kg > 0:
            rincian.append(f"{beras_kg:g} kg beras")
        if uang_rp > 0:
            rincian.append(f"Rp {uang_rp:,}".replace(",", "."))
        teks_rincian = " & ".join(rincian) if rincian else "0"

        nama = target.nama if target else front_item.mustahik_id
        self.riwayat_queue.insert(0, CatatanQueue("DEQUEUE", f"Antrean #{front_item.nomor_antrean} ({nama}) dilayani - {teks_rincian}", jam))
        self.simpan()
        return True, f"Penyaluran untuk {nama} ({teks_rincian}) selesai dicatat."

    def peek_antrean(self) -> str:
        front_item = self.antrean.peek()
        jam = self._jam_sekarang()
        if front_item is None:
            pesan = "PEEK FRONT: Antrean saat ini kosong (is_empty() == True)."
        else:
            target = self.cari_mustahik_by_id(front_item.mustahik_id)
            nama = target.nama if target else front_item.mustahik_id
            pesan = f"PEEK FRONT: Antrean #{front_item.nomor_antrean} - {nama} ({target.kategori if target else '-'})"
        self.riwayat_queue.insert(0, CatatanQueue("PEEK", pesan, jam))
        self.simpan()
        return pesan

    def batalkan_antrean(self, mustahik_id: str) -> str:
        item = self.antrean.hapus(mustahik_id)
        target = self.cari_mustahik_by_id(mustahik_id)
        if target and target.status_penyaluran == "Dalam Antrean":
            target.status_penyaluran = "Belum Menerima"
        jam = self._jam_sekarang()
        nama = target.nama if target else mustahik_id
        nomor = item.nomor_antrean if item else "-"
        self.riwayat_queue.insert(0, CatatanQueue("BATAL", f"Antrean #{nomor} ({nama}) dikeluarkan dari antrean", jam))
        self.simpan()
        return f"{nama} dikeluarkan dari antrean."

    def atur_standar(self, nama_masjid: str, standar_beras_kg: float, standar_uang_rp: int) -> str:
        if nama_masjid.strip():
            self.nama_masjid = nama_masjid.strip()
        self.standar_beras_kg = max(0.5, float(standar_beras_kg))
        self.standar_uang_rp = max(1000, int(standar_uang_rp))
        self.simpan()
        return "Pengaturan standar zakat berhasil diperbarui."

    # --- Fitur F: Ekspor CSV ---
    def ekspor_csv(self) -> str:
        buf = io.StringIO()
        writer = csv.writer(buf)
        r = self.hitung_ringkasan()

        writer.writerow([f"LAPORAN ZAKAT FITRAH - {self.nama_masjid}"])
        writer.writerow(["Tanggal Ekspor", self._tanggal_sekarang()])
        writer.writerow([])
        writer.writerow(["RINGKASAN"])
        writer.writerow(["Total Muzakki (KK)", r["total_muzakki"]])
        writer.writerow(["Total Jiwa", r["total_jiwa"]])
        writer.writerow(["Beras Terkumpul (kg)", r["beras_masuk"]])
        writer.writerow(["Uang Terkumpul (Rp)", r["uang_masuk"]])
        writer.writerow(["Beras Disalurkan (kg)", r["beras_keluar"]])
        writer.writerow(["Uang Disalurkan (Rp)", r["uang_keluar"]])
        writer.writerow(["Sisa Beras (kg)", r["sisa_beras"]])
        writer.writerow(["Sisa Uang (Rp)", r["sisa_uang"]])
        writer.writerow([])
        writer.writerow(["DATA MUZAKKI"])
        writer.writerow(["Indeks", "Kode", "Nama", "Alamat", "Jiwa", "Jenis", "Beras (kg)", "Uang (Rp)", "Tanggal"])
        for idx, m in enumerate(self.daftar_muzakki):
            writer.writerow([idx, m.id, m.nama, m.alamat, m.jumlah_anggota, m.jenis_zakat, m.jumlah_beras_kg, m.jumlah_uang_rp, m.tanggal_bayar])
        writer.writerow([])
        writer.writerow(["DATA MUSTAHIK"])
        writer.writerow(["Indeks", "Kode", "Nama", "Alamat", "Kategori", "Terverifikasi", "Status", "Beras (kg)", "Uang (Rp)", "Waktu"])
        for idx, m in enumerate(self.daftar_mustahik):
            writer.writerow([idx, m.id, m.nama, m.alamat, m.kategori, "Ya" if m.terverifikasi else "Belum", m.status_penyaluran, m.diterima_beras_kg, m.diterima_uang_rp, m.waktu_penyaluran or "-"])

        return buf.getvalue()
