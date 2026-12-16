"""JSON import tests."""
import json

from conftest import upload


def test_imports_sample_json_20_tickets(client):
    body = upload(client, "sample_tickets.json").json()
    assert (body["format"], body["total"], body["successful"]) == ("json", 20, 20)


def test_accepts_wrapped_tickets_object(client, payload):
    r = upload(client, "t.json", json.dumps({"tickets": [payload, payload]}).encode())
    assert r.status_code == 201 and r.json()["successful"] == 2


def test_invalid_records_reported(client):
    body = upload(client, "invalid_tickets.json").json()
    assert body["successful"] == 1 and body["failed"] == 5
    fields = {d["field"] for e in body["errors"] for d in e["errors"]}
    assert {"customer_email", "description", "subject", "priority", "category"} <= fields


def test_malformed_json_returns_400_with_line(client):
    r = upload(client, "malformed.json")
    assert r.status_code == 400 and "Malformed JSON at line 1" in r.json()["error"]


def test_json_must_be_array(client):
    r = upload(client, "t.json", b'{"customer_id": "C1"}')
    assert r.status_code == 400 and "array" in r.json()["error"]


def test_non_object_records_fail_individually(client, payload):
    body = upload(client, "t.json", json.dumps([payload, "oops", 5]).encode()).json()
    assert body["successful"] == 1 and body["failed"] == 2
    assert body["errors"][0]["errors"][0]["message"] == "Record must be an object"


def test_all_records_invalid_returns_400_summary(client):
    r = upload(client, "t.json", b'[{"customer_id": "C1"}]')
    assert r.status_code == 400 and r.json()["successful"] == 0 and r.json()["failed"] == 1


def test_empty_array_returns_400(client):
    assert upload(client, "t.json", b"[]").status_code == 400
