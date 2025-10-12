#!/usr/bin/env python3
"""
Test script for vector database and embedding implementation
"""
import asyncio
import sys
import os
import tempfile
from pathlib import Path

# Add the app directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'app'))

from app.services.embedding_service import embedding_service
from app.services.vector_service import vector_service


async def test_embedding_service():
    """Test the embedding service functionality"""
    print("Testing Embedding Service...")
    
    # Test basic embedding generation
    test_texts = [
        "This is a test document about security policies.",
        "The company requires all employees to follow data protection guidelines.",
        "Access controls must be implemented for all systems."
    ]
    
    try:
        embeddings = embedding_service.generate_embeddings(test_texts)
        print(f"✓ Generated embeddings for {len(test_texts)} texts")
        print(f"✓ Embedding dimension: {embedding_service.embedding_dimension}")
        print(f"✓ Model name: {embedding_service.model_name}")
        
        # Test document embedding with chunking
        long_text = """
        This is a longer document that will be split into chunks for better processing.
        It contains multiple paragraphs and sections that discuss various topics.
        
        Security Policy Overview:
        All employees must follow the established security protocols.
        Access to sensitive data requires proper authorization.
        Regular security training is mandatory for all staff members.
        
        Data Protection Guidelines:
        Personal data must be handled according to GDPR requirements.
        Data encryption is required for all sensitive information.
        Regular backups must be performed and tested.
        
        Compliance Requirements:
        The organization must comply with industry standards.
        Regular audits are conducted to ensure compliance.
        Documentation must be maintained for all processes.
        """
        
        doc_embeddings = embedding_service.generate_document_embeddings(long_text)
        print(f"✓ Generated document embeddings with {doc_embeddings['chunk_count']} chunks")
        
        # Test similarity calculation
        if len(embeddings) >= 2:
            similarity = embedding_service.calculate_similarity(embeddings[0], embeddings[1])
            print(f"✓ Calculated similarity between embeddings: {similarity:.3f}")
        
        return True
        
    except Exception as e:
        print(f"✗ Embedding service test failed: {str(e)}")
        return False


async def test_vector_service():
    """Test the vector database service functionality"""
    print("\nTesting Vector Database Service...")
    
    try:
        # Test collection creation and stats
        stats = vector_service.get_collection_stats()
        print(f"✓ Vector database initialized")
        print(f"✓ Collection stats: {stats}")
        
        # Test adding document chunks
        test_chunks = [
            "This document outlines the security policies for the organization.",
            "All employees must follow data protection guidelines and procedures.",
            "Access controls are implemented to protect sensitive information."
        ]
        
        # Generate embeddings for test chunks
        embeddings = embedding_service.generate_embeddings(test_chunks)
        
        # Add chunks to vector database
        doc_id = "test_doc_001"
        metadata = {
            "document_name": "Test Security Policy.pdf",
            "version": 1,
            "user_id": "test_user"
        }
        
        success = vector_service.add_document_chunks(
            document_id=doc_id,
            chunks=test_chunks,
            embeddings=embeddings,
            metadata=metadata
        )
        
        if success:
            print(f"✓ Added {len(test_chunks)} chunks to vector database")
        else:
            print("✗ Failed to add chunks to vector database")
            return False
        
        # Test semantic search
        search_results = vector_service.semantic_search(
            query_text="What are the security policies?",
            top_k=3
        )
        
        print(f"✓ Semantic search returned {len(search_results)} results")
        for i, result in enumerate(search_results):
            print(f"  Result {i+1}: Score {result['similarity_score']:.3f} - {result['chunk_text'][:50]}...")
        
        # Test getting document chunks
        doc_chunks = vector_service.get_document_chunks(doc_id)
        print(f"✓ Retrieved {len(doc_chunks)} chunks for document {doc_id}")
        
        # Test removing document chunks
        remove_success = vector_service.remove_document_chunks(doc_id)
        if remove_success:
            print(f"✓ Removed chunks for document {doc_id}")
        else:
            print("✗ Failed to remove document chunks")
            return False
        
        return True
        
    except Exception as e:
        print(f"✗ Vector service test failed: {str(e)}")
        return False


async def test_integration():
    """Test integration between embedding and vector services"""
    print("\nTesting Service Integration...")
    
    try:
        # Simulate document processing workflow
        document_text = """
        Audit Readiness Checklist
        
        1. Documentation Review
        - Ensure all policies are up to date
        - Verify compliance documentation is complete
        - Check that procedures are properly documented
        
        2. Access Controls
        - Review user access permissions
        - Validate segregation of duties
        - Confirm approval workflows are in place
        
        3. Data Protection
        - Verify encryption is implemented
        - Check backup and recovery procedures
        - Ensure data retention policies are followed
        """
        
        # Generate embeddings for the document
        doc_embeddings = embedding_service.generate_document_embeddings(document_text)
        print(f"✓ Generated embeddings for document with {doc_embeddings['chunk_count']} chunks")
        
        # Store in vector database
        doc_id = "audit_checklist_001"
        metadata = {
            "document_name": "Audit Readiness Checklist.txt",
            "document_type": "checklist",
            "version": 1
        }
        
        success = vector_service.add_document_chunks(
            document_id=doc_id,
            chunks=doc_embeddings["chunks"],
            embeddings=doc_embeddings["embeddings"],
            metadata=metadata
        )
        
        if not success:
            print("✗ Failed to store document in vector database")
            return False
        
        print(f"✓ Stored document chunks in vector database")
        
        # Test various search queries
        test_queries = [
            "What documentation is needed for audit?",
            "How should access controls be reviewed?",
            "What are the data protection requirements?"
        ]
        
        for query in test_queries:
            results = vector_service.semantic_search(query, top_k=2)
            print(f"✓ Query: '{query}' - Found {len(results)} relevant chunks")
            if results:
                best_result = results[0]
                print(f"  Best match (score: {best_result['similarity_score']:.3f}): {best_result['chunk_text'][:80]}...")
        
        # Clean up
        vector_service.remove_document_chunks(doc_id)
        print("✓ Cleaned up test data")
        
        return True
        
    except Exception as e:
        print(f"✗ Integration test failed: {str(e)}")
        return False


async def main():
    """Run all tests"""
    print("=== Vector Database and Embedding Implementation Test ===\n")
    
    # Run tests
    embedding_test = await test_embedding_service()
    vector_test = await test_vector_service()
    integration_test = await test_integration()
    
    # Summary
    print("\n=== Test Summary ===")
    print(f"Embedding Service: {'✓ PASS' if embedding_test else '✗ FAIL'}")
    print(f"Vector Database Service: {'✓ PASS' if vector_test else '✗ FAIL'}")
    print(f"Integration Test: {'✓ PASS' if integration_test else '✗ FAIL'}")
    
    all_passed = embedding_test and vector_test and integration_test
    print(f"\nOverall Result: {'✓ ALL TESTS PASSED' if all_passed else '✗ SOME TESTS FAILED'}")
    
    return 0 if all_passed else 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)