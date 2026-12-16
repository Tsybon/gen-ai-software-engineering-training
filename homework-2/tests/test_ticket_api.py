"""API endpoint tests (Task 1 + Task 2 endpoints)."""
from uuid import uuid4


def create(client, payload, **params):
    return client.post("/tickets", json=payload, params=params)


def test_create_ticket_returns_201_with_generated_fields(client, payload):
    r = create(client, payload)
    assert r.status_code == 201
    body = r.json()
    assert body["id"] and body["created_at"] and body["status"] == "new"
    assert body["category"] == "other" and body["priority"] == "medium"
    assert body["classification"] is None


def test_create_invalid_ticket_returns_400_with_field_errors(client, payload):
    r = create(client, payload | {"customer_email": "bad", "description": "short"})
    assert r.status_code == 400
    fields = {d["field"] for d in r.json()["details"]}
    assert {"customer_email", "description"} <= fields


def test_create_with_auto_classify_flag(client, payload):
    body = create(client, payload, auto_classify="true").json()
    assert body["category"] == "account_access"
    assert body["priority"] == "urgent"
    assert 0 < body["classification"]["confidence"] <= 1


def test_list_tickets_and_filter_by_status(client, payload):
    create(client, payload)
    create(client, payload | {"status": "closed"})
    assert len(client.get("/tickets").json()) == 2
    closed = client.get("/tickets", params={"status": "closed"}).json()
    assert [t["status"] for t in closed] == ["closed"]


def test_list_filter_with_invalid_enum_returns_400(client):
    assert client.get("/tickets", params={"priority": "huge"}).status_code == 400


def test_get_ticket_by_id(client, payload):
    tid = create(client, payload).json()["id"]
    r = client.get(f"/tickets/{tid}")
    assert r.status_code == 200 and r.json()["id"] == tid


def test_get_missing_ticket_returns_404(client):
    r = client.get(f"/tickets/{uuid4()}")
    assert r.status_code == 404
    assert "not found" in r.json()["error"]


def test_get_with_malformed_id_returns_400(client):
    assert client.get("/tickets/not-a-uuid").status_code == 400


def test_update_ticket_changes_only_given_fields(client, payload):
    t = create(client, payload).json()
    r = client.put(f"/tickets/{t['id']}", json={"assigned_to": "agent.anna", "status": "in_progress"})
    assert r.status_code == 200
    body = r.json()
    assert body["assigned_to"] == "agent.anna" and body["status"] == "in_progress"
    assert body["subject"] == t["subject"] and body["updated_at"] > t["updated_at"]


def test_update_missing_ticket_returns_404(client):
    assert client.put(f"/tickets/{uuid4()}", json={"status": "closed"}).status_code == 404


def test_update_rejects_null_required_field(client, payload):
    tid = create(client, payload).json()["id"]
    r = client.put(f"/tickets/{tid}", json={"subject": None})
    assert r.status_code == 400 and "subject" in r.json()["error"]


def test_resolved_at_set_and_cleared_with_status(client, payload):
    tid = create(client, payload).json()["id"]
    resolved = client.put(f"/tickets/{tid}", json={"status": "resolved"}).json()
    assert resolved["resolved_at"] is not None
    closed = client.put(f"/tickets/{tid}", json={"status": "closed"}).json()
    assert closed["resolved_at"] == resolved["resolved_at"]
    reopened = client.put(f"/tickets/{tid}", json={"status": "in_progress"}).json()
    assert reopened["resolved_at"] is None


def test_delete_ticket_then_404(client, payload):
    tid = create(client, payload).json()["id"]
    assert client.delete(f"/tickets/{tid}").status_code == 204
    assert client.get(f"/tickets/{tid}").status_code == 404
    assert client.delete(f"/tickets/{tid}").status_code == 404


def test_auto_classify_endpoint_returns_and_stores_result(client, payload):
    tid = create(client, payload).json()["id"]
    r = client.post(f"/tickets/{tid}/auto-classify")
    assert r.status_code == 200
    result = r.json()
    assert set(result) >= {"category", "priority", "confidence", "reasoning", "keywords"}
    stored = client.get(f"/tickets/{tid}").json()
    assert stored["category"] == result["category"]
    assert stored["classification"]["confidence"] == result["confidence"]


def test_auto_classify_missing_ticket_returns_404(client):
    assert client.post(f"/tickets/{uuid4()}/auto-classify").status_code == 404


def test_manual_override_marks_classification(client, payload):
    tid = create(client, payload, auto_classify="true").json()["id"]
    body = client.put(f"/tickets/{tid}", json={"category": "billing_question"}).json()
    assert body["category"] == "billing_question"
    assert body["classification"]["manual_override"] is True


def test_import_unsupported_file_type_returns_400(client):
    r = client.post("/tickets/import", files={"file": ("tickets.txt", b"hello")})
    assert r.status_code == 400 and "Unsupported" in r.json()["error"]


def test_import_detects_format_from_content_type(client):
    r = client.post(
        "/tickets/import",
        files={"file": ("upload", b"not json", "application/json")},
    )
    assert r.status_code == 400 and "JSON" in r.json()["error"]


def test_import_too_large_file_returns_413(client, monkeypatch):
    monkeypatch.setattr("app.main.MAX_UPLOAD_BYTES", 10)
    r = client.post("/tickets/import", files={"file": ("a.json", b"[" + b" " * 20 + b"]")})
    assert r.status_code == 413


def test_ui_is_served_at_root(client):
    r = client.get("/")
    assert r.status_code == 200 and "<html" in r.text.lower()
