import hmac
import json
import os
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from csv_processor import parse_csv
from job_tracker import job_tracker
from worker_manager import worker_manager

GENERATED_DIR = Path(os.getenv("GENERATED_DIR", "/app/generated"))
WORKER_TOKEN = os.getenv("WORKER_TOKEN", "")
if not WORKER_TOKEN:
    raise SystemExit("WORKER_TOKEN is not set, see .env.example")


@asynccontextmanager
async def lifespan(app: FastAPI):
    GENERATED_DIR.mkdir(parents=True, exist_ok=True)
    job_tracker.set_worker_manager(worker_manager)
    worker_manager.set_on_worker_available(job_tracker.dispatch_pending)
    await worker_manager.start()
    yield
    await worker_manager.stop()


app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/api/translate")
async def translate(
    file: UploadFile = File(...),
    email: str = Form(...),
    source_lang: str = Form(...),
    target_lang: str = Form(...),
    columns: str = Form(...),
):
    content = await file.read()
    try:
        selected_columns = json.loads(columns)
    except json.JSONDecodeError:
        raise HTTPException(400, "columns must be a JSON array")

    rows, fieldnames, delimiter = parse_csv(content)
    job_id = str(uuid.uuid4())

    job = job_tracker.create_job(
        job_id=job_id,
        email=email,
        source_lang=source_lang,
        target_lang=target_lang,
        columns=selected_columns,
        rows=rows,
        fieldnames=fieldnames,
        delimiter=delimiter,
    )
    await job_tracker.enqueue(job)
    return {"job_id": job_id}


@app.websocket("/ws/worker")
async def worker_endpoint(ws: WebSocket):
    sent = ws.headers.get("authorization", "")
    if not hmac.compare_digest(sent.encode(), f"Bearer {WORKER_TOKEN}".encode()):
        await ws.close(code=1008)
        return

    await ws.accept()

    try:
        reg = await ws.receive_json()
    except Exception:
        await ws.close()
        return

    if reg.get("type") != "register":
        await ws.close()
        return

    name = reg.get("name", "unknown")
    system = reg.get("system", {})
    ip = (
        ws.headers.get("x-real-ip")
        or ws.headers.get("x-forwarded-for", "").split(",")[0].strip()
        or (ws.client.host if ws.client else "unknown")
    )

    worker_id = await worker_manager.connect(ws, name, system, ip)
    await job_tracker.dispatch_pending()

    try:
        while True:
            data = await ws.receive_json()
            msg_type = data.get("type")

            if msg_type == "pong":
                await worker_manager.on_pong(worker_id)

            elif msg_type == "result":
                await job_tracker.on_chunk_result(
                    chunk_id=data.get("chunk_id"),
                    job_id=data.get("job_id"),
                    worker_id=worker_id,
                    rows=data.get("rows", []),
                    elapsed=data.get("elapsed", 0),
                )

            elif msg_type == "error":
                await job_tracker.on_chunk_error(
                    chunk_id=data.get("chunk_id"),
                    job_id=data.get("job_id"),
                    worker_id=worker_id,
                    error=data.get("error", "unknown error"),
                )

    except WebSocketDisconnect:
        pass
    except Exception as e:
        print(f"[ws] worker {worker_id[:8]} error: {e}", flush=True)
    finally:
        chunk_id = await worker_manager.disconnect(worker_id)
        await job_tracker.on_worker_disconnected(chunk_id)


@app.get("/api/status")
async def get_status():
    return {
        "workers": worker_manager.get_all_workers_info(),
        **job_tracker.get_status(),
    }


@app.get("/metrics")
async def get_metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/files/{file_id}")
async def get_file(file_id: str):
    if not file_id.replace("-", "").isalnum():
        raise HTTPException(400, "invalid file id")

    path = GENERATED_DIR / f"{file_id}.csv"
    if not path.exists():
        raise HTTPException(404, "file not found")

    return FileResponse(path, media_type="text/csv", filename=f"translated_{file_id}.csv")
