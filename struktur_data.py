"""
==============================================================================
MODUL STRUKTUR DATA - SISTEM PENDATAAN & PENYALURAN ZAKAT FITRAH
==============================================================================
PETA STRUKTUR DATA YANG DIPAKAI:
  [STRUCT]  = record/data berisi beberapa kolom -> dataclass
               -> Muzakki, Mustahik, ItemAntrean, CatatanQueue

  [ARRAY]   = kumpulan data berurutan, diakses lewat indeks -> list Python
               -> daftar_muzakki, daftar_mustahik, riwayat_queue
               -> hasil pencarian = list of tuple (indeks, objek Struct)

  [QUEUE]   = struktur antrean FIFO (First In, First Out):
               masuk di belakang (enqueue), dilayani/diambil dari depan (dequeue)
               -> class QueueAntrean, dipakai sebagai self.antrean

ALUR DATA:
  Panitia isi data Muzakki (pembayar) & Mustahik (penerima) -> disimpan di ARRAY.
  Mustahik terverifikasi masuk QUEUE antrean -> dilayani satu per satu
  dari paling depan -> status penyaluran diperbarui.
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
    "Adesta Eka Saputra",
    "Ariyoga Dwi Ahmad",
    "Alfan Azis Herdiansyah",
    "Akhmad Hanifudin Arsyad",
]


# ==============================================================================
# 1. STRUCT (RECORD) - Menggabungkan beberapa data satu orang dalam satu objek
# ==============================================================================
# Setiap kelass dataclass = satu STRUCT: wadah yang menyimpan kolom-kolom data
# yang saling berkaitan, seperti struct di C / record di Pascal.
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
    operasi: str           # "TAMBAH", "SALUR", "LIHAT", "BATAL"
    keterangan: str
    waktu: str


# ==============================================================================
# 2. QUEUE (FIFO) - Prinsip First In, First Out untuk Penyaluran
# ==============================================================================
# Queue diimplementasikan dengan list; bagian paling depan = antrean pertama
# yang dilayani karena penyaluran zakat bersifat adil sesuai urutan masuk.
class QueueAntrean:
    """Antrean penyaluran zakat: yang masuk lebih dulu dilayani lebih dulu."""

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
        """Menambahkan warga ke posisi paling belakang (OPERASI ENQUEUE / INSERT)."""
        self.items.append(item)

    def dequeue(self) -> Optional[ItemAntrean]:
        """Mengambil dan mengeluarkan warga paling depan (OPERASI DEQUEUE / DELETE)."""
        if self.is_empty():
            return None
        return self.items.pop(0)

    def peek(self) -> Optional[ItemAntrean]:
        """Melihat warga paling depan tanpa mengeluarkannya."""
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
# 3. PENGELOLA DATA (ARRAY daftar + QUEUE antrean + Penyimpanan JSON)
# ==============================================================================
# SistemZakat memegang SEMUA struktur data:
#   - ARRAY  : daftar_muzakki, daftar_mustahik, riwayat_queue
#   - QUEUE  : antrean
# Setiap perubahan disimpan ke file JSON lewat metode simpan() .
# ==============================================================================
class SistemZakat:
    def __init__(self, file_penyimpanan: str = FILE_DATA) -> None:
        self.file_penyimpanan = file_penyimpanan
        self.nama_masjid: str = "Masjid Al-Falah Muhammadiyah"
        self.standar_beras_kg: float = 2.5
        self.standar_uang_rp: int = 45000

        # ===== ARRAY 1: Daftar pembayar zakat (muzakki) =====
        self.daftar_muzakki: list[Muzakki] = []

        # ===== ARRAY 2: Daftar penerima zakat (mustahik) =====
        self.daftar_mustahik: list[Mustahik] = []

        # ===== QUEUE: Antrean penyaluran penerima zakat (FIFO) =====
        self.antrean: QueueAntrean = QueueAntrean()
        self.nomor_antrean_berikutnya: int = 1

        # ===== ARRAY 3: Riwayat log operasi queue (catatan audit) =====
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
        # Menyimpan seluruh STRUCT menjadi dict, lalu ditulis sebagai file JSON.
        data = {
            "nama_masjid": self.nama_masjid,
            "standar_beras_kg": self.standar_beras_kg,
            "standar_uang_rp": self.standar_uang_rp,
            "nomor_antrean_berikutnya": self.nomor_antrean_berikutnya,
            "daftar_muzakki": [asdict(m) for m in self.daftar_muzakki],     # ARRAY -> daftar dict
            "daftar_mustahik": [asdict(m) for m in self.daftar_mustahik],   # ARRAY -> daftar dict
            "antrean": [asdict(q) for q in self.antrean.items],              # QUEUE -> daftar dict
            "riwayat_queue": [asdict(r) for r in self.riwayat_queue],        # ARRAY -> daftar dict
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
            CatatanQueue("TAMBAH", "Antrean #5 (Ustadz Ridwan) masuk ke antrean", "09:47"),
            CatatanQueue("TAMBAH", "Antrean #4 (Ibu Maryam) masuk ke antrean", "09:41"),
            CatatanQueue("TAMBAH", "Antrean #3 (Pak Slamet Riyadi) masuk ke antrean", "09:35"),
            CatatanQueue("SALUR", "Antrean #2 (Ibu Tukinem) dilayani - 2.5 kg beras & Rp 45.000", "09:28"),
            CatatanQueue("SALUR", "Antrean #1 (Mbah Karto Pawiro) dilayani - 5 kg beras", "09:15"),
        ]
        self.simpan()

    def bersihkan_data(self) -> str:
        """Mengosongkan seluruh data: muzakki, mustahik, antrean, dan riwayat."""
        self.daftar_muzakki = []
        self.daftar_mustahik = []
        self.antrean = QueueAntrean()
        self.nomor_antrean_berikutnya = 1
        self.riwayat_queue = []
        self.simpan()
        return "Seluruh data dikosongkan: muzakki, mustahik, antrean, dan riwayat."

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

        # Cek potensi data ganda sebelum menambah ke daftar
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
        return True, f"Muzakki {nama} ({kode}) berhasil disimpan.{peringatan_ganda}"

    def hapus_muzakki(self, muzakki_id: str) -> str:
        self.daftar_muzakki = [m for m in self.daftar_muzakki if m.id != muzakki_id]
        self.simpan()
        return f"Data Muzakki {muzakki_id} telah dihapus."

    def cari_muzakki(self, kata_kunci: str = "", filter_jenis: str = "semua") -> list[tuple[int, Muzakki]]:
        # === TRAVERSAL ARRAY: telusuri daftar_muzakki dari indeks 0 sampai akhir ===
        hasil: list[tuple[int, Muzakki]] = []           # ARRAY penampung hasil sementara
        q = kata_kunci.strip().lower()
        for indeks, m in enumerate(self.daftar_muzakki):  # loop dari indeks 0, 1, 2, ...
            if filter_jenis != "semua" and m.jenis_zakat != filter_jenis:
                continue
            if q and (q not in m.nama.lower() and q not in m.alamat.lower() and q not in m.id.lower()):
                continue
            hasil.append((indeks, m))                   # simpan (indeks, data) yang cocok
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
        return True, f"Mustahik {nama} ({kode}) berhasil disimpan."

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
        # === TRAVERSAL ARRAY: telusuri daftar_mustahik dari indeks 0 sampai akhir ===
        hasil: list[tuple[int, Mustahik]] = []           # ARRAY penampung hasil sementara
        q = kata_kunci.strip().lower()
        for indeks, m in enumerate(self.daftar_mustahik):  # loop dari indeks 0, 1, 2, ...
            if filter_status != "semua" and m.status_penyaluran != filter_status:
                continue
            if q and (q not in m.nama.lower() and q not in m.alamat.lower() and q not in m.id.lower()):
                continue
            hasil.append((indeks, m))                   # simpan (indeks, data) yang cocok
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
        # === OPERASI ENQUEUE (INSERT): mustahik masuk ke BELAKANG antrean ===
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
        self.antrean.enqueue(item)                      # <<< tambah ke BELAKANG antrean
        target.status_penyaluran = "Dalam Antrean"
        self.riwayat_queue.insert(0, CatatanQueue("TAMBAH", f"Antrean #{nomor} ({target.nama}) masuk ke antrean", jam))
        self.simpan()
        return True, f"{target.nama} berhasil masuk antrean #{nomor}."

    def dequeue_dan_salurkan(self, beras_kg: float, uang_rp: int) -> tuple[bool, str]:
        # === OPERASI DEQUEUE (DELETE): mustahik paling DEPAN dikeluarkan & disalurkan ===
        front_item = self.antrean.dequeue()             # <<< ambil dari DEPAN antrean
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
        self.riwayat_queue.insert(0, CatatanQueue("SALUR", f"Antrean #{front_item.nomor_antrean} ({nama}) dilayani - {teks_rincian}", jam))
        self.simpan()
        return True, f"Penyaluran untuk {nama} ({teks_rincian}) selesai dicatat."

    def peek_antrean(self) -> str:
        front_item = self.antrean.peek()
        jam = self._jam_sekarang()
        if front_item is None:
            pesan = "Antrean saat ini kosong, tidak ada warga yang menunggu."
        else:
            target = self.cari_mustahik_by_id(front_item.mustahik_id)
            nama = target.nama if target else front_item.mustahik_id
            pesan = f"Antrean terdepan: #{front_item.nomor_antrean} - {nama} ({target.kategori if target else '-'})"
        self.riwayat_queue.insert(0, CatatanQueue("LIHAT", pesan, jam))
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

    # --- Fitur F: Ekspor Excel (.xlsx) ---
    def ekspor_xlsx(self) -> bytes:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

        hijau = "047857"
        hijau_muda = "D1FAE5"
        abu_muda = "F1F5F9"
        teks_muda = "475569"
        warna_border = "C7D2E0"
        side = Side(style="thin", color=warna_border)
        border = Border(left=side, right=side, top=side, bottom=side)
        r = self.hitung_ringkasan()

        wb = Workbook()
        ws = wb.active
        ws.title = "Laporan Zakat"
        ws.sheet_view.showGridLines = False

        def tulis(baris, kolom, nilai, bold=False, size=11, fill=None, warna=None,
                  align="left", merge=None, border_sel=None):
            cel = ws.cell(column=kolom, row=baris, value=nilai)
            cel.font = Font(bold=bold, size=size, color=warna or "0F172A")
            cel.alignment = Alignment(horizontal=align, vertical="center", wrap_text=(align == "left" and isinstance(nilai, str) and len(nilai) > 40))
            if fill:
                cel.fill = PatternFill("solid", fgColor=fill)
            if border_sel:
                cel.border = border_sel
            if merge:
                ws.merge_cells(start_row=baris, start_column=kolom, end_row=baris, end_column=merge[0])
            return cel

        # ---- Judul ----
        tulis(1, 1, f"LAPORAN ZAKAT FITRAH - {self.nama_masjid}",
              bold=True, size=14, fill=hijau, warna="FFFFFF", merge=(7,))
        ws.row_dimensions[1].height = 24
        tulis(2, 1, f"Tanggal Ekspor: {self._tanggal_sekarang()}", size=10, warna=teks_muda, merge=(7,))

        # ---- Ringkasan ----
        tulis(4, 1, "RINGKASAN", bold=True, size=12, fill=hijau_muda, warna="065F46", merge=(5,))
        ringkasan = [
            ("Total Muzakki", f"{r['total_muzakki']} KK ({r['total_jiwa']} jiwa)"),
            ("Total Jiwa", r["total_jiwa"]),
            ("Beras Terkumpul", f"{r['beras_masuk']} kg"),
            ("Uang Terkumpul", f"Rp {r['uang_masuk']:,.0f}".replace(",", ".")),
            ("Beras Disalurkan", f"{r['beras_keluar']} kg"),
            ("Uang Disalurkan", f"Rp {r['uang_keluar']:,.0f}".replace(",", ".")),
            ("Sisa Beras", f"{r['sisa_beras']} kg"),
            ("Sisa Uang", f"Rp {r['sisa_uang']:,.0f}".replace(",", ".")),
        ]
        for i, (k, v) in enumerate(ringkasan):
            baris = 5 + i
            tulis(baris, 1, k, fill=abu_muda, border_sel=border)
            tulis(baris, 2, v, border_sel=border)

        # ---- Tabel Muzakki ----
        n_muzakki = 13 + len(self.daftar_muzakki)
        tulis(n_muzakki, 1, "1. DAFTAR PEMBAYAR ZAKAT (MUZAKKI)", bold=True, size=12, fill=hijau_muda, warna="065F46", merge=(7,))
        judul_muzakki = ["Indeks", "Kode", "Nama", "Alamat", "Jiwa", "Jenis", "Tanggal"]
        n = n_muzakki + 1
        for k, judul in enumerate(judul_muzakki, start=1):
            tulis(n, k, judul, bold=True, fill=hijau, warna="FFFFFF", border_sel=border)
        for i, m in enumerate(self.daftar_muzakki, start=1):
            baris = n + i
            nominal = f"{m.jumlah_beras_kg} kg" if m.jenis_zakat == "beras" else f"Rp {m.jumlah_uang_rp:,.0f}".replace(",", ".")
            values = [i, m.id, m.nama, m.alamat, m.jumlah_anggota, nominal, m.tanggal_bayar]
            for k, v in enumerate(values, start=1):
                tulis(baris, k, v, border_sel=border)

        # ---- Tabel Mustahik ----
        n_mustahik = n_muzakki + len(self.daftar_muzakki) + 4
        tulis(n_mustahik, 1, "2. DAFTAR PENERIMA & PENYALURAN ZAKAT (MUSTAHIK)", bold=True, size=12, fill=hijau_muda, warna="065F46", merge=(8,))
        judul_mustahik = ["Indeks", "Kode", "Nama", "Alamat", "Kategori", "Verifikasi", "Status", "Beras (kg)", "Uang (Rp)", "Waktu"]
        n = n_mustahik + 1
        for k, judul in enumerate(judul_mustahik, start=1):
            tulis(n, k, judul, bold=True, fill=hijau, warna="FFFFFF", border_sel=border)
        for i, m in enumerate(self.daftar_mustahik, start=1):
            baris = n + i
            values = [i, m.id, m.nama, m.alamat, m.kategori, "Ya" if m.terverifikasi else "Belum",
                      m.status_penyaluran,
                      f"{m.diterima_beras_kg:g} kg" if m.diterima_beras_kg > 0 else "-",
                      f"Rp {m.diterima_uang_rp:,.0f}".replace(",", ".") if m.diterima_uang_rp > 0 else "-",
                      m.waktu_penyaluran or "-"]
            for k, v in enumerate(values, start=1):
                tulis(baris, k, v, border_sel=border)

        # ---- Lebar kolom & area cetak ----
        for k, lebar in [(1, 8), (2, 12), (3, 26), (4, 34), (5, 9), (6, 12), (7, 12), (8, 12), (9, 12), (10, 16)]:
            ws.column_dimensions[chr(64 + k)].width = lebar
        ws.print_area = f"A1:{chr(64 + len(judul_mustahik))}{n + len(self.daftar_mustahik)}"
        ws.page_setup.orientation = "landscape"
        ws.page_setup.fitToWidth = 1

        buf = io.BytesIO()
        wb.save(buf)
        return buf.getvalue()
