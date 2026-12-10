import json
from pathlib import Path
from datetime import datetime, timezone
from app.watcher import JsonlWatcher

def test_partial_line_is_not_consumed(tmp_path):
    log=tmp_path/"sample.jsonl"; log.write_text('{"event_id":')
    watcher=JsonlWatcher(tmp_path,tmp_path/"dead.jsonl",tmp_path/"checkpoint.json",debounce=0)
    watcher.notify(log); watcher.process_ready(force=True)
    assert watcher.offsets.get(str(log.resolve()),0)==0

def test_malformed_complete_row_goes_to_dead_letter(tmp_path, monkeypatch):
    import app.watcher as module
    class DummyDB:
        def __enter__(self): return self
        def __exit__(self,*a): pass
    monkeypatch.setattr(module,"SessionLocal",lambda:DummyDB())
    monkeypatch.setattr(module,"persist_event",lambda db,payload: True)
    log=tmp_path/"sample.jsonl"; log.write_text("{bad json}\n")
    watcher=JsonlWatcher(tmp_path,tmp_path/"dead.jsonl",tmp_path/"checkpoint.json",debounce=0)
    watcher.notify(log); watcher.process_ready(force=True)
    assert (tmp_path/"dead.jsonl").exists()
    assert "JSON" in (tmp_path/"dead.jsonl").read_text() or "Expecting" in (tmp_path/"dead.jsonl").read_text()
