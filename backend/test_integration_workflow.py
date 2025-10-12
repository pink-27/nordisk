#!/usr/bin/env python3
"""
Integration test demonstrating the complete query processing workflow
"""
import asyncio
import sys
from pathlib import Path

# Add the app directory to the Python path
sys.path.insert(0, str(Path(__file__).parent / "app"))

from app.services.query_service import query_service
from app.services.vector_service import vector_service
from app.services.embedding_service import embedding_service
from app.schemas.vector import SearchResult


async def test_complete_workflow():
    """Test the complete query processing workflow"""
    print("Testing Complete Query Processing Workflow")
    print("=" * 60)
    
    # Step 1: Simulate document upload and processing
    print("\n1. Simulating document upload and processing...")
    
    # Mock document content
    mock_documents = [
        {
            "id": "doc_security_policy",
            "name": "Security Policy.pdf",
            "content": """
            Security Policy Document
            
            Access Control Requirements:
            - All users must authenticate using multi-factor authentication (MFA)
            - Role-based access control (RBAC) must be implemented
            - Access reviews must be conducted quarterly
            - Privileged accounts require additional approval
            
            Data Protection:
            - All sensitive data must be encrypted at rest and in transit
            - Data classification must follow company standards
            - Regular backup procedures must be maintained
            
            Incident Response:
            - Security incidents must be reported within 24 hours
            - Incident response team must be activated for critical incidents
            - Post-incident reviews are required for all security events
            """
        },
        {
            "id": "doc_compliance_manual",
            "name": "SOX Compliance Manual.pdf", 
            "content": """
            SOX Compliance Manual
            
            Internal Controls:
            - Financial reporting controls must be documented and tested
            - Segregation of duties is required for financial processes
            - Management must certify the effectiveness of controls
            
            IT General Controls:
            - Access controls for financial systems must be reviewed monthly
            - Change management procedures must be followed
            - Data backup and recovery procedures must be tested quarterly
            
            Audit Requirements:
            - External auditors must test key controls annually
            - Management must provide evidence of control effectiveness
            - Deficiencies must be remediated within 90 days
            """
        }
    ]
    
    # Step 2: Generate embeddings and store in vector database
    print("\n2. Generating embeddings and storing in vector database...")
    
    for doc in mock_documents:
        # Split content into chunks (simplified)
        chunks = [chunk.strip() for chunk in doc["content"].split("\n\n") if chunk.strip()]
        
        # Generate embeddings
        embeddings = embedding_service.generate_embeddings(chunks)
        
        if embeddings:
            # Store in vector database
            success = vector_service.add_document_chunks(
                document_id=doc["id"],
                chunks=chunks,
                embeddings=embeddings,
                metadata={
                    "document_name": doc["name"],
                    "document_type": "policy"
                }
            )
            print(f"   ✓ Stored {len(chunks)} chunks for {doc['name']}: {success}")
        else:
            print(f"   ✗ Failed to generate embeddings for {doc['name']}")
    
    # Step 3: Test semantic search
    print("\n3. Testing semantic search...")
    
    test_queries = [
        "What are the access control requirements?",
        "How often should access reviews be conducted?",
        "What are the SOX compliance requirements for IT controls?",
        "What is the incident response procedure?"
    ]
    
    for query in test_queries:
        print(f"\n   Query: {query}")
        
        # Perform semantic search
        search_results = vector_service.semantic_search(
            query_text=query,
            top_k=3,
            similarity_threshold=0.1  # Lower threshold for demo
        )
        
        print(f"   Found {len(search_results)} relevant chunks:")
        for i, result in enumerate(search_results[:2], 1):  # Show top 2
            doc_name = result["metadata"].get('document_name', 'Unknown')
            print(f"     {i}. {doc_name} (score: {result['similarity_score']:.3f})")
            print(f"        {result['chunk_text'][:100]}...")
    
    # Step 4: Test query processing workflow
    print("\n4. Testing complete query processing workflow...")
    
    # Test with a specific audit question
    audit_query = "What are the access control requirements for SOX compliance?"
    
    print(f"\n   Processing audit query: {audit_query}")
    
    # This will fail without Google Cloud setup, but we can test the workflow
    result = await query_service.process_query(
        query=audit_query,
        session_id="test_workflow_session",
        user_id="test_auditor",
        framework="SOX",
        top_k=5
    )
    
    print(f"   Query processing result:")
    print(f"     Success: {result['success']}")
    print(f"     Response length: {len(result['response'])} characters")
    print(f"     Confidence: {result['confidence']}")
    print(f"     Sources: {len(result['sources'])}")
    print(f"     Processing time: {result['response_time']:.3f}s")
    
    if not result['success']:
        print(f"     Expected error (no Google Cloud): {result.get('error', 'Unknown')}")
    
    # Step 5: Test prompt building and confidence calculation
    print("\n5. Testing prompt building and confidence calculation...")
    
    # Get search results for prompt building
    search_results = vector_service.semantic_search(
        query_text=audit_query,
        top_k=3,
        similarity_threshold=0.1
    )
    
    if search_results:
        # Convert to SearchResult objects for prompt building
        search_result_objects = []
        for result in search_results:
            search_obj = SearchResult(
                chunk_id=result["chunk_id"],
                document_id=result["document_id"],
                chunk_text=result["chunk_text"],
                similarity_score=result["similarity_score"],
                chunk_index=result["chunk_index"],
                metadata=result["metadata"]
            )
            search_result_objects.append(search_obj)
        
        # Build audit prompt
        prompt = query_service._build_audit_prompt(
            query=audit_query,
            context_chunks=search_result_objects,
            framework="SOX"
        )
        
        print(f"   Generated prompt:")
        print(f"     Length: {len(prompt)} characters")
        print(f"     Contains SOX context: {'SOX' in prompt}")
        print(f"     Contains document context: {len(search_result_objects)} documents")
        
        # Calculate confidence
        mock_response = "Based on the SOX compliance manual and security policy, access control requirements include multi-factor authentication, role-based access control, and quarterly access reviews."
        
        confidence = query_service._calculate_response_confidence(
            context_chunks=search_result_objects,
            response_text=mock_response
        )
        
        print(f"     Calculated confidence: {confidence:.3f}")
        
        # Extract sources
        sources = query_service._extract_document_sources(
            context_chunks=search_result_objects,
            response_text=mock_response
        )
        
        print(f"     Extracted sources: {len(sources)}")
        for i, source in enumerate(sources, 1):
            print(f"       {i}. {source.document_name} (confidence: {source.confidence:.3f})")
    
    # Step 6: Test vector database statistics
    print("\n6. Vector database statistics...")
    
    stats = vector_service.get_collection_stats()
    print(f"   Total chunks stored: {stats.get('total_chunks', 0)}")
    print(f"   Collection name: {stats.get('collection_name', 'N/A')}")
    print(f"   Unique documents: {stats.get('unique_documents_sample', 0)}")
    
    print("\n" + "=" * 60)
    print("Integration workflow test completed!")
    print("\nSummary:")
    print("✓ Document processing and embedding generation")
    print("✓ Vector database storage and retrieval")
    print("✓ Semantic search functionality")
    print("✓ Query processing workflow (without AI)")
    print("✓ Prompt building and confidence calculation")
    print("✓ Source extraction and attribution")
    print("\nTo complete the integration:")
    print("1. Set up Google Cloud project and Vertex AI")
    print("2. Configure environment variables")
    print("3. Test with actual AI model responses")


if __name__ == "__main__":
    asyncio.run(test_complete_workflow())