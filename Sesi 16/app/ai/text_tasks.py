"""AI logic layer untuk /summarize dan /analyze."""

from app.ai import llm
from app.config import pilih_effort

PROMPT_SUMMARIZE = """Ringkas teks berikut dalam maksimal tiga kalimat Bahasa Indonesia.
Jangan menambah informasi yang tidak ada di teks.

TEKS:
{teks}"""

PROMPT_CLASSIFY = """Klasifikasikan pesan nasabah ke SATU label: keluhan, pertanyaan, atau pujian.
Jawab dengan satu kata saja.

Pesan: Klaim saya sudah dua minggu belum diproses, ini keterlaluan.
Label: keluhan

Pesan: Apakah polis saya menanggung rawat jalan?
Label: pertanyaan

Pesan: Terima kasih, agennya sangat membantu kemarin.
Label: pujian

Pesan: {teks}
Label:"""

VALID_LABELS = {"keluhan", "pertanyaan", "pujian"}


def summarize_text(teks):
    prompt = PROMPT_SUMMARIZE.format(teks=teks)
    return {"ringkasan": llm.tanya(prompt, pilih_effort(teks))}


def stream_summarize(teks):
    yield from llm.stream(PROMPT_SUMMARIZE.format(teks=teks), pilih_effort(teks))


def classify_text(teks):
    kata = llm.tanya(PROMPT_CLASSIFY.format(teks=teks)).lower().split()
    label = kata[0].strip(".,:*") if kata else ""
    if label not in VALID_LABELS:
        label = "tidak_diketahui"
    return {"label": label}