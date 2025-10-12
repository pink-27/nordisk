"""
Pydantic schemas for confidence scoring and source attribution
"""
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum


class ConfidenceLevel(str, Enum):
    """Confidence level categories for responses"""
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    VERY_LOW = "very_low"


class InconsistencyType(str, Enum):
    """Types of inconsistencies that can be detected"""
    CONTRADICTORY = "contradictory"
    OUTDATED = "outdated"
    INCOMPLETE = "incomplete"
    CONFLICTING_VERSIONS = "conflicting_versions"
    MISSING_REFERENCE = "missing_reference"


class ConfidenceFactorsSchema(BaseModel):
    """Detailed breakdown of confidence scoring factors"""
    source_relevance: float = Field(..., ge=0.0, le=1.0, description="Average relevance of source documents")
    source_count_factor: float = Field(..., ge=0.0, le=1.0, description="Factor based on number and diversity of sources")
    response_completeness: float = Field(..., ge=0.0, le=1.0, description="Completeness of the response")
    uncertainty_factor: float = Field(..., ge=0.0, le=1.0, description="Factor based on uncertainty indicators")
    consistency_factor: float = Field(..., ge=0.0, le=1.0, description="Cross-document consistency factor")
    recency_factor: float = Field(..., ge=0.0, le=1.0, description="Document recency factor")
    authority_factor: float = Field(..., ge=0.0, le=1.0, description="Document authority factor")
    overall_confidence: float = Field(..., ge=0.0, le=1.0, description="Overall calculated confidence score")
    
    class Config:
        json_schema_extra = {
            "example": {
                "source_relevance": 0.85,
                "source_count_factor": 0.8,
                "response_completeness": 0.9,
                "uncertainty_factor": 0.95,
                "consistency_factor": 0.88,
                "recency_factor": 0.75,
                "authority_factor": 0.82,
                "overall_confidence": 0.84
            }
        }


class InconsistencySchema(BaseModel):
    """Schema for detected inconsistencies"""
    type: InconsistencyType = Field(..., description="Type of inconsistency detected")
    description: str = Field(..., description="Human-readable description of the inconsistency")
    affected_documents: List[str] = Field(..., description="List of document IDs affected by this inconsistency")
    severity: str = Field(..., description="Severity level: high, medium, or low")
    details: Dict[str, Any] = Field(default_factory=dict, description="Additional details about the inconsistency")
    
    class Config:
        json_schema_extra = {
            "example": {
                "type": "contradictory",
                "description": "Contradictory statements found between Policy A and Policy B",
                "affected_documents": ["doc_123", "doc_456"],
                "severity": "high",
                "details": {
                    "contradictions": [
                        {
                            "source_indices": [0, 1],
                            "type": "direct_contradiction",
                            "negative_text": "not allowed",
                            "positive_text": "allowed"
                        }
                    ],
                    "document_names": ["Policy A", "Policy B"]
                }
            }
        }


class AuditCitationSchema(BaseModel):
    """Schema for audit-ready citations"""
    citation_id: str = Field(..., description="Unique citation identifier")
    document_name: str = Field(..., description="Name of the source document")
    document_version: int = Field(..., description="Version of the source document")
    page_numbers: List[int] = Field(default_factory=list, description="Page numbers referenced")
    section_references: List[str] = Field(default_factory=list, description="Section references within the document")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score for this source")
    last_modified: Optional[datetime] = Field(None, description="Last modification date of the document")
    checksum: Optional[str] = Field(None, description="Document checksum for integrity verification")
    formatted_citation: str = Field(..., description="Formatted citation string ready for audit documentation")
    
    class Config:
        json_schema_extra = {
            "example": {
                "citation_id": "a1b2c3d4",
                "document_name": "Security Policy.pdf",
                "document_version": 2,
                "page_numbers": [5, 6],
                "section_references": ["Section 3.1", "Section 3.2"],
                "confidence": 0.85,
                "last_modified": "2024-01-15T10:30:00Z",
                "checksum": "sha256:abc123...",
                "formatted_citation": "Security Policy.pdf (v2), pp. 5-6, Section 3.1, Section 3.2, last modified 2024-01-15 [Ref: a1b2c3d4]"
            }
        }


class EnhancedDocumentSource(BaseModel):
    """Enhanced document source with confidence and citation information"""
    document_id: str = Field(..., description="Unique document identifier")
    document_name: str = Field(..., description="Name of the source document")
    document_version: int = Field(..., description="Version of the source document")
    relevant_sections: List[str] = Field(default_factory=list, description="Relevant text sections from the document")
    page_numbers: List[int] = Field(default_factory=list, description="Page numbers where information was found")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score for this source")
    citation: AuditCitationSchema = Field(..., description="Formatted audit citation")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata about the source")
    
    class Config:
        json_schema_extra = {
            "example": {
                "document_id": "doc_123",
                "document_name": "Security Policy.pdf",
                "document_version": 2,
                "relevant_sections": ["Access control requirements are defined as..."],
                "page_numbers": [5],
                "confidence": 0.85,
                "citation": {
                    "citation_id": "a1b2c3d4",
                    "document_name": "Security Policy.pdf",
                    "document_version": 2,
                    "page_numbers": [5],
                    "section_references": ["Section 3.1"],
                    "confidence": 0.85,
                    "formatted_citation": "Security Policy.pdf (v2), p. 5, Section 3.1 [Ref: a1b2c3d4]"
                },
                "metadata": {
                    "upload_date": "2024-01-15T10:30:00Z",
                    "file_size": 1024000,
                    "mime_type": "application/pdf"
                }
            }
        }


class ConfidenceAnalysisResult(BaseModel):
    """Complete confidence analysis result"""
    overall_confidence: float = Field(..., ge=0.0, le=1.0, description="Overall confidence score")
    confidence_level: ConfidenceLevel = Field(..., description="Categorical confidence level")
    confidence_factors: ConfidenceFactorsSchema = Field(..., description="Detailed breakdown of confidence factors")
    inconsistencies: List[InconsistencySchema] = Field(default_factory=list, description="Detected inconsistencies")
    explanation: str = Field(..., description="Human-readable explanation of the confidence score")
    recommendations: List[str] = Field(default_factory=list, description="Recommendations for improving confidence")
    
    class Config:
        json_schema_extra = {
            "example": {
                "overall_confidence": 0.84,
                "confidence_level": "high",
                "confidence_factors": {
                    "source_relevance": 0.85,
                    "source_count_factor": 0.8,
                    "response_completeness": 0.9,
                    "uncertainty_factor": 0.95,
                    "consistency_factor": 0.88,
                    "recency_factor": 0.75,
                    "authority_factor": 0.82,
                    "overall_confidence": 0.84
                },
                "inconsistencies": [],
                "explanation": "High relevance of source documents; Good diversity and number of sources",
                "recommendations": [
                    "Consider updating older documents to improve recency factor",
                    "Verify information with additional authoritative sources"
                ]
            }
        }


class EnhancedQueryResponse(BaseModel):
    """Enhanced query response with detailed confidence analysis"""
    success: bool = Field(..., description="Whether the query was processed successfully")
    response: str = Field(..., description="AI-generated response to the query")
    sources: List[EnhancedDocumentSource] = Field(default_factory=list, description="Enhanced source documents with citations")
    confidence_analysis: ConfidenceAnalysisResult = Field(..., description="Detailed confidence analysis")
    response_time: float = Field(..., ge=0.0, description="Time taken to process the query in seconds")
    query: str = Field(..., description="Original query text")
    session_id: Optional[str] = Field(None, description="Session identifier")
    user_id: str = Field(..., description="User who made the query")
    framework: Optional[str] = Field(None, description="Compliance framework used")
    search_results_count: Optional[int] = Field(None, description="Number of search results used for context")
    error: Optional[str] = Field(None, description="Error message if query failed")
    
    class Config:
        json_schema_extra = {
            "example": {
                "success": True,
                "response": "Based on the security policy document, access control requirements include...",
                "sources": [
                    {
                        "document_id": "doc_123",
                        "document_name": "Security Policy.pdf",
                        "document_version": 2,
                        "relevant_sections": ["Access control requirements are defined..."],
                        "page_numbers": [5],
                        "confidence": 0.85,
                        "citation": {
                            "citation_id": "a1b2c3d4",
                            "formatted_citation": "Security Policy.pdf (v2), p. 5 [Ref: a1b2c3d4]"
                        }
                    }
                ],
                "confidence_analysis": {
                    "overall_confidence": 0.84,
                    "confidence_level": "high",
                    "explanation": "High relevance of source documents"
                },
                "response_time": 2.34,
                "query": "What are the access control requirements?",
                "session_id": "session_123",
                "user_id": "user_456",
                "framework": "SOX",
                "search_results_count": 3
            }
        }


class SourceAttributionRequest(BaseModel):
    """Request for generating source attribution and citations"""
    document_ids: List[str] = Field(..., description="List of document IDs to generate citations for")
    query: str = Field(..., description="Original query for context")
    response_text: str = Field(..., description="Generated response text")
    framework: Optional[str] = Field(None, description="Compliance framework context")
    
    class Config:
        json_schema_extra = {
            "example": {
                "document_ids": ["doc_123", "doc_456"],
                "query": "What are the access control requirements?",
                "response_text": "Access control requirements include authentication, authorization, and audit logging...",
                "framework": "SOX"
            }
        }


class InconsistencyDetectionRequest(BaseModel):
    """Request for detecting inconsistencies across documents"""
    document_ids: List[str] = Field(..., description="List of document IDs to analyze for inconsistencies")
    query: Optional[str] = Field(None, description="Optional query context")
    framework: Optional[str] = Field(None, description="Compliance framework context")
    
    class Config:
        json_schema_extra = {
            "example": {
                "document_ids": ["doc_123", "doc_456", "doc_789"],
                "query": "What are the data retention policies?",
                "framework": "GDPR"
            }
        }


class InconsistencyDetectionResponse(BaseModel):
    """Response for inconsistency detection"""
    inconsistencies: List[InconsistencySchema] = Field(..., description="List of detected inconsistencies")
    total_documents_analyzed: int = Field(..., description="Total number of documents analyzed")
    analysis_summary: str = Field(..., description="Summary of the inconsistency analysis")
    recommendations: List[str] = Field(default_factory=list, description="Recommendations for resolving inconsistencies")
    
    class Config:
        json_schema_extra = {
            "example": {
                "inconsistencies": [
                    {
                        "type": "contradictory",
                        "description": "Contradictory data retention periods found",
                        "affected_documents": ["doc_123", "doc_456"],
                        "severity": "high",
                        "details": {}
                    }
                ],
                "total_documents_analyzed": 3,
                "analysis_summary": "Found 1 high-severity inconsistency across 3 documents",
                "recommendations": [
                    "Review and reconcile contradictory data retention periods",
                    "Ensure all policies reference the same authoritative source"
                ]
            }
        }