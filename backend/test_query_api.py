#!/usr/bin/env python3
"""
Test script for the Query API endpoints
"""
import asyncio
import sys
from pathlib import Path
import httpx
import json

# Add the app directory to the Python path
sys.path.insert(0, str(Path(__file__).parent / "app"))

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_query_endpoints():
    """Test the query API endpoints"""
    print("Testing Query API Endpoints")
    print("=" * 50)
    
    # Test health check
    print("\n1. Testing health check...")
    response = client.get("/api/v1/query/health")
    print(f"Health check status: {response.status_code}")
    print(f"Response: {response.json()}")
    
    # Test service status
    print("\n2. Testing service status...")
    response = client.get("/api/v1/query/status")
    print(f"Status endpoint: {response.status_code}")
    if response.status_code == 200:
        status_data = response.json()
        print(f"Service initialized: {status_data['initialized']}")
        print(f"Model name: {status_data['model_name']}")
    else:
        print(f"Error: {response.text}")
    
    # Test query processing
    print("\n3. Testing query processing...")
    query_data = {
        "query": "What are the security policies for access control?",
        "session_id": "test_session_123",
        "framework": "SOX",
        "top_k": 5
    }
    
    response = client.post("/api/v1/query/ask", json=query_data)
    print(f"Query processing status: {response.status_code}")
    
    if response.status_code == 200:
        result = response.json()
        print(f"Query success: {result['success']}")
        print(f"Response length: {len(result['response'])} characters")
        print(f"Confidence: {result['confidence']}")
        print(f"Sources count: {len(result['sources'])}")
    else:
        print(f"Expected error (no Google Cloud setup): {response.text}")
    
    # Test batch queries
    print("\n4. Testing batch queries...")
    batch_data = {
        "queries": [
            "What are the access control requirements?",
            "How is data backup handled?",
            "What are the incident response procedures?"
        ],
        "session_id": "test_batch_session",
        "framework": "SOX"
    }
    
    response = client.post("/api/v1/query/batch", json=batch_data)
    print(f"Batch query status: {response.status_code}")
    
    if response.status_code == 200:
        result = response.json()
        print(f"Total queries: {result['total_queries']}")
        print(f"Successful queries: {result['successful_queries']}")
        print(f"Processing time: {result['total_processing_time']:.2f}s")
    else:
        print(f"Expected error (no Google Cloud setup): {response.text}")
    
    # Test confidence breakdown
    print("\n5. Testing confidence breakdown...")
    response = client.post("/api/v1/query/confidence-breakdown", json=query_data)
    print(f"Confidence breakdown status: {response.status_code}")
    
    if response.status_code == 200:
        result = response.json()
        print(f"Overall confidence: {result['overall_confidence']}")
        print(f"Source relevance: {result['source_relevance']}")
    else:
        print(f"Expected error (no Google Cloud setup): {response.text}")
    
    # Test service initialization
    print("\n6. Testing service initialization...")
    response = client.post("/api/v1/query/initialize")
    print(f"Initialization status: {response.status_code}")
    print(f"Response: {response.json()}")
    
    print("\nQuery API test completed!")


def test_schema_validation():
    """Test request/response schema validation"""
    print("\n" + "=" * 50)
    print("Testing Schema Validation")
    print("=" * 50)
    
    # Test invalid query (empty)
    print("\n1. Testing empty query validation...")
    invalid_query = {"query": ""}
    response = client.post("/api/v1/query/ask", json=invalid_query)
    print(f"Empty query status: {response.status_code}")
    if response.status_code == 422:
        print("✓ Correctly rejected empty query")
    
    # Test invalid top_k
    print("\n2. Testing invalid top_k validation...")
    invalid_topk = {"query": "test query", "top_k": 0}
    response = client.post("/api/v1/query/ask", json=invalid_topk)
    print(f"Invalid top_k status: {response.status_code}")
    if response.status_code == 422:
        print("✓ Correctly rejected invalid top_k")
    
    # Test valid query structure
    print("\n3. Testing valid query structure...")
    valid_query = {
        "query": "What are the security policies?",
        "session_id": "test_session",
        "framework": "SOX",
        "document_ids": ["doc1", "doc2"],
        "top_k": 5
    }
    response = client.post("/api/v1/query/ask", json=valid_query)
    print(f"Valid query structure status: {response.status_code}")
    # Should be 500 (service error) not 422 (validation error)
    if response.status_code != 422:
        print("✓ Query structure validation passed")
    
    print("\nSchema validation test completed!")


if __name__ == "__main__":
    test_query_endpoints()
    test_schema_validation()