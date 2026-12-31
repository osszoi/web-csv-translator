import asyncio
import csv
import io
import os
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import metrics
from mailer import send_ready_email

GENERATED_DIR = Path(os.getenv("GENERATED_DIR", "/app/generated"))
BASE_URL = os.getenv("BASE_URL", "http://localhost:8000")
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "10"))
CHUNK_TIMEOUT = int(os.getenv("CHUNK_TIMEOUT", "120"))


@dataclass
class Chunk:
    chunk_id: str
    job_id: str
    rows: list
    source_lang: str
    target_lang: str
    columns: list
    word_count: int = 0
    status: str = "pending"  # pending | assigned | done
    assigned_to: Optional[str] = None
    assigned_at: Optional[float] = None
    result: Optional[list] = None


@dataclass
class TranslationJob:
    job_id: str
    email: str
    source_lang: str
    target_lang: str
    columns: list
    delimiter: str
    fieldnames: list
    all_rows: list
    pivot: bool = False
    phase: int = 1
    chunks: dict = field(default_factory=dict)
    chunk_order: list = field(default_factory=list)
    status: str = "queued"


class JobTracker:
    def __init__(self):
        self._queue: list[TranslationJob] = []
        self._active_job: Optional[TranslationJob] = None
        self._timeout_tasks: dict[str, asyncio.Task] = {}
        self._lock = asyncio.Lock()
        self._dispatch_lock = asyncio.Lock()
        self._worker_manager = None

    def set_worker_manager(self, wm):
        self._worker_manager = wm

    def create_job(
        self,
        job_id: str,
        email: str,
        source_lang: str,
        target_lang: str,
        columns: list,
        rows: list,
        fieldnames: list,
        delimiter: str,
    ) -> TranslationJob:
        pivot = source_lang != "en" and target_lang != "en" and source_lang != target_lang

        if source_lang == target_lang or not rows:
            return TranslationJob(
                job_id=job_id,
                email=email,
                source_lang=source_lang,
                target_lang=target_lang,
                columns=columns,
                delimiter=delimiter,
                fieldnames=fieldnames,
                all_rows=rows,
                pivot=False,
                chunks={},
                chunk_order=[],
            )

        phase1_target = "en" if pivot else target_lang
        chunks, order = self._create_chunks(job_id, rows, source_lang, phase1_target, columns)

        return TranslationJob(
            job_id=job_id,
            email=email,
            source_lang=source_lang,
            target_lang=target_lang,
            columns=columns,
            delimiter=delimiter,
            fieldnames=fieldnames,
            all_rows=rows,
            pivot=pivot,
            chunks=chunks,
            chunk_order=order,
        )

    async def enqueue(self, job: TranslationJob):
        async with self._lock:
            self._queue.append(job)
            should_start = self._active_job is None

        metrics.jobs_queued.inc()
        if should_start:
            await self._start_next()

    async def _start_next(self):
        async with self._lock:
            if not self._queue:
                self._active_job = None
                return
            job = self._queue.pop(0)
            job.status = "processing"
            self._active_job = job

        metrics.jobs_queued.dec()
        metrics.active_chunks_total.set(len(job.chunks))
        metrics.active_chunks_done.set(0)
        metrics.active_job_phase.set(job.phase)

        print(
            f"[jobs] starting {job.job_id[:8]} ({job.source_lang}→{job.target_lang}"
            f"{', pivot' if job.pivot else ''}, {len(job.all_rows)} rows)",
            flush=True,
        )

        if not job.chunks:
            await self._finish_job(job, job.all_rows)
            return

        await self.dispatch_pending()

    async def dispatch_pending(self):
        async with self._dispatch_lock:
            job = self._active_job
            if not job:
                return

            for chunk in list(job.chunks.values()):
                if chunk.status != "pending":
                    continue
                wid = await self._worker_manager.get_available_worker_id()
                if not wid:
                    break

                msg = {
                    "type": "work",
                    "chunk_id": chunk.chunk_id,
                    "job_id": chunk.job_id,
                    "rows": chunk.rows,
                    "source_lang": chunk.source_lang,
                    "target_lang": chunk.target_lang,
                    "columns": chunk.columns,
                }
                assigned = await self._worker_manager.assign_chunk(wid, msg, chunk.chunk_id)
                if assigned:
                    chunk.status = "assigned"
                    chunk.assigned_to = wid
                    chunk.assigned_at = time.time()
                    self._timeout_tasks[chunk.chunk_id] = asyncio.create_task(
                        self._chunk_timeout(chunk.chunk_id)
                    )
                    print(f"[jobs] chunk {chunk.chunk_id[:8]} → worker {wid[:8]}", flush=True)

    async def on_chunk_result(self, chunk_id: str, job_id: str, worker_id: str, rows: list, elapsed: float):
        job = self._active_job
        if not job or job.job_id != job_id:
            await self._worker_manager.mark_available(worker_id, 0, 0)
            return

        chunk = job.chunks.get(chunk_id)
        if not chunk or chunk.status == "done" or chunk.assigned_to != worker_id:
            # stale result (chunk reassigned or already done)
            await self._worker_manager.mark_available(worker_id, 0, 0)
            return

        task = self._timeout_tasks.pop(chunk_id, None)
        if task:
            task.cancel()

        chunk.status = "done"
        chunk.result = rows

        await self._worker_manager.mark_available(
            worker_id, len(rows), elapsed,
            source_lang=chunk.source_lang,
            target_lang=chunk.target_lang,
            phase=job.phase,
            word_count=chunk.word_count,
        )
        metrics.active_chunks_done.set(sum(1 for c in job.chunks.values() if c.status == "done"))
        print(f"[jobs] chunk {chunk_id[:8]} done ({len(rows)} rows, {elapsed:.1f}s)", flush=True)

        await self._check_phase_complete(job)

    async def on_chunk_error(self, chunk_id: str, job_id: str, worker_id: str, error: str):
        print(f"[jobs] chunk {chunk_id[:8]} error from {worker_id[:8]}: {error}", flush=True)
        await self._requeue_chunk(chunk_id, job_id, worker_id)

    async def on_worker_disconnected(self, chunk_id: Optional[str]):
        if not chunk_id:
            return
        job = self._active_job
        if not job:
            return
        chunk = job.chunks.get(chunk_id)
        if not chunk or chunk.status != "assigned":
            return

        task = self._timeout_tasks.pop(chunk_id, None)
        if task:
            task.cancel()

        chunk.status = "pending"
        chunk.assigned_to = None
        chunk.assigned_at = None
        print(f"[jobs] chunk {chunk_id[:8]} requeued (worker disconnected)", flush=True)
        await self.dispatch_pending()

    async def _requeue_chunk(self, chunk_id: str, job_id: str, worker_id: str):
        job = self._active_job
        if not job or job.job_id != job_id:
            await self._worker_manager.mark_available(worker_id, 0, 0)
            return

        chunk = job.chunks.get(chunk_id)
        if chunk and chunk.status == "assigned":
            task = self._timeout_tasks.pop(chunk_id, None)
            if task:
                task.cancel()
            chunk.status = "pending"
            chunk.assigned_to = None
            chunk.assigned_at = None

        await self._worker_manager.mark_available(worker_id, 0, 0)
        await self.dispatch_pending()

    async def _chunk_timeout(self, chunk_id: str):
        await asyncio.sleep(CHUNK_TIMEOUT)

        job = self._active_job
        if not job:
            return

        chunk = job.chunks.get(chunk_id)
        if not chunk or chunk.status != "assigned":
            return

        timed_out_worker_id = chunk.assigned_to
        worker_labels = self._worker_manager.get_worker_labels(timed_out_worker_id)

        print(
            f"[jobs] chunk {chunk_id[:8]} timed out (worker {(timed_out_worker_id or '')[:8]} still processing, will reassign)",
            flush=True,
        )
        chunk.status = "pending"
        chunk.assigned_to = None
        chunk.assigned_at = None

        metrics.chunks_timed_out.labels(
            worker_id=worker_labels["worker_id"],
            name=worker_labels["name"],
            ip=worker_labels["ip"],
            source_lang=chunk.source_lang,
            target_lang=chunk.target_lang,
        ).inc()

        # worker stays "busy" — when it eventually sends the result, on_chunk_result will
        # reject it as stale and mark the worker available then
        await self.dispatch_pending()

    async def _check_phase_complete(self, job: TranslationJob):
        if any(c.status != "done" for c in job.chunks.values()):
            return

        if job.phase == 1 and job.pivot:
            phase1_rows = self._assemble_rows(job)
            job.phase = 2
            job.chunks, job.chunk_order = self._create_chunks(
                job.job_id, phase1_rows, "en", job.target_lang, job.columns
            )
            metrics.active_chunks_total.set(len(job.chunks))
            metrics.active_chunks_done.set(0)
            metrics.active_job_phase.set(2)
            print(f"[jobs] {job.job_id[:8]} phase 1 done → phase 2 (en→{job.target_lang})", flush=True)
            await self.dispatch_pending()
        else:
            final_rows = self._assemble_rows(job)
            await self._finish_job(job, final_rows)

    async def _finish_job(self, job: TranslationJob, rows: list):
        content = self._rows_to_csv(rows, job.fieldnames, job.delimiter)
        out_path = GENERATED_DIR / f"{job.job_id}.csv"
        out_path.write_bytes(content)

        url = f"{BASE_URL}/files/{job.job_id}"
        try:
            await asyncio.to_thread(send_ready_email, job.email, url)
        except Exception as e:
            # the file is ready anyway, and raising here would block every job after this one
            print(f"[jobs] {job.job_id[:8]} email failed: {e}", flush=True)

        job.status = "done"
        metrics.jobs_completed.labels(
            source_lang=job.source_lang,
            target_lang=job.target_lang,
            pivot=str(job.pivot).lower(),
        ).inc()
        metrics.active_chunks_total.set(0)
        metrics.active_chunks_done.set(0)
        metrics.active_job_phase.set(0)
        print(f"[jobs] {job.job_id[:8]} complete → {url}", flush=True)

        await self._start_next()

    def _assemble_rows(self, job: TranslationJob) -> list:
        rows = []
        for chunk_id in job.chunk_order:
            rows.extend(job.chunks[chunk_id].result or [])
        return rows

    def _rows_to_csv(self, rows: list, fieldnames: list, delimiter: str) -> bytes:
        out = io.StringIO()
        writer = csv.DictWriter(out, fieldnames=fieldnames, delimiter=delimiter, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
        return out.getvalue().encode("utf-8")

    def _create_chunks(self, job_id: str, rows: list, source_lang: str, target_lang: str, columns: list):
        chunks = {}
        order = []
        cols = set(columns)
        for i in range(0, len(rows), CHUNK_SIZE):
            chunk_rows = rows[i : i + CHUNK_SIZE]
            word_count = sum(
                len(str(v).split())
                for row in chunk_rows
                for k, v in row.items()
                if k in cols and v
            )
            chunk_id = str(uuid.uuid4())
            chunks[chunk_id] = Chunk(
                chunk_id=chunk_id,
                job_id=job_id,
                rows=chunk_rows,
                source_lang=source_lang,
                target_lang=target_lang,
                columns=columns,
                word_count=word_count,
            )
            order.append(chunk_id)
        return chunks, order

    def get_status(self) -> dict:
        active = None
        if self._active_job:
            j = self._active_job
            chunks = list(j.chunks.values())
            active = {
                "job_id": j.job_id,
                "email": j.email,
                "source_lang": j.source_lang,
                "target_lang": j.target_lang,
                "phase": j.phase,
                "pivot": j.pivot,
                "status": j.status,
                "chunks_total": len(chunks),
                "chunks_done": sum(1 for c in chunks if c.status == "done"),
                "chunks_assigned": sum(1 for c in chunks if c.status == "assigned"),
                "chunks_pending": sum(1 for c in chunks if c.status == "pending"),
            }
        return {
            "active_job": active,
            "queued_jobs": len(self._queue),
        }


job_tracker = JobTracker()
