# Secure Edge Log Watcher

A local-first telemetry ingestion and diagnostics demonstration built with FastAPI, SQLite, Watchdog, Pydantic and vanilla JavaScript.

## Features
- Watches `edge_logs/*.jsonl`, processes complete newline-terminated records and debounces file activity.
- Validates event shape with Pydantic; malformed rows are routed to `dead_letter.jsonl`.
- Persists events with database-level uniqueness on `event_id`.
- Exposes filterable event APIs, acknowledgement, deletion, health and deterministic SQL statistics.
- Provides a read-only diagnostics baseline that detects common prompt-injection phrases in retrieved log text.
- Includes a synthetic edge-log generator and pytest suite.

## Requirements
Python 3.11+ recommended.

## Local setup
```bash
python -m venv .venv
# macOS/Linux
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env
```

## Run the application
Terminal 1:
```bash
uvicorn app.main:app --reload
```
Open http://127.0.0.1:8000 and API docs at http://127.0.0.1:8000/docs.

Terminal 2:
```bash
python -m app.watcher
```
Terminal 3:
```bash
python scripts/simulate_edge.py --count 30
```

## Tests
```bash
pytest -q
```

## Important implementation note
The included diagnostics implementation is deterministic and read-only. It does **not** call a hosted LLM by default. This keeps the baseline safe, reproducible and runnable without an API key. The assessment allows free LLM options, but a provider adapter, response validation and citation verification should be added and tested before describing the system as a live LLM-powered agent. The current service demonstrates the permission boundary and injection detection, not a production-grade prompt-injection-proof LLM.

## API quick reference
- `POST /api/v1/events` — ingest one event or a batch.
- `GET /api/v1/events` — list/filter events (`limit`, `offset`, `device_id`, `severity`, `acknowledged`).
- `GET /api/v1/events/{event_id}` — inspect one event.
- `PATCH /api/v1/events/{event_id}/ack` — acknowledge with notes.
- `DELETE /api/v1/events/{event_id}` — delete a record.
- `GET /api/v1/stats` and `GET /health` — system status.
- `POST /api/v1/diagnostics/query` — read-only diagnostics response.

## GitHub publication
Create a new empty public repository. Then:
```bash
git init
git add .
git commit -m "chore: scaffold telemetry service"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/secure-edge-log-watcher.git
git push -u origin main
```
Continue with smaller commits for watcher, API, diagnostics, frontend and tests. Do not commit `.env`, database files or generated log files.

## Limitations and next steps
- The watcher checkpoint stores byte offsets by resolved path. If a file is truncated or replaced in place, delete its checkpoint entry or add inode/size reconciliation before production use.
- The dead-letter file is append-only and is summarized by count; a paginated dead-letter inspection API is a useful next enhancement.
- The UI is a local operations console and has no authentication. Do not expose it publicly without authentication, authorization, TLS and rate limiting.
- Prompt-injection phrase detection is heuristic. Stronger isolation requires treating log content as data, constrained structured outputs, citation checks, redaction and adversarial tests.
- The file watcher runs as a separate process; it is not automatically started by the API server.
