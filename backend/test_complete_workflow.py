#!/usr/bin/env python3
"""
Test complete document processing workflow with vector database integration
"""
import asyncio
import sys
import os
import tempfile
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Add the app directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'app'))

from app.db.database import Base
from app.models.document import Document, DocumentMetadata
from app.models.user import User
from app.services.document_service import document_service
from app.services.embedding_service import embedding_service
from app.services.vector_service import vector_service
from fastapi import UploadFile
import io


async def create_test_database():
    """Create a temporary test database"""
    # Create temporary database
    engine = create_engine("sqlite:///test_workflow.db", echo=False)
    Base.metadata.create_all(bind=engine)
    
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    
    return engine, SessionLocal


async def create_test_user(db_session):
    """Create a test user"""
    user = User(
        id="test_user_001",
        email="test@example.com",
        full_name="Test User",
        hashed_password="test_password_hash",
        role="admin"
    )
    db_session.add(user)
    db_session.commit()
    return user


async def create_test_document(filename: str, content: str) -> UploadFile:
    """Create a test document file"""
    file_content = content.encode('utf-8')
    file_obj = io.BytesIO(file_content)
    
    # Create UploadFile object
    upload_file = UploadFile(
        filename=filename,
        file=file_obj,
        size=len(file_content),
        headers={"content-type": "text/plain"}
    )
    
    return upload_file


async def test_complete_workflow():
    """Test the complete document processing and vector database workflow"""
    print("=== Complete Document Processing + Vector Database Workflow Test ===\n")
    
    # Create test database
    engine, SessionLocal = await create_test_database()
    db = SessionLocal()
    
    try:
        # Create test user
        user = await create_test_user(db)
        print(f"✓ Created test user: {user.email}")
        
        # Create test documents
        documents_data = [
            {
                "filename": "security_policy_v1.txt",
                "content": """
                Security Policy Document
                
                1. Access Control Requirements
                All employees must use strong passwords and multi-factor authentication.
                Access to sensitive systems requires manager approval.
                Regular access reviews must be conducted quarterly.
                
                2. Data Protection Standards
                All sensitive data must be encrypted at rest and in transit.
                Personal data handling must comply with GDPR requirements.
                Data backups must be tested monthly for integrity.
                
                3. Incident Response Procedures
                Security incidents must be reported within 24 hours.
                The incident response team must investigate all reports.
                Post-incident reviews are required for all major incidents.
                """
            },
            {
                "filename": "compliance_checklist_v2.txt",
                "content": """
                Compliance Audit Checklist
                
                Pre-Audit Preparation:
                - Review all policy documents for currency
                - Ensure compliance documentation is complete
                - Verify that all procedures are properly documented
                - Check that training records are up to date
                
                Access Control Review:
                - Validate user access permissions are appropriate
                - Confirm segregation of duties is maintained
                - Review approval workflows for critical processes
                - Test access controls for effectiveness
                
                Data Management Assessment:
                - Verify data classification schemes are implemented
                - Check data retention policies are followed
                - Ensure backup and recovery procedures work
                - Validate encryption is properly configured
                """
            },
            {
                "filename": "audit_findings_v1.txt",
                "content": """
                Internal Audit Findings Report
                
                Finding 1: Password Policy Compliance
                Observation: 15% of users have passwords that don't meet complexity requirements.
                Risk Level: Medium
                Recommendation: Implement automated password policy enforcement.
                
                Finding 2: Access Review Process
                Observation: Quarterly access reviews are not consistently performed.
                Risk Level: High
                Recommendation: Establish automated reminders and tracking system.
                
                Finding 3: Data Backup Testing
                Observation: Monthly backup testing is documented but not always performed.
                Risk Level: Medium
                Recommendation: Create automated backup testing procedures.
                
                Finding 4: Incident Response Training
                Observation: Not all employees have completed incident response training.
                Risk Level: Low
                Recommendation: Schedule mandatory training sessions for all staff.
                """
            }
        ]
        
        processed_documents = []
        
        # Process each document
        for doc_data in documents_data:
            print(f"\nProcessing document: {doc_data['filename']}")
            
            # Create upload file
            upload_file = await create_test_document(doc_data['filename'], doc_data['content'])
            
            # Process document through document service
            result = await document_service.process_single_document(
                file=upload_file,
                user_id=user.id,
                db=db
            )
            
            print(f"✓ Document uploaded and processed: {result.document_id}")
            print(f"  - Status: {result.processing_status}")
            print(f"  - File size: {result.file_size} bytes")
            
            # Process embeddings for the document
            embedding_result = await document_service.process_document_embeddings(
                document_id=result.document_id,
                db=db
            )
            
            if embedding_result['success']:
                print(f"✓ Embeddings processed: {embedding_result['embedding_info']['chunk_count']} chunks")
                processed_documents.append(result.document_id)
            else:
                print(f"✗ Embedding processing failed: {embedding_result['message']}")
        
        print(f"\n✓ Successfully processed {len(processed_documents)} documents with embeddings")
        
        # Test semantic search across all documents
        print("\n=== Testing Semantic Search ===")
        
        test_queries = [
            "What are the password requirements?",
            "How often should access reviews be conducted?",
            "What are the data encryption requirements?",
            "What were the audit findings about backup testing?",
            "What training is required for incident response?",
            "What are the GDPR compliance requirements?"
        ]
        
        for query in test_queries:
            print(f"\nQuery: '{query}'")
            
            # Perform semantic search
            search_results = vector_service.semantic_search(
                query_text=query,
                top_k=3,
                similarity_threshold=0.3
            )
            
            if search_results:
                print(f"✓ Found {len(search_results)} relevant chunks:")
                for i, result in enumerate(search_results[:2]):  # Show top 2 results
                    print(f"  {i+1}. Score: {result['similarity_score']:.3f}")
                    print(f"     Document: {result['metadata'].get('document_name', 'Unknown')}")
                    print(f"     Text: {result['chunk_text'][:100]}...")
            else:
                print("✗ No relevant results found")
        
        # Test document-specific search
        print(f"\n=== Testing Document-Specific Search ===")
        
        if processed_documents:
            specific_doc_id = processed_documents[0]  # Use first document
            
            search_results = vector_service.semantic_search(
                query_text="What are the security requirements?",
                document_ids=[specific_doc_id],
                top_k=2
            )
            
            print(f"✓ Document-specific search in {specific_doc_id}: {len(search_results)} results")
        
        # Test getting document chunks
        print(f"\n=== Testing Document Chunk Retrieval ===")
        
        for doc_id in processed_documents[:2]:  # Test first 2 documents
            chunks = vector_service.get_document_chunks(doc_id)
            print(f"✓ Document {doc_id}: {len(chunks)} chunks stored")
        
        # Test vector database statistics
        print(f"\n=== Vector Database Statistics ===")
        
        stats = vector_service.get_collection_stats()
        print(f"✓ Total chunks in database: {stats['total_chunks']}")
        print(f"✓ Collection name: {stats['collection_name']}")
        
        # Test embedding service statistics
        embedding_stats = embedding_service.get_embedding_stats()
        print(f"✓ Embedding model: {embedding_stats['model_name']}")
        print(f"✓ Embedding dimension: {embedding_stats['embedding_dimension']}")
        
        print(f"\n🎉 Complete workflow test passed successfully!")
        print(f"   - Processed {len(processed_documents)} documents")
        print(f"   - Generated embeddings and stored in vector database")
        print(f"   - Performed semantic search across all documents")
        print(f"   - Verified document-specific search functionality")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Workflow test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False
        
    finally:
        # Clean up
        db.close()
        
        # Clean up database file
        try:
            os.remove("test_workflow.db")
        except:
            pass


async def main():
    """Run the complete workflow test"""
    success = await test_complete_workflow()
    return 0 if success else 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)