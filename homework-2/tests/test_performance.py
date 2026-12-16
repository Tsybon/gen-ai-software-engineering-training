"""Performance benchmarks. Thresholds are generous so CI on slow machines stays green."""
import asyncio
import time

import httpx
import pytest

from app.classifier import classify
from conftest import upload

pytestmark = pytest.mark.performance


def timed(fn):
    start = time.perf_counter()
    result = fn()
    return result, time.perf_counter() - start


def test_create_100_tickets_under_2s(client, payload):
    _, elapsed = timed(lambda: [client.post("/tickets", json=payload) for _ in range(100)])
    assert elapsed < 2.0, f"{elapsed:.2f}s"


def test_import_50_csv_with_classification_under_1s(client):
    r, elapsed = timed(lambda: upload(client, "sample_tickets.csv", auto_classify=True))
    assert r.json()["successful"] == 50
    assert elapsed < 1.0, f"{elapsed:.2f}s"


def test_classify_1000_texts_under_2s():
    text = "I can't access my account, password reset fails, this is critical"
    # includes INFO logging of every decision, which dominates the cost
    _, elapsed = timed(lambda: [classify("Login", text) for _ in range(1000)])
    assert elapsed < 2.0, f"{elapsed:.2f}s"


def test_filtered_list_over_1000_tickets_under_500ms(client):
    for name in ["sample_tickets.csv", "sample_tickets.json", "sample_tickets.xml"] * 10:
        upload(client, name, auto_classify=True)
    assert len(client.get("/tickets").json()) == 1000
    r, elapsed = timed(lambda: client.get("/tickets", params={"category": "bug_report", "priority": "medium"}))
    assert r.status_code == 200 and r.json()
    assert elapsed < 0.5, f"{elapsed:.3f}s"


def test_50_concurrent_requests_under_3s(app, payload):
    async def run() -> list[httpx.Response]:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as ac:
            return await asyncio.gather(*[ac.post("/tickets", json=payload) for _ in range(50)])

    responses, elapsed = timed(lambda: asyncio.run(run()))
    assert all(r.status_code == 201 for r in responses)
    assert elapsed < 3.0, f"{elapsed:.2f}s"
