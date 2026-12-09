---
title: Dashboard Analitik Isu Nasional Indonesia
emoji: 📰
colorFrom: blue
colorTo: green
sdk: docker
app_port: 8501
pinned: false
---

# Tugas 2: Data Product — Dashboard Analitik Isu Nasional Indonesia

Data product individu untuk **Tugas 2** mata kuliah **Analisis Big Data** (S1 Teknik Informatika).
Dashboard interaktif berbasis Streamlit untuk menjelajah **isu nasional Indonesia** dari 20 portal berita (2024–2026).

---

## Informasi Umum

| Parameter | Keterangan |
|-----------|------------|
| **Nama** | Muhammad Althof Taqiyyuddin |
| **NIM** | 202310370311023 |
| **GitHub** | [@malthoft](https://github.com/malthoft) |
| **Tipe Tugas** | Individu |
| **Dataset** | Indonesian News (dipakai ulang dari Tugas 1) |
| **Bobot Penilaian** | 35% dari Nilai Akhir Mata Kuliah |

---

## Tautan Produk Data

- **Live Dashboard (HuggingFace Spaces):** `https://huggingface.co/spaces/malthoft/tugas2-dashboard`
- **Video Demo (3–5 Menit):** _[tambahkan tautan setelah direkam]_

---

## Pitch (Ringkas)

> Setiap hari berita Indonesia tersebar di 20 portal dengan topik berbeda. Tanpa alat bantu, sulit melacak **isu apa yang paling banyak dibahas**, **portal mana yang paling aktif**, dan **isu apa yang paling menguat akhir-akhir ini**. Dashboard ini merangkum 640 ribu artikel berita nasional ke dalam 4 tab interaktif: **Ringkasan Nasional** (KPI + tren bulanan), **Distribusi Isu** (6 kategori isu via keyword matching), **Peta Kekuatan Portal** (Pareto portal per isu), dan **Peta Isu Indonesia** (isu per wilayah). Dengan filter interaktif (rentang tahun, isu, portal, pencarian kata kunci) + unduh CSV, dashboard ini membantu melihat peta isu nasional secara cepat dan terukur.

Baca detail lengkap di [`docs/architecture.md`](docs/architecture.md).

---

## Arsitektur Singkat

```text
Parquet Bersih (640 rb baris)
        │
        ▼
  DuckDB (query SQL in-process)
        │
        ▼
Streamlit UI (4 tab, filter widget, Plotly, unduh CSV)
        │
        ▼
Cache: data/processed/berita_politik_640rb.parquet
```

| Lapisan | Teknologi | Peran |
|---------|-----------|-------|
| Data | Parquet (ZSTD) | 640.410 baris × 10 kolom, 542 MB |
| Query | DuckDB | SQL langsung ke Parquet tanpa server DB |
| Visual | Plotly | Bar / line / pie / choropleth |
| UI | Streamlit | 4 tab, filter interaktif, unduh CSV |

---

## Dataset

| Parameter | Nilai |
|-----------|-------|
| **Sumber** | [ardimardiana/indonesian-political-news-clean](https://huggingface.co/datasets/ardimardiana/indonesian-political-news-clean) |
| **Berkas bersih** | `data/processed/berita_politik_640rb.parquet` |
| **Baris** | 640.000 (622.433 valid setelah filter tanggal 2024–2026) |
| **Kolom** | 10 (id, judul, sumber, hostname, tanggal, teks, tags, kabkot, intent) |
| **Ukuran** | ± 542 MB |
| **Rentang tanggal** | 2024 – 2026 (sudah dibersihkan) |

> **Catatan data:** kolom `news_intent` dari sumber asli rusak berformat JSON bertingkat dan **tidak dipakai** sebagai kategori. Kategori isu dibangun sendiri melalui **keyword matching judul** (6 kategori: Bencana, Politik, Kriminal, Ekonomi-APBD, Olahraga, Sosial-Budaya, Lainnya).

### Skema Kolom Utama

| Kolom | Tipe | Deskripsi |
|-------|------|-----------|
| `news_title` | Utf8 | Judul artikel — dasar keyword matching isu |
| `news_source` | Utf8 | Nama portal berita |
| `news_hostname` | Utf8 | Domain portal |
| `news_date` | Datetime | Tanggal terbit (sudah difilter 2024–2026) |
| `news_text` | Utf8 | Isi artikel bersih |
| `news_kabkot` | Utf8 | Kota/kabupaten pemberitaan — dasar peta |
| `news_tags` | List(Utf8) | Tag asli artikel |

---

## Cara Menjalankan

### 1. Menjalankan Lokal (Python)
```bash
pip install -r requirements.txt
python src/download_dataset.py     # unduh + susun Parquet bersih (542 MB, sekali saja)
streamlit run app.py
```
Buka `http://localhost:8501`

### 2. Menjalankan via Docker
```bash
docker build -t tugas2-dashboard .
docker run -p 8501:8501 tugas2-dashboard
```
Dataset di-gitignore (542 MB), jadi Dockerfile mengunduh + menyusun data **saat build**.

### 3. Deploy ke HuggingFace Spaces
1. Buat Space baru → SDK **Docker**, port **8501**.
2. Hubungkan repo GitHub ini ke Space.
3. Space akan build otomatis; unduhan data berjalan pada lapisan build (ter-cache).

---

## Struktur Folder

```text
.
├── .github/workflows/lint_check.yml  # GitHub Actions: compile + ruff + cek dok
├── data/
│   └── README.md                     # Panduan dataset (data besar di-gitignore)
├── docs/
│   └── architecture.md               # Pitch & arsitektur data product
├── src/
│   ├── download_dataset.py           # Unduh + susun Parquet bersih
│   └── pipeline.py                   # Loader, classifier isu, query DuckDB
├── app.py                            # Aplikasi Streamlit utama
├── Dockerfile                        # Konfigurasi container
├── .dockerignore                     # Blokir dataset dari konteks build
├── identitas.md                      # Nama, NIM, akun GitHub
├── requirements.txt                  # Daftar pustaka Python
└── README.md                         # Laporan utama proyek
```

---

## Hasil Temuan Utama

- **159.7K** artikel · **20** portal · **983** wilayah · median judul **1.668** karakter
- **Distribusi isu** (keyword matching judul): Lainnya 328K · Politik 77K · Ekonomi-APBD 66K · **Bencana 56K** · Kriminal 43K
- **Pareto portal**: `rri.co.id` **30%** → `tribunnews.com` 17% → `detik.com` 7.6% (2 portal = 47% artikel)
- **Top wilayah**: Kota Malang, Medan, Semarang (± 5 ribu artikel masing-masing)

---

## Pernyataan Penggunaan AI (AI Disclosure Statement)

- **Apakah menggunakan AI (ChatGPT / Claude / Copilot / LLM lain)?** Ya
- **Jika Ya, sebutkan alat yang digunakan:** Google Gemini
- **Komponen mana yang dibantu AI:** Gemini digunakan sebagai alat bantu diskusi pada tahap perencanaan — memberikan gambaran langkah-langkah pengerjaan, urutan milestone, dan pilihan pustaka yang umum dipakai. Rancangan, penulisan kode, pembersihan data, pengujian, dan penyusunan laporan sepenuhnya dikerjakan sendiri oleh saya; AI hanya membantu menjelaskan langkah-langkahnya.
- **Komitmen:** Saya memahami sepenuhnya setiap bagian kode dan keputusan teknis dalam proyek ini, serta bertanggung jawab penuh atas integritas dan fungsionalitas aplikasi saat evaluasi/presentasi.
