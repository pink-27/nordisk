"""
Full integration test for document upload with database
"""
import asyncio
import tempfile
import os
from pathlib import Path
from io import BytesIO
import sqlite3

# Add the app directory to the path
import sys
sys.path.append(str(Path(__file__).parent / "app"))

from app.services.document_service import document_service
from app.db.database import get_db, engine
from app.models.document import Document, DocumentMetadata
from sqlalchemy.orm import sessionmaker
from fastapi import UploadFile


def create_test_files():
    """Create various test files for upload"""
    files = {}
    
    # TXT file
    txt_content = """Audit Readiness Policy Document

This document outlines the key policies and procedures for maintaining audit readiness:

1. Document Management
   - All documents must be version controlled
   - Latest versions must be clearly identified
   - Document retention policies must be followed

2. Compliance Requirements
   - SOX compliance documentation
   - ISO 27001 security controls
   - GDPR data protection measures

3. Access Controls
   - Role-based access to sensitive documents
   - Audit trail for all document access
   - Regular access reviews

This policy is effective immediately and supersedes all previous versions."""
    
    files['policy.txt'] = BytesIO(txt_content.encode('utf-8'))
    
    # CSV file with compliance data
    csv_content = """Control ID,Control Name,Implementation Status,Last Review Date,Owner
SOX-001,Segregation of Duties,Implemented,2024-01-15,Finance Team
SOX-002,Authorization Controls,Implemented,2024-01-20,IT Security
ISO-001,Access Management,In Progress,2024-02-01,IT Operations
ISO-002,Incident Response,Implemented,2024-01-10,Security Team
GDPR-001,Data Classification,Implemented,2024-01-25,Data Protection Officer"""
    
    files['compliance_matrix.csv'] = BytesIO(csv_content.encode('utf-8'))
    
    # Version test files
    policy_v1 = """Policy Document Version 1
This is the first version of our audit policy."""
    
    policy_v2 = """Policy Document Version 2
This is the updated version of our audit policy with new requirements:
- Enhanced security controls
- Updated compliance frameworks
- Improved documentation standards"""
    
    files['audit_policy_v1.txt'] = BytesIO(policy_v1.encode('utf-8'))
    files['audit_policy_v2.txt'] = BytesIO(policy_v2.encode('utf-8'))
    
    return files


async def test_full_document_processing():
    """Test complete document processing workflow"""
    print("Testing full document processing workflow...")
    
    # Create database session
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    
    try:
        test_user_id = "test_user_123"
        test_files = create_test_files()
        
        uploaded_documents = []
        
        for filename, content in test_files.items():
            print(f"\nProcessing file: {filename}")
            
            # Create UploadFile object
            upload_file = UploadFile(
                filename=filename,
                file=content,
                size=len(content.getvalue())
            )
            
            try:
                # Process the document
                result = await document_service.process_single_document(
                    upload_file, test_user_id, db
                )
                
                print(f"✓ Successfully processed: {result.original_name}")
                print(f"  Document ID: {result.document_id}")
                print(f"  Normalized name: {result.normalized_name}")
                print(f"  Version: {result.version}")
                print(f"  Processing status: {result.processing_status}")
                print(f"  File size: {result.file_size} bytes")
                print(f"  MIME type: {result.mime_type}")
                
                uploaded_documents.append(result)
                
            except Exception as e:
                print(f"✗ Failed to process {filename}: {str(e)}")
        
        # Test version management
        print(f"\nTesting version management...")
        
        # Check that audit_policy_v2 is marked as latest version
        latest_policy = db.query(Document).filter(
            Document.normalized_name == "audit_policy",
            Document.user_id == test_user_id,
            Document.is_latest_version == True
        ).first()
        
        if latest_policy:
            print(f"✓ Latest policy version: {latest_policy.version}")
            print(f"  Original name: {latest_policy.original_name}")
        else:
            print("✗ Could not find latest policy version")
        
        # Check that v1 is not marked as latest
        old_policy = db.query(Document).filter(
            Document.normalized_name == "audit_policy",
            Document.user_id == test_user_id,
            Document.version == 1
        ).first()
        
        if old_policy:
            print(f"✓ Old policy version 1 is_latest: {old_policy.is_latest_version}")
        
        # Test text extraction verification
        print(f"\nVerifying text extraction...")
        
        for doc in uploaded_documents:
            document = db.query(Document).filter(Document.id == doc.document_id).first()
            if document and document.extracted_text:
                preview = document.extracted_text[:100].replace('\n', ' ')
                print(f"✓ {document.original_name}: {len(document.extracted_text)} chars - '{preview}...'")
            else:
                print(f"✗ {doc.original_name}: No extracted text found")
        
        # Test duplicate detection
        print(f"\nTesting duplicate detection...")
        
        # Try to upload the same file again
        duplicate_content = BytesIO(b"Policy Document Version 1\nThis is the first version of our audit policy.")
        duplicate_file = UploadFile(
            filename="duplicate_policy.txt",
            file=duplicate_content,
            size=len(duplicate_content.getvalue())
        )
        
        try:
            await document_service.process_single_document(
                duplicate_file, test_user_id, db
            )
            print("✗ Duplicate detection failed - file was uploaded")
        except Exception as e:
            if "identical content already exists" in str(e):
                print("✓ Duplicate detection working correctly")
            else:
                print(f"✗ Unexpected error: {str(e)}")
        
        print(f"\nDocument processing test completed!")
        print(f"Total documents processed: {len(uploaded_documents)}")
        
        return uploaded_documents
        
    finally:
        # Clean up uploaded files
        for doc in uploaded_documents:
            document = db.query(Document).filter(Document.id == doc.document_id).first()
            if document and os.path.exists(document.file_path):
                try:
                    os.remove(document.file_path)
                    print(f"Cleaned up file: {document.file_path}")
                except:
                    pass
        
        db.close()


async def test_error_handling():
    """Test error handling for various scenarios"""
    print("\nTesting error handling...")
    
    # Test empty file
    empty_file = UploadFile(
        filename="empty.txt",
        file=BytesIO(b""),
        size=0
    )
    
    validation_result = await document_service.validate_file(empty_file)
    if not validation_result.is_valid and "empty" in validation_result.error_message.lower():
        print("✓ Empty file detection working")
    else:
        print("✗ Empty file detection failed")
    
    # Test unsupported file type
    unsupported_file = UploadFile(
        filename="test.exe",
        file=BytesIO(b"fake executable content"),
        size=20
    )
    
    validation_result = await document_service.validate_file(unsupported_file)
    if not validation_result.is_valid and "unsupported" in validation_result.error_message.lower():
        print("✓ Unsupported file type detection working")
    else:
        print("✗ Unsupported file type detection failed")
    
    # Test oversized file (simulate by setting a very small max size)
    original_max_size = document_service.max_file_size
    document_service.max_file_size = 10  # 10 bytes
    
    large_file = UploadFile(
        filename="large.txt",
        file=BytesIO(b"This content is longer than 10 bytes"),
        size=35
    )
    
    validation_result = await document_service.validate_file(large_file)
    if not validation_result.is_valid and "exceeds maximum" in validation_result.error_message.lower():
        print("✓ File size limit detection working")
    else:
        print("✗ File size limit detection failed")
    
    # Restore original max size
    document_service.max_file_size = original_max_size


async def main():
    """Run all integration tests"""
    print("Starting full document upload integration tests...\n")
    
    # Test full document processing
    await test_full_document_processing()
    
    # Test error handling
    await test_error_handling()
    
    print("\nAll integration tests completed!")


if __name__ == "__main__":
    asyncio.run(main())