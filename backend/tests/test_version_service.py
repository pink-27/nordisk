"""
Tests for the Document Version Management Service

Tests cover:
- Version detection from various filename patterns
- Latest version identification and maintenance
- Version history management
- Edge case handling for non-sequential versions
"""

import pytest
from unittest.mock import Mock, patch
from sqlalchemy.orm import Session

from app.services.version_service import DocumentVersionService, version_service
from app.schemas.document import DocumentVersionInfo
from app.models.document import Document


class TestDocumentVersionService:
    """Test cases for DocumentVersionService"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.service = DocumentVersionService()
        self.mock_db = Mock(spec=Session)
    
    def test_detect_semantic_version(self):
        """Test detection of semantic versioning patterns"""
        # Test semantic version pattern: name_v1.2.3
        result = self.service.detect_document_version("policy_document_v1.2.3.pdf")
        
        assert result.base_name == "policy_document"
        assert result.version == 10203  # 1*10000 + 2*100 + 3
        assert result.has_version_pattern == True
        assert result.version_pattern == "semantic"
        assert result.version_details['major'] == 1
        assert result.version_details['minor'] == 2
        assert result.version_details['patch'] == 3
        assert result.version_details['semantic'] == True
    
    def test_detect_major_minor_version(self):
        """Test detection of major.minor versioning patterns"""
        # Test major.minor version pattern: name_v1.5
        result = self.service.detect_document_version("user_manual_v2.1.docx")
        
        assert result.base_name == "user_manual"
        assert result.version == 201  # 2*100 + 1
        assert result.has_version_pattern == True
        assert result.version_pattern == "major_minor"
        assert result.version_details['major'] == 2
        assert result.version_details['minor'] == 1
        assert result.version_details['semantic'] == False
    
    def test_detect_simple_numeric_versions(self):
        """Test detection of simple numeric version patterns"""
        test_cases = [
            ("document_v5.pdf", "document", 5, "v_numeric"),
            ("report_123.docx", "report", 123, "numeric"),
            ("policy v7.txt", "policy", 7, "space_v_numeric"),
            ("manual 42.pdf", "manual", 42, "space_numeric"),
            ("guide (15).docx", "guide", 15, "parentheses"),
            ("spec.v8.txt", "spec", 8, "dot_v_numeric"),
            ("readme-v3.md", "readme", 3, "dash_v_numeric"),
            ("changelog-10.txt", "changelog", 10, "dash_numeric")
        ]
        
        for filename, expected_base, expected_version, expected_pattern in test_cases:
            result = self.service.detect_document_version(filename)
            
            assert result.base_name == expected_base, f"Failed for {filename}"
            assert result.version == expected_version, f"Failed for {filename}"
            assert result.has_version_pattern == True, f"Failed for {filename}"
            assert result.version_pattern == expected_pattern, f"Failed for {filename}"
    
    def test_detect_no_version_pattern(self):
        """Test handling of filenames without version patterns"""
        result = self.service.detect_document_version("simple_document.pdf")
        
        assert result.base_name == "simple_document"
        assert result.version == 1
        assert result.has_version_pattern == False
        assert result.version_details['default'] == True
    
    def test_case_insensitive_detection(self):
        """Test that version detection is case insensitive"""
        test_cases = [
            "Document_V5.PDF",
            "REPORT_v3.DOCX",
            "policy V2.txt"
        ]
        
        for filename in test_cases:
            result = self.service.detect_document_version(filename)
            assert result.has_version_pattern == True
            assert result.version > 1
    
    def test_version_pattern_priority(self):
        """Test that more specific patterns take priority"""
        # Test semantic version pattern takes priority over simple numeric
        result = self.service.detect_document_version("test_v1.2.3.pdf")
        
        # Should match the semantic pattern
        assert result.version_pattern == "semantic"
        assert result.version == 10203  # 1.2.3 converted
        
        # Test that the pattern matching works from left to right
        result2 = self.service.detect_document_version("document_v2.1.pdf")
        assert result2.version_pattern == "major_minor"
        assert result2.version == 201
    
    def test_get_latest_version_number(self):
        """Test getting the highest version number for a document"""
        # Mock database query results
        self.mock_db.query.return_value.filter.return_value.scalar.return_value = 5
        
        result = self.service.get_latest_version_number(
            self.mock_db, "test_document", "user123"
        )
        
        assert result == 5
        self.mock_db.query.assert_called_once()
    
    def test_get_latest_version_number_no_documents(self):
        """Test getting version number when no documents exist"""
        # Mock database query returning None
        self.mock_db.query.return_value.filter.return_value.scalar.return_value = None
        
        result = self.service.get_latest_version_number(
            self.mock_db, "nonexistent_document", "user123"
        )
        
        assert result == 0
    
    def test_handle_version_conflicts_no_conflict(self):
        """Test version conflict handling when no conflict exists"""
        # Mock database query returning no existing versions
        self.mock_db.query.return_value.filter.return_value.all.return_value = []
        
        result = self.service.handle_version_conflicts(
            self.mock_db, "test_document", "user123", 5
        )
        
        assert result == 5  # Should use proposed version
    
    def test_handle_version_conflicts_with_conflict(self):
        """Test version conflict handling when conflict exists"""
        # Mock database query returning existing versions
        self.mock_db.query.return_value.filter.return_value.all.return_value = [
            (1,), (2,), (5,), (7,)  # Existing versions 1, 2, 5, 7
        ]
        
        # Try to add version 5 (conflicts)
        result = self.service.handle_version_conflicts(
            self.mock_db, "test_document", "user123", 5
        )
        
        assert result == 6  # Should increment to next available
    
    def test_handle_version_conflicts_sequential_conflicts(self):
        """Test version conflict handling with multiple sequential conflicts"""
        # Mock database query returning consecutive versions
        self.mock_db.query.return_value.filter.return_value.all.return_value = [
            (3,), (4,), (5,), (6,)  # Existing versions 3, 4, 5, 6
        ]
        
        # Try to add version 4 (conflicts with multiple)
        result = self.service.handle_version_conflicts(
            self.mock_db, "test_document", "user123", 4
        )
        
        assert result == 7  # Should find first available after conflicts
    
    def test_get_version_history_with_gaps(self):
        """Test version history generation with missing versions"""
        # Mock documents with gaps in version sequence
        mock_documents = [
            Mock(version=1, original_name="doc_v1.pdf", created_at="2023-01-01", 
                 is_latest_version=False, processing_status="completed"),
            Mock(version=3, original_name="doc_v3.pdf", created_at="2023-01-03", 
                 is_latest_version=False, processing_status="completed"),
            Mock(version=5, original_name="doc_v5.pdf", created_at="2023-01-05", 
                 is_latest_version=True, processing_status="completed")
        ]
        
        with patch.object(self.service, 'get_document_versions', return_value=mock_documents):
            result = self.service.get_version_history(
                self.mock_db, "test_document", "user123"
            )
        
        assert result['total_versions'] == 3
        assert result['latest_version'] == 5
        assert result['has_gaps'] == True
        assert result['missing_versions'] == [2, 4]
        assert len(result['versions']) == 3
    
    def test_get_version_history_no_documents(self):
        """Test version history for non-existent document"""
        with patch.object(self.service, 'get_document_versions', return_value=[]):
            result = self.service.get_version_history(
                self.mock_db, "nonexistent", "user123"
            )
        
        assert result['total_versions'] == 0
        assert result['latest_version'] is None
        assert result['has_gaps'] == False
        assert result['missing_versions'] == []
    
    def test_validate_version_consistency_multiple_latest(self):
        """Test validation detecting multiple documents marked as latest"""
        # Mock query for multiple latest versions
        self.mock_db.query.return_value.filter.return_value.distinct.return_value.all.return_value = [
            ("test_document",)
        ]
        self.mock_db.query.return_value.filter.return_value.count.return_value = 3  # Multiple latest
        
        result = self.service.validate_version_consistency(self.mock_db, "user123")
        
        assert len(result) == 1
        assert result[0]['type'] == 'multiple_latest'
        assert result[0]['severity'] == 'high'
    
    def test_validate_version_consistency_no_latest(self):
        """Test validation detecting no document marked as latest"""
        # Mock query setup
        self.mock_db.query.return_value.filter.return_value.distinct.return_value.all.return_value = [
            ("test_document",)
        ]
        
        # First call returns 0 (no latest), second call returns 2 (documents exist)
        self.mock_db.query.return_value.filter.return_value.count.side_effect = [0, 2]
        
        result = self.service.validate_version_consistency(self.mock_db, "user123")
        
        assert len(result) == 1
        assert result[0]['type'] == 'no_latest'
        assert result[0]['severity'] == 'medium'
    
    def test_repair_version_flags(self):
        """Test repairing version flags"""
        # Mock documents for repair
        mock_doc1 = Mock(version=1, is_latest_version=True)
        mock_doc2 = Mock(version=2, is_latest_version=False)
        mock_doc3 = Mock(version=3, is_latest_version=False)  # Should become latest
        
        mock_documents = [mock_doc1, mock_doc2, mock_doc3]
        
        # Mock database queries
        self.mock_db.query.return_value.filter.return_value.distinct.return_value.all.return_value = [
            ("test_document",)
        ]
        self.mock_db.query.return_value.filter.return_value.order_by.return_value.all.return_value = mock_documents
        
        result = self.service.repair_version_flags(self.mock_db, "user123")
        
        assert result['repairs_made'] == 1
        assert len(result['documents_repaired']) == 1
        assert result['documents_repaired'][0]['latest_version'] == 3
        
        # Verify flags were updated correctly
        assert mock_doc1.is_latest_version == False
        assert mock_doc2.is_latest_version == False
        assert mock_doc3.is_latest_version == True
    
    def test_edge_case_very_high_version_numbers(self):
        """Test handling of very high version numbers"""
        result = self.service.detect_document_version("document_v999999.pdf")
        
        assert result.base_name == "document"
        assert result.version == 999999
        assert result.has_version_pattern == True
    
    def test_edge_case_zero_version_number(self):
        """Test handling of zero version numbers"""
        result = self.service.detect_document_version("document_v0.pdf")
        
        assert result.base_name == "document"
        assert result.version == 0
        assert result.has_version_pattern == True
    
    def test_edge_case_complex_filename(self):
        """Test version detection with complex filenames"""
        test_cases = [
            ("My Complex Document Name_v2.1.pdf", "My Complex Document Name", 201),
            ("file-with-many-dashes_v5.docx", "file-with-many-dashes", 5),
            ("document.with.dots_v3.txt", "document.with.dots", 3),
            ("UPPERCASE_FILENAME_V7.PDF", "UPPERCASE_FILENAME", 7)
        ]
        
        for filename, expected_base, expected_version in test_cases:
            result = self.service.detect_document_version(filename)
            
            assert result.base_name == expected_base, f"Failed for {filename}"
            assert result.version == expected_version, f"Failed for {filename}"
            assert result.has_version_pattern == True, f"Failed for {filename}"


class TestVersionServiceIntegration:
    """Integration tests for version service with database operations"""
    
    @pytest.fixture
    def mock_documents(self):
        """Create mock document objects for testing"""
        return [
            Mock(
                id="doc1", normalized_name="test_doc", version=1, 
                is_latest_version=False, user_id="user123"
            ),
            Mock(
                id="doc2", normalized_name="test_doc", version=3, 
                is_latest_version=False, user_id="user123"
            ),
            Mock(
                id="doc3", normalized_name="test_doc", version=2, 
                is_latest_version=True, user_id="user123"  # Incorrect - should be v3
            )
        ]
    
    def test_update_version_flags_integration(self, mock_documents):
        """Test version flag updates with realistic document data"""
        mock_db = Mock(spec=Session)
        
        # Mock the query chain for getting latest version
        mock_db.query.return_value.filter.return_value.scalar.return_value = 3
        
        # Mock the update query
        mock_update_query = Mock()
        mock_db.query.return_value.filter.return_value.update = Mock()
        
        service = DocumentVersionService()
        service.update_version_flags(mock_db, "test_doc", "user123", 3)
        
        # Verify that update was called to set latest version
        assert mock_db.query.return_value.filter.return_value.update.call_count == 2
    
    def test_comprehensive_version_workflow(self):
        """Test complete version management workflow"""
        service = DocumentVersionService()
        
        # Test version detection
        version_info = service.detect_document_version("policy_document_v2.1.pdf")
        assert version_info.base_name == "policy_document"
        assert version_info.version == 201
        
        # Test conflict handling (mock no conflicts)
        mock_db = Mock(spec=Session)
        mock_db.query.return_value.filter.return_value.all.return_value = []
        
        final_version = service.handle_version_conflicts(
            mock_db, "policy_document", "user123", 201
        )
        assert final_version == 201
        
        # Test version history structure
        mock_db.query.return_value.filter.return_value.scalar.return_value = 201
        latest_version = service.get_latest_version_number(
            mock_db, "policy_document", "user123"
        )
        assert latest_version == 201


# Test the global service instance
def test_global_service_instance():
    """Test that the global service instance is properly configured"""
    assert version_service is not None
    assert isinstance(version_service, DocumentVersionService)
    assert len(version_service.version_patterns) > 0
    
    # Test that it can detect versions
    result = version_service.detect_document_version("test_v1.pdf")
    assert result.base_name == "test"
    assert result.version == 1