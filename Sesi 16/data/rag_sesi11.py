"""Data layer: retrieval FAISS dengan embedding nomic."""

import json
import pathlib

import faiss
import numpy as np
import ollama

MODEL_EMBED = "nomic-embed-text:latest"
FOLDER = pathlib.Path(__file__).resolve().parent
BERKAS_INDEX = FOLDER / "index_lindungiku.faiss"
BERKAS_POTONGAN = FOLDER / "potongan.json"

client = ollama.Client()
potongan = json.loads(BERKAS_POTONGAN.read_text(encoding="utf-8"))


def embed(daftar_teks, prefix):
    # nomic butuh prefix: "search_document: " atau "search_query: "
    resp = client.embed(model=MODEL_EMBED, input=[prefix + t for t in daftar_teks])
    v = np.array(resp.embeddings, dtype="float32")
    faiss.normalize_L2(v)
    return v


_index = None


def _muat_index():
    global _index
    if _index is None:
        _index = faiss.read_index(str(BERKAS_INDEX))
        assert _index.ntotal == len(potongan), "Index tidak cocok. Bangun ulang."
    return _index


def cari(pertanyaan, k=3):
    skor, baris = _muat_index().search(embed([pertanyaan], "search_query: "), k)
    return [{**potongan[i], "skor": float(s)} for s, i in zip(skor[0], baris[0])]


if __name__ == "__main__":
    for p in cari("masa tunggu klaim rawat inap"):
        print(f"\n[{p['skor']:.3f}] {p['sumber']}")
        print(p["teks"][:160].replace("\n", " "))