import asyncio
import json
import os
import time
import uuid
from dataclasses import dataclass, field
from typing import Optional

import metrics
from fastapi import WebSocket

PING_INTERVAL = int(os.getenv("WORKER_PING_INTERVAL", "30"))

# label key order must match the metric definitions in metrics.py
_INFO_LABEL_KEYS = ["worker_id", "name", "ip", "os", "cpu", "cpu_count", "ram_gb"]
_STATUS_LABEL_KEYS = ["worker_id", "name", "ip"]


@dataclass
class Worker:
    worker_id: str
    ws: WebSocket
    name: str
    system: dict
    ip: str
    connected_at: float
    last_pong: float
    status: str  # "available" | "busy"
    current_chunk_id: Optional[str]
    rows_processed: int
    processing_time: float
    info_labels: dict = field(default_factory=dict)
    status_labels: dict = field(default_factory=dict)


class WorkerManager:
    def __init__(self):
        self._workers: dict[str, Worker] = {}
        self._lock = asyncio.Lock()
        self._ping_task: Optional[asyncio.Task] = None
        self._on_worker_available = None

    def set_on_worker_available(self, callback):
        self._on_worker_available = callback

    async def start(self):
        self._ping_task = asyncio.create_task(self._ping_loop())

    async def stop(self):
        if self._ping_task:
            self._ping_task.cancel()

    async def connect(self, ws: WebSocket, name: str, system: dict, ip: str) -> str:
        worker_id = str(uuid.uuid4())
        now = time.time()

        info_labels = {
            "worker_id": worker_id,
            "name": name,
            "ip": ip,
            "os": system.get("os", ""),
            "cpu": system.get("cpu", ""),
            "cpu_count": str(system.get("cpu_count", "")),
            "ram_gb": str(system.get("ram_gb", "")),
        }
        status_labels = {"worker_id": worker_id, "name": name, "ip": ip}

        async with self._lock:
            self._workers[worker_id] = Worker(
                worker_id=worker_id,
                ws=ws,
                name=name,
                system=system,
                ip=ip,
                connected_at=now,
                last_pong=now,
                status="available",
                current_chunk_id=None,
                rows_processed=0,
                processing_time=0.0,
                info_labels=info_labels,
                status_labels=status_labels,
            )

        metrics.worker_info.labels(**info_labels).set(1)
        metrics.worker_is_busy.labels(**status_labels).set(0)
        self._update_worker_metrics()
        print(f"[workers] '{name}' ({worker_id[:8]}) connected from {ip}", flush=True)
        return worker_id

    async def disconnect(self, worker_id: str) -> Optional[str]:
        async with self._lock:
            worker = self._workers.pop(worker_id, None)
        if not worker:
            return None

        try:
            metrics.worker_info.remove(*[worker.info_labels[k] for k in _INFO_LABEL_KEYS])
            metrics.worker_is_busy.remove(*[worker.status_labels[k] for k in _STATUS_LABEL_KEYS])
        except KeyError:
            pass

        self._update_worker_metrics()
        print(f"[workers] '{worker.name}' ({worker_id[:8]}) disconnected", flush=True)
        return worker.current_chunk_id

    async def get_available_worker_id(self) -> Optional[str]:
        async with self._lock:
            for wid, w in self._workers.items():
                if w.status == "available":
                    return wid
        return None

    async def assign_chunk(self, worker_id: str, message: dict, chunk_id: str) -> bool:
        async with self._lock:
            worker = self._workers.get(worker_id)
            if not worker or worker.status != "available":
                return False
            worker.status = "busy"
            worker.current_chunk_id = chunk_id
            status_labels = worker.status_labels

        try:
            await worker.ws.send_text(json.dumps(message))
            metrics.worker_is_busy.labels(**status_labels).set(1)
            self._update_worker_metrics()
            return True
        except Exception as e:
            print(f"[workers] failed to send to {worker_id[:8]}: {e}", flush=True)
            async with self._lock:
                w = self._workers.get(worker_id)
                if w:
                    w.status = "available"
                    w.current_chunk_id = None
            metrics.worker_is_busy.labels(**status_labels).set(0)
            self._update_worker_metrics()
            return False

    async def mark_available(
        self,
        worker_id: str,
        rows_count: int,
        elapsed: float,
        source_lang: str = "",
        target_lang: str = "",
        phase: int = 0,
        word_count: int = 0,
    ):
        status_labels = None
        async with self._lock:
            worker = self._workers.get(worker_id)
            if not worker:
                return
            status_labels = worker.status_labels
            worker.status = "available"
            worker.current_chunk_id = None
            if rows_count > 0:
                worker.rows_processed += rows_count
                worker.processing_time += elapsed

        metrics.worker_is_busy.labels(**status_labels).set(0)

        if word_count > 0 and source_lang:
            metrics.words_translated.labels(
                worker_id=status_labels["worker_id"],
                name=status_labels["name"],
                ip=status_labels["ip"],
                source_lang=source_lang,
                target_lang=target_lang,
                phase=str(phase),
            ).inc(word_count)

        self._update_worker_metrics()

        if self._on_worker_available:
            asyncio.create_task(self._on_worker_available())

    async def on_pong(self, worker_id: str):
        async with self._lock:
            w = self._workers.get(worker_id)
            if w:
                w.last_pong = time.time()

    def get_worker_labels(self, worker_id: str) -> dict:
        """Returns {worker_id, name, ip} for a connected worker, or unknowns if gone."""
        w = self._workers.get(worker_id)
        if w:
            return w.status_labels.copy()
        return {"worker_id": worker_id, "name": "unknown", "ip": "unknown"}

    def get_all_workers_info(self) -> list[dict]:
        result = []
        for wid, w in self._workers.items():
            rate = (w.rows_processed / w.processing_time * 60) if w.processing_time > 0 else 0
            result.append({
                "worker_id": wid,
                "name": w.name,
                "system": w.system,
                "ip": w.ip,
                "status": w.status,
                "connected_at": w.connected_at,
                "rows_processed": w.rows_processed,
                "rows_per_minute": round(rate, 1),
                "current_chunk_id": w.current_chunk_id,
            })
        return result

    def _update_worker_metrics(self):
        workers = list(self._workers.values())
        busy = sum(1 for w in workers if w.status == "busy")
        metrics.workers_total.set(len(workers))
        metrics.workers_busy.set(busy)
        metrics.workers_idle.set(len(workers) - busy)

    async def _ping_loop(self):
        while True:
            await asyncio.sleep(PING_INTERVAL)
            async with self._lock:
                workers = list(self._workers.values())

            now = time.time()
            for w in workers:
                if now - w.last_pong > PING_INTERVAL * 3:
                    print(f"[workers] '{w.name}' ({w.worker_id[:8]}) unresponsive, closing", flush=True)
                    try:
                        await w.ws.close()
                    except Exception:
                        pass
                    continue
                try:
                    await w.ws.send_text(json.dumps({"type": "ping"}))
                except Exception:
                    pass


worker_manager = WorkerManager()
