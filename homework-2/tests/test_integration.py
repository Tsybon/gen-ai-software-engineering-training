"""End-to-end workflows (Task 6)."""
import asyncio

import httpx

from conftest import upload


def test_complete_ticket_lifecycle(client, payload):
    t = client.post("/tickets", json=payload).json()
    cls = client.post(f"/tickets/{t['id']}/auto-classify").json()
    assert cls["category"] == "account_access"
    client.put(f"/tickets/{t['id']}", json={"status": "in_progress", "assigned_to": "agent.anna"})
    client.put(f"/tickets/{t['id']}", json={"status": "waiting_customer"})
    done = client.put(f"/tickets/{t['id']}", json={"status": "resolved"}).json()
    assert done["resolved_at"] and done["assigned_to"] == "agent.anna"
    closed = client.put(f"/tickets/{t['id']}", json={"status": "closed"}).json()
    assert closed["status"] == "closed"
    assert client.delete(f"/tickets/{t['id']}").status_code == 204
    assert client.get("/tickets").json() == []


def test_bulk_import_with_auto_classification(client):
    body = upload(client, "sample_tickets.csv", auto_classify=True).json()
    assert body["successful"] == 50
    tickets = client.get("/tickets").json()
    assert all(t["classification"] is not None for t in tickets)
    categories = {t["category"] for t in tickets}
    assert {"account_access", "technical_issue", "billing_question",
            "feature_request", "bug_report", "other"} <= categories
    urgent = [t for t in tickets if t["priority"] == "urgent"]
    assert urgent and all(t["classification"]["keywords"] for t in urgent)


def test_concurrent_requests(app, payload):
    async def run() -> list[httpx.Response]:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as ac:
            creates = [ac.post("/tickets?auto_classify=true", json=payload) for _ in range(25)]
            reads = [ac.get("/tickets") for _ in range(10)]
            return await asyncio.gather(*creates, *reads)

    responses = asyncio.run(run())
    assert len(responses) == 35
    assert [r.status_code for r in responses[:25]] == [201] * 25
    assert all(r.status_code == 200 for r in responses[25:])
    ids = {r.json()["id"] for r in responses[:25]}
    assert len(ids) == 25 and len(app.state.store.all()) == 25


def test_combined_filter_category_and_priority(client):
    upload(client, "sample_tickets.json", auto_classify=True)
    params = {"category": "account_access", "priority": "urgent"}
    result = client.get("/tickets", params=params).json()
    assert result
    assert all(t["category"] == "account_access" and t["priority"] == "urgent" for t in result)
    every = client.get("/tickets").json()
    expected = [t for t in every if t["category"] == "account_access" and t["priority"] == "urgent"]
    assert len(result) == len(expected)
    triple = client.get("/tickets", params=params | {"status": "closed"}).json()
    assert all(t["status"] == "closed" for t in triple)


def test_filter_by_tag_assignee_and_customer(client, payload):
    client.post("/tickets", json=payload | {"tags": ["eu"], "assigned_to": "bob"})
    client.post("/tickets", json=payload | {"customer_id": "OTHER"})
    assert len(client.get("/tickets", params={"tag": "eu"}).json()) == 1
    assert len(client.get("/tickets", params={"assigned_to": "bob"}).json()) == 1
    assert len(client.get("/tickets", params={"customer_id": "OTHER"}).json()) == 1


def test_manual_override_survives_reclassify_and_mixed_import(client):
    body = upload(client, "invalid_tickets.json", auto_classify=True).json()
    tid = body["created_ids"][0]
    client.put(f"/tickets/{tid}", json={"priority": "low"})
    assert client.get(f"/tickets/{tid}").json()["classification"]["manual_override"] is True
    again = client.post(f"/tickets/{tid}/auto-classify").json()
    assert again["manual_override"] is False
    assert client.get(f"/tickets/{tid}").json()["priority"] == again["priority"]
