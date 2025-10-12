from pydantic import BaseModel, Field, validator
from datetime import datetime
from typing import List, Optional, Dict, Any
from enum import Enum


class InconsistencyType(str, Enum):
    POLICY_CONFLICT = "policy_conflict"
    CONTRADICTORY_INFORMATION = "contradictory_information"
    MISSING_REFERENCE = "missing_reference"
    OUTDATED_DOCUMENT = "outdated_document"
    VERSION_MISMATCH = "version_mismatch"


class InconsistencySeverity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class DocumentInconsistencyBase(BaseModel):
    inconsistency_type: InconsistencyType
    severity: InconsistencySeverity
    title: str = Field(max_length=255)
    description: str
    source_section: Optional[str] = None
    source_line_number: Optional[int] = None
    target_section: Optional[str] = None
    target_line_number: Optional[int] = None
    context: Optional[Dict[str, Any]] = None
    confidence_score: float = Field(ge=0.0, le=1.0, default=0.0)


class DocumentInconsistencyCreate(DocumentInconsistencyBase):
    source_document_id: str
    target_document_id: Optional[str] = None
    user_id: str


class DocumentInconsistencyUpdate(BaseModel):
    is_resolved: Optional[bool] = None
    resolution_notes: Optional[str] = None
    resolved_by: Optional[str] = None


class DocumentInconsistency(DocumentInconsistencyBase):
    id: str
    source_document_id: str
    target_document_id: Optional[str] = None
    is_resolved: bool
    resolution_notes: Optional[str] = None
    resolved_at: Optional[datetime] = None
    resolved_by: Optional[str] = None
    detected_at: datetime
    updated_at: datetime
    user_id: str
    
    class Config:
        from_attributes = True


class DocumentDependencyBase(BaseModel):
    referenced_document_name: str = Field(max_length=255)
    reference_context: str
    reference_type: str = Field(max_length=50)


class DocumentDependencyCreate(DocumentDependencyBase):
    source_document_id: str
    referenced_document_id: Optional[str] = None
    user_id: str


class DocumentDependencyUpdate(BaseModel):
    referenced_document_id: Optional[str] = None
    is_broken: Optional[bool] = None
    is_verified: Optional[bool] = None


class DocumentDependency(DocumentDependencyBase):
    id: str
    source_document_id: str
    referenced_document_id: Optional[str] = None
    is_broken: bool
    is_verified: bool
    detected_at: datetime
    verified_at: Optional[datetime] = None
    user_id: str
    
    class Config:
        from_attributes = True


class ValidationReportBase(BaseModel):
    report_type: str = Field(max_length=50)
    total_documents_analyzed: int = Field(ge=0, default=0)
    total_inconsistencies_found: int = Field(ge=0, default=0)
    total_dependencies_checked: int = Field(ge=0, default=0)
    total_broken_dependencies: int = Field(ge=0, default=0)
    critical_issues: int = Field(ge=0, default=0)
    high_issues: int = Field(ge=0, default=0)
    medium_issues: int = Field(ge=0, default=0)
    low_issues: int = Field(ge=0, default=0)
    processing_time_seconds: float = Field(ge=0.0, default=0.0)
    status: str = Field(max_length=20, default="completed")
    summary: Optional[str] = None
    detailed_findings: Optional[Dict[str, Any]] = None
    recommendations: Optional[Dict[str, Any]] = None


class ValidationReportCreate(ValidationReportBase):
    user_id: str


class ValidationReport(ValidationReportBase):
    id: str
    created_at: datetime
    completed_at: Optional[datetime] = None
    user_id: str
    
    class Config:
        from_attributes = True


class ValidationSummary(BaseModel):
    """Summary of validation results"""
    total_documents: int
    total_inconsistencies: int
    total_dependencies: int
    broken_dependencies: int
    severity_breakdown: Dict[str, int]
    inconsistency_types: Dict[str, int]
    most_problematic_documents: List[Dict[str, Any]]
    recommendations: List[str]


class CrossDocumentValidationRequest(BaseModel):
    """Request model for cross-document validation"""
    user_id: str
    document_ids: Optional[List[str]] = None  # If None, validate all user documents
    validation_types: List[str] = Field(default_factory=lambda: ["all"])  # Types of validation to perform
    include_resolved: bool = Field(default=False)  # Include already resolved issues


class CrossDocumentValidationResponse(BaseModel):
    """Response model for cross-document validation"""
    validation_id: str
    status: str
    summary: ValidationSummary
    inconsistencies: List[DocumentInconsistency]
    dependencies: List[DocumentDependency]
    processing_time: float
    recommendations: List[str]


class InconsistencyResolutionRequest(BaseModel):
    """Request to resolve an inconsistency"""
    resolution_notes: str
    resolved_by: str


class DependencyVerificationRequest(BaseModel):
    """Request to verify a document dependency"""
    referenced_document_id: Optional[str] = None
    is_verified: bool = True


class ValidationMetrics(BaseModel):
    """Metrics for validation performance"""
    total_validations_run: int
    average_processing_time: float
    most_common_inconsistency_types: Dict[str, int]
    resolution_rate: float
    documents_with_issues: int
    clean_documents: int