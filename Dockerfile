FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Salin kode dulu agar unduh dataset tak membatalkan cache layer pip.
COPY app.py ./
COPY src/ src/
COPY data/README.md data/

# Dataset bersih di-gitignore (542 MB) dan diblok .dockerignore, jadi tak
# ikut di-COPY. Unduh + susun saat build supaya image membawa data siap
# analisis. Lapisan ini di-cache HuggingFace, jadi unduhan hanya berjalan
# bila data belum ada.
RUN python src/download_dataset.py --hapus-asli

# Salin sisa berkas repo yang dibutuhkan Space (dok, identitas).
COPY README.md identitas.md ./
COPY docs/ docs/

EXPOSE 8501

HEALTHCHECK CMD curl --fail http://localhost:8501/_stcore/health || exit 1

ENTRYPOINT ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
