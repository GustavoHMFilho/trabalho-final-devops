from fastapi.testclient import TestClient

from app import __version__
from app.main import app


def test_root_exposes_service_metadata() -> None:
    with TestClient(app) as client:
        response = client.get("/")

    assert response.status_code == 200
    body = response.json()
    assert body["service"] == "devops-final-api"
    assert body["version"] == __version__
    assert len(body["authors"]) == 2


def test_health_is_independent_of_external_services() -> None:
    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
    assert response.json()["uptime_seconds"] >= 0


def test_ready_after_application_startup() -> None:
    with TestClient(app) as client:
        response = client.get("/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


def test_info_endpoint() -> None:
    with TestClient(app) as client:
        response = client.get("/api/v1/info")

    assert response.status_code == 200
    body = response.json()
    assert body["course"] == "DevOps na Prática"
    assert body["artifact"] == "Trabalho Final - Parte 1"
    assert body["timestamp"].endswith("+00:00")


def test_echo_returns_the_received_message() -> None:
    with TestClient(app) as client:
        response = client.post("/api/v1/echo", json={"message": "pipeline verde"})

    assert response.status_code == 200
    assert response.json() == {"message": "pipeline verde"}


def test_echo_rejects_empty_message() -> None:
    with TestClient(app) as client:
        response = client.post("/api/v1/echo", json={"message": ""})

    assert response.status_code == 422


def test_openapi_document_is_available() -> None:
    with TestClient(app) as client:
        response = client.get("/openapi.json")

    assert response.status_code == 200
    assert response.json()["info"]["title"] == "DevOps Final API"
