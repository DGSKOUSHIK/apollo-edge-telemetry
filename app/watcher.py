import json
import time
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from pydantic import ValidationError
from app.config import EDGE_LOG_DIR, DEAD_LETTER_PATH, CHECKPOINT_PATH
from app.database import SessionLocal
from app.services.ingestion import persist_event, write_dead_letter

class JsonlWatcher:
    """Polls file sizes after watchdog notifications; only complete newline-terminated rows are consumed."""
    def __init__(self, log_dir=EDGE_LOG_DIR, dead_letter=DEAD_LETTER_PATH, checkpoint=CHECKPOINT_PATH, debounce=0.35):
        self.log_dir, self.dead_letter, self.checkpoint = Path(log_dir), Path(dead_letter), Path(checkpoint)
        self.debounce = debounce
        self.pending = {}
        self.offsets = self._load_offsets()
        self.observer = None

    def _load_offsets(self):
        try:
            return json.loads(self.checkpoint.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError):
            return {}

    def _save_offsets(self):
        self.checkpoint.parent.mkdir(parents=True, exist_ok=True)
        temp = self.checkpoint.with_suffix(".tmp")
        temp.write_text(json.dumps(self.offsets, indent=2), encoding="utf-8")
        temp.replace(self.checkpoint)

    def notify(self, path):
        path = Path(path)
        if path.suffix == ".jsonl":
            self.pending[str(path)] = time.monotonic()

    def process_ready(self, force=False):
        now = time.monotonic()
        for name, last_change in list(self.pending.items()):
            if not force and now - last_change < self.debounce:
                continue
            path = Path(name)
            if not path.exists():
                self.pending.pop(name, None)
                continue
            key = str(path.resolve())
            offset = int(self.offsets.get(key, 0))
            try:
                with path.open("rb") as handle:
                    handle.seek(offset)
                    chunk = handle.read()
            except OSError:
                continue
            last_newline = chunk.rfind(b"\n")
            if last_newline < 0:
                continue
            complete, consumed = chunk[:last_newline + 1], last_newline + 1
            rows = complete.splitlines()
            with SessionLocal() as db:
                for raw in rows:
                    line = raw.decode("utf-8", errors="replace")
                    if not line.strip():
                        continue
                    try:
                        payload = json.loads(line)
                        persist_event(db, payload)
                    except (json.JSONDecodeError, ValidationError, ValueError, TypeError) as exc:
                        write_dead_letter(self.dead_letter, line, str(exc), str(path))
            self.offsets[key] = offset + consumed
            self._save_offsets()
            if consumed == len(chunk):
                self.pending.pop(name, None)
            else:
                self.pending[name] = now

    def start(self):
        self.log_dir.mkdir(parents=True, exist_ok=True)
        handler = _Handler(self)
        self.observer = Observer()
        self.observer.schedule(handler, str(self.log_dir), recursive=False)
        self.observer.start()
        return self.observer

    def stop(self):
        if self.observer:
            self.observer.stop()
            self.observer.join(timeout=3)

class _Handler(FileSystemEventHandler):
    def __init__(self, watcher): self.watcher = watcher
    def on_created(self, event):
        if not event.is_directory: self.watcher.notify(event.src_path)
    def on_modified(self, event):
        if not event.is_directory: self.watcher.notify(event.src_path)

def run_watcher():
    watcher = JsonlWatcher()
    watcher.start()
    print(f"Watching {watcher.log_dir.resolve()} — press Ctrl+C to stop")
    try:
        while True:
            watcher.process_ready()
            time.sleep(0.1)
    except KeyboardInterrupt:
        watcher.process_ready(force=True)
        watcher.stop()

if __name__ == "__main__":
    run_watcher()
