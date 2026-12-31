import asyncio
import json
import os
import platform
import time

import aiohttp
import psutil
import websockets

SERVER_URL = os.getenv("SERVER_URL", "ws://localhost:8000/ws/worker")
LIBRETRANSLATE_URL = os.getenv("LIBRETRANSLATE_URL", "http://libretranslate:5000")
WORKER_NAME = os.getenv("WORKER_NAME") or platform.node()
WORKER_TOKEN = os.getenv("WORKER_TOKEN", "")
_cpu = psutil.cpu_count(logical=False) or psutil.cpu_count() or 4
_LT_SEM = asyncio.Semaphore(_cpu * 2)


def get_system_info() -> dict:
    return {
        "cpu": platform.processor() or platform.machine(),
        "cpu_count": psutil.cpu_count(logical=False) or psutil.cpu_count(),
        "ram_gb": round(psutil.virtual_memory().total / (1024**3), 1),
        "os": f"{platform.system()} {platform.release()}",
    }


async def _translate_cell(session: aiohttp.ClientSession, text: str, source: str, target: str) -> str:
    if not text or not str(text).strip():
        return text
    for attempt in range(3):
        try:
            async with _LT_SEM:
                async with session.post(
                    f"{LIBRETRANSLATE_URL}/translate",
                    json={"q": str(text), "source": source, "target": target, "format": "text"},
                    timeout=aiohttp.ClientTimeout(total=30),
                ) as resp:
                    data = await resp.json()
                    return data["translatedText"]
        except Exception:
            if attempt == 2:
                return text
            await asyncio.sleep(1)
    return text


async def _translate_row(session: aiohttp.ClientSession, row: dict, columns_set: set, source: str, target: str) -> dict:
    tasks = {
        key: _translate_cell(session, value, source, target)
        for key, value in row.items()
        if key in columns_set and value and str(value).strip()
    }
    if not tasks:
        return dict(row)
    results = await asyncio.gather(*tasks.values())
    translated = dict(zip(tasks.keys(), results))
    return {k: translated.get(k, v) for k, v in row.items()}


async def _handle_work(ws, data: dict):
    chunk_id = data["chunk_id"]
    job_id = data["job_id"]
    rows = data["rows"]
    source_lang = data["source_lang"]
    target_lang = data["target_lang"]
    columns = data["columns"]

    print(f"[worker] chunk {chunk_id[:8]}: {len(rows)} rows ({source_lang}→{target_lang})", flush=True)
    start = time.time()

    try:
        columns_set = set(columns)
        async with aiohttp.ClientSession() as session:
            translated = await asyncio.gather(
                *[_translate_row(session, row, columns_set, source_lang, target_lang) for row in rows]
            )
        elapsed = time.time() - start
        print(f"[worker] chunk {chunk_id[:8]} done in {elapsed:.1f}s", flush=True)
        await ws.send(json.dumps({
            "type": "result",
            "chunk_id": chunk_id,
            "job_id": job_id,
            "rows": list(translated),
            "elapsed": elapsed,
        }))
    except Exception as e:
        print(f"[worker] chunk {chunk_id[:8]} failed: {e}", flush=True)
        await ws.send(json.dumps({
            "type": "error",
            "chunk_id": chunk_id,
            "job_id": job_id,
            "error": str(e),
        }))


async def run():
    system = get_system_info()
    print(
        f"[worker] '{WORKER_NAME}' | {system['cpu']} | {system['ram_gb']}GB | {system['os']}",
        flush=True,
    )
    print(f"[worker] server: {SERVER_URL}", flush=True)

    backoff = 5
    while True:
        try:
            async with websockets.connect(
                SERVER_URL, additional_headers={"Authorization": f"Bearer {WORKER_TOKEN}"}
            ) as ws:
                await ws.send(json.dumps({
                    "type": "register",
                    "name": WORKER_NAME,
                    "system": system,
                }))
                print(f"[worker] connected and registered, waiting for work", flush=True)
                backoff = 5

                async for raw in ws:
                    data = json.loads(raw)
                    msg_type = data.get("type")

                    if msg_type == "ping":
                        await ws.send(json.dumps({"type": "pong"}))

                    elif msg_type == "work":
                        # run in background so pings keep working during translation
                        asyncio.create_task(_handle_work(ws, data))

        except Exception as e:
            print(f"[worker] disconnected: {e}. Retrying in {backoff}s...", flush=True)
            await asyncio.sleep(backoff)
            backoff = min(backoff * 2, 60)


if __name__ == "__main__":
    asyncio.run(run())
