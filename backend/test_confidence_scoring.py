"""
Test suite for confidence scoring and source attribution system
"""
import pytest
from datetime import datetime, timedelta
from typing import List

from app.services.confidence_service import (
    ConfidenceService, 
    ConfidenceFactors, 
    Inconsistency, 
    InconsistencyType,
    AuditCitation,
    ConfidenceLevel
)
from app.schemas.vector import SearchResult


class TestConfidenceService:
    """Test cases for the ConfidenceService"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.confidence_service = ConfidenceService()
        
        # Create sample search results
        self.sample_search_results = [
            SearchResult(
                chunk_id="doc_1_chunk_0",
                document_id="doc_1",
                chunk_text="Access control requirements include multi-factor authentication and role-based permissions.",
                similarity_score=0.85,
                chunk_index=0,
                metadata={
                    "document_name": "Security Policy v2.pdf",
                    "version": 2,
                    "page_numbers": [5],
                    "upload_date": datetime.now().isoformat(),
                    "is_latest_version": True
                }
            ),
            SearchResult(
                chunk_id="doc_2_chunk_0",
                document_id="doc_2", 
                chunk_text="User authentication must use strong passwords and two-factor authentication.",
                similarity_score=0.78,
                chunk_index=0,
                metadata={
                    "document_name": "Access Control Standard v1.pdf",
                    "version": 1,
                    "page_numbers": [3],
                    "upload_date": (datetime.now() - timedelta(days=30)).isoformat(),
                    "is_latest_version": True
                }
            ),
            SearchResult(
                chunk_id="doc_3_chunk_0",
                document_id="doc_3",
                chunk_text="Authentication procedures require password complexity and regular updates.",
                similarity_score=0.72,
                chunk_index=0,
                metadata={
                    "document_name": "IT Procedures v3.pdf", 
                    "version": 3,
                    "page_numbers": [12, 13],
                    "upload_date": (datetime.now() - timedelta(days=60)).isoformat(),
                    "is_latest_version": True
                }
            )
        ]
        
        self.sample_query = "What are the access control requirements?"
        self.sample_response = "Access control requirements include multi-factor authentication, role-based permissions, strong passwords, and regular password updates. All users must authenticate using two-factor authentication."
    
    def test_calculate_confidence_score(self):
        """Test confidence score calculation"""
        confidence, factors = self.confidence_service.calculate_confidence_score(
            self.sample_search_results,
            self.sample_response,
            self.sample_query
        )
        
        # Confidence should be between 0 and 1
        assert 0.0 <= confidence <= 1.0
        
        # All factors should be between 0 and 1
        assert 0.0 <= factors.source_relevance <= 1.0
        assert 0.0 <= factors.source_count_factor <= 1.0
        assert 0.0 <= factors.response_completeness <= 1.0
        assert 0.0 <= factors.uncertainty_factor <= 1.0
        assert 0.0 <= factors.consistency_factor <= 1.0
        assert 0.0 <= factors.recency_factor <= 1.0
        assert 0.0 <= factors.authority_factor <= 1.0
        
        # With good search results, confidence should be reasonably high
        assert confidence > 0.5
    
    def test_source_relevance_calculation(self):
        """Test source relevance factor calculation"""
        relevance = self.confidence_service._calculate_source_relevance(self.sample_search_results)
        
        # Should be weighted average with higher weight for first results
        expected_weighted = (0.85 * 1.0 + 0.78 * 0.833 + 0.72 * 0.714) / 3
        assert abs(relevance - expected_weighted) < 0.1
    
    def test_source_count_factor(self):
        """Test source count factor calculation"""
        # Test with optimal number of sources (3-7)
        factor = self.confidence_service._calculate_source_count_factor(self.sample_search_results)
        assert factor >= 0.8  # Should be high with 3 sources
        
        # Test with too few sources
        single_source = [self.sample_search_results[0]]
        factor_low = self.confidence_service._calculate_source_count_factor(single_source)
        assert factor_low < factor  # Should be lower with fewer sources
    
    def test_uncertainty_factor(self):
        """Test uncertainty factor calculation"""
        # Response with no uncertainty indicators
        certain_response = "Access control requires multi-factor authentication and role-based permissions."
        factor_certain = self.confidence_service._calculate_uncertainty_factor(certain_response)
        
        # Response with uncertainty indicators
        uncertain_response = "Access control may require multi-factor authentication and possibly role-based permissions."
        factor_uncertain = self.confidence_service._calculate_uncertainty_factor(uncertain_response)
        
        # Certain response should have higher factor
        assert factor_certain > factor_uncertain
        assert factor_certain >= 0.8
        assert factor_uncertain < 0.8
    
    def test_detect_inconsistencies(self):
        """Test inconsistency detection"""
        # Create contradictory search results
        contradictory_results = [
            SearchResult(
                chunk_id="doc_1_chunk_0",
                document_id="doc_1",
                chunk_text="Multi-factor authentication is required for all users.",
                similarity_score=0.85,
                chunk_index=0,
                metadata={"document_name": "Policy A", "version": 1}
            ),
            SearchResult(
                chunk_id="doc_2_chunk_0",
                document_id="doc_2",
                chunk_text="Multi-factor authentication is not required for internal users.",
                similarity_score=0.80,
                chunk_index=0,
                metadata={"document_name": "Policy B", "version": 1}
            )
        ]
        
        inconsistencies = self.confidence_service.detect_inconsistencies(
            contradictory_results,
            "Multi-factor authentication requirements"
        )
        
        # Should detect contradictions
        assert len(inconsistencies) > 0
        contradiction_found = any(inc.type == InconsistencyType.CONTRADICTORY for inc in inconsistencies)
        assert contradiction_found
    
    def test_version_conflict_detection(self):
        """Test version conflict detection"""
        version_conflict_results = [
            SearchResult(
                chunk_id="doc_1_chunk_0",
                document_id="doc_1",
                chunk_text="Current access policy requirements.",
                similarity_score=0.85,
                chunk_index=0,
                metadata={
                    "document_name": "Security_Policy_v2.pdf",
                    "version": 2,
                    "is_latest_version": True
                }
            ),
            SearchResult(
                chunk_id="doc_2_chunk_0",
                document_id="doc_2",
                chunk_text="Old access policy requirements.",
                similarity_score=0.75,
                chunk_index=0,
                metadata={
                    "document_name": "Security_Policy_v1.pdf", 
                    "version": 1,
                    "is_latest_version": False
                }
            )
        ]
        
        inconsistencies = self.confidence_service.detect_inconsistencies(
            version_conflict_results,
            "Security policy requirements"
        )
        
        # Should detect version conflicts
        version_conflict_found = any(inc.type == InconsistencyType.CONFLICTING_VERSIONS for inc in inconsistencies)
        assert version_conflict_found
    
    def test_outdated_document_detection(self):
        """Test outdated document detection"""
        old_date = datetime.now() - timedelta(days=800)  # Over 2 years old
        
        outdated_results = [
            SearchResult(
                chunk_id="doc_1_chunk_0",
                document_id="doc_1",
                chunk_text="Old policy requirements.",
                similarity_score=0.85,
                chunk_index=0,
                metadata={
                    "document_name": "Old Policy.pdf",
                    "version": 1,
                    "upload_date": old_date.isoformat()
                }
            )
        ]
        
        inconsistencies = self.confidence_service.detect_inconsistencies(
            outdated_results,
            "Policy requirements"
        )
        
        # Should detect outdated documents
        outdated_found = any(inc.type == InconsistencyType.OUTDATED for inc in inconsistencies)
        assert outdated_found
    
    def test_generate_audit_citations(self):
        """Test audit citation generation"""
        confidence_scores = [0.85, 0.78, 0.72]
        
        citations = self.confidence_service.generate_audit_citations(
            self.sample_search_results,
            confidence_scores
        )
        
        assert len(citations) == len(self.sample_search_results)
        
        for citation in citations:
            assert isinstance(citation, AuditCitation)
            assert citation.citation_id is not None
            assert citation.document_name is not None
            assert citation.formatted_citation is not None
            assert 0.0 <= citation.confidence <= 1.0
    
    def test_citation_formatting(self):
        """Test audit citation formatting"""
        formatted = self.confidence_service._format_audit_citation(
            doc_name="Security Policy.pdf",
            doc_version=2,
            page_numbers=[5, 6],
            section_refs=["Section 3.1", "Section 3.2"],
            last_modified=datetime(2024, 1, 15),
            citation_id="abc123"
        )
        
        expected_elements = [
            "Security Policy.pdf (v2)",
            "pp. 5, 6",
            "Section 3.1, Section 3.2", 
            "last modified 2024-01-15",
            "[Ref: abc123]"
        ]
        
        for element in expected_elements:
            assert element in formatted
    
    def test_section_reference_extraction(self):
        """Test section reference extraction from text"""
        text_with_sections = """
        This document covers Section 3.1 and Section 3.2 requirements.
        See also Article 5.1 and Chapter 2 for additional details.
        """
        
        sections = self.confidence_service._extract_section_references(text_with_sections)
        
        assert len(sections) > 0
        assert any("Section 3.1" in section for section in sections)
        assert any("Section 3.2" in section for section in sections)
    
    def test_confidence_level_categorization(self):
        """Test confidence level categorization"""
        assert self.confidence_service.get_confidence_level(0.9) == ConfidenceLevel.HIGH
        assert self.confidence_service.get_confidence_level(0.7) == ConfidenceLevel.MEDIUM
        assert self.confidence_service.get_confidence_level(0.5) == ConfidenceLevel.LOW
        assert self.confidence_service.get_confidence_level(0.2) == ConfidenceLevel.VERY_LOW
    
    def test_confidence_explanation_generation(self):
        """Test confidence explanation generation"""
        factors = ConfidenceFactors(
            source_relevance=0.85,
            source_count_factor=0.80,
            response_completeness=0.90,
            uncertainty_factor=0.95,
            consistency_factor=0.88,
            recency_factor=0.75,
            authority_factor=0.82
        )
        
        inconsistencies = []
        
        explanation = self.confidence_service.generate_confidence_explanation(factors, inconsistencies)
        
        assert isinstance(explanation, str)
        assert len(explanation) > 0
        assert "High relevance" in explanation or "Moderate relevance" in explanation
    
    def test_empty_search_results(self):
        """Test handling of empty search results"""
        confidence, factors = self.confidence_service.calculate_confidence_score(
            [], "Some response", "Some query"
        )
        
        assert confidence == 0.0
        assert all(getattr(factors, field) == 0.0 for field in factors.__dataclass_fields__)
    
    def test_authority_factor_calculation(self):
        """Test authority factor calculation"""
        # Create results with authoritative documents
        auth_results = [
            SearchResult(
                chunk_id="doc_1_chunk_0",
                document_id="doc_1",
                chunk_text="This policy shall be mandatory for all users.",
                similarity_score=0.85,
                chunk_index=0,
                metadata={"document_name": "Security Policy Standard.pdf"}
            ),
            SearchResult(
                chunk_id="doc_2_chunk_0",
                document_id="doc_2",
                chunk_text="Guidelines suggest best practices.",
                similarity_score=0.75,
                chunk_index=0,
                metadata={"document_name": "Best Practices Guide.pdf"}
            )
        ]
        
        authority_factor = self.confidence_service._calculate_authority_factor(auth_results)
        
        # Should be reasonably high due to policy document and mandatory language
        assert authority_factor > 0.5
    
    def test_recency_factor_calculation(self):
        """Test recency factor calculation"""
        # Mix of recent and old documents
        mixed_age_results = [
            SearchResult(
                chunk_id="doc_1_chunk_0",
                document_id="doc_1",
                chunk_text="Recent policy.",
                similarity_score=0.85,
                chunk_index=0,
                metadata={"upload_date": datetime.now().isoformat()}
            ),
            SearchResult(
                chunk_id="doc_2_chunk_0",
                document_id="doc_2", 
                chunk_text="Old policy.",
                similarity_score=0.75,
                chunk_index=0,
                metadata={"upload_date": (datetime.now() - timedelta(days=400)).isoformat()}
            )
        ]
        
        recency_factor = self.confidence_service._calculate_recency_factor(mixed_age_results)
        
        # Should be between recent (1.0) and old (0.7) scores
        assert 0.7 < recency_factor < 1.0


if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v"])