"""
Pengaturan di satu tempat (baru di 13.4).

Sampai 13.3, nama model dan pembacaan API key untuk AI logic layer ditulis
dua kali, di app/ai/workflow_sesi12.py dan app/ai/text_tasks.py. Mengganti
model berarti mengubah dua file, dan mudah terlewat satu. Mulai 13.4, AI logic
layer mengambil keduanya dari sini.

Data layer (data/rag_sesi11.py) sengaja tetap membaca API key sendiri untuk
embedding, supaya bisa diuji sendirian tanpa folder app/.

API layer (main.py) tidak membaca file ini: ia tidak perlu tahu model apa
yang dipakai di belakangnya.
"""

import os

from dotenv import load_dotenv

load_dotenv()

MODEL = "gpt-oss:20b"
MODEL_EMBED = "nomic-embed-text:latest"
STUB_SECONDS = 6

# 16.2: semantic cache (Upstash Vector). Tanpa keduanya, cache otomatis nonaktif.
UPSTASH_VECTOR_REST_URL = os.getenv("UPSTASH_VECTOR_REST_URL")
UPSTASH_VECTOR_REST_TOKEN = os.getenv("UPSTASH_VECTOR_REST_TOKEN")
MIN_PROXIMITY = float(
    os.getenv("MIN_PROXIMITY", "0.95")
)  # 0..1; makin tinggi makin ketat


def pilih_effort(teks):
    """16.4: routing. Modelnya satu, yang dibedakan tingkat reasoning-nya."""
    return "low" if len((teks or "").strip()) < 500 else "medium"
