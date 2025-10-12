#!/usr/bin/env python3
"""
Test script for the Query Processing Service
"""
import asyncio
import sys
import os
from pathlib import Path

# Add the app directory to the Python path
sys.path.insert(0, str(Path(__file__).parent / "app"))

from app.services.query_service import query_service
from app.core.config import get_settings


async def test_query_service():
    """Test the query service functionality"""
    print("Testing Query Processing Service")
    print("=" * 50)
    
    # Test service status
    print("\n1. Testing service status...")
    status = query_service.get_service_status()
    print(f"Service Status: {status}")
    
    # Test configuration
    settings = get_settings()
    print(f"\nGoogle Cloud Project: {settings.google_cloud_project}")
    print(f"Model Name: {settings.gemini_model_name}")
    print(f"Location: {settings.vertex_ai_location}")
    
    # Test query processing (will fail without proper Google Cloud setup)
    print("\n2. Testing query processing...")
    try:
        result = await query_service.process_query(
            query="What are the security policies?",
            session_id="test_session",
            user_id="test_user"
        )
        
        print(f"Query Result Success: {result['success']}")
        if result['success']:
            print(f"Response: {result['response'][:100]}...")
            print(f"Confidence: {result['confidence']}")
            print(f"Sources: {len(result['sources'])}")
        else:
            print(f"Error: {result.get('error', 'Unknown error')}")
            
    except Exception as e:
        print(f"Query processing failed (expected without Google Cloud setup): {str(e)}")
    
    print("\n3. Testing prompt building...")
    # Test prompt building functionality
    from app.schemas.vector import SearchResult
    
    # Create mock search results
    mock_results = [
        SearchResult(
            chunk_id="test_chunk_1",
            document_id="test_doc_1",
            chunk_text="This document outlines security policies including access controls and data protection measures.",
            similarity_score=0.85,
            chunk_index=0,
            metadata={"document_name": "Security Policy.pdf", "page": 1}
        )
    ]
    
    prompt = query_service._build_audit_prompt(
        query="What are the security policies?",
        context_chunks=mock_results,
        framework="SOX"
    )
    
    print("Generated prompt structure:")
    print(f"Prompt length: {len(prompt)} characters")
    print(f"Contains framework context: {'SOX' in prompt}")
    print(f"Contains document context: {'Security Policy.pdf' in prompt}")
    
    print("\n4. Testing confidence calculation...")
    confidence = query_service._calculate_response_confidence(
        context_chunks=mock_results,
        response_text="Based on the security policy document, access controls include multi-factor authentication and role-based permissions."
    )
    print(f"Calculated confidence: {confidence}")
    
    print("\n5. Testing source extraction...")
    sources = query_service._extract_document_sources(
        context_chunks=mock_results,
        response_text="Test response"
    )
    print(f"Extracted sources: {len(sources)}")
    if sources:
        print(f"First source: {sources[0].document_name} (confidence: {sources[0].confidence})")
    
    print("\nQuery service test completed!")


if __name__ == "__main__":
    asyncio.run(test_query_service())