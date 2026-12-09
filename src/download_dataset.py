"""Siapkan Parquet bersih untuk dashboard.

Dataset di-gitignore (542 MB) jadi tidak ikut ke Docker/HuggingFace Space.
Skrip ini mengunduh 9 berkas Parquet mentah lalu menyusun tabel bersih
`data/processed/berita_politik_640rb.parquet` — persis seperti pipeline Tugas 1.

Pemakaian:
    python src/download_dataset.py                 (unduh + susun penuh)
    python src/download_dataset.py --batas-baris 20000   (uji cepat)
    python src/download_dataset.py --hapus-asli          (buang berkas asli)

Sumber data (revisi terkunci supaya hasilnya bisa direproduksi):
    https://huggingface.co/datasets/ardimardiana/indonesian-political-news-clean
"""

from __future__ import annotations

import argparse
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import duckdb
import requests

# Revisi dikunci agar isi dataset tidak berubah sewaktu-waktu.
REVISI = "5da6267ea89cfba359a0d061738b22cc878dfe85"

AKAR_REPO = Path(__file__).resolve().parent.parent
RAW = AKAR_REPO / "data" / "raw" / "berita_politik"
OUTPUT = AKAR_REPO / "data" / "processed" / "berita_politik_640rb.parquet"
TEMP = OUTPUT.with_suffix(".parquet.part")

AKAR_BERKAS = (
    "https://huggingface.co/datasets/ardimardiana/indonesian-political-news-clean"
    f"/resolve/{REVISI}/data"
)

# 9 berkas pertama memuat 666.117 baris; diambil 640.000 di antaranya.
JUMLAH_BERKAS = 9
BATAS_BARIS = 640_000
UTAS = 6
MAKS_PERCOBAAN = 3

# Kolom yang dipakai, urut sesuai berkas aslinya.
KOLOM = [
    "id",
    "news_title",
    "news_source",
    "news_author",
    "news_hostname",
    "news_date",
    "news_text",
    "news_tags",
    "news_kabkot",
    "news_intent",
]


def daftar_berkas() -> list[str]:
    """Daftar nama berkas Parquet mentah yang perlu diunduh."""
    return [f"train-{i:05d}-of-00022.parquet" for i in range(JUMLAH_BERKAS)]


def unduh_berkas(sesi: requests.Session, nama: str) -> Path:
    """Unduh satu berkas mentah ke data/raw. Bila sudah ada, langsung dipakai."""
    tujuan = RAW / nama
    if tujuan.exists() and tujuan.stat().st_size > 1_000_000:
        return tujuan

    for percobaan in range(1, MAKS_PERCOBAAN + 1):
        try:
            resp = sesi.get(f"{AKAR_BERKAS}/{nama}", timeout=600)
            resp.raise_for_status()
            # Tulis ke berkas sementara dulu agar tidak menyimpan berkas terpotong.
            sementara = tujuan.with_suffix(".part")
            sementara.write_bytes(resp.content)
            sementara.replace(tujuan)
            return tujuan
        except Exception:
            if percobaan == MAKS_PERCOBAAN:
                raise
    return tujuan


def susun(batas_baris: int) -> None:
    """Bentuk tabel bersih dari berkas mentah, tanpa mengubah berkas aslinya."""
    con = duckdb.connect()
    con.execute("SET enable_progress_bar = false")
    con.execute("SET threads = 2")
    con.execute("SET memory_limit = '5GB'")
    con.execute("SET preserve_insertion_order = true")  # hasil deterministik

    daftar = ", ".join(f"'{(RAW / n).as_posix()}'" for n in daftar_berkas())
    kolom = ", ".join(KOLOM)

    con.execute(
        f"""
        COPY (
            SELECT {kolom}
            FROM read_parquet([{daftar}])
            LIMIT {batas_baris}
        ) TO '{TEMP.as_posix()}' (FORMAT PARQUET, COMPRESSION ZSTD)
        """
    )
    con.close()


def periksa(path: Path) -> int:
    """Kembalikan jumlah baris, atau 0 bila berkasnya belum utuh."""
    if not path.exists():
        return 0
    with open(path, "rb") as f:
        f.seek(-4, 2)
        if f.read(4) != b"PAR1":
            return 0
    try:
        con = duckdb.connect()
        con.execute("SET enable_progress_bar = false")
        hasil = con.execute(
            f"SELECT count(*) FROM read_parquet('{path.as_posix()}')"
        ).fetchone()
        con.close()
        return int(hasil[0]) if hasil else 0
    except Exception:
        return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--batas-baris",
        type=int,
        default=BATAS_BARIS,
        help=f"jumlah baris yang diambil (bawaan {BATAS_BARIS:,})",
    )
    parser.add_argument(
        "--hapus-asli",
        action="store_true",
        help="hapus berkas mentah di data/raw/berita_politik setelah selesai",
    )
    opsi = parser.parse_args()

    # Pintasan: bila tabel bersih sudah ada dan valid, langsung selesai.
    if OUTPUT.exists() and periksa(OUTPUT) > 0:
        print(f"Tabel bersih sudah ada: {OUTPUT} ({periksa(OUTPUT):,} baris). Selesai.")
        return 0

    RAW.mkdir(parents=True, exist_ok=True)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    print(f"Mengunduh {JUMLAH_BERKAS} berkas mentah ke data/raw/berita_politik ...")
    sesi = requests.Session()
    sesi.headers.update({"User-Agent": "tugas2-bigdata/1.0"})
    gagal: list[str] = []
    selesai = 0
    with ThreadPoolExecutor(UTAS) as kolam:
        tugas = {kolam.submit(unduh_berkas, sesi, n): n for n in daftar_berkas()}
        for tugas_selesai in tugas:
            nama = tugas[tugas_selesai]
            try:
                tugas_selesai.result()
            except Exception as e:
                gagal.append(nama)
                print(f"  gagal: {nama} ({type(e).__name__})")
            selesai += 1
            if selesai % 3 == 0:
                print(f"  {selesai}/{JUMLAH_BERKAS}")

    if gagal:
        print(f"{len(gagal)} berkas gagal, jalankan ulang untuk mencoba lagi")
        return 1

    ukuran_raw = sum(f.stat().st_size for f in RAW.glob("*.parquet"))
    print(f"  berkas mentah: {ukuran_raw / 1e6:,.0f} MB")

    print(
        f"Menyusun {opsi.batas_baris:,} baris dengan {len(KOLOM)} kolom "
        "ke data/processed ..."
    )
    susun(opsi.batas_baris)

    baris = periksa(TEMP)
    if baris == 0:
        print("Berkas hasil tidak valid.")
        return 1
    TEMP.replace(OUTPUT)

    if opsi.hapus_asli:
        for f in RAW.glob("*"):
            f.unlink()
        RAW.rmdir()
        print("Berkas mentah dihapus. Jalankan ulang skrip ini untuk mengunduhnya lagi.")

    ukuran = OUTPUT.stat().st_size / 1e6
    print()
    print(f"Tabel bersih: data/processed/{OUTPUT.name}")
    print(f"Baris       : {baris:,}")
    print(f"Kolom       : {len(KOLOM)}")
    print(f"Ukuran      : {ukuran:,.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
