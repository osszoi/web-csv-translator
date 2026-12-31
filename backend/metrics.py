from prometheus_client import Counter, Gauge

# ---- Worker fleet (aggregates — useful for quick status panels) ----
workers_total = Gauge("csv_translator_workers_total", "Total connected workers")
workers_busy = Gauge("csv_translator_workers_busy", "Workers currently processing a chunk")
workers_idle = Gauge("csv_translator_workers_idle", "Workers waiting for work")

# Info metric: one series per worker while connected, value always 1.
# Join this with rate() on rows_translated in Grafana to enrich with system specs.
worker_info = Gauge(
    "csv_translator_worker_info",
    "Worker metadata — value=1 while connected",
    ["worker_id", "name", "ip", "os", "cpu", "cpu_count", "ram_gb"],
)

# Per-worker busyness (changes each time a chunk is assigned / returned)
worker_is_busy = Gauge(
    "csv_translator_worker_is_busy",
    "1 if processing a chunk, 0 if idle",
    ["worker_id", "name", "ip"],
)

# ---- Translation throughput ----
# Use rate(csv_translator_words_translated_total[2m])*60 for words/min per worker.
words_translated = Counter(
    "csv_translator_words_translated_total",
    "Source words translated",
    ["worker_id", "name", "ip", "source_lang", "target_lang", "phase"],
)

# ---- Chunk reliability ----
chunks_timed_out = Counter(
    "csv_translator_chunks_timed_out_total",
    "Chunks that timed out and were reassigned to another worker",
    ["worker_id", "name", "ip", "source_lang", "target_lang"],
)

# ---- Jobs ----
jobs_completed = Counter(
    "csv_translator_jobs_completed_total",
    "Translation jobs completed successfully",
    ["source_lang", "target_lang", "pivot"],
)
jobs_queued = Gauge("csv_translator_jobs_queued", "Jobs waiting in queue")

# ---- Active job state ----
active_chunks_total = Gauge(
    "csv_translator_active_job_chunks_total",
    "Total chunks in the active job (0 = no active job)",
)
active_chunks_done = Gauge(
    "csv_translator_active_job_chunks_done",
    "Completed chunks in the active job",
)
active_job_phase = Gauge(
    "csv_translator_active_job_phase",
    "Current phase of the active job (0 = no active job, 1 or 2 for pivot)",
)
