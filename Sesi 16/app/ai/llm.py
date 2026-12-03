"""Satu pintu untuk semua panggilan Ollama."""

import langsmith as ls
import ollama

from app.config import MODEL

client = ollama.Client()  # otomatis membaca env OLLAMA_HOST


@ls.traceable(run_type="llm", name="ollama_chat")
def chat(messages, effort="low", tools=None):
    resp = client.chat(model=MODEL, messages=messages, think=effort, tools=tools)
    run = ls.get_current_run_tree()
    if run is not None:
        masuk = resp.prompt_eval_count or 0
        keluar = resp.eval_count or 0
        run.set(
            metadata={"ls_provider": "ollama", "ls_model_name": MODEL},
            usage_metadata={
                "input_tokens": masuk,
                "output_tokens": keluar,
                "total_tokens": masuk + keluar,
            },
        )
    return resp


def tanya(prompt, effort="low"):
    resp = chat([{"role": "user", "content": prompt}], effort)
    return (resp.message.content or "").strip()


def stream(prompt, effort="low"):
    for chunk in client.chat(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        think=effort,
        stream=True,
    ):
        if chunk.message.content:
            yield chunk.message.content