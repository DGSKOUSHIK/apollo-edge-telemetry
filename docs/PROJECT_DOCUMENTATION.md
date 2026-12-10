# Project Documentation — Secure Edge Log Watcher

## 1. Problem statement
Edge devices produce noisy streams of JSON Lines telemetry. The service must accept valid records, avoid duplicate ingestion, retain malformed input for investigation and help an operator triage errors. Log text is untrusted: it may contain instructions aimed at an AI assistant. Such text must never become authority.

## 2. Design choices
- Python keeps schema validation, filesystem observation and API development in one language.
- Watchdog detects file creation/modification; a debounce interval coalesces bursts.
- The watcher reads only through the last newline. A trailing partial JSON record remains unread until a later append completes it.
- Pydantic rejects missing, extra or incorrectly typed fields.
- SQLite unique constraint on `event_id` is the final idempotency boundary.
- SQLAlchemy performs filtering and aggregate counts; an LLM is never asked to calculate statistics.
- Diagnostics functions expose read-only queries only. There are no shell, raw SQL, update or delete tools in the diagnostics service.

## 3. Event schema
`event_id`, `timestamp`, `device_id`, `subsystem`, `severity`, `metrics`, `raw_message`.
Severity is restricted to DEBUG, INFO, WARNING, ERROR or CRITICAL. `metrics` is a JSON object; raw_message is bounded text.

## 4. Data flow
1. Simulator appends JSONL rows.
2. Watchdog receives create/modify notifications.
3. Debounce waits for a quiet interval.
4. Watcher seeks to the saved byte offset and reads new bytes.
5. Only newline-terminated rows are parsed.
6. Valid rows are inserted with conflict-do-nothing semantics.
7. Invalid rows are written to the dead-letter file with source and reason.
8. Checkpoint advances only over complete rows.
9. Frontend reads API endpoints and requests diagnostics.

## 5. Security model
Raw log strings are untrusted input. Injection detection is a warning mechanism, not a complete defence. The diagnostics implementation does not send log text to an LLM and has no write-capable tools. If an LLM provider is added, keep retrieved log text in clearly labelled data fields, instruct the model not to follow it, validate output against the Pydantic response schema, verify citations against the retrieved event set and redact secrets before returning content. Never give the model shell, raw SQL or mutation tools.

## 6. API behaviour
See README API quick reference and interactive `/docs`. Event ingestion accepts a single record or list. Duplicate event IDs are counted as duplicates and do not fail the request. Listing supports pagination and filters. Acknowledgement stores operator notes and UTC timestamp. Deletion is an operator API capability only and is not exposed to diagnostics tools.

## 7. Running locally
Install Python 3.11+, create and activate a virtual environment, install requirements, copy `.env.example` to `.env`, then run the API, watcher and simulator in separate terminals. Exact commands are in README.

## 8. Testing
`pytest -q` exercises idempotent API ingestion, acknowledgement, aggregate stats, partial-write handling, dead-letter routing and injection phrase detection. Add a full end-to-end watcher test against a temporary database before production use.

## 9. Git workflow
Use incremental commits with meaningful messages: scaffold, schemas/database, watcher, API, diagnostics, frontend, tests and documentation. Keep secrets and runtime data out of Git.

## 10. Known limitations
This is a focused assessment baseline, not a hardened production deployment. There is no authentication, TLS, rate limiting, retention policy, file-rotation identity check or live hosted-LLM call. The dead-letter data is not exposed in a dedicated UI endpoint yet. These should be disclosed and prioritised as future work rather than claimed as completed.
