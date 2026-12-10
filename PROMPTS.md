# Development prompt log

This file records the project-building direction for transparency. Update it with the actual prompts and debugging steps used during your implementation.

1. Scaffold a modular FastAPI + SQLite telemetry application with Pydantic event validation.
2. Implement a debounced JSONL file watcher that only consumes complete lines and checkpoints byte offsets.
3. Add idempotent event ingestion, filtering, acknowledgement, deletion and deterministic statistics.
4. Add a read-only diagnostics service with prompt-injection detection for untrusted log text.
5. Build a lightweight HTML/CSS/JavaScript operations console.
6. Add pytest coverage for API idempotency, acknowledgements, watcher partial writes and injection phrase detection.
7. Run the test suite, inspect failures and record any fixes made before submission.

Replace or supplement these entries with the exact prompts actually used if required by the assessment.
