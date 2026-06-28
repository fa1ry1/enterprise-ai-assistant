"""Tests for the document management endpoints.

POST   /api/v1/documents/upload  — upload a document (txt/pdf/docx)
GET    /api/v1/documents          — list documents for the current user
GET    /api/v1/documents/{id}      — get a single document's metadata
DELETE /api/v1/documents/{id}      — delete a document and its file
"""

API_PREFIX = "/api/v1"


async def test_list_documents_empty(auth_headers, client):
    """A fresh user has no documents."""
    response = await client.get(f"{API_PREFIX}/documents", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 0
    assert data["items"] == []


async def test_upload_txt_file(auth_headers, client):
    """Uploading a .txt file returns 201 and processed metadata."""
    content = b"This is a test document used for RAG retrieval testing. " * 20
    response = await client.post(
        f"{API_PREFIX}/documents/upload",
        headers=auth_headers,
        files={"file": ("test.txt", content, "text/plain")},
    )
    assert response.status_code == 201
    data = response.json()
    assert "message" in data
    doc = data["document"]
    assert doc["original_filename"] == "test.txt"
    assert doc["file_type"] == "txt"
    assert doc["file_size"] == len(content)
    assert doc["content_chars"] > 0
    assert doc["status"] == "processed"
    assert doc["id"] > 0
    assert doc["user_id"] > 0


async def test_upload_appears_in_list(auth_headers, client):
    """An uploaded document shows up in the documents list."""
    content = b"Listed document content for the documents endpoint test."
    upload = await client.post(
        f"{API_PREFIX}/documents/upload",
        headers=auth_headers,
        files={"file": ("listed.txt", content, "text/plain")},
    )
    assert upload.status_code == 201

    response = await client.get(f"{API_PREFIX}/documents", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert len(data["items"]) == 1
    assert data["items"][0]["original_filename"] == "listed.txt"


async def test_get_document(auth_headers, client):
    """A single document can be retrieved by ID."""
    content = b"Hello world document content for testing retrieval."
    upload = await client.post(
        f"{API_PREFIX}/documents/upload",
        headers=auth_headers,
        files={"file": ("notes.txt", content, "text/plain")},
    )
    assert upload.status_code == 201
    doc_id = upload.json()["document"]["id"]

    response = await client.get(
        f"{API_PREFIX}/documents/{doc_id}", headers=auth_headers
    )
    assert response.status_code == 200
    doc = response.json()
    assert doc["id"] == doc_id
    assert doc["original_filename"] == "notes.txt"
    assert doc["file_type"] == "txt"


async def test_get_nonexistent_document(auth_headers, client):
    """Requesting a document that does not exist returns 404."""
    response = await client.get(
        f"{API_PREFIX}/documents/9999", headers=auth_headers
    )
    assert response.status_code == 404


async def test_delete_document(auth_headers, client):
    """Deleting a document returns 204; it is then not retrievable."""
    content = b"Document that will be deleted by the test."
    upload = await client.post(
        f"{API_PREFIX}/documents/upload",
        headers=auth_headers,
        files={"file": ("delete.txt", content, "text/plain")},
    )
    assert upload.status_code == 201
    doc_id = upload.json()["document"]["id"]

    delete_resp = await client.delete(
        f"{API_PREFIX}/documents/{doc_id}", headers=auth_headers
    )
    assert delete_resp.status_code == 204

    get_resp = await client.get(
        f"{API_PREFIX}/documents/{doc_id}", headers=auth_headers
    )
    assert get_resp.status_code == 404


async def test_documents_require_auth(client):
    """Listing documents without authentication is rejected with 401."""
    response = await client.get(f"{API_PREFIX}/documents")
    assert response.status_code == 401
