import pytest
from fastapi.testclient import TestClient

from app import main
from app.store import build_store


def test_health_reports_missing_elasticsearch(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(main, "build_store", lambda: build_store(url="http://127.0.0.1:1"))
    with TestClient(main.app, base_url="http://localhost") as client:
        assert client.get("/health").status_code == 503


def test_other_hosts_are_rejected() -> None:
    with TestClient(main.app, base_url="http://evil.example") as client:
        assert client.get("/health").status_code == 400
