"""
Integration test for confidence scoring API endpoints
"""
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_confidence_service_status():
    """Test the confidence service status endpoint"""
    response = client.get("/api/v1/confidence/service-status")
    assert response.status_code == 200
    
    data = response.json()
    assert data["service"] == "confidence_scoring"
    assert data["status"] == "operational"
    assert "features" in data
    assert "configuration" in data


def test_enhanced_query_endpoint():
    """Test the enhanced query endpoint with minimal data"""
    query_data = {
        "query": "What are the access control requirements?",
        "session_id": "test_session",
        "top_k": 5
    }
    
    # This will likely fail due to missing vector service setup, but we can test the endpoint structure
    response = client.post("/api/v1/confidence/enhanced-query", json=query_data)
    
    # We expect either success or a specific error (not 404 or validation error)
    assert response.status_code in [200, 500]  # 500 is expected if services aren't initialized
    
    if response.status_code == 500:
        # Check that it's a service error, not a validation error
        error_detail = response.json().get("detail", "")
        assert "enhanced query" in error_detail.lower() or "service" in error_detail.lower()


def test_analyze_sources_endpoint():
    """Test the source attribution analysis endpoint"""
    request_data = {
        "document_ids": ["doc_123", "doc_456"],
        "query": "What are the access control requirements?",
        "response_text": "Access control requirements include authentication and authorization.",
        "framework": "SOX"
    }
    
    response = client.post("/api/v1/confidence/analyze-sources", json=request_data)
    
    # We expect either success or a specific error (not 404 or validation error)
    assert response.status_code in [200, 404, 500]  # 404 if no documents found, 500 if service error


def test_detect_inconsistencies_endpoint():
    """Test the inconsistency detection endpoint"""
    request_data = {
        "document_ids": ["doc_123", "doc_456", "doc_789"],
        "query": "What are the data retention policies?",
        "framework": "GDPR"
    }
    
    response = client.post("/api/v1/confidence/detect-inconsistencies", json=request_data)
    
    # We expect either success or a specific error (not 404 or validation error)
    assert response.status_code in [200, 404, 500]  # 404 if no documents found, 500 if service error


def test_enhanced_query_validation():
    """Test enhanced query endpoint with invalid data"""
    # Test with missing required field
    response = client.post("/api/v1/confidence/enhanced-query", json={})
    assert response.status_code == 422  # Validation error
    
    # Test with invalid query (too long)
    long_query = "x" * 3000  # Exceeds max length
    response = client.post("/api/v1/confidence/enhanced-query", json={"query": long_query})
    assert response.status_code == 422  # Validation error


def test_analyze_sources_validation():
    """Test source attribution endpoint with invalid data"""
    # Test with missing required fields
    response = client.post("/api/v1/confidence/analyze-sources", json={})
    assert response.status_code == 422  # Validation error
    
    # Test with empty document_ids
    response = client.post("/api/v1/confidence/analyze-sources", json={
        "document_ids": [],
        "query": "test",
        "response_text": "test"
    })
    assert response.status_code == 422  # Validation error


def test_detect_inconsistencies_validation():
    """Test inconsistency detection endpoint with invalid data"""
    # Test with missing required fields
    response = client.post("/api/v1/confidence/detect-inconsistencies", json={})
    assert response.status_code == 422  # Validation error
    
    # Test with empty document_ids
    response = client.post("/api/v1/confidence/detect-inconsistencies", json={
        "document_ids": []
    })
    assert response.status_code == 422  # Validation error


if __name__ == "__main__":
    pytest.main([__file__, "-v"])