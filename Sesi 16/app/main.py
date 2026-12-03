"""
API layer: endpoint saja, tanpa logika AI.

13.4 LLM Integration: API yang production-ready.

main.py hanya mengenal tiga fungsi dari app/ai/adapter.py. Ia tidak tahu
bahwa di belakangnya ada LangGraph, RAG, atau prompt apa pun.

Setiap response punya bentuk yang sama:
    berhasil  {"status": "ok",    "data": ...}
    gagal     {"status": "error", "pesan": "...", "detail": [...] (opsional)}

Di kelas, /ask ditulis dua kali untuk demo sync vs async:
  1. `hasil = answer_question(data.pertanyaan)` di dalam async def (blocking);
  2. `hasil = await asyncio.to_thread(answer_question, data.pertanyaan)`.
File ini berisi hasil akhirnya, versi 2.

Jalankan dari folder 13-4_layanan_ai/:

    uvicorn app.main:app --reload
"""

import asyncio
import json

import langsmith as ls

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, StreamingResponse

from app import cache
from app.schemas import Pesanan, Pertanyaan, Teks
from app.ai.adapter import (
    answer_question,
    summarize_text,
    classify_text,
    stream_summarize,
)

app = FastAPI()


def error_response(status_code, pesan, detail=None):
    """Bentuk response error yang selalu sama."""
    isi = {"status": "error", "pesan": pesan}
    if detail is not None:
        isi["detail"] = detail
    return JSONResponse(status_code=status_code, content=isi)


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    """Request yang ditolak Pydantic tetap 422, tetapi kini memakai bentuk yang sama."""
    detail = [
        {
            "field": ".".join(str(bagian) for bagian in err["loc"][1:]) or "body",
            "masalah": err["msg"],
        }
        for err in exc.errors()
    ]
    return error_response(422, "Input tidak sesuai format.", detail)


# ---------------------------------------------------------------------------
# 13.1 dan 13.3
# ---------------------------------------------------------------------------


@app.get("/")
def hello():
    return {"status": "ok", "data": {"pesan": "Hello, AI Engineer!"}}


@app.post("/pesan")
def create_order(data: Pesanan):
    return {"status": "ok", "data": data}


# ---------------------------------------------------------------------------
# 13.4 Endpoint AI: membungkus AI logic layer, tidak menulis ulang
# ---------------------------------------------------------------------------


@app.post("/ask")
@ls.traceable(run_type="chain", name="ask")
async def ask(data: Pertanyaan):
    # 16.2: semantic cache untuk pertanyaan yang mirip/berulang.
    hit = cache.cache_get(data.pertanyaan)
    run = ls.get_current_run_tree()
    if hit is not None:
        if run is not None:
            run.extra = run.extra or {}
            run.extra.setdefault("metadata", {})["cache_hit"] = True
        return {"status": "ok", "data": json.loads(hit)}
    if run is not None:
        run.extra = run.extra or {}
        run.extra.setdefault("metadata", {})["cache_hit"] = False
    try:
        hasil = await asyncio.to_thread(answer_question, data.pertanyaan)
    except Exception as e:
        return error_response(503, f"LLM gagal menjawab: {type(e).__name__}")
    if hasil.get("intent") != "stub":
        cache.cache_set(data.pertanyaan, json.dumps(hasil, ensure_ascii=False))
    return {"status": "ok", "data": hasil}


@app.post("/summarize")
async def summarize(data: Teks):
    try:
        hasil = await asyncio.to_thread(summarize_text, data.teks)
    except Exception as e:
        return error_response(503, f"LLM gagal meringkas: {type(e).__name__}")
    return {"status": "ok", "data": hasil}


@app.post("/summarize/stream")
def summarize_stream(data: Teks):
    # 16.1: streaming response (Server-Sent Events) untuk teks panjang.
    def frame():
        for token in stream_summarize(data.teks):
            yield f"data: {json.dumps(token)}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(frame(), media_type="text/event-stream")


@app.post("/summarize/batch")
async def summarize_batch(items: list[Teks]):
    # 16.3: proses massal dengan batas concurrency.
    sem = asyncio.Semaphore(5)

    async def one(item):
        async with sem:
            return await asyncio.to_thread(summarize_text, item.teks)

    hasil = await asyncio.gather(*(one(i) for i in items), return_exceptions=True)
    data = []
    for item, h in zip(items, hasil):
        if isinstance(h, Exception):
            data.append(
                {"teks": item.teks, "status": "error", "pesan": type(h).__name__}
            )
        else:
            data.append({"teks": item.teks, "status": "ok", **h})
    return {"status": "ok", "data": data}


@app.post("/analyze")
async def analyze(data: Teks):
    try:
        hasil = await asyncio.to_thread(classify_text, data.teks)
    except Exception as e:
        return error_response(503, f"LLM gagal menganalisis: {type(e).__name__}")
    return {"status": "ok", "data": hasil}


@app.get("/error500")
@ls.traceable(run_type="chain", name="error500")
def error500():
    raise RuntimeError("Endpoint uji: error 500 yang disengaja.")
