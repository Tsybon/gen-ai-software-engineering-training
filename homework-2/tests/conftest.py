from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import create_app

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def app():
    return create_app()


@pytest.fixture
def client(app):
    return TestClient(app)


@pytest.fixture
def payload():
    return {
        "customer_id": "CUST-001",
        "customer_email": "olena@example.com",
        "customer_name": "Olena Koval",
        "subject": "Cannot log in",
        "description": "I can't access my account, the password reset link does not work.",
        "tags": ["vip"],
        "metadata": {"source": "web_form", "browser": "Chrome 131", "device_type": "desktop"},
    }


def upload(client, name: str, content: bytes | None = None, auto_classify: bool = False):
    data = content if content is not None else (FIXTURES / name).read_bytes()
    url = "/tickets/import" + ("?auto_classify=true" if auto_classify else "")
    return client.post(url, files={"file": (name, data)})
