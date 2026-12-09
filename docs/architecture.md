# Dokumen Arsitektur & Pitch Proposal Produk Data (Phase 1)

**Mata Kuliah:** Analisis Big Data
**Target Check-in:** Pertemuan 10 (Diumumkan Pertemuan 8, repositori dibagikan Pertemuan 9)
**Nama:** Muhammad Althof Taqiyyuddin (202310370311023)
**Topik / Judul Produk Data:** Dashboard Pemantauan Berita Politik & Bencana Indonesia

---

## 1. Problem Statement & Sasaran Pengguna (The Pitch)

### 1.1 Latar Belakang Masalah

Setiap hari ribuan artikel berita nasional terbit di ratusan portal Indonesia,
membahas isu politik, pemerintahan, hingga bencana alam. Volume ini jauh
melampaui kemampuan pembaca biasa untuk mengikuti. Informasi penting — misal
lonjakan pemberitaan bencana di satu provinsi, atau dominasi satu isu politik
pada periode tertentu — terkubur di bawah banjir artikel lain dan hanya bisa
ditemukan jika ada yang manual membuka portal satu per satu.

Data besar semacam ini hanya berguna kalau bisa disarikan dan disajikan secara
interaktif. Dashboard memungkinkan pengguna memotong data dari berbagai sudut —
waktu, wilayah, jenis isu, portal — tanpa perlu menulis kueri sendiri. Dengan
dataset berita politik Indonesia yang memuat 640.000 artikel dari 1.003 kab/kota
(542 MB dalam format Parquet), dashboard ini menyajikan potret pemberitaan
nasional yang dapat dieksplorasi langsung di browser.

### 1.2 Target Pengguna (Target Audience)

- **Analis media & peneliti komunikasi politik** yang ingin melihat pola
  pemberitaan antarwilayah dan antarportal.
- **Jurnalis & redaksi** yang ingin mengetahui isu apa yang sedang naik daun di
  daerah tertentu.
- **Pemangku kebijakan daerah** yang ingin memantau seberapa sering wilayahnya
  diberitakan dan dalam konteks isu apa.
- **Mahasiswa & masyarakat umum** yang ingin mengeksplorasi lanskap berita
  politik Indonesia secara mandiri.

### 1.3 Nilai Tambah & Wawasan Utama

Setelah berinteraksi dengan dashboard, pengguna dapat:

- Melihat tren jumlah pemberitaan harian/mingguan/bulanan beserta rata-rata
  bergerak 7 hari untuk membedakan lonjakan nyata dari kebisingan harian.
- Menemukan wilayah (provinsi/kab-kota) yang paling banyak/kecil porsinya dalam
  pemberitaan nasional.
- Membandingkan proporsi jenis isu politik yang beredar, dan bagaimana proporsi
  itu bergeser antarperiode waktu.
- Mengidentifikasi portal berita yang paling dominan memproduksi artikel pada
  tiap kombinasi filter (kurva Pareto).
- Mengunduh ringkasan agregat (CSV) untuk dipakai pada laporan atau analisis
  lanjutan.

---

## 2. Sumber Dataset & Skala Data

| Parameter | Keterangan |
|-----------|------------|
| **Nama Dataset** | Berita Politik Indonesia 640K (Indonesian Political News) |
| **Sumber Resmi** | <https://huggingface.co/datasets/MuhammadHelmiHakim/indonesian-political-news-640k> |
| **Format Awal** | Parquet (hasil unduhan langsung dari Hugging Face melalui `src/utils.py`) |
| **Ukuran Data** | ± 542 MB, **640.000 baris** (memenuhi syarat >500 MB) |
| **Dimensi Waktu / Temporal** | `news_date` (rentang Sep 2025 – Mei 2026) |
| **Fitur / Kolom Kunci** | `news_title`, `news_source`, `news_hostname`, `news_date`, `news_text`, `news_tags`, `news_kabkot`, `news_intent` |

Kolom `news_kabkot` dipakai sebagai **dimensi wilayah**, `news_hostname` /
`news_source` sebagai **portal penerbit**, `news_date` sebagai **dimensi
temporal**, dan `news_text` sebagai sumber metrik panjang artikel.

> **Catatan penting soal `news_intent`:** kolom ini **tidak dipakai** sebagai
> kategori isu. Hasil inspeksi menunjukkan nilai `news_intent` sangat kotor —
> hampir seluruh 640.000 baris berupa **string JSON bertingkat dan rusak**
> (638.656 nilai unik, banyak duplikasi bertingkat, tidak dapat di-parse
> sebagai kategori bersih). Memakainya akan menghasilkan kategori sampah.
>
> Sebagai gantinya, **kategori isu dibangun sendiri dari judul berita** melalui
> pencocokan kata kunci (keyword matching) sederhana: artikel dipetakan ke salah
> satu topik utama seperti `Bencana`, `Politik`, `Kriminal`, `Ekonomi/APBD`,
> `Olahraga`, dan `Lainnya` berdasarkan kemunculan kata kunci pada
> `news_title`. Pendekatan ini transparan, dapat direproduksi, dan aman untuk
> dipresentasikan karena logikanya bisa dijelaskan dan diperiksa langsung.

> Dataset ini adalah dataset yang sama yang digunakan pada Tugas 1
> (`tugas1-abd-2026`). Hasil pembersihan Tugas 1 menjadi input untuk dashboard
> Tugas 2 ini.

---

## 3. Diagram Arsitektur Data & Aliran Informasi

```mermaid
flowchart TD
    A[Parquet 640rb baris / 542MB<br/>data/processed/berita_politik_640rb.parquet] -->|unduh via src/utils.py| B[DuckDB In-Process Analytics Engine]
    B -->|VIEW + filter berparameter| C[Polars LazyFrame Transformation]
    C -->|ringkasan kecil (puluhan s.d. ribuan baris)| D[Streamlit Caching Layer @st.cache_data]
    D --> E[Interactive UI Controls<br/>Sidebar: provinsi, isu, portal, rentang tanggal, granularitas]
    E --> F[Plotly Express / Plotly Graph Objects Charts]
    F --> G[HuggingFace Spaces Live Web App<br/>Docker, port 8501]
```

Kolom turunan `isu` (kategori isu) **tidak** diambil dari `news_intent` (rusak).
Ia dihasilkan pada langkah Polars: setiap artikel dicocokkan dengan daftar kata
kunci pada `news_title` dan dipetakan ke topik utama. Hasilnya adalah kolom
kategori bersih berjumlah beberapa nilai saja — cocok untuk filter `multiselect`
dan agregasi.

---

## 4. Rencana Pemrosesan Data & Strategi Caching

### 4.1 Peran DuckDB (SQL Engine)

- Parquet **tidak** dimuat penuh ke RAM. DuckDB membaca file lewat
  `read_parquet()` dan hanya menarik kolom dan *row group* yang dibutuhkan
  setiap kueri. Pada Streamlit, satu koneksi in-memory dibungkus `VIEW` di atas
  Parquet.
- Operasi berat yang didelegasikan ke DuckDB:
  - `COUNT(*)`, `AVG`, `SUM`, `MIN`, `MAX` untuk KPI kartu metrik.
  - `date_trunc('day'|'week'|'month', news_date)` untuk agregasi temporal.
  - `GROUP BY` per wilayah / per isu / per portal untuk tab komposisi.
  - `SUM(...) OVER (PARTITION BY ... ORDER BY ...)` untuk persentase kumulatif
    (kurva Pareto portal).
  - Filter berparameter (`WHERE ... IN (?, ?, ...)` + `BETWEEN`) agar aman dari
    SQL injection.

### 4.2 Peran Polars (Transformasi Data)

- `pl.scan_parquet(...)` dipakai pada langkah pembersihan (mirroring pipeline
  Tugas 1) dan penambahan kolom turunan (`panjang_teks`, `is_outlier_teks`).
- Setelah hasil kueri DuckDB kembali sebagai DataFrame Polars yang kecil,
  Polars melakukan transformasi ringan: `.rolling_mean(window_size=7)` untuk
  MA-7, `.shift(1)` untuk perubahan dibanding periode sebelumnya, dan
  `replace_strict` untuk memetakan nomor hari ke nama hari.

### 4.3 Strategi Optimasi Memori & Caching Streamlit

- Koneksi DuckDB disimpan lewat `@st.cache_resource` (dibuat sekali per proses
  server, dipakai bersama semua sesi).
- Hasil kueri disimpan lewat `@st.cache_data(ttl="1h", max_entries=100)` pada
  satu fungsi `hitung_dashboard(...)` yang menerima seluruh kombinasi filter.
  Hasilnya selalu ringkasan (puluhan s.d. ribuan baris), **bukan** 640.000
  baris mentah.
- `news_text` **tidak pernah** di-`SELECT *`. Kolom teks panjang hanya
  diambil untuk tabel sampel berita yang dibatasi `LIMIT`.
- Streamlit `st.form` dipakai di sidebar agar skrip hanya dijalankan ulang saat
  pengguna menekan tombol "Terapkan filter", bukan pada setiap perubahan widget.
- Batas 16 GB RAM HF Spaces aman karena beban memori hanya berupa hasil
  agregat + sampel tabel.

---

## 5. Rencana Tampilan Dashboard (Wireframe & Fitur UI)

1. **Header & Key Metrics KPI (4 kartu):**
   - Total artikel terfilter.
   - Rata-rata panjang artikel (karakter).
   - Jumlah portal aktif.
   - Jumlah wilayah (kab/kota) aktif.
2. **Filter Interaktif (Sidebar, dibungkus `st.form`):**
   - `st.multiselect` Wilayah Kab/Kota (dari `news_kabkot`, 50 teratas).
   - `st.multiselect` Jenis Isu (hasil keyword matching dari `news_title`).
   - `st.multiselect` Portal (dari `news_hostname`, 20 teratas).
   - `st.date_input` rentang tanggal (`news_date`).
   - `st.radio` granularitas tren: Harian / Mingguan / Bulanan.
3. **Panel Visualisasi Utama (4 tab):**
   - **Tab 1 — Tren Temporal:** Line chart jumlah artikel + MA-7
     (`go.Scatter` + `rangeslider`).
   - **Tab 2 — Distribusi & Komposisi:** Bar chart per jenis isu, box plot
     panjang artikel per isu (deteksi pencilan via kolom `is_outlier_teks`).
   - **Tab 3 — Peta Wilayah:** Bar chart horizontal 20 kab/kota teratas
     (`news_kabkot`) berdasarkan jumlah artikel. (Kolom provinsi tidak tersedia
     secara eksplisit pada dataset, sehingga dipakai dimensi kab/kota langsung.)
   - **Tab 4 — Tabel Data Detail:** 1.000 artikel dengan judul terpanjang pada
     kombinasi filter aktif, lengkap tombol unduh ringkasan CSV.

---

## 6. Pembagian Tugas & Tanggung Jawab Anggota Tim

Tugas ini dikerjakan secara **individu** oleh satu mahasiswa, sehingga seluruh
tanggung jawab berada pada:

| Anggota | Tanggung Jawab Utama (Phase 1 – Final) |
|---------|----------------------------------------|
| Muhammad Althof Taqiyyuddin | Desain arsitektur, pipeline ekstraksi data, kueri analitik DuckDB, transformasi Polars, antarmuka Streamlit, visualisasi Plotly, integrasi Dockerfile, dan deployment ke HuggingFace Spaces |
