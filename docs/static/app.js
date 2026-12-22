/* =============================================================================
 * SiZakat Fitrah — versi web STATIC (GitHub Pages).
 * =============================================================================
 * Duplikat logika struktur_data.py dalam JavaScript agar aplikasi berjalan
 * tanpa server Python. Data disimpan di localStorage browser (bukan file JSON).
 *
 * PETA STRUKTUR DATA (sama dengan Python):
 *   STRUCT : kelas Muzakki, Mustahik, ItemAntrean, CatatanQueue (sel-sel data)
 *   ARRAY  : daftar_muzakki, daftar_mustahik, riwayat_queue (list)
 *   QUEUE  : class QueueAntrean -> antrean (FIFO: masuk di belakang)
 *      -> proses ENQUEUE (tambah ke belakang) & DEQUEUE (layani dari depan)
 * ============================================================================= */

const DAFTAR_ASNAF = ["Fakir","Miskin","Amil","Muallaf","Riqab","Gharim","Fisabilillah","Ibnu Sabil"];
const KUNCI_STORAGE = "sizakat_data_v1";

/* ---------- DATA: STRUCT (RECORD) pembayar & penerima zakat ---------- */
class Muzakki {
  constructor(id, nama, alamat, jumlahAnggota, jenisZakat, berasKg, uangRp, tanggalBayar, catatan = "") {
    this.id = id; this.nama = nama; this.alamat = alamat;
    this.jumlah_anggota = jumlahAnggota; this.jenis_zakat = jenisZakat;
    this.jumlah_beras_kg = berasKg; this.jumlah_uang_rp = uangRp;
    this.tanggal_bayar = tanggalBayar; this.catatan = catatan;
  }
}
class Mustahik {
  constructor(id, nama, alamat, kategori, terverifikasi, statusPenyaluran, beras = 0, uang = 0, waktu = "") {
    this.id = id; this.nama = nama; this.alamat = alamat; this.kategori = kategori;
    this.terverifikasi = terverifikasi; this.status_penyaluran = statusPenyaluran;
    this.diterima_beras_kg = beras; this.diterima_uang_rp = uang; this.waktu_penyaluran = waktu;
  }
}
class ItemAntrean {
  constructor(nomor, mustahikId, jenisJatah, berasKg, uangRp, waktuMasuk) {
    this.nomor_antrean = nomor; this.mustahik_id = mustahikId;
    this.jenis_jatah = jenisJatah; this.jatah_beras_kg = berasKg;
    this.jatah_uang_rp = uangRp; this.waktu_masuk = waktuMasuk;
  }
}
class CatatanQueue {
  constructor(operasi, keterangan, waktu) { this.operasi = operasi; this.keterangan = keterangan; this.waktu = waktu; }
}

/* ---------- QUEUE (FIFO): antrean penyaluran, depan dilayani lebih dulu ---------- */
class QueueAntrean {
  constructor() { this.items = []; }
  is_empty() { return this.items.length === 0; }
  size() { return this.items.length; }
  front_index() { return this.items.length ? 0 : -1; }
  rear_index() { return this.items.length - 1; }
  enqueue(item) { this.items.push(item); }               // OPERASI ENQUEUE (INSERT) -> masuk di REAR
  dequeue() { return this.is_empty() ? null : this.items.shift(); } // OPERASI DEQUEUE (DELETE) -> keluar dari FRONT
  peek() { return this.is_empty() ? null : this.items[0]; }         // melihat terdepan tanpa mengeluarkan
  ada_di_antrean(id) { return this.items.some(i => i.mustahik_id === id); }
  hapus(id) {
    const idx = this.items.findIndex(i => i.mustahik_id === id);
    return idx >= 0 ? this.items.splice(idx, 1)[0] : null;
  }
}

/* ---------- PENGELOLA DATA (ARRAY daftar + QUEUE antrean + localStorage) ---------- */
const sistem = {
  nama_masjid: "Masjid Al-Falah Muhammadiyah",
  standar_beras_kg: 2.5,
  standar_uang_rp: 45000,
  daftar_muzakki: [],        // ARRAY data pembayar zakat
  daftar_mustahik: [],       // ARRAY data penerima zakat
  antrean: new QueueAntrean(), // QUEUE antrean penyaluran (FIFO)
  nomor_antrean_berikutnya: 1,
  riwayat_queue: [],         // ARRAY log operasi queue

  muat() {
    try {
      const raw = localStorage.getItem(KUNCI_STORAGE);
      if (raw) {
        const d = JSON.parse(raw);
        Object.assign(this, {
          nama_masjid: d.nama_masjid, standar_beras_kg: d.standar_beras_kg,
          standar_uang_rp: d.standar_uang_rp, nomor_antrean_berikutnya: d.nomor_antrean_berikutnya,
        });
        this.daftar_muzakki = d.daftar_muzakki;
        this.daftar_mustahik = d.daftar_mustahik;
        this.antrean = new QueueAntrean();
        for (const x of d.antrean) this.antrean.enqueue(x);
        this.riwayat_queue = d.riwayat_queue;
        return;
      }
    } catch (e) { /* data korup -> reset */ }
    this.reset_data_contoh();
  },
  simpan() {
    // Simpan seluruh data (STRUCT -> dict) ke localStorage sebagai JSON
    localStorage.setItem(KUNCI_STORAGE, JSON.stringify({
      nama_masjid: this.nama_masjid, standar_beras_kg: this.standar_beras_kg,
      standar_uang_rp: this.standar_uang_rp, nomor_antrean_berikutnya: this.nomor_antrean_berikutnya,
      daftar_muzakki: this.daftar_muzakki, daftar_mustahik: this.daftar_mustahik,
      antrean: this.antrean.items, riwayat_queue: this.riwayat_queue,
    }));
  },
  _jam() { return new Date().toTimeString().slice(0, 5); },
  _tanggal() { return new Date().toISOString().slice(0, 10); },
  _waktu_lengkap() { return this._tanggal() + " " + this._jam(); },
  _kode(awalan, daftar) {
    // Membuat kode baru (MZK-004, MST-008) dari ARRAY data yang ada
    let maks = 0;
    for (const x of daftar) {
      const bag = x.id.split("-");
      if (bag.length === 2 && /^\d+$/.test(bag[1])) maks = Math.max(maks, parseInt(bag[1], 10));
    }
    return `${awalan}-${String(maks + 1).padStart(3, "0")}`;
  },

  reset_data_contoh() {
    // Mengisi data contoh awal (dipakai saat tombol Reset / data kosong)
    this.nama_masjid = "Masjid Al-Falah Muhammadiyah";
    this.standar_beras_kg = 2.5; this.standar_uang_rp = 45000;
    const M = (id,n,a,j,jz,b,u,t,c="") => new Muzakki(id,n,a,j,jz,b,u,t,c);
    this.daftar_muzakki = [
      M("MZK-001","H. Ahmad Sudirman","Jl. Melati No. 12, RT 02/RW 04",4,"beras",10,0,"2026-03-15","Pembayaran sekeluarga"),
      M("MZK-002","Budi Santoso","Jl. Kenanga No. 05, RT 01/RW 04",3,"uang",0,135000,"2026-03-16","Tunai di posko masjid"),
      M("MZK-003","Siti Aminah","Gang Cempaka II No. 08, RT 03/RW 04",5,"beras",12.5,0,"2026-03-16","Beras kualitas premium"),
      M("MZK-004","Rahmat Hidayat","Perum Surya Asri Blok B4",2,"uang",0,90000,"2026-03-17"),
      M("MZK-005","Dewi Kartika Sari","Jl. Ahmad Dahlan No. 21, RT 02/RW 05",4,"beras",10,0,"2026-03-17"),
      M("MZK-006","Fajar Nugroho","Jl. Kamboja No. 14, RT 04/RW 04",3,"uang",0,135000,"2026-03-18"),
    ];
    const S = (id,n,a,k,v,st,b=0,u=0,w="") => new Mustahik(id,n,a,k,v,st,b,u,w);
    this.daftar_mustahik = [
      S("MST-001","Mbah Karto Pawiro","Gang Mawar RT 01/RW 04","Fakir",true,"Sudah Menerima",5,0,"2026-03-17 09:15"),
      S("MST-002","Ibu Tukinem","Gang Mawar RT 02/RW 04","Miskin",true,"Sudah Menerima",2.5,45000,"2026-03-17 09:28"),
      S("MST-003","Pak Slamet Riyadi","Jl. Flamboyan Ujung RT 03/RW 04","Miskin",true,"Dalam Antrean"),
      S("MST-004","Ibu Maryam","Kampung Baru RT 04/RW 04","Fakir",true,"Dalam Antrean"),
      S("MST-005","Ustadz Ridwan (Amil)","Kompleks Masjid Al-Falah","Amil",true,"Dalam Antrean"),
      S("MST-006","Hendro Wijaya","Jl. Veteran No. 19, RT 02/RW 05","Gharim",true,"Belum Menerima"),
      S("MST-007","Saudara Yusuf (Muallaf)","Kontrakan Pak Jaya No. 3","Muallaf",false,"Belum Menerima"),
    ];
    this.antrean = new QueueAntrean();
    this.antrean.enqueue(new ItemAntrean(3,"MST-003","beras",5,0,"09:35"));
    this.antrean.enqueue(new ItemAntrean(4,"MST-004","uang",0,90000,"09:41"));
    this.antrean.enqueue(new ItemAntrean(5,"MST-005","beras",2.5,0,"09:47"));
    this.nomor_antrean_berikutnya = 6;
    this.riwayat_queue = [
      new CatatanQueue("TAMBAH","Antrean #5 (Ustadz Ridwan) masuk ke antrean","09:47"),
      new CatatanQueue("TAMBAH","Antrean #4 (Ibu Maryam) masuk ke antrean","09:41"),
      new CatatanQueue("TAMBAH","Antrean #3 (Pak Slamet Riyadi) masuk ke antrean","09:35"),
      new CatatanQueue("SALUR","Antrean #2 (Ibu Tukinem) dilayani - 2.5 kg beras & Rp 45.000","09:28"),
      new CatatanQueue("SALUR","Antrean #1 (Mbah Karto Pawiro) dilayani - 5 kg beras","09:15"),
    ];
    this.simpan();
  },

  hitung_ringkasan() {
    const totalJiwa = this.daftar_muzakki.reduce((s, m) => s + m.jumlah_anggota, 0);
    const berasMasuk = this.daftar_muzakki.reduce((s, m) => s + m.jumlah_beras_kg, 0);
    const uangMasuk = this.daftar_muzakki.reduce((s, m) => s + m.jumlah_uang_rp, 0);
    const sudah = this.daftar_mustahik.filter(m => m.status_penyaluran === "Sudah Menerima");
    const berasKeluar = sudah.reduce((s, m) => s + m.diterima_beras_kg, 0);
    const uangKeluar = sudah.reduce((s, m) => s + m.diterima_uang_rp, 0);
    return {
      total_muzakki: this.daftar_muzakki.length, total_jiwa: totalJiwa,
      beras_masuk: berasMasuk, uang_masuk: uangMasuk,
      beras_keluar: berasKeluar, uang_keluar: uangKeluar,
      sisa_beras: Math.max(0, berasMasuk - berasKeluar),
      sisa_uang: Math.max(0, uangMasuk - uangKeluar),
      total_mustahik: this.daftar_mustahik.length,
      mustahik_terverifikasi: this.daftar_mustahik.filter(m => m.terverifikasi).length,
      mustahik_sudah_terima: sudah.length,
      jumlah_antrean: this.antrean.size(),
    };
  },

  tambah_muzakki({ nama, alamat, jumlah_anggota, jenis_zakat, nominal_manual, catatan }) {
    nama = (nama || "").trim(); alamat = (alamat || "").trim();
    if (!nama || !alamat) return { ok: false, pesan: "Nama dan alamat pembayar zakat wajib diisi." };
    const jiwa = Math.max(1, parseInt(jumlah_anggota, 10) || 1);
    const jenis = jenis_zakat === "uang" ? "uang" : "beras";
    const nominal = parseFloat(nominal_manual) || 0;
    let beras = 0, uang = 0;
    if (jenis === "beras") beras = nominal > 0 ? nominal : Math.round(jiwa * this.standar_beras_kg * 100) / 100;
    else uang = nominal > 0 ? Math.round(nominal) : jiwa * this.standar_uang_rp;
    let peringatan = "";
    const kembar = this.daftar_muzakki.find(m => m.nama.toLowerCase() === nama.toLowerCase());
    if (kembar) peringatan = ` (Catatan: ditemukan nama serupa pada ${kembar.id})`;
    const id = this._kode("MZK", this.daftar_muzakki);
    this.daftar_muzakki.push(new Muzakki(id, nama, alamat, jiwa, jenis, beras, uang, this._tanggal(), (catatan || "").trim()));
    this.simpan();
    return { ok: true, pesan: `Muzakki ${nama} (${id}) berhasil disimpan.${peringatan}` };
  },
  hapus_muzakki(id) {
    this.daftar_muzakki = this.daftar_muzakki.filter(m => m.id !== id);
    this.simpan();
    return `Data Muzakki ${id} telah dihapus.`;
  },
  cari_muzakki(kata = "", jenis = "semua") {
    const q = kata.trim().toLowerCase();
    return this.daftar_muzakki
      .map((m, indeks) => [indeks, m])
      .filter(([, m]) => (jenis === "semua" || m.jenis_zakat === jenis) &&
        (!q || [m.nama, m.alamat, m.id].some(x => x.toLowerCase().includes(q))));
  },

  tambah_mustahik({ nama, alamat, kategori, terverifikasi }) {
    nama = (nama || "").trim(); alamat = (alamat || "").trim();
    if (!nama || !alamat) return { ok: false, pesan: "Nama dan alamat penerima zakat wajib diisi." };
    const id = this._kode("MST", this.daftar_mustahik);
    this.daftar_mustahik.push(new Mustahik(id, nama, alamat,
      DAFTAR_ASNAF.includes(kategori) ? kategori : "Fakir", !!terverifikasi, "Belum Menerima"));
    this.simpan();
    return { ok: true, pesan: `Mustahik ${nama} (${id}) berhasil disimpan.` };
  },
  ubah_verifikasi_mustahik(id) {
    const m = this.daftar_mustahik.find(x => x.id === id);
    if (!m) return "Mustahik tidak ditemukan.";
    if (m.status_penyaluran !== "Belum Menerima") return "Status verifikasi tidak bisa diubah saat sudah di antrean/menerima.";
    m.terverifikasi = !m.terverifikasi;
    this.simpan();
    return `Verifikasi ${m.nama} diubah menjadi: ${m.terverifikasi ? "Terverifikasi" : "Belum Verifikasi"}.`;
  },
  hapus_mustahik(id) {
    this.daftar_mustahik = this.daftar_mustahik.filter(m => m.id !== id);
    this.antrean.hapus(id);
    this.simpan();
    return `Data Mustahik ${id} telah dihapus.`;
  },
  cari_mustahik_by_id(id) { return this.daftar_mustahik.find(m => m.id === id) || null; },
  cari_mustahik(kata = "", status = "semua") {
    const q = kata.trim().toLowerCase();
    return this.daftar_mustahik
      .map((m, indeks) => [indeks, m])
      .filter(([, m]) => (status === "semua" || m.status_penyaluran === status) &&
        (!q || [m.nama, m.alamat, m.id].some(x => x.toLowerCase().includes(q))));
  },

  enqueue_mustahik(mustahikId, jenisJatah, berasKg, uangRp) {
    // === OPERASI ENQUEUE (INSERT): tambah mustahik ke BELAKANG antrean ===
    const target = this.cari_mustahik_by_id(mustahikId);
    if (!target) return { ok: false, pesan: "Mustahik tidak ditemukan." };
    if (!target.terverifikasi) return { ok: false, pesan: "Ditolak: Mustahik belum diverifikasi panitia." };
    if (target.status_penyaluran !== "Belum Menerima" || this.antrean.ada_di_antrean(mustahikId))
      return { ok: false, pesan: "Ditolak: Mustahik sudah di antrean atau sudah menerima." };
    const jenis = jenisJatah === "uang" ? "uang" : "beras";
    const nomor = this.nomor_antrean_berikutnya++;
    const jam = this._jam();
    this.antrean.enqueue(new ItemAntrean(nomor, mustahikId, jenis,       // <<< ke belakang (REAR)
      jenis === "beras" ? parseFloat(berasKg) || 0 : 0,
      jenis === "uang" ? parseInt(uangRp, 10) || 0 : 0, jam));
    target.status_penyaluran = "Dalam Antrean";
    this.riwayat_queue.unshift(new CatatanQueue("TAMBAH", `Antrean #${nomor} (${target.nama}) masuk ke antrean`, jam));
    this.simpan();
    return { ok: true, pesan: `${target.nama} berhasil masuk antrean #${nomor}.` };
  },
  dequeue_dan_salurkan(berasKg, uangRp) {
    // === OPERASI DEQUEUE (DELETE): ambil mustahik paling DEPAN =====
    const front = this.antrean.dequeue();                 // <<< dari depan (FRONT)
    if (!front) return { ok: false, pesan: "Antrean kosong, tidak ada warga untuk disalurkan." };
    const target = this.cari_mustahik_by_id(front.mustahik_id);
    const jam = this._jam();
    if (target) {
      target.status_penyaluran = "Sudah Menerima";
      target.diterima_beras_kg = Math.max(0, parseFloat(berasKg) || 0);
      target.diterima_uang_rp = Math.max(0, parseInt(uangRp, 10) || 0);
      target.waktu_penyaluran = this._waktu_lengkap();
    }
    const rincian = [];
    if (berasKg > 0) rincian.push(`${berasKg} kg beras`);
    if (uangRp > 0) rincian.push("Rp " + Number(uangRp).toLocaleString("id-ID"));
    const nama = target ? target.nama : front.mustahik_id;
    this.riwayat_queue.unshift(new CatatanQueue("SALUR",
      `Antrean #${front.nomor_antrean} (${nama}) dilayani - ${rincian.join(" & ") || "0"}`, jam));
    this.simpan();
    return { ok: true, pesan: `Penyaluran untuk ${nama} (${rincian.join(" & ") || "0"}) selesai dicatat.` };
  },
  peek_antrean() {
    const front = this.antrean.peek();
    let pesan;
    if (!front) pesan = "Antrean saat ini kosong, tidak ada warga yang menunggu.";
    else {
      const m = this.cari_mustahik_by_id(front.mustahik_id);
      pesan = `Antrean terdepan: #${front.nomor_antrean} - ${m ? m.nama : front.mustahik_id} (${m ? m.kategori : "-"})`;
    }
    this.riwayat_queue.unshift(new CatatanQueue("LIHAT", pesan, this._jam()));
    this.simpan();
    return pesan;
  },
  batalkan_antrean(mustahikId) {
    const item = this.antrean.hapus(mustahikId);
    const target = this.cari_mustahik_by_id(mustahikId);
    if (target && target.status_penyaluran === "Dalam Antrean") target.status_penyaluran = "Belum Menerima";
    const nama = target ? target.nama : mustahikId;
    const nomor = item ? item.nomor_antrean : "-";
    this.riwayat_queue.unshift(new CatatanQueue("BATAL", `Antrean #${nomor} (${nama}) dikeluarkan dari antrean`, this._jam()));
    this.simpan();
    return `${nama} dikeluarkan dari antrean.`;
  },
  bersihkan_data() {
    this.daftar_muzakki = [];
    this.daftar_mustahik = [];
    this.antrean = new QueueAntrean();
    this.nomor_antrean_berikutnya = 1;
    this.riwayat_queue = [];
    this.simpan();
    return "Seluruh data dikosongkan: muzakki, mustahik, antrean, dan riwayat.";
  },
  atur_standar(nama, beras, uang) {
    if (nama && nama.trim()) this.nama_masjid = nama.trim();
    this.standar_beras_kg = Math.max(0.5, parseFloat(beras) || 2.5);
    this.standar_uang_rp = Math.max(1000, parseInt(uang, 10) || 45000);
    this.simpan();
    return "Pengaturan standar zakat berhasil diperbarui.";
  },
};

/* ---------- HELPERS ---------- */
const e = (t) => String(t ?? "").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");
const rp = (n) => "Rp " + Number(n || 0).toLocaleString("id-ID");
const kg = (n) => {
  n = Number(n || 0);
  return Number.isInteger(n) ? `${n} kg` : `${parseFloat(n.toFixed(2))} kg`;
};
function showPesan(teks) {
  const el = document.getElementById("flash");
  if (!el || !teks) return;
  el.textContent = teks; el.style.display = "block";
}
function tampilkanPesanDariURL() {
  const p = new URLSearchParams(location.search).get("pesan");
  if (p) showPesan(p);
}
function bindForms() {
  // Semua form memakai data-aksi -> diproses oleh JS, lalu pesan ditampilkan di halaman tujuan
  document.querySelectorAll("form[data-aksi]").forEach(form => {
    form.addEventListener("submit", (ev) => {
      ev.preventDefault();
      const fd = new FormData(form);
      const get = (k) => fd.get(k) ?? "";
      let hasil = { ok: true, pesan: "" };
      switch (form.dataset.aksi) {
        case "muzakki-tambah":
          hasil = sistem.tambah_muzakki({
            nama: get("nama"), alamat: get("alamat"), jumlah_anggota: get("jumlah_anggota"),
            jenis_zakat: get("jenis_zakat"), nominal_manual: get("nominal_manual"), catatan: get("catatan"),
          }); break;
        case "muzakki-hapus": hasil = { ok: true, pesan: sistem.hapus_muzakki(get("id")) }; break;
        case "mustahik-tambah":
          hasil = sistem.tambah_mustahik({
            nama: get("nama"), alamat: get("alamat"), kategori: get("kategori"),
            terverifikasi: fd.get("terverifikasi") === "1",
          }); break;
        case "mustahik-verifikasi": hasil = { ok: true, pesan: sistem.ubah_verifikasi_mustahik(get("id")) }; break;
        case "mustahik-hapus": hasil = { ok: true, pesan: sistem.hapus_mustahik(get("id")) }; break;
        case "antrean-enqueue":
          hasil = sistem.enqueue_mustahik(get("mustahik_id"), get("jenis_jatah"),
            parseFloat(get("jatah_beras_kg")) || 0, parseInt(get("jatah_uang_rp"), 10) || 0);
          break;
        case "antrean-dequeue":
          hasil = sistem.dequeue_dan_salurkan(parseFloat(get("beras_kg")) || 0, parseInt(get("uang_rp"), 10) || 0);
          break;
        case "antrean-peek": hasil = { ok: true, pesan: sistem.peek_antrean() }; break;
        case "antrean-batal": hasil = { ok: true, pesan: sistem.batalkan_antrean(get("mustahik_id")) }; break;
        case "pengaturan":
          hasil = { ok: true, pesan: sistem.atur_standar(get("nama_masjid"), get("standar_beras_kg"), get("standar_uang_rp")) }; break;
        case "bersihkan":
          if (!confirm("Yakin kosongkan semua data? Tindakan ini tidak bisa dibatalkan.")) ev.preventDefault();
          else hasil = { ok: true, pesan: sistem.bersihkan_data() }; break;
        case "reset":
          if (!confirm("Yakin kembalikan seluruh data ke data default? Data yang ada sekarang akan hilang.")) ev.preventDefault();
          else { sistem.reset_data_contoh(); hasil = { ok: true, pesan: "Data dikembalikan ke data contoh awal." }; } break;
      }
      renderHalaman();
      showPesan(hasil.pesan);
      if (form.dataset.reload !== "no") window.scrollTo({ top: 0 });
      return false;
    });
  });
}
function updateNavCounts() {
  const r = sistem.hitung_ringkasan();
  document.querySelectorAll(".nav-count").forEach(el => {
    el.textContent = r[el.dataset.count];
  });
  document.querySelectorAll(".nav-link").forEach(a => {
    const hal = document.body.dataset.page;
    a.classList.toggle("active", a.dataset.page === hal);
  });
  const brandSub = document.querySelector(".sidebar-brand span");
  if (brandSub) brandSub.textContent = sistem.nama_masjid;
}

/* ---------- RENDER PER HALAMAN ---------- */
function renderRingkasan() {
  const r = sistem.hitung_ringkasan();
  const set = (id, v) => { const el = document.getElementById(id); if (el) el.textContent = v; };
  set("kpi-muzakki", `${r.total_muzakki} KK`);
  set("kpi-jiwa", `${r.total_jiwa} jiwa tercatat`);
  set("kpi-beras", kg(r.beras_masuk));
  set("kpi-beras-sub", `Disalurkan ${kg(r.beras_keluar)} · Sisa ${kg(r.sisa_beras)}`);
  set("kpi-uang", rp(r.uang_masuk));
  set("kpi-uang-sub", `Disalurkan ${rp(r.uang_keluar)} · Sisa ${rp(r.sisa_uang)}`);
  set("kpi-realisasi", `${r.mustahik_sudah_terima} / ${r.total_mustahik}`);
  set("kpi-realisasi-sub", `${r.mustahik_terverifikasi} terverifikasi · ${r.jumlah_antrean} dalam antrean`);
  set("std-beras", kg(sistem.standar_beras_kg));
  set("std-uang", rp(sistem.standar_uang_rp));
  set("masjid-sub", `${sistem.nama_masjid} · Standar Zakat: `);

  // blok antrean berikutnya
  const blok = document.getElementById("blok-antrean");
  const front = sistem.antrean.peek();
  if (front) {
    const m = sistem.cari_mustahik_by_id(front.mustahik_id);
    const jatah = front.jenis_jatah === "beras" ? kg(front.jatah_beras_kg) : rp(front.jatah_uang_rp);
    blok.innerHTML = `
      <div style="padding:16px; background:var(--bg); border:1px solid var(--border); border-radius:10px; display:flex; justify-content:space-between; align-items:center; gap:16px; flex-wrap:wrap;">
        <div>
          <div class="mono" style="font-size:12px; color:var(--accent); font-weight:600;">Menunggu dilayani · Antrean #${front.nomor_antrean} · Masuk ${e(front.waktu_masuk)}</div>
          <div style="font-size:18px; font-weight:700; margin-top:4px;">${e(m ? m.nama : front.mustahik_id)}</div>
          <div class="subtext">${e(m ? m.kategori : "-")} · ${e(m ? m.alamat : "")}</div>
        </div>
        <div style="text-align:right;">
          <div class="kpi-label">Jatah Penyaluran</div>
          <div class="num" style="font-size:16px; font-weight:600; margin-top:2px;">${e(jatah)}</div>
        </div>
      </div>`;
  } else {
    blok.innerHTML = '<div class="empty-box">Antrean penyaluran saat ini kosong. Tambahkan mustahik terverifikasi pada menu Antrean Penyaluran.</div>';
  }

  // progres asnaf
  let baris = "";
  for (const kat of DAFTAR_ASNAF) {
    const anggota = sistem.daftar_mustahik.filter(m => m.kategori === kat);
    if (!anggota.length) continue;
    const selesai = anggota.filter(m => m.status_penyaluran === "Sudah Menerima").length;
    const persen = Math.round(selesai / anggota.length * 100);
    baris += `
      <div class="progress-row">
        <div class="progress-top"><span>${e(kat)}</span>
        <span class="num" style="font-size:12px; color:var(--text-soft);">${selesai} / ${anggota.length} tersalurkan (${persen}%)</span></div>
        <div class="progress-bar"><div class="progress-fill" style="width:${persen}%;"></div></div>
      </div>`;
  }
  document.getElementById("baris-asnaf").innerHTML = baris || '<p class="subtext">Belum ada data mustahik.</p>';

}

function renderMuzakki() {
  const q = new URLSearchParams(location.search);
  const cari = q.get("cari") || "", jenis = q.get("jenis") || "semua";
  document.querySelector('input[name="cari"]').value = cari;
  document.querySelector('select[name="jenis"]').value = jenis;
  const hasil = sistem.cari_muzakki(cari, jenis);
  let totJiwa = 0, totBeras = 0, totUang = 0;
  const baris = hasil.map(([idx, m]) => {
    totJiwa += m.jumlah_anggota; totBeras += m.jumlah_beras_kg; totUang += m.jumlah_uang_rp;
    const nominal = m.jenis_zakat === "beras" ? kg(m.jumlah_beras_kg) : rp(m.jumlah_uang_rp);
    const catatan = m.catatan ? ` · ${e(m.catatan)}` : "";
    return `<tr>
      <td class="mono" style="color:var(--text-soft);">[${idx}]</td>
      <td class="mono">${e(m.id)}</td>
      <td><strong>${e(m.nama)}</strong><div class="subtext">${e(m.alamat)}${catatan}</div></td>
      <td class="text-right num">${m.jumlah_anggota}</td>
      <td style="text-transform:capitalize;">${e(m.jenis_zakat)}</td>
      <td class="text-right num"><strong>${e(nominal)}</strong></td>
      <td class="mono" style="color:var(--text-soft);">${e(m.tanggal_bayar)}</td>
      <td class="text-right"><form data-aksi="muzakki-hapus" style="display:inline;">
        <input type="hidden" name="id" value="${e(m.id)}" />
        <button type="submit" class="btn btn-danger btn-sm">Hapus</button></form></td>
    </tr>`;
  }).join("");
  document.querySelector("#tabel-muzakki tbody").innerHTML = baris ||
    '<tr><td colspan="8" style="text-align:center; padding:28px; color:var(--text-soft);">Tidak ada data muzakki yang sesuai pencarian.</td></tr>';
  const set2 = (id, v) => { const el = document.getElementById(id); if (el) el.textContent = v; };
  set2("mzk-total-kata", `${sistem.daftar_muzakki.length} muzakki`);
  set2("mzk-std-beras", kg(sistem.standar_beras_kg));
  set2("mzk-std-uang", rp(sistem.standar_uang_rp));
  set2("foot-jumlah", hasil.length);
  set2("foot-jiwa", `${totJiwa} jiwa`);
  set2("foot-total", `${kg(totBeras)} · ${rp(totUang)}`);
  document.querySelector('option[value="semua"]').selected = jenis === "semua";
  document.querySelector('option[value="beras"]').selected = jenis === "beras";
  document.querySelector('option[value="uang"]').selected = jenis === "uang";
}

function renderMustahik() {
  const q = new URLSearchParams(location.search);
  const cari = q.get("cari") || "", status = q.get("status") || "semua";
  document.querySelector('input[name="cari"]').value = cari;
  const sel = document.querySelector('select[name="status"]');
  if (sel) sel.value = status;
  const hasil = sistem.cari_mustahik(cari, status);
  const baris = hasil.map(([idx, m]) => {
    const verif = m.terverifikasi ? '<span class="status-ok">Terverifikasi</span>' : '<span class="status-wait">Belum Verifikasi</span>';
    const st = m.status_penyaluran === "Sudah Menerima" ? '<span class="status-ok">Sudah Menerima</span>'
      : m.status_penyaluran === "Dalam Antrean" ? '<span class="status-wait">Dalam Antrean</span>'
      : '<span class="status-idle">Belum Menerima</span>';
    const diterima = [];
    if (m.diterima_beras_kg > 0) diterima.push(kg(m.diterima_beras_kg));
    if (m.diterima_uang_rp > 0) diterima.push(rp(m.diterima_uang_rp));
    const tombolAntre = (m.terverifikasi && m.status_penyaluran === "Belum Menerima") ? `
      <form data-aksi="antrean-enqueue" style="display:inline;">
        <input type="hidden" name="mustahik_id" value="${e(m.id)}" />
        <input type="hidden" name="jenis_jatah" value="beras" />
        <input type="hidden" name="jatah_beras_kg" value="${sistem.standar_beras_kg}" />
        <input type="hidden" name="jatah_uang_rp" value="0" />
        <button type="submit" class="btn btn-soft btn-sm">Antrekan</button></form>` : "";
    const tombolVerif = m.status_penyaluran === "Belum Menerima" ? `
      <form data-aksi="mustahik-verifikasi" style="display:inline;">
        <input type="hidden" name="id" value="${e(m.id)}" />
        <button type="submit" class="btn btn-sm">Ubah Verifikasi</button></form>` : "";
    return `<tr>
      <td class="mono" style="color:var(--text-soft);">[${idx}]</td>
      <td class="mono">${e(m.id)}</td>
      <td><strong>${e(m.nama)}</strong><div class="subtext">${e(m.alamat)}</div></td>
      <td>${e(m.kategori)}</td><td>${verif}</td><td>${st}</td>
      <td class="text-right num">${e(diterima.length ? diterima.join(" · ") : "—")}</td>
      <td class="text-right"><div class="actions-inline">${tombolAntre}${tombolVerif}
        <form data-aksi="mustahik-hapus" style="display:inline;">
          <input type="hidden" name="id" value="${e(m.id)}" />
          <button type="submit" class="btn btn-danger btn-sm">Hapus</button></form>
      </div></td></tr>`;
  }).join("");
  document.querySelector("#tabel-mustahik tbody").innerHTML = baris ||
    '<tr><td colspan="8" style="text-align:center; padding:28px; color:var(--text-soft);">Tidak ada data mustahik yang sesuai filter.</td></tr>';
  document.getElementById("mst-total-kata").textContent = `${sistem.daftar_mustahik.length} warga`;
  const opsi = document.getElementById("mst-kat");
  if (opsi) opsi.innerHTML = DAFTAR_ASNAF.map(k => `<option value="${e(k)}">${e(k)}</option>`).join("");
}

function renderAntrean() {
  const r = sistem.hitung_ringkasan();
  const set = (id, v) => { const el = document.getElementById(id); if (el) el.textContent = v; };
  set("q-sisa-beras", kg(r.sisa_beras));
  set("q-sisa-uang", rp(r.sisa_uang));
  set("q-size", sistem.antrean.size());
  set("q-front", sistem.antrean.front_index());
  set("q-rear", sistem.antrean.rear_index());

  const jalur = document.getElementById("blok-jalur");
  if (sistem.antrean.size()) {
    const kartu = sistem.antrean.items.map((item, idx) => {
      const m = sistem.cari_mustahik_by_id(item.mustahik_id);
      const isFront = idx === 0, isRear = idx === sistem.antrean.items.length - 1;
      const posisi = isFront ? "Paling Depan" : (isRear ? `Urutan Ke-${idx + 1}` : `Urutan Ke-${idx + 1}`);
      const jatah = item.jenis_jatah === "beras" ? kg(item.jatah_beras_kg) : rp(item.jatah_uang_rp);
      const panah = idx < sistem.antrean.items.length - 1 ? '<div class="queue-arrow">&rarr;</div>' : "";
      return `
      <div class="queue-node ${isFront ? "front" : ""}">
        <div>
          <div style="display:flex; justify-content:space-between; align-items:center;">
            <span class="mono" style="font-size:12px; font-weight:600; color:${isFront ? "var(--accent)" : "var(--text-soft)"};">${posisi}</span>
            <form data-aksi="antrean-batal" style="display:inline;">
              <input type="hidden" name="mustahik_id" value="${e(item.mustahik_id)}" />
              <button type="submit" class="btn btn-sm" style="padding:2px 8px;">Batal</button>
            </form>
          </div>
          <div style="font-weight:700; margin-top:8px;">#${item.nomor_antrean} · ${e(m ? m.nama : item.mustahik_id)}</div>
          <div class="subtext">${e(m ? m.kategori : "-")} · Masuk ${e(item.waktu_masuk)}</div>
        </div>
        <div class="mono" style="font-size:12px; padding-top:8px; border-top:1px solid var(--border);">Jatah: ${e(jatah)}</div>
      </div>${panah}`;
    }).join("");
    jalur.innerHTML = `<div class="queue-lane">${kartu}</div>`;
  } else {
    jalur.innerHTML = '<div class="empty-box">Queue antrean kosong (front = -1, size = 0). Tambahkan mustahik lewat panel Enqueue di bawah.</div>';
  }

  // panel dequeue
  const front = sistem.antrean.peek();
  const panelDeq = document.getElementById("panel-dequeue");
  if (front) {
    const m = sistem.cari_mustahik_by_id(front.mustahik_id);
    panelDeq.innerHTML = `
      <div style="padding:14px; background:var(--bg); border:1px solid var(--border); border-radius:10px; margin-bottom:14px;">
        <div class="mono" style="font-size:12px; color:var(--accent); font-weight:600;">SEDANG DILAYANI · Antrean #${front.nomor_antrean}</div>
        <div style="font-size:16px; font-weight:700; margin-top:4px;">${e(m ? m.nama : front.mustahik_id)}</div>
        <div class="subtext">${e(m ? m.kategori : "-")} · ${e(m ? m.alamat : "")}</div>
      </div>
      <form data-aksi="antrean-dequeue" class="form-grid">
        <div class="field"><label>Salurkan Beras (kg)</label>
          <input name="beras_kg" type="number" step="0.5" min="0" value="${front.jatah_beras_kg}" /></div>
        <div class="field"><label>Salurkan Uang (Rp)</label>
          <input name="uang_rp" type="number" step="1000" min="0" value="${front.jatah_uang_rp}" /></div>
        <div class="form-full"><button type="submit" class="btn btn-primary" style="width:100%;">Selesaikan Penyaluran</button></div>
      </form>`;
  } else {
    panelDeq.innerHTML = '<div class="empty-box">Tidak ada warga di urutan terdepan untuk dilayani.</div>';
  }

  // panel enqueue
  const kandidat = sistem.daftar_mustahik.filter(m => m.terverifikasi && m.status_penyaluran === "Belum Menerima");
  const panelEnq = document.getElementById("panel-enqueue");
  if (kandidat.length) {
    panelEnq.innerHTML = `
      <form data-aksi="antrean-enqueue" class="form-grid">
        <div class="field form-full"><label>Pilih Mustahik Terverifikasi</label>
          <select name="mustahik_id">${kandidat.map(m => `<option value="${e(m.id)}">${e(m.id)} — ${e(m.nama)} (${e(m.kategori)})</option>`).join("")}</select></div>
        <div class="field"><label>Jenis Jatah</label>
          <select name="jenis_jatah"><option value="beras">Beras</option><option value="uang">Uang Tunai</option></select></div>
        <div class="field"><label>Jatah Beras (kg)</label>
          <input name="jatah_beras_kg" type="number" step="0.5" min="0" value="${sistem.standar_beras_kg}" /></div>
        <div class="field form-full"><label>Jatah Uang (Rp) — dipakai jika pilih Uang Tunai</label>
          <input name="jatah_uang_rp" type="number" step="5000" min="0" value="${sistem.standar_uang_rp}" /></div>
        <div class="form-full"><button type="submit" class="btn btn-soft" style="width:100%;">Masukkan ke Antrean</button></div>
      </form>`;
  } else {
    panelEnq.innerHTML = '<div class="empty-box">Semua mustahik terverifikasi sudah masuk antrean atau telah menerima zakat.</div>';
  }

  // riwayat
  document.getElementById("baris-log").innerHTML = sistem.riwayat_queue.map(x =>
    `<div class="kv-row"><span><strong class="mono" style="margin-right:10px;">${e(x.operasi)}</strong> ${e(x.keterangan)}</span><span class="mono" style="color:var(--text-soft);">${e(x.waktu)}</span></div>`
  ).join("") || '<p class="subtext">Belum ada aktivitas antrean.</p>';
}

function renderLaporan() {
  const r = sistem.hitung_ringkasan();
  const set = (id, v) => { const el = document.getElementById(id); if (el) el.textContent = v; };
  set("lp-masjid", sistem.nama_masjid);
  set("lp-tanggal", sistem._tanggal());
  
  set("lp-total-muzakki", `${r.total_muzakki} KK (${r.total_jiwa} jiwa)`);
  set("lp-beras", `${kg(r.beras_masuk)} / ${kg(r.beras_keluar)} / ${kg(r.sisa_beras)}`);
  set("lp-uang", `${rp(r.uang_masuk)} / ${rp(r.uang_keluar)}`);
  set("lp-uang-sisa", rp(r.sisa_uang));
  set("lp-selesai", `${r.mustahik_sudah_terima} / ${r.total_mustahik} selesai`);
  document.getElementById("lp-baris-muzakki").innerHTML = sistem.daftar_muzakki.map(m => {
    const nominal = m.jenis_zakat === "beras" ? kg(m.jumlah_beras_kg) : rp(m.jumlah_uang_rp);
    return `<tr><td class="mono">${e(m.id)}</td><td><strong>${e(m.nama)}</strong></td><td>${e(m.alamat)}</td><td class="text-right num">${m.jumlah_anggota}</td><td style="text-transform:capitalize;">${e(m.jenis_zakat)}</td><td class="text-right num">${e(nominal)}</td><td class="mono">${e(m.tanggal_bayar)}</td></tr>`;
  }).join("") || '<tr><td colspan="7" style="text-align:center; padding:20px; color:var(--text-soft);">Belum ada data.</td></tr>';
  document.getElementById("lp-baris-mustahik").innerHTML = sistem.daftar_mustahik.map(m => {
    return `<tr><td class="mono">${e(m.id)}</td><td><strong>${e(m.nama)}</strong></td><td>${e(m.kategori)}</td><td>${m.terverifikasi ? "Terverifikasi" : "Belum"}</td><td><strong>${e(m.status_penyaluran)}</strong></td><td class="text-right num">${m.diterima_beras_kg > 0 ? e(kg(m.diterima_beras_kg)) : "—"}</td><td class="text-right num">${m.diterima_uang_rp > 0 ? e(rp(m.diterima_uang_rp)) : "—"}</td><td class="mono">${e(m.waktu_penyaluran || "—")}</td></tr>`;
  }).join("") || '<tr><td colspan="8" style="text-align:center; padding:20px; color:var(--text-soft);">Belum ada data.</td></tr>';
}

function renderPengaturan() {
  document.getElementById("cfg-masjid").value = sistem.nama_masjid;
  document.getElementById("cfg-beras").value = sistem.standar_beras_kg;
  document.getElementById("cfg-uang").value = sistem.standar_uang_rp;
}

function renderHalaman() {
  updateNavCounts();
  switch (document.body.dataset.page) {
    case "ringkasan": renderRingkasan(); break;
    case "muzakki": renderMuzakki(); break;
    case "mustahik": renderMustahik(); break;
    case "antrean": renderAntrean(); break;
    case "laporan": renderLaporan(); break;
    case "pengaturan": renderPengaturan(); break;
  }
  bindForms();
}

sistem.muat();
document.addEventListener("DOMContentLoaded", () => {
  renderHalaman();
  tampilkanPesanDariURL();
});

/* ---------- EKSPOR EXCEL .xls (client-side, tanpa library) ---------- */
const GAYA_XLS = {
  border: "border:1pt solid #C7D2E0;",
  th: (warna = "#047857") =>
    `background:${warna}; color:#FFFFFF; font-weight:bold; font-family:Calibri; font-size:11pt; padding:5px 8px; ${GAYA_XLS.border}`,
  td: (bg = "", angka = false) =>
    `background:${bg}; color:#0F172A; font-family:Calibri; font-size:11pt; padding:4px 8px; ${GAYA_XLS.border}` + (angka ? " text-align:right;" : ""),
};
function sel(teks, gaya) { return `<td style="${gaya}">${Number.isFinite(teks) ? teks : String(teks ?? "")}</td>`; }
function barisJudul(teks, colspan) {
  return `<tr><td colspan="${colspan}" style="background:#047857; color:#FFFFFF; font-weight:bold; font-family:Calibri; font-size:14pt; padding:8px; ${GAYA_XLS.border}">${teks}</td></tr>`;
}
function barisBagian(teks, colspan) {
  return `<tr><td colspan="${colspan}" style="background:#D1FAE5; color:#065F46; font-weight:bold; font-family:Calibri; font-size:12pt; padding:6px; ${GAYA_XLS.border}">${teks}</td></tr>`;
}
function eksporExcel() {
  const r = sistem.hitung_ringkasan();
  const rp0 = (n) => `Rp ${Number(n || 0).toLocaleString("id-ID")}`;
  const tabel = ["<html xmlns:o=\"urn:schemas-microsoft-com:office:office\" xmlns:x=\"urn:schemas-microsoft-com:office:excel\" xmlns=\"http://www.w3.org/TR/REC-html40\">",
    "<head><meta charset=\"UTF-8\"></head><body><table>"];
  tabel.push(barisJudul(`LAPORAN ZAKAT FITRAH - ${sistem.nama_masjid}`, 10));
  tabel.push(`<tr><td colspan="10" style="font-family:Calibri; font-size:10pt; color:#475569; padding:4px; ${GAYA_XLS.border}">Tanggal Ekspor: ${sistem._tanggal()}</td></tr>`);
  // Ringkasan
  tabel.push(barisBagian("RINGKASAN", 10));
  const ring = [
    ["Total Muzakki", `${r.total_muzakki} KK (${r.total_jiwa} jiwa)`],
    ["Beras Terkumpul", `${kg(r.beras_masuk)}`], ["Uang Terkumpul", rp0(r.uang_masuk)],
    ["Beras Disalurkan", `${kg(r.beras_keluar)}`], ["Uang Disalurkan", rp0(r.uang_keluar)],
    ["Sisa Beras", `${kg(r.sisa_beras)}`], ["Sisa Uang", rp0(r.sisa_uang)],
  ];
  ring.forEach(([k, v]) => tabel.push(`<tr>${sel(k, GAYA_XLS.td("#F1F5F9"))}${sel(v, GAYA_XLS.td("#FFFFFF"))}</tr>`));
  // Muzakki
  tabel.push(barisBagian("1. DAFTAR PEMBAYAR ZAKAT (MUZAKKI)", 10));
  const mhead = ["Indeks","Kode","Nama","Alamat","Jiwa","Jenis","Tanggal"];
  tabel.push(`<tr>${mhead.map(h => sel(h, GAYA_XLS.th())).join("")}</tr>`);
  sistem.daftar_muzakki.forEach((m, i) => {
    const nominal = m.jenis_zakat === "beras" ? `${kg(m.jumlah_beras_kg)}` : rp0(m.jumlah_uang_rp);
    const isi = [i, m.id, m.nama, m.alamat, m.jumlah_anggota, m.jenis_zakat, m.tanggal_bayar];
    tabel.push(`<tr>${isi.map(v => sel(v, GAYA_XLS.td(""))).join("")}</tr>`);
  });
  // Mustahik
  tabel.push(barisBagian("2. DAFTAR PENERIMA & PENYALURAN ZAKAT (MUSTAHIK)", 10));
  const thead = ["Indeks","Kode","Nama","Alamat","Kategori","Verifikasi","Status","Beras (kg)","Uang (Rp)","Waktu"];
  tabel.push(`<tr>${thead.map(h => sel(h, GAYA_XLS.th())).join("")}</tr>`);
  sistem.daftar_mustahik.forEach((m, i) => {
    const isi = [i, m.id, m.nama, m.alamat, m.kategori, m.terverifikasi ? "Ya" : "Belum", m.status_penyaluran,
      m.diterima_beras_kg > 0 ? `${kg(m.diterima_beras_kg)}` : "-",
      m.diterima_uang_rp > 0 ? rp0(m.diterima_uang_rp) : "-",
      m.waktu_penyaluran || "-"];
    tabel.push(`<tr>${isi.map(v => sel(v, GAYA_XLS.td(""))).join("")}</tr>`);
  });
  tabel.push("</table></body></html>");
  const blob = new Blob(["\ufeff" + tabel.join("")], { type: "application/vnd.ms-excel;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url; a.download = "laporan-zakat-fitrah.xls";
  document.body.appendChild(a); a.click(); a.remove();
  URL.revokeObjectURL(url);
}
document.addEventListener("DOMContentLoaded", () => {
  const btn = document.getElementById("btn-unduh-xls");
  if (btn) btn.addEventListener("click", eksporExcel);
});
