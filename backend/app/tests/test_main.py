
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_home_endpoint():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {
        "message": "AI Job Intelligence Platform API is running"
    }


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "healthy"
    assert data["database"] == "connected"


def test_invalid_endpoint_returns_404():
    response = client.get("/this-endpoint-does-not-exist")

    assert response.status_code == 404


def test_resume_list_requires_authentication():
    response = client.get("/resume/list")

    assert response.status_code == 401
    assert response.json()["detail"] == "Not authenticated"


def test_job_list_requires_authentication():
    response = client.get("/job/list")

    assert response.status_code == 401
    assert response.json()["detail"] == "Not authenticated"


def test_applications_list_requires_authentication():
    response = client.get("/applications/list")

    assert response.status_code == 401
    assert response.json()["detail"] == "Not authenticated"
