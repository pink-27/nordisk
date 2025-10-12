"""
Integration tests for Document Service with Version Management

Tests the complete integration between document processing and version management,
including edge cases and real-world scenarios.
"""

import pytest
import tempfile
import os
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from sqlalchemy.orm import Session
from fastapi import UploadFile
import io

from app.services.document_service import DocumentProcessingService
from app.services.version_service import DocumentVersionService
from app.models.document import Document, DocumentMetadata
from app.schemas.document import ProcessingStatus


class TestDocumentVersionIntegration:
    """Integration tests for document processing with version management"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.doc_service = DocumentProcessingService()
        self.version_service = DocumentVersionService()
        self.mock_db = Mock(spec=Session)
        
        # Create temporary directory for test files
        self.temp_dir = tempfile.mkdtemp()
        self.doc_service.upload_dir = Path(self.temp_dir)
    
    def teardown_method(self):
        """Clean up test fixtures"""
        # Clean up temporary files
        import shutil
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
    
    def create_mock_upload_file(self, filename: str, content: str = "Test content") -> UploadFile:
        """Create a mock UploadFile for testing"""
        file_obj = io.BytesIO(content.encode())
        return UploadFile(
            filename=filename,
            file=file_obj,
            size=len(content),
            headers={"content-type": "text/plain"}
        )
    
    @pytest.mark.asyncio
    async def test_version_detection_during_upload(self):
        """Test that version detection works correctly during document upload"""
        # Create mock file
        mock_file = self.create_mock_upload_file("policy_document_v2.pdf")
        
        # Mock database operations
        self.mock_db.query.return_value.filter.return_value.first.return_value = None  # No duplicate
        self.mock_db.query.return_value.filter.return_value.all.return_value = []  # No version conflicts
        self.mock_db.query.return_value.filter.return_value.scalar.return_value = 0  # No existing versions
        
        # Mock successful text extraction
        with patch.object(self.doc_service, 'extract_document_text', return_value=("Extracted text", 1)):
            with patch.object(self.doc_service, 'calculate_checksum', return_value="test_checksum"):
                with patch('app.services.document_service.DocumentMetadata') as MockMetadata:
                    with patch('app.services.document_service.Document') as MockDocument:
                        # Configure mocks
                        mock_metadata = Mock()
                        mock_metadata.id = "metadata_id"
                        MockMetadata.return_value = mock_metadata
                        
                        mock_document = Mock()
                        mock_document.id = "document_id"
                        MockDocument.return_value = mock_document
                        
                        # Test the upload
                        result = await self.doc_service.process_single_document(
                            mock_file, "user123", self.mock_db
                        )
                        
                        # Verify version detection worked
                        assert result.normalized_name == "policy_document"
                        assert result.version == 2
    
    @pytest.mark.asyncio
    async def test_version_conflict_resolution(self):
        """Test version conflict resolution during upload"""
        # Create mock file with version that conflicts
        mock_file = self.create_mock_upload_file("report_v3.pdf")
        
        # Mock existing versions 1, 2, 3 (conflict with v3)
        self.mock_db.query.return_value.filter.return_value.first.return_value = None  # No duplicate
        self.mock_db.query.return_value.filter.return_value.all.return_value = [(1,), (2,), (3,)]
        self.mock_db.query.return_value.filter.return_value.scalar.return_value = 3  # Highest existing
        
        with patch.object(self.doc_service, 'extract_document_text', return_value=("Extracted text", 1)):
            with patch.object(self.doc_service, 'calculate_checksum', return_value="test_checksum"):
                with patch('app.services.document_service.DocumentMetadata') as MockMetadata:
                    with patch('app.services.document_service.Document') as MockDocument:
                        # Configure mocks
                        mock_metadata = Mock()
                        mock_metadata.id = "metadata_id"
                        MockMetadata.return_value = mock_metadata
                        
                        mock_document = Mock()
                        mock_document.id = "document_id"
                        MockDocument.return_value = mock_document
                        
                        # Test the upload
                        result = await self.doc_service.process_single_document(
                            mock_file, "user123", self.mock_db
                        )
                        
                        # Should resolve conflict by using version 4
                        assert result.version == 4
    
    @pytest.mark.asyncio
    async def test_latest_version_flag_management(self):
        """Test that latest version flags are properly managed"""
        # Create mock file
        mock_file = self.create_mock_upload_file("manual_v5.pdf")
        
        # Mock no conflicts, but existing versions
        self.mock_db.query.return_value.filter.return_value.first.return_value = None
        self.mock_db.query.return_value.filter.return_value.all.return_value = []
        self.mock_db.query.return_value.filter.return_value.scalar.return_value = 5
        
        # Mock update operations
        mock_update = Mock()
        self.mock_db.query.return_value.filter.return_value.update = mock_update
        
        with patch.object(self.doc_service, 'extract_document_text', return_value=("Extracted text", 1)):
            with patch.object(self.doc_service, 'calculate_checksum', return_value="test_checksum"):
                with patch('app.services.document_service.DocumentMetadata') as MockMetadata:
                    with patch('app.services.document_service.Document') as MockDocument:
                        # Configure mocks
                        mock_metadata = Mock()
                        mock_metadata.id = "metadata_id"
                        MockMetadata.return_value = mock_metadata
                        
                        mock_document = Mock()
                        mock_document.id = "document_id"
                        MockDocument.return_value = mock_document
                        
                        # Test the upload
                        await self.doc_service.process_single_document(
                            mock_file, "user123", self.mock_db
                        )
                        
                        # Verify version flag updates were called
                        assert mock_update.call_count >= 1
    
    def test_get_latest_documents_integration(self):
        """Test retrieving latest documents through document service"""
        # Mock version service response
        mock_documents = [
            Mock(normalized_name="doc1", version=3, is_latest_version=True),
            Mock(normalized_name="doc2", version=1, is_latest_version=True),
            Mock(normalized_name="doc3", version=5, is_latest_version=True)
        ]
        
        with patch('app.services.version_service.version_service.get_all_latest_versions', 
                         return_value=mock_documents) as mock_get_latest:
            
            result = self.doc_service.get_latest_documents(self.mock_db, "user123")
            
            assert len(result) == 3
            assert all(doc.is_latest_version for doc in result)
            mock_get_latest.assert_called_once_with(self.mock_db, "user123")
    
    def test_get_document_versions_integration(self):
        """Test retrieving document versions through document service"""
        # Mock version service response
        mock_versions = [
            Mock(normalized_name="test_doc", version=3, is_latest_version=True),
            Mock(normalized_name="test_doc", version=2, is_latest_version=False),
            Mock(normalized_name="test_doc", version=1, is_latest_version=False)
        ]
        
        with patch('app.services.version_service.version_service.get_document_versions',
                         return_value=mock_versions) as mock_get_versions:
            
            result = self.doc_service.get_document_versions(
                self.mock_db, "test_doc", "user123", latest_only=False
            )
            
            assert len(result) == 3
            assert result[0].version == 3  # Should be ordered by version desc
            mock_get_versions.assert_called_once_with(
                self.mock_db, "test_doc", "user123", False
            )
    
    def test_version_history_integration(self):
        """Test getting version history through document service"""
        expected_history = {
            'normalized_name': 'test_doc',
            'total_versions': 3,
            'latest_version': 3,
            'versions': [
                {'version': 3, 'is_latest': True},
                {'version': 2, 'is_latest': False},
                {'version': 1, 'is_latest': False}
            ],
            'has_gaps': False,
            'missing_versions': []
        }
        
        with patch('app.services.version_service.version_service.get_version_history',
                         return_value=expected_history) as mock_get_history:
            
            result = self.doc_service.get_version_history(
                self.mock_db, "test_doc", "user123"
            )
            
            assert result == expected_history
            mock_get_history.assert_called_once_with(self.mock_db, "test_doc", "user123")
    
    def test_version_consistency_validation_integration(self):
        """Test version consistency validation through document service"""
        expected_inconsistencies = [
            {
                'type': 'multiple_latest',
                'normalized_name': 'problematic_doc',
                'description': 'Multiple documents marked as latest version (2 found)',
                'severity': 'high'
            }
        ]
        
        with patch('app.services.version_service.version_service.validate_version_consistency',
                         return_value=expected_inconsistencies) as mock_validate:
            
            result = self.doc_service.validate_version_consistency(self.mock_db, "user123")
            
            assert result == expected_inconsistencies
            mock_validate.assert_called_once_with(self.mock_db, "user123")
    
    def test_version_repair_integration(self):
        """Test version flag repair through document service"""
        expected_repair_result = {
            'repairs_made': 2,
            'documents_repaired': [
                {'normalized_name': 'doc1', 'latest_version': 3, 'total_versions': 3},
                {'normalized_name': 'doc2', 'latest_version': 1, 'total_versions': 1}
            ]
        }
        
        with patch('app.services.version_service.version_service.repair_version_flags',
                         return_value=expected_repair_result) as mock_repair:
            
            result = self.doc_service.repair_version_flags(self.mock_db, "user123")
            
            assert result == expected_repair_result
            mock_repair.assert_called_once_with(self.mock_db, "user123")
    
    @pytest.mark.asyncio
    async def test_bulk_upload_with_versions(self):
        """Test bulk upload with multiple versions of the same document"""
        # Create multiple files with different versions
        files = [
            self.create_mock_upload_file("policy_v1.pdf", "Version 1 content"),
            self.create_mock_upload_file("policy_v2.pdf", "Version 2 content"),
            self.create_mock_upload_file("policy_v3.pdf", "Version 3 content"),
            self.create_mock_upload_file("different_doc.pdf", "Different document")
        ]
        
        # Mock database operations for each file
        self.mock_db.query.return_value.filter.return_value.first.return_value = None
        self.mock_db.query.return_value.filter.return_value.all.return_value = []
        self.mock_db.query.return_value.filter.return_value.scalar.return_value = 0
        
        with patch.object(self.doc_service, 'extract_document_text', return_value=("Extracted text", 1)):
            with patch.object(self.doc_service, 'calculate_checksum', side_effect=["hash1", "hash2", "hash3", "hash4"]):
                with patch('app.services.document_service.DocumentMetadata') as MockMetadata:
                    with patch('app.services.document_service.Document') as MockDocument:
                        # Configure mocks to return different instances
                        MockMetadata.side_effect = lambda **kwargs: Mock(id=f"meta_{kwargs.get('checksum', 'default')}")
                        MockDocument.side_effect = lambda **kwargs: Mock(id=f"doc_{kwargs.get('version', 'default')}")
                        
                        # Test bulk upload
                        result = await self.doc_service.process_multiple_documents(
                            files, "user123", self.mock_db
                        )
                        
                        # All uploads should succeed
                        assert result.successful_count == 4
                        assert result.failed_count == 0
                        
                        # Check that versions were detected correctly
                        successful_uploads = result.successful_uploads
                        policy_uploads = [u for u in successful_uploads if u.normalized_name == "policy"]
                        
                        assert len(policy_uploads) == 3
                        versions = [u.version for u in policy_uploads]
                        assert set(versions) == {1, 2, 3}
    
    def test_edge_case_non_sequential_versions(self):
        """Test handling of non-sequential version numbers"""
        # Test version conflict resolution with non-sequential existing versions
        existing_versions = [(1,), (5,), (10,), (15,)]  # Non-sequential
        
        self.mock_db.query.return_value.filter.return_value.all.return_value = existing_versions
        
        # Try to add version 5 (conflicts)
        result = self.version_service.handle_version_conflicts(
            self.mock_db, "test_doc", "user123", 5
        )
        
        # Should find next available version
        assert result == 6
        
        # Try to add version 12 (between existing versions)
        result = self.version_service.handle_version_conflicts(
            self.mock_db, "test_doc", "user123", 12
        )
        
        # Should use 12 since it doesn't conflict
        assert result == 12
    
    def test_edge_case_missing_version_numbers(self):
        """Test handling of documents with missing version numbers in sequence"""
        # Mock documents with gaps: versions 1, 3, 5, 8
        mock_documents = [
            Mock(version=1, original_name="doc_v1.pdf", created_at="2023-01-01", 
                 is_latest_version=False, processing_status="completed"),
            Mock(version=3, original_name="doc_v3.pdf", created_at="2023-01-03", 
                 is_latest_version=False, processing_status="completed"),
            Mock(version=5, original_name="doc_v5.pdf", created_at="2023-01-05", 
                 is_latest_version=False, processing_status="completed"),
            Mock(version=8, original_name="doc_v8.pdf", created_at="2023-01-08", 
                 is_latest_version=True, processing_status="completed")
        ]
        
        with patch.object(self.version_service, 'get_document_versions', return_value=mock_documents):
            history = self.version_service.get_version_history(
                self.mock_db, "test_doc", "user123"
            )
            
            assert history['total_versions'] == 4
            assert history['latest_version'] == 8
            assert history['has_gaps'] == True
            assert set(history['missing_versions']) == {2, 4, 6, 7}
    
    def test_complex_filename_patterns(self):
        """Test version detection with complex real-world filename patterns"""
        test_cases = [
            # Complex document names with spaces and special characters
            ("Financial Report Q4 2023_v1.2.pdf", "Financial Report Q4 2023", 102),
            ("User Manual (Updated)_v3.docx", "User Manual (Updated)", 3),
            ("Policy-Document-Final_v2.1.3.pdf", "Policy-Document-Final", 20103),
            ("README_v1.0.0.txt", "README", 10000),  # Should match semantic pattern
            ("data_export_2023-12-01_v5.csv", "data_export_2023-12-01", 5),
            
            # Edge cases with numbers in base name
            ("Report2023_v2.pdf", "Report2023", 2),
            ("Version1Document_v3.pdf", "Version1Document", 3),
            ("File123_v456.txt", "File123", 456),
            
            # Different separators and formats
            ("document-v5.pdf", "document", 5),  # dash_v_numeric pattern
            ("file.v3.txt", "file", 3),
            ("report (5).docx", "report", 5),
            ("manual v7.pdf", "manual", 7)
        ]
        
        for filename, expected_base, expected_version in test_cases:
            result = self.version_service.detect_document_version(filename)
            
            assert result.base_name == expected_base, f"Base name failed for {filename}"
            assert result.version == expected_version, f"Version failed for {filename}"
            assert result.has_version_pattern == True, f"Pattern detection failed for {filename}"


class TestVersionServiceErrorHandling:
    """Test error handling and edge cases in version service"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.version_service = DocumentVersionService()
        self.mock_db = Mock(spec=Session)
    
    def test_database_error_handling(self):
        """Test handling of database errors during version operations"""
        # Mock database error
        self.mock_db.query.side_effect = Exception("Database connection error")
        
        # Should handle gracefully without crashing
        with pytest.raises(Exception):
            self.version_service.get_latest_version_number(
                self.mock_db, "test_doc", "user123"
            )
    
    def test_invalid_version_patterns(self):
        """Test handling of invalid or malformed version patterns"""
        invalid_patterns = [
            "document_v.pdf",      # Missing version number
            "document_v1.2.3.4.5.pdf",  # Too many version parts
            "document_v1.2.a.pdf", # Non-numeric version parts
            "document_v.2.3.pdf",  # Missing major version
            "document_vABC.pdf",   # Non-numeric version
        ]
        
        for pattern in invalid_patterns:
            result = self.version_service.detect_document_version(pattern)
            
            # Should fall back to default behavior (no version pattern)
            assert result.has_version_pattern == False
            assert result.version == 1
    
    def test_extremely_long_filenames(self):
        """Test handling of extremely long filenames"""
        # Create a very long filename
        long_base = "a" * 200
        long_filename = f"{long_base}_v5.pdf"
        
        result = self.version_service.detect_document_version(long_filename)
        
        assert result.base_name == long_base
        assert result.version == 5
        assert result.has_version_pattern == True
    
    def test_unicode_filenames(self):
        """Test handling of filenames with unicode characters"""
        unicode_filenames = [
            "文档_v2.pdf",           # Chinese characters
            "документ_v3.docx",      # Cyrillic characters
            "café_menu_v1.txt",      # Accented characters
            "résumé_v2.1.pdf"       # Mixed unicode
        ]
        
        for filename in unicode_filenames:
            result = self.version_service.detect_document_version(filename)
            
            # Should handle unicode gracefully
            assert result is not None
            assert isinstance(result.base_name, str)
            assert isinstance(result.version, int)