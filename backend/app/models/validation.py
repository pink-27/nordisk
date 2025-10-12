from sqlalchemy import Column, String, Integer, Text, Boolean, DateTime, Float, JSON, ForeignKey, Enum as SQLEnum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.database import Base
import uuid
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


class DocumentInconsistency(Base):
    __tablename__ = "document_inconsistencies"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    inconsistency_type = Column(SQLEnum(InconsistencyType), nullable=False)
    severity = Column(SQLEnum(InconsistencySeverity), nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    
    # Source document information
    source_document_id = Column(String, ForeignKey("documents.id"), nullable=False)
    source_section = Column(Text, nullable=True)  # Specific section or text that has the issue
    source_line_number = Column(Integer, nullable=True)
    
    # Target document information (for conflicts between documents)
    target_document_id = Column(String, ForeignKey("documents.id"), nullable=True)
    target_section = Column(Text, nullable=True)
    target_line_number = Column(Integer, nullable=True)
    
    # Additional context and metadata
    context = Column(JSON, nullable=True)  # Additional context information
    confidence_score = Column(Float, nullable=False, default=0.0)  # Confidence in the detection
    
    # Status tracking
    is_resolved = Column(Boolean, nullable=False, default=False)
    resolution_notes = Column(Text, nullable=True)
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    resolved_by = Column(String, nullable=True)
    
    # Timestamps
    detected_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # User context
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    
    # Relationships
    source_document = relationship("Document", foreign_keys=[source_document_id], back_populates="source_inconsistencies")
    target_document = relationship("Document", foreign_keys=[target_document_id], back_populates="target_inconsistencies")
    user = relationship("User", back_populates="document_inconsistencies")


class DocumentDependency(Base):
    __tablename__ = "document_dependencies"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Source document that references another document
    source_document_id = Column(String, ForeignKey("documents.id"), nullable=False)
    
    # Referenced document information
    referenced_document_name = Column(String(255), nullable=False)  # Name as mentioned in source
    referenced_document_id = Column(String, ForeignKey("documents.id"), nullable=True)  # Actual document if found
    
    # Reference context
    reference_context = Column(Text, nullable=False)  # The text context where reference appears
    reference_type = Column(String(50), nullable=False)  # e.g., "policy_reference", "procedure_link", "document_citation"
    
    # Status
    is_broken = Column(Boolean, nullable=False, default=False)
    is_verified = Column(Boolean, nullable=False, default=False)
    
    # Timestamps
    detected_at = Column(DateTime(timezone=True), server_default=func.now())
    verified_at = Column(DateTime(timezone=True), nullable=True)
    
    # User context
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    
    # Relationships
    source_document = relationship("Document", foreign_keys=[source_document_id], back_populates="outgoing_dependencies")
    referenced_document = relationship("Document", foreign_keys=[referenced_document_id], back_populates="incoming_dependencies")
    user = relationship("User", back_populates="document_dependencies")


class ValidationReport(Base):
    __tablename__ = "validation_reports"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    report_type = Column(String(50), nullable=False)  # e.g., "full_validation", "incremental_validation"
    
    # Report metadata
    total_documents_analyzed = Column(Integer, nullable=False, default=0)
    total_inconsistencies_found = Column(Integer, nullable=False, default=0)
    total_dependencies_checked = Column(Integer, nullable=False, default=0)
    total_broken_dependencies = Column(Integer, nullable=False, default=0)
    
    # Severity breakdown
    critical_issues = Column(Integer, nullable=False, default=0)
    high_issues = Column(Integer, nullable=False, default=0)
    medium_issues = Column(Integer, nullable=False, default=0)
    low_issues = Column(Integer, nullable=False, default=0)
    
    # Processing information
    processing_time_seconds = Column(Float, nullable=False, default=0.0)
    status = Column(String(20), nullable=False, default="completed")  # pending, processing, completed, failed
    
    # Report content
    summary = Column(Text, nullable=True)
    detailed_findings = Column(JSON, nullable=True)
    recommendations = Column(JSON, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)
    
    # User context
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    
    # Relationships
    user = relationship("User", back_populates="validation_reports")