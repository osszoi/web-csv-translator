# CSV Translator

Translates the columns you choose of a CSV file and leaves the rest as they are. The translation runs offline, on your own machines, with [LibreTranslate](https://github.com/LibreTranslate/LibreTranslate).

A server splits each file into small groups of rows and hands them out to workers. A worker is any computer with Docker, and adding more makes a file finish sooner.

```mermaid
flowchart LR
  page[Web page] -->|CSV| server[Server]
  server <-->|rows, over WebSocket| w1[Worker 1]
  server <-->|rows, over WebSocket| w2[Worker 2]
  server -->|link to the file| mail[Email]
```

## Run the server

```bash
cp .env.example .env    # set WORKER_TOKEN, BASE_URL and the SMTP values
docker compose up --build
```

The web page is at http://localhost:3000. Without SMTP values the file is still translated, and its link appears in the server's log.

## Add a worker

On each machine, with the same `WORKER_TOKEN` as the server:

```bash
git clone https://github.com/osszoi/web-csv-translator.git
cd web-csv-translator/worker-client
cp .env.example .env    # set SERVER_URL and WORKER_TOKEN
./run.sh
```

`install.sh` does the same and also installs Docker on Linux if it's missing: `SERVER_URL=... WORKER_TOKEN=... ./install.sh`.

If the server runs on the same machine, `SERVER_URL` is `ws://host.docker.internal:8000/ws/worker`.

The first start downloads the language models, which can take 5 to 10 minutes. Set `LT_LOAD_ONLY=de,en,it` to download only those languages. Always include `en`.

`run.sh` uses the GPU when it finds an NVIDIA one. On a Mac, `run-native.sh` runs the worker without Docker.

## How it works

- **Languages:** when neither language is English, the file goes through English first, so it is translated twice.
- **Lost workers:** when a worker disconnects, its rows go back to the queue.
- **Slow workers:** after `CHUNK_TIMEOUT` seconds the rows go to another worker, and a late answer from the first one is ignored.
- **No workers:** the job waits until one connects.
- **Failed cells:** a cell that fails three times keeps its original text.
- **Jobs:** they run one at a time, in order. They live in memory, so restarting the server loses the ones that were not finished.

## Before you put it on the internet

- The web page has no login. Anyone who can open it can translate files and make the server send an email. Put it behind one.
- Workers receive the full rows, including the columns that are not translated. Only give the token to machines you trust.
- `/api/status` and `/metrics` show the name and IP address of each worker. Keep them private.
- Translated files stay in `generated/` until you delete them. Anyone with the link can download them.

## Configuration

| Variable | Default | What it does |
| --- | --- | --- |
| `WORKER_TOKEN` | | Workers must send it to connect. The server does not start without it. |
| `BASE_URL` | `http://localhost:8000` | Start of the link to the translated file. |
| `ALLOWED_HOST` | | Domain that serves the web page. |
| `CHUNK_SIZE` | `10` | Rows sent to a worker at a time. |
| `CHUNK_TIMEOUT` | `120` | Seconds before the rows go to another worker. |
| `WORKER_PING_INTERVAL` | `30` | Seconds between checks that a worker is alive. |
| `SMTP_*` | | Account that sends the email. |

Behind nginx, send `/api/`, `/files/` and `/ws/` to port 8000 and the rest to port 3000. `/ws/` needs the `Upgrade` and `Connection` headers and a long `proxy_read_timeout`.

## Metrics

`/metrics` has the data for Prometheus: workers connected and busy, words translated by each worker, groups of rows that timed out, and jobs waiting.

## License

MIT
