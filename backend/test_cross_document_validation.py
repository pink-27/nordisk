import pytest
import asyncio
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from fastapi.testclient import TestClient
from app.main import app
from app.db.database import get_db, SessionLocal, engine
from app.models.document import Document, DocumentMetadata
from app.models.user import User
from app.models.validation import DocumentInconsistency, DocumentDependency, ValidationReport
from app.services.cross_document_validation_service import cross_document_validation_service
from app.schemas.validation import CrossDocumentValidationRequest
import uuid


# Test client
client = TestClient(app)


# Test database setup
@pytest.fixture(scope="function")
def db_session():
    """Create a test database session"""
    from app.db.database import Base
    Base.metadata.create_all(bind=engine)
    
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
        # Clean up test data
        Base.metadata.drop_all(bind=engine)


@pytest.fixture
def test_user(db_session: Session):
    """Create a test user"""
    user = User(
        id=str(uuid.uuid4()),
        email="test@example.com",
        full_name="Test User",
        hashed_password="hashed_password",
        role="admin"
    )
    db_session.add(user)
    db_session.commit()
    return user


@pytest.fixture
def test_documents(db_session: Session, test_user: User):
    """Create test documents with potential conflicts"""
    documents = []
    
    # Document 1: Policy document with strict requirements
    metadata1 = DocumentMetadata(
        id=str(uuid.uuid4()),
        file_size=1000,
        mime_type="text/plain",
        checksum="checksum1"
    )
    db_session.add(metadata1)
    db_session.flush()
    
    doc1 = Document(
        id=str(uuid.uuid4()),
        original_name="security_policy_v1.txt",
        normalized_name="security_policy",
        version=1,
        file_path="/test/security_policy_v1.txt",
        extracted_text="""
        Security Policy Document
        
        All employees must use strong passwords with at least 12 characters.
        Password changes are required every 90 days.
        Two-factor authentication is mandatory for all systems.
        Access to confidential data is prohibited without proper authorization.
        """,
        processing_status="completed",
        user_id=test_user.id,
        document_metadata_id=metadata1.id,
        is_latest_version=True
    )
    db_session.add(doc1)
    documents.append(doc1)
    
    # Document 2: Procedure document with conflicting information
    metadata2 = DocumentMetadata(
        id=str(uuid.uuid4()),
        file_size=1200,
        mime_type="text/plain",
        checksum="checksum2"
    )
    db_session.add(metadata2)
    db_session.flush()
    
    doc2 = Document(
        id=str(uuid.uuid4()),
        original_name="access_procedure_v1.txt",
        normalized_name="access_procedure",
        version=1,
        file_path="/test/access_procedure_v1.txt",
        extracted_text="""
        Access Control Procedure
        
        Passwords must be at least 8 characters long.
        Password changes are required every 180 days.
        Two-factor authentication is recommended but not mandatory.
        Refer to the Security Policy Document for additional requirements.
        See also: Data Classification Manual for confidential data handling.
        """,
        processing_status="completed",
        user_id=test_user.id,
        document_metadata_id=metadata2.id,
        is_latest_version=True
    )
    db_session.add(doc2)
    documents.append(doc2)
    
    # Document 3: Outdated document
    metadata3 = DocumentMetadata(
        id=str(uuid.uuid4()),
        file_size=800,
        mime_type="text/plain",
        checksum="checksum3"
    )
    db_session.add(metadata3)
    db_session.flush()
    
    old_date = datetime.utcnow() - timedelta(days=400)  # More than 1 year old
    doc3 = Document(
        id=str(uuid.uuid4()),
        original_name="old_policy_v1.txt",
        normalized_name="old_policy",
        version=1,
        file_path="/test/old_policy_v1.txt",
        extracted_text="This is an old policy document that should be flagged as outdated.",
        processing_status="completed",
        user_id=test_user.id,
        document_metadata_id=metadata3.id,
        is_latest_version=True,
        created_at=old_date
    )
    db_session.add(doc3)
    documents.append(doc3)
    
    db_session.commit()
    return documents


class TestCrossDocumentValidationService:
    """Test the cross-document validation service"""
    
    @pytest.mark.asyncio
    async def test_validate_documents_basic(self, db_session: Session, test_user: User, test_documents):
        """Test basic document validation functionality"""
        result = await cross_document_validation_service.validate_documents(
            db=db_session,
            user_id=test_user.id
        )
        
        assert result.status == "completed"
        assert result.summary.total_documents == 3
        assert result.summary.total_inconsistencies > 0
        assert result.processing_time > 0
        assert len(result.recommendations) > 0
    
    @pytest.mark.asyncio
    async def test_detect_policy_conflicts(self, db_session: Session, test_user: User, test_documents):
        """Test detection of policy conflicts between documents"""
        result = await cross_document_validation_service.validate_documents(
            db=db_session,
            user_id=test_user.id
        )
        
        # Should detect conflicts between password requirements
        policy_conflicts = [inc for inc in result.inconsistencies 
                          if inc.inconsistency_type == "policy_conflict"]
        
        assert len(policy_conflicts) > 0
        
        # Check that the conflict involves password requirements
        conflict = policy_conflicts[0]
        assert "password" in conflict.description.lower() or "password" in conflict.source_section.lower()
    
    @pytest.mark.asyncio
    async def test_detect_document_dependencies(self, db_session: Session, test_user: User, test_documents):
        """Test detection of document dependencies and references"""
        result = await cross_document_validation_service.validate_documents(
            db=db_session,
            user_id=test_user.id
        )
        
        # Should detect references to other documents
        assert result.summary.total_dependencies > 0
        
        # Check for broken dependencies (referenced documents that don't exist)
        broken_deps = [dep for dep in result.dependencies if dep.referenced_document_id is None]
        assert len(broken_deps) > 0  # "Data Classification Manual" doesn't exist
    
    @pytest.mark.asyncio
    async def test_detect_outdated_documents(self, db_session: Session, test_user: User, test_documents):
        """Test detection of outdated documents"""
        result = await cross_document_validation_service.validate_documents(
            db=db_session,
            user_id=test_user.id
        )
        
        # Should detect the old document
        outdated_issues = [inc for inc in result.inconsistencies 
                          if inc.inconsistency_type == "outdated_document"]
        
        assert len(outdated_issues) > 0
        
        # Check that it's the old policy document
        outdated = outdated_issues[0]
        assert "old_policy" in outdated.title.lower()
    
    @pytest.mark.asyncio
    async def test_resolve_inconsistency(self, db_session: Session, test_user: User, test_documents):
        """Test resolving an inconsistency"""
        # First run validation to create inconsistencies
        result = await cross_document_validation_service.validate_documents(
            db=db_session,
            user_id=test_user.id
        )
        
        assert len(result.inconsistencies) > 0
        
        # Resolve the first inconsistency
        inconsistency_id = result.inconsistencies[0].id
        success = await cross_document_validation_service.resolve_inconsistency(
            db=db_session,
            inconsistency_id=inconsistency_id,
            resolution_notes="Fixed password requirements conflict",
            resolved_by="test_user"
        )
        
        assert success
        
        # Check that it's marked as resolved
        resolved_inc = db_session.query(DocumentInconsistency).filter(
            DocumentInconsistency.id == inconsistency_id
        ).first()
        
        assert resolved_inc.is_resolved
        assert resolved_inc.resolution_notes == "Fixed password requirements conflict"
        assert resolved_inc.resolved_by == "test_user"
        assert resolved_inc.resolved_at is not None
    
    @pytest.mark.asyncio
    async def test_verify_dependency(self, db_session: Session, test_user: User, test_documents):
        """Test verifying a document dependency"""
        # First run validation to create dependencies
        result = await cross_document_validation_service.validate_documents(
            db=db_session,
            user_id=test_user.id
        )
        
        assert len(result.dependencies) > 0
        
        # Verify the first dependency
        dependency_id = result.dependencies[0].id
        success = await cross_document_validation_service.verify_dependency(
            db=db_session,
            dependency_id=dependency_id,
            referenced_document_id=test_documents[0].id  # Link to first document
        )
        
        assert success
        
        # Check that it's marked as verified
        verified_dep = db_session.query(DocumentDependency).filter(
            DocumentDependency.id == dependency_id
        ).first()
        
        assert verified_dep.is_verified
        assert verified_dep.referenced_document_id == test_documents[0].id
        assert not verified_dep.is_broken
        assert verified_dep.verified_at is not None


class TestCrossDocumentValidationAPI:
    """Test the cross-document validation API endpoints"""
    
    def test_validate_documents_endpoint(self, db_session: Session, test_user: User, test_documents):
        """Test the validation endpoint"""
        # Override the database dependency
        def override_get_db():
            try:
                yield db_session
            finally:
                pass
        
        app.dependency_overrides[get_db] = override_get_db
        
        try:
            response = client.post(
                "/api/v1/validation/validate",
                json={
                    "user_id": test_user.id,
                    "validation_types": ["all"]
                }
            )
            
            assert response.status_code == 200
            data = response.json()
            
            assert data["status"] == "completed"
            assert data["summary"]["total_documents"] == 3
            assert data["summary"]["total_inconsistencies"] >= 0
            assert len(data["recommendations"]) > 0
            
        finally:
            app.dependency_overrides.clear()
    
    def test_get_inconsistencies_endpoint(self, db_session: Session, test_user: User, test_documents):
        """Test getting inconsistencies endpoint"""
        # First create some inconsistencies by running validation
        asyncio.run(cross_document_validation_service.validate_documents(
            db=db_session,
            user_id=test_user.id
        ))
        
        def override_get_db():
            try:
                yield db_session
            finally:
                pass
        
        app.dependency_overrides[get_db] = override_get_db
        
        try:
            response = client.get(f"/api/v1/validation/inconsistencies/{test_user.id}")
            
            assert response.status_code == 200
            data = response.json()
            
            assert isinstance(data, list)
            if len(data) > 0:
                inconsistency = data[0]
                assert "id" in inconsistency
                assert "inconsistency_type" in inconsistency
                assert "severity" in inconsistency
                assert "title" in inconsistency
                
        finally:
            app.dependency_overrides.clear()
    
    def test_get_dependencies_endpoint(self, db_session: Session, test_user: User, test_documents):
        """Test getting dependencies endpoint"""
        # First create some dependencies by running validation
        asyncio.run(cross_document_validation_service.validate_documents(
            db=db_session,
            user_id=test_user.id
        ))
        
        def override_get_db():
            try:
                yield db_session
            finally:
                pass
        
        app.dependency_overrides[get_db] = override_get_db
        
        try:
            response = client.get(f"/api/v1/validation/dependencies/{test_user.id}")
            
            assert response.status_code == 200
            data = response.json()
            
            assert isinstance(data, list)
            if len(data) > 0:
                dependency = data[0]
                assert "id" in dependency
                assert "source_document_id" in dependency
                assert "referenced_document_name" in dependency
                assert "reference_type" in dependency
                
        finally:
            app.dependency_overrides.clear()
    
    def test_resolve_inconsistency_endpoint(self, db_session: Session, test_user: User, test_documents):
        """Test resolving inconsistency endpoint"""
        # First create inconsistencies
        result = asyncio.run(cross_document_validation_service.validate_documents(
            db=db_session,
            user_id=test_user.id
        ))
        
        if len(result.inconsistencies) == 0:
            pytest.skip("No inconsistencies found to resolve")
        
        inconsistency_id = result.inconsistencies[0].id
        
        def override_get_db():
            try:
                yield db_session
            finally:
                pass
        
        app.dependency_overrides[get_db] = override_get_db
        
        try:
            response = client.post(
                f"/api/v1/validation/inconsistencies/{inconsistency_id}/resolve",
                json={
                    "resolution_notes": "Test resolution",
                    "resolved_by": "test_user"
                }
            )
            
            assert response.status_code == 200
            data = response.json()
            
            assert data["message"] == "Inconsistency resolved successfully"
            assert data["inconsistency_id"] == inconsistency_id
            
        finally:
            app.dependency_overrides.clear()
    
    def test_get_validation_summary_endpoint(self, db_session: Session, test_user: User, test_documents):
        """Test getting validation summary endpoint"""
        # First run validation to create data
        asyncio.run(cross_document_validation_service.validate_documents(
            db=db_session,
            user_id=test_user.id
        ))
        
        def override_get_db():
            try:
                yield db_session
            finally:
                pass
        
        app.dependency_overrides[get_db] = override_get_db
        
        try:
            response = client.get(f"/api/v1/validation/summary/{test_user.id}")
            
            assert response.status_code == 200
            data = response.json()
            
            assert "total_documents" in data
            assert "total_inconsistencies" in data
            assert "total_dependencies" in data
            assert "severity_breakdown" in data
            assert "recommendations" in data
            
        finally:
            app.dependency_overrides.clear()


class TestValidationAlgorithms:
    """Test specific validation algorithms"""
    
    def test_extract_policy_statements(self):
        """Test policy statement extraction"""
        text = """
        All users must use strong passwords.
        Two-factor authentication is required for admin access.
        Sharing passwords is prohibited.
        Users should change passwords regularly.
        """
        
        statements = cross_document_validation_service._extract_policy_statements(text)
        
        assert len(statements) >= 3  # Should find statements with policy keywords
        
        # Check that statements contain expected keywords
        statement_texts = [stmt["text"] for stmt in statements]
        assert any("must" in text.lower() for text in statement_texts)
        assert any("required" in text.lower() for text in statement_texts)
        assert any("prohibited" in text.lower() for text in statement_texts)
    
    def test_find_document_references(self):
        """Test document reference detection"""
        text = """
        Please refer to the Security Policy Document for details.
        See also Data Classification Manual section 3.2.
        According to the Access Control Procedure, users must...
        """
        
        references = cross_document_validation_service._find_document_references(text)
        
        assert len(references) >= 2  # Should find multiple references
        
        # Check that references are detected
        ref_names = [ref["name"] for ref in references]
        assert any("Security Policy" in name for name in ref_names)
        assert any("Data Classification Manual" in name for name in ref_names)
    
    def test_classify_document_type(self):
        """Test document type classification"""
        assert cross_document_validation_service._classify_document_type("security_policy.pdf") == "policy"
        assert cross_document_validation_service._classify_document_type("access_procedure.docx") == "procedure"
        assert cross_document_validation_service._classify_document_type("user_manual.txt") == "manual"
        assert cross_document_validation_service._classify_document_type("compliance_guide.pdf") == "guide"
        assert cross_document_validation_service._classify_document_type("iso_standard.pdf") == "standard"
        assert cross_document_validation_service._classify_document_type("random_document.pdf") == "document"


if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v"])