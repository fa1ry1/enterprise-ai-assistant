"""Smoke tests for the system / health endpoints.

These verify that the application boots and its public contract holds.
All tests use the shared async ``client`` fixture from conftest.py and the
autouse ``_setup_database`` fixture that creates a fresh schema before each
test (the readiness probe issues a ``SELECT 1`` so the database must exist).
"""

API_PREFIX = "/api/v1"


async def test_root_endpoint_returns_service_metadata(client):
    """The root endpoint returns the service name, docs URL, and health URL."""
    response = await client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Enterprise AI Assistant"
    assert "docs" in data
    assert "health" in data


async def test_liveness_probe_is_healthy(client):
    """GET /health returns 200 with status 'healthy'."""
    response = await client.get(f"{API_PREFIX}/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


async def test_readiness_probe_reports_ready(client):
    """GET /health/ready returns 200 with status 'ready'.

    The readiness probe issues a SELECT 1 against the SQLite database,
    which is created by the autouse _setup_database fixture.
    """
    response = await client.get(f"{API_PREFIX}/health/ready")
    assert response.status_code == 200
    assert response.json()["status"] == "ready"


async def test_api_docs_are_available(client):
    """The Swagger UI is reachable at /api/v1/docs."""
    response = await client.get(f"{API_PREFIX}/docs")
    assert response.status_code == 200


async def test_openapi_schema_is_available(client):
    """The OpenAPI schema is reachable and has the correct title."""
    response = await client.get(f"{API_PREFIX}/openapi.json")
    assert response.status_code == 200
    schema = response.json()
    assert schema["info"]["title"] == "Enterprise AI Assistant"
