"""
Tests for Version Management API Endpoints

Tests the REST API endpoints for document version management functionality.
"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch
from app.main import app
from app.schemas.document import DocumentVersionInfo


client = TestClient(app)


class TestVersionAPIEndpoints:
    """Test version management API endpoints"""
    
    def test_detect_version_endpoint(self):
        """Test the version detection endpoint"""
        # Test with a filename that has a version pattern
        response = client.post(
            "/api/v1/documents/versions/detect",
            data={"filename": "policy_document_v2.1.pdf"}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["base_name"] == "policy_document"
        assert data["version"] == 201  # 2.1 converted to 201
        assert data["has_version_pattern"] == True
        assert data["version_pattern"] == "major_minor"
    
    def test_detect_version_no_pattern(self):
        """Test version detection with filename without version pattern"""
        response = client.post(
            "/api/v1/documents/versions/detect",
            data={"filename": "simple_document.pdf"}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["base_name"] == "simple_document"
        assert data["version"] == 1
        assert data["has_version_pattern"] == False
    
    @patch('app.services.document_service.document_service.get_latest_documents')
    def test_get_latest_versions_endpoint(self, mock_get_latest):
        """Test the get latest versions endpoint"""
        # Mock the service response
        mock_documents = [
            Mock(
                id="doc1", normalized_name="test_doc", version=3, 
                is_latest_version=True, original_name="test_doc_v3.pdf"
            )
        ]
        mock_get_latest.return_value = mock_documents
        
        response = client.get("/api/v1/documents/versions/latest/user123")
        
        assert response.status_code == 200
        mock_get_latest.assert_called_once()
    
    @patch('app.services.document_service.document_service.get_document_versions')
    def test_get_document_versions_endpoint(self, mock_get_versions):
        """Test the get document versions endpoint"""
        # Mock the service response
        mock_versions = [
            Mock(
                id="doc1", normalized_name="test_doc", version=3, 
                is_latest_version=True, original_name="test_doc_v3.pdf"
            ),
            Mock(
                id="doc2", normalized_name="test_doc", version=2, 
                is_latest_version=False, original_name="test_doc_v2.pdf"
            )
        ]
        mock_get_versions.return_value = mock_versions
        
        response = client.get("/api/v1/documents/versions/test_doc/user123")
        
        assert response.status_code == 200
        mock_get_versions.assert_called_once_with(
            mock_get_versions.call_args[0][0],  # db session
            "test_doc", 
            "user123", 
            False  # latest_only default
        )
    
    @patch('app.services.document_service.document_service.get_version_history')
    def test_get_version_history_endpoint(self, mock_get_history):
        """Test the get version history endpoint"""
        # Mock the service response
        mock_history = {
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
        mock_get_history.return_value = mock_history
        
        response = client.get("/api/v1/documents/versions/history/test_doc/user123")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data == mock_history
        mock_get_history.assert_called_once()
    
    @patch('app.services.document_service.document_service.validate_version_consistency')
    def test_validate_version_consistency_endpoint(self, mock_validate):
        """Test the validate version consistency endpoint"""
        # Mock the service response
        mock_inconsistencies = [
            {
                'type': 'multiple_latest',
                'normalized_name': 'problematic_doc',
                'description': 'Multiple documents marked as latest version (2 found)',
                'severity': 'high'
            }
        ]
        mock_validate.return_value = mock_inconsistencies
        
        response = client.get("/api/v1/documents/versions/validate/user123")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["user_id"] == "user123"
        assert data["inconsistencies_found"] == 1
        assert data["inconsistencies"] == mock_inconsistencies
        assert data["is_consistent"] == False
        
        mock_validate.assert_called_once()
    
    @patch('app.services.document_service.document_service.repair_version_flags')
    def test_repair_version_flags_endpoint(self, mock_repair):
        """Test the repair version flags endpoint"""
        # Mock the service response
        mock_repair_result = {
            'repairs_made': 2,
            'documents_repaired': [
                {'normalized_name': 'doc1', 'latest_version': 3, 'total_versions': 3},
                {'normalized_name': 'doc2', 'latest_version': 1, 'total_versions': 1}
            ]
        }
        mock_repair.return_value = mock_repair_result
        
        response = client.post("/api/v1/documents/versions/repair/user123")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["user_id"] == "user123"
        assert data["repair_summary"] == mock_repair_result
        assert "Successfully repaired" in data["message"]
        
        mock_repair.assert_called_once()
    
    def test_version_detection_edge_cases(self):
        """Test version detection with various edge cases"""
        test_cases = [
            # Semantic versioning
            ("app_v1.2.3.pdf", "app", 10203, "semantic"),
            # Major.minor versioning
            ("doc_v2.1.docx", "doc", 201, "major_minor"),
            # Simple numeric
            ("file_v5.txt", "file", 5, "v_numeric"),
            ("report_123.pdf", "report", 123, "numeric"),
            # Space separated
            ("manual v7.pdf", "manual", 7, "space_v_numeric"),
            ("guide 42.docx", "guide", 42, "space_numeric"),
            # Parentheses
            ("policy (3).pdf", "policy", 3, "parentheses"),
            # Dot separated
            ("spec.v8.txt", "spec", 8, "dot_v_numeric"),
            # Dash separated
            ("readme-v9.md", "readme", 9, "dash_v_numeric"),
            ("changelog-10.txt", "changelog", 10, "dash_numeric"),
        ]
        
        for filename, expected_base, expected_version, expected_pattern in test_cases:
            response = client.post(
                "/api/v1/documents/versions/detect",
                data={"filename": filename}
            )
            
            assert response.status_code == 200, f"Failed for {filename}"
            data = response.json()
            
            assert data["base_name"] == expected_base, f"Base name failed for {filename}"
            assert data["version"] == expected_version, f"Version failed for {filename}"
            assert data["has_version_pattern"] == True, f"Pattern detection failed for {filename}"
            assert data["version_pattern"] == expected_pattern, f"Pattern type failed for {filename}"
    
    def test_error_handling_endpoints(self):
        """Test error handling in version endpoints"""
        # Test with non-existent document
        with patch('app.services.document_service.document_service.get_version_history') as mock_history:
            mock_history.return_value = {'total_versions': 0, 'latest_version': None}
            
            response = client.get("/api/v1/documents/versions/history/nonexistent/user123")
            assert response.status_code == 404
    
    def test_endpoint_parameter_validation(self):
        """Test parameter validation in endpoints"""
        # Test missing filename parameter
        response = client.post("/api/v1/documents/versions/detect", data={})
        assert response.status_code == 422  # Validation error
        
        # Test empty user_id
        response = client.get("/api/v1/documents/versions/latest/")
        assert response.status_code == 404  # Not found due to missing parameter


class TestVersionEndpointIntegration:
    """Integration tests for version endpoints with realistic scenarios"""
    
    def test_complete_version_workflow_via_api(self):
        """Test complete version management workflow through API"""
        # Step 1: Detect version from filename
        response = client.post(
            "/api/v1/documents/versions/detect",
            data={"filename": "company_policy_v2.1.pdf"}
        )
        
        assert response.status_code == 200
        version_info = response.json()
        assert version_info["base_name"] == "company_policy"
        assert version_info["version"] == 201
        
        # Step 2: Mock getting versions (would normally require uploaded documents)
        with patch('app.services.document_service.document_service.get_document_versions') as mock_versions:
            mock_versions.return_value = [
                Mock(id="1", version=201, is_latest_version=True),
                Mock(id="2", version=101, is_latest_version=False)
            ]
            
            response = client.get("/api/v1/documents/versions/company_policy/user123")
            assert response.status_code == 200
        
        # Step 3: Validate consistency
        with patch('app.services.document_service.document_service.validate_version_consistency') as mock_validate:
            mock_validate.return_value = []  # No inconsistencies
            
            response = client.get("/api/v1/documents/versions/validate/user123")
            assert response.status_code == 200
            data = response.json()
            assert data["is_consistent"] == True
    
    def test_version_conflict_scenario_via_api(self):
        """Test version conflict detection and repair through API"""
        # Step 1: Validate and find inconsistencies
        with patch('app.services.document_service.document_service.validate_version_consistency') as mock_validate:
            mock_validate.return_value = [
                {
                    'type': 'multiple_latest',
                    'normalized_name': 'conflicted_doc',
                    'description': 'Multiple documents marked as latest version (3 found)',
                    'severity': 'high'
                }
            ]
            
            response = client.get("/api/v1/documents/versions/validate/user123")
            assert response.status_code == 200
            data = response.json()
            assert data["is_consistent"] == False
            assert data["inconsistencies_found"] == 1
        
        # Step 2: Repair the inconsistencies
        with patch('app.services.document_service.document_service.repair_version_flags') as mock_repair:
            mock_repair.return_value = {
                'repairs_made': 1,
                'documents_repaired': [
                    {'normalized_name': 'conflicted_doc', 'latest_version': 5, 'total_versions': 5}
                ]
            }
            
            response = client.post("/api/v1/documents/versions/repair/user123")
            assert response.status_code == 200
            data = response.json()
            assert data["repair_summary"]["repairs_made"] == 1