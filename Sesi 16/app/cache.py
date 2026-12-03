"""
Sesi 16.2: semantic cache = embedding nomic + Uptash vector.
"""

import logging
import hashlib

from upstash_vector import Index

from app.config import (
    MIN_PROXIMITY,
    UPSTASH_VECTOR_REST_TOKEN,
    UPSTASH_VECTOR_REST_URL,
)
from data.rag_sesi11 import embed

logger = logging.getLogger(__name__)

_index = None
if UPSTASH_VECTOR_REST_URL and UPSTASH_VECTOR_REST_TOKEN:
    _index = Index(url=UPSTASH_VECTOR_REST_URL, token=UPSTASH_VECTOR_REST_TOKEN)


def _boleh(pertanyaan):
    # Pertanyaan berangka tidak di-cache: beda angka, kalimatnya tetap mirip
    return _index is not None and not any(c.isdigit() for c in pertanyaan)

def _vektor(pertanyaan):
    return embed([pertanyaan], "search_query: ")[0].tolist()


def cache_get(pertanyaan):
    if not _boleh(pertanyaan):
        return None
    try:
        hasil = _index.query(vector=_vektor(pertanyaan), top_k=1,
                             include_metadata=True)
        if hasil and hasil[0].score >= MIN_PROXIMITY:
            return hasil[0].metadata["jawaban"]
    except Exception as e:
        logger.warning("Cache gagal dibaca: %s", e)
    return None

def cache_set(pertanyaan, jawaban):
    if not _boleh(pertanyaan):
        return
    try:
        kunci = hashlib.sha256(pertanyaan.strip().lower().encode()).hexdigest()
        _index.upsert(vectors=[(kunci, _vektor(pertanyaan), {"jawaban": jawaban})])
    except Exception as e:
        logger.warning("Cache gagal ditulis: %s", e)