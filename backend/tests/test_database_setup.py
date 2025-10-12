"""
Test suite for database setup and models
"""
import pytest
import sys
from pathlib import Path
from datetime import datetime
import uuid

# Add the app directory to the path
sys.path.append(str(Path(__file__).parent.parent))

from app.db.database import SessionLocal, DatabaseManager
from app.models.user import User
from app.models.document import Document, DocumentMetadata
from app.models.compliance import ComplianceFramework, AuditQuestion
from app.models.audit_log import AuditLog, DocumentSource
from app.schemas.document import DocumentCreate, DocumentMetadata as DocumentMetadataSchema
from app.schemas.user import UserCreate
from app.schemas.compliance import ComplianceFrameworkCreate, AuditQuestion as AuditQuestionSchema


class TestDatabaseSetup:
    """Test database setup and basic operations"""
    
    def test_database_connection(self):
        """Test that database connection works"""
        assert DatabaseManager.health_check() is True
    
    def test_database_info(self):
        """Test database connection info"""
        info = DatabaseManager.get_connection_info()
        assert "url" in info
        assert "engine" in info
        assert "sqlite" in info["url"]


class TestUserModel:
    """Test User model operations"""
    
    def test_create_user(self):
        """Test creating a user"""
        db = SessionLocal()
        try:
            user = User(
                id=str(uuid.uuid4()),
                email="test@example.com",
                full_name="Test User",
                hashed_password="hashed_password",
                role="auditor"
            )
            db.add(user)
            db.flush()
            
            assert user.id is not None
            assert user.email == "test@example.com"
            assert user.role == "auditor"
            assert user.is_active is True
            
        finally:
            db.rollback()
            db.close()


class TestDocumentModel:
    """Test Document and DocumentMetadata model operations"""
    
    def test_create_document_with_metadata(self):
        """Test creating a document with metadata"""
        db = SessionLocal()
        try:
            # Create user first
            user = User(
                id=str(uuid.uuid4()),
                email="doc_test@example.com",
                full_name="Doc Test User",
                hashed_password="hashed_password",
                role="viewer"
            )
            db.add(user)
            db.flush()
            
            # Create document metadata
            doc_metadata = DocumentMetadata(
                id=str(uuid.uuid4()),
                file_size=2048,
                mime_type="application/pdf",
                page_count=10,
                checksum="test_checksum_123"
            )
            db.add(doc_metadata)
            db.flush()
            
            # Create document
            document = Document(
                id=str(uuid.uuid4()),
                original_name="test_doc.pdf",
                normalized_name="test_doc",
                version=1,
                file_path="/uploads/test_doc.pdf",
                extracted_text="Test document content",
                processing_status="completed",
                user_id=user.id,
                document_metadata_id=doc_metadata.id
            )
            db.add(document)
            db.flush()
            
            assert document.id is not None
            assert document.original_name == "test_doc.pdf"
            assert document.version == 1
            assert document.is_latest_version is True
            
            # Test relationship
            assert document.user.email == "doc_test@example.com"
            assert document.document_metadata.checksum == "test_checksum_123"
            
        finally:
            db.rollback()
            db.close()


class TestComplianceModel:
    """Test Compliance framework and audit question models"""
    
    def test_create_compliance_framework_with_questions(self):
        """Test creating a compliance framework with questions"""
        db = SessionLocal()
        try:
            # Create compliance framework
            framework = ComplianceFramework(
                id=str(uuid.uuid4()),
                name="Test Framework",
                version="1.0",
                description="Test compliance framework",
                categories=["Category 1", "Category 2"],
                required_documents=["Doc Type 1", "Doc Type 2"],
                scoring_weights={"Category 1": 0.6, "Category 2": 0.4}
            )
            db.add(framework)
            db.flush()
            
            # Create audit questions
            question1 = AuditQuestion(
                id=str(uuid.uuid4()),
                category="Category 1",
                question="Test question 1?",
                expected_elements=["element1", "element2"],
                criticality="high",
                framework_id=framework.id
            )
            
            question2 = AuditQuestion(
                id=str(uuid.uuid4()),
                category="Category 2",
                question="Test question 2?",
                expected_elements=["element3", "element4"],
                criticality="medium",
                framework_id=framework.id
            )
            
            db.add_all([question1, question2])
            db.flush()
            
            assert framework.id is not None
            assert framework.name == "Test Framework"
            assert len(framework.categories) == 2
            
            # Test relationship
            questions = db.query(AuditQuestion).filter(AuditQuestion.framework_id == framework.id).all()
            assert len(questions) == 2
            
        finally:
            db.rollback()
            db.close()


class TestAuditLogModel:
    """Test Audit log and document source models"""
    
    def test_create_audit_log_with_sources(self):
        """Test creating an audit log with document sources"""
        db = SessionLocal()
        try:
            # Create user
            user = User(
                id=str(uuid.uuid4()),
                email="audit_test@example.com",
                full_name="Audit Test User",
                hashed_password="hashed_password",
                role="auditor"
            )
            db.add(user)
            db.flush()
            
            # Create document metadata and document
            doc_metadata = DocumentMetadata(
                id=str(uuid.uuid4()),
                file_size=1024,
                mime_type="text/plain",
                checksum="audit_test_checksum"
            )
            db.add(doc_metadata)
            db.flush()
            
            document = Document(
                id=str(uuid.uuid4()),
                original_name="audit_test.txt",
                normalized_name="audit_test",
                version=1,
                file_path="/uploads/audit_test.txt",
                extracted_text="Audit test content",
                processing_status="completed",
                user_id=user.id,
                document_metadata_id=doc_metadata.id
            )
            db.add(document)
            db.flush()
            
            # Create audit log
            audit_log = AuditLog(
                id=str(uuid.uuid4()),
                session_id=str(uuid.uuid4()),
                query="Test audit query?",
                response="Test audit response",
                overall_confidence=0.85,
                framework="Test Framework",
                response_time=1.5,
                user_id=user.id
            )
            db.add(audit_log)
            db.flush()
            
            # Create document source
            doc_source = DocumentSource(
                id=str(uuid.uuid4()),
                document_name="audit_test.txt",
                document_version="1",
                relevant_sections=["Section 1"],
                page_numbers=[1],
                confidence=0.9,
                audit_log_id=audit_log.id,
                document_id=document.id
            )
            db.add(doc_source)
            db.flush()
            
            assert audit_log.id is not None
            assert audit_log.query == "Test audit query?"
            assert audit_log.overall_confidence == 0.85
            
            # Test relationships
            assert audit_log.user.email == "audit_test@example.com"
            sources = db.query(DocumentSource).filter(DocumentSource.audit_log_id == audit_log.id).all()
            assert len(sources) == 1
            assert sources[0].document_name == "audit_test.txt"
            
        finally:
            db.rollback()
            db.close()


if __name__ == "__main__":
    # Run tests manually
    test_db = TestDatabaseSetup()
    test_db.test_database_connection()
    test_db.test_database_info()
    print("✅ Database setup tests passed")
    
    test_user = TestUserModel()
    test_user.test_create_user()
    print("✅ User model tests passed")
    
    test_doc = TestDocumentModel()
    test_doc.test_create_document_with_metadata()
    print("✅ Document model tests passed")
    
    test_compliance = TestComplianceModel()
    test_compliance.test_create_compliance_framework_with_questions()
    print("✅ Compliance model tests passed")
    
    test_audit = TestAuditLogModel()
    test_audit.test_create_audit_log_with_sources()
    print("✅ Audit log model tests passed")
    
    print("\n🎉 All database tests passed successfully!")