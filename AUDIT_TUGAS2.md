# Audit Kepatuhan Tugas 2 — Data Product

Tanggal audit: 2026-12-09 · Referensi: `materi/docs/spesifikasi_tugas.pdf` (hal. 15–16, Bobot 35%)

## 1. Ringkasan Verdict

| Kategori | Status | Catatan singkat |
|---|---|---|
| Data besar (>500 MB / >1 jt baris) | ✅ | 640.000 baris, 542,4 MB — terverifikasi DuckDB |
| Dashboard interaktif (Streamlit) | ✅ | 4 KPI + 4 tab + Plotly |
| Backend analitik (DuckDB) | ✅ | In-process, VIEW atas Parquet |
| Data bencana + politik | ✅ | Bencana 56.330, Politik 77.499 artikel (keyword judul) |
| Filter interaktif + granularitas waktu | ✅ | Wilayah/isu/portal/tanggal + harian/mingguan/bulanan |
| Kepatuhan `.gitignore` data besar | ✅ | `*.parquet`, `data/raw`, `data/processed` di-ignore |
| `identitas.md` | ✅ | Nama, NIM, akun GitHub |
| GitHub Actions validasi otomatis | ✅ | `lint_check.yml` (compileall + ruff + cek architecture.md) |
| **Konsistensi platform deploy** | ⛔ | README/Dockerfile/arst = HuggingFace Spaces; realita = Streamlit Cloud |
| **Video demo 3–5 menit** | ❌ | Masih placeholder di README (WAJIB, masuk bobot) |
| Sinkron README ↔ implementasi | ⚠️ | Pitch README menyebut 4 tab & fitur yang tidak persis sama dengan `app.py` |
| `docs/architecture.md` | ⚠️ | Masih berupa "pitch Phase 1", bukan dokumen arsitektur final |
| `data/README.md` | ⚠️ | Masih template (`[Isi nama dataset]`) |

---

## 2. Yang Sudah Sesuai (bukti terukur)

1. **Skala data.** `SELECT count(*) FROM read_parquet('data/processed/berita_politik_640rb.parquet')` = **640.000 baris**, ukuran **542,4 MB**, 10 kolom. Melampaui syarat >500 MB.
2. **DuckDB in-process.** `src/pipeline.py:buat_koneksi()` membuka koneksi in-memory dan membuat `VIEW berita` atas Parquet; tidak memuat file penuh ke RAM.
3. **Data bencana & politik tercakup.** Distribusi isu (keyword `news_title`):
   `Lainnya 328.573 · Politik 77.499 · Ekonomi/APBD 66.142 · Bencana 56.330 · Kriminal 42.976 · Sosial/Budaya 41.009 · Olahraga 9.904`.
   Kata kunci `banjir` muncul pada 27.984 judul — kolom `news_intent` sengaja tak dipakai (terbukti rusak).
4. **Filter interaktif.** Sidebar `st.form`: multiselect wilayah (top 50 kab/kota), isu, portal (top 20), rentang `date_input`, granularitas harian/mingguan/bulanan.
5. **Keamanan kueri.** Nilai filter di-escape tanda kutip (`_filter_ekspresi`) sebelum disisipkan ke SQL.
6. **Kepatuhan repositori.** `.gitignore` memblok `*.parquet`, `data/raw/`, `data/processed/`; terverifikasi `git status` bersih dari data besar. Identitas & struktur wajib lengkap.
7. **Perbaikan deploy terakhir.** `src/pipeline.py:_pastikan_parquet()` mengunduh Parquet dari HF `althof/tugas2-data` bila file lokal absen (fix `_duckdb.IOException`); `huggingface-hub` sudah masuk `requirements.txt`; sudah ter-push (`7643f31`).

---

## 3. Gap Terhadap Spesifikasi

### ⛔ G1 — Kontradiksi platform deployment (prioritas tertinggi)
- `README.md` frontmatter: `sdk: docker`, `app_port: 8501`; link "Live Dashboard (HuggingFace Spaces) `…/spaces/malthoft/tugas2-dashboard`".
- Ada `Dockerfile` (ENTRYPOINT streamlit port 8501) + `.dockerignore` — seluruh jalur build mengarah ke HF Spaces.
- Realita: dashboard di-deploy ke **Streamlit Cloud** (`share.streamlit.io`) yang menarik dari `malthoft/tugas2-abd-2026`.
- **Dampak:** dokumen menjanjikan URL HF Spaces yang tidak dipakai; reviewer yang mengeklik link akan 404. Spesifikasi mensyaratkan "BUKTI deployment: URL Space aktif".
- **Pilihan penyelesaian:** (a) tetap Streamlit Cloud → hapus `Dockerfile`, `.dockerignore`, frontmatter HF, perbarui link & `architecture.md`; atau (b) deploy beneran ke HF Spaces dan pakai URL itu. Pilih satu, jangan campur.

### ❌ G2 — Video demo 3–5 menit belum ada
- Spesifikasi: "Rekam video demo 3–5 menit yang menunjukkan fitur utama dan interaksi dashboard" — WAJIB, masuk penilaian.
- README masih `_[tambahkan tautan setelah direkam]_`.

### ⚠️ G3 — README pitch tidak sinkron dengan `app.py`
| Klaim README | Realita `app.py` |
|---|---|
| Tab "Ringkasan Nasional" | Tab "📈 Tren Temporal" |
| Tab "Distribusi Isu" | Tab "📊 Distribusi & Komposisi" (isi + Pareto portal) |
| Tab "Peta Kekuatan Portal" (Pareto per isu) | Pareto portal ada di tab Distribusi, bukan tab tersendiri |
| Tab "Peta Isu Indonesia" (isu per wilayah) | Tab "🗺️ Peta Wilayah" (top 20 kab/kota, bukan peta isu per wilayah) |
| "filter pencarian kata kunci" | Tidak ada kotak pencarian kata kunci di `app.py` |
| "dari 20 portal berita" | Data punya 4.961 portal unik; top-20 hanya default filter |

### ⚠️ G4 — `docs/architecture.md` = pitch, bukan arsitektur final
- Isinya masih proposal Phase 1 (problem statement, pitch, rencana). Spesifikasi minta project overview berisi **tujuan, arsitektur, cara menjalankan aplikasi**.
- Rencana UI di dokumen menyebut "box plot panjang artikel per isu (deteksi pencilan via `is_outlier_teks`)" — **tidak ada** di implementasi; tidak ada kolom `is_outlier_teks` di pipeline.

### ⚠️ G5 — `data/README.md` masih template
- Kolom contoh (`timestamp`, `wilayah`, `kategori`, `nilai_metrik`) tidak sesuai dataset nyata; placeholder `[Isi nama dataset]` dll. belum diisi.

---

## 4. Risiko Teknis yang Tersisa

- **Cold-start Streamlit Cloud**: Parquet 542 MB diunduh dari HF setiap container tidur lalu bangun; menambah waktu buka pertama. Alternatif: baca remote via DuckDB `httpfs` (tanpa unduh penuh) — hanya perlu jika waktu buka terasa lambat.
- **`news_date` 2024-01-02 s.d. 2026-12-31** setelah dibatasi `TANGGAL_MIN/MAX`; default `date_input` awal `max(tgl_min, 2025-01-01)` — aman.
- **Ruff tidak terpasang di venv lokal** (`No module named ruff`), sehingga validasi lint hanya berjalan di GitHub Actions, bukan di mesin ini.

---

## 5. Urutan Tindakan yang Disarankan

1. Putuskan platform deploy final (Streamlit Cloud vs HF Spaces) → bersihkan kontradiksi G1.
2. Rekam + unggah video demo 3–5 menit → perbarui link di README (G2).
3. Samakan pitch README dengan tab & fitur `app.py` yang benar (G3).
4. Tulis ulang `docs/architecture.md` sebagai dokumen arsitektur final (tujuan/arsitektur/cara menjalankan) (G4).
5. Isi `data/README.md` dengan metadata dataset nyata (G5).
6. (Opsional) uji waktu cold-start; pertimbangkan `httpfs` bila lambat.
