#!/usr/bin/env python3
"""
Simple test script to verify database models work correctly
"""
import sys
from pathlib import Path
from datetime import datetime

# Add the app directory to the path
sys.path.append(str(Path(__file__).parent))

from app.db.database import SessionLocal
from app.models.user import User
from app.models.document import Document, DocumentMetadata
from app.models.compliance import ComplianceFramework, AuditQuestion
from app.models.audit_log import AuditLog, DocumentSource
import uuid


def test_models():
    """Test creating and querying database models"""
    db = SessionLocal()
    
    try:
        print("Testing database models...")
        
        # Test User model
        user = User(
            id=str(uuid.uuid4()),
            email="test@example.com",
            full_name="Test User",
            hashed_password="hashed_password_here",
            role="auditor"
        )
        db.add(user)
        db.flush()  # Get the ID without committing
        print(f"✅ Created user: {user.email}")
        
        # Test DocumentMetadata model
        doc_metadata = DocumentMetadata(
            id=str(uuid.uuid4()),
            file_size=1024,
            mime_type="application/pdf",
            page_count=5,
            checksum="abc123def456"
        )
        db.add(doc_metadata)
        db.flush()
        print(f"✅ Created document metadata: {doc_metadata.checksum}")
        
        # Test Document model
        document = Document(
            id=str(uuid.uuid4()),
            original_name="test_document.pdf",
            normalized_name="test_document",
            version=1,
            file_path="/uploads/test_document.pdf",
            extracted_text="This is test content",
            processing_status="completed",
            user_id=user.id,
            document_metadata_id=doc_metadata.id
        )
        db.add(document)
        db.flush()
        print(f"✅ Created document: {document.original_name}")
        
        # Test ComplianceFramework model
        framework = ComplianceFramework(
            id=str(uuid.uuid4()),
            name="SOX",
            version="1.0",
            description="Sarbanes-Oxley Act compliance framework",
            categories=["Internal Controls", "Financial Reporting"],
            required_documents=["Policy Manual", "Procedure Documents"],
            scoring_weights={"Internal Controls": 0.6, "Financial Reporting": 0.4}
        )
        db.add(framework)
        db.flush()
        print(f"✅ Created compliance framework: {framework.name}")
        
        # Test AuditQuestion model
        question = AuditQuestion(
            id=str(uuid.uuid4()),
            category="Internal Controls",
            question="What controls are in place to prevent unauthorized access?",
            expected_elements=["access controls", "segregation of duties"],
            criticality="high",
            framework_id=framework.id
        )
        db.add(question)
        db.flush()
        print(f"✅ Created audit question: {question.category}")
        
        # Test AuditLog model
        audit_log = AuditLog(
            id=str(uuid.uuid4()),
            session_id=str(uuid.uuid4()),
            query="What are our access controls?",
            response="We have role-based access controls...",
            overall_confidence=0.85,
            framework="SOX",
            response_time=2.5,
            user_id=user.id
        )
        db.add(audit_log)
        db.flush()
        print(f"✅ Created audit log: {audit_log.query[:30]}...")
        
        # Test DocumentSource model
        doc_source = DocumentSource(
            id=str(uuid.uuid4()),
            document_name="test_document.pdf",
            document_version="1",
            relevant_sections=["Section 2.1", "Section 3.4"],
            page_numbers=[2, 3],
            confidence=0.9,
            audit_log_id=audit_log.id,
            document_id=document.id
        )
        db.add(doc_source)
        db.flush()
        print(f"✅ Created document source: {doc_source.document_name}")
        
        # Test relationships
        print("\nTesting relationships...")
        
        # User -> Documents relationship
        user_docs = db.query(Document).filter(Document.user_id == user.id).all()
        print(f"✅ User has {len(user_docs)} documents")
        
        # Framework -> Questions relationship
        framework_questions = db.query(AuditQuestion).filter(AuditQuestion.framework_id == framework.id).all()
        print(f"✅ Framework has {len(framework_questions)} questions")
        
        # AuditLog -> DocumentSources relationship
        log_sources = db.query(DocumentSource).filter(DocumentSource.audit_log_id == audit_log.id).all()
        print(f"✅ Audit log has {len(log_sources)} document sources")
        
        print("\n🎉 All model tests passed successfully!")
        
        # Rollback to not persist test data
        db.rollback()
        print("✅ Test data rolled back")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    test_models()