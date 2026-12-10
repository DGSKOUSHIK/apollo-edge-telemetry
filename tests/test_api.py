from datetime import datetime, timezone
from uuid import uuid4

def sample():
    return {"event_id":str(uuid4()),"timestamp":datetime.now(timezone.utc).isoformat(),
            "device_id":"edge-test","subsystem":"motor","severity":"ERROR",
            "metrics":{"temperature_c":88.2},"raw_message":"Motor temperature high"}

def test_ingest_is_idempotent(client):
    row=sample()
    first=client.post("/api/v1/events",json=row).json()
    second=client.post("/api/v1/events",json=row).json()
    assert first["inserted"]==1
    assert second["duplicates"]==1

def test_acknowledge_event(client):
    row=sample(); client.post("/api/v1/events",json=row)
    response=client.patch(f"/api/v1/events/{row['event_id']}/ack",json={"notes":"Checked by operator"})
    assert response.status_code==200
    assert response.json()["acknowledged"] is True

def test_stats_are_deterministic(client):
    client.post("/api/v1/events",json=sample())
    data=client.get("/api/v1/stats").json()
    assert data["total_events"]==1
    assert data["severity_breakdown"]["ERROR"]==1
