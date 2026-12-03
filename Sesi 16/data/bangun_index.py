"""
Bangun Ulang index FAISS dari potongan.json memakai nomic.
"""

import faiss

from data.rag_sesi11 import BERKAS_INDEX, embed, potongan

vector = embed([p['teks'] for p in potongan], "search_document: ")
index = faiss.IndexFlatIP(vector.shape[1])
index.add(vector)
faiss.write_index(index, str(BERKAS_INDEX))
print(f"Selesai: {index.ntotal} vector, dimensi {index.d}")