from sqlalchemy import Column, String, Integer, Text, Boolean, DateTime, Float, JSON, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.database import Base
import uuid


class DocumentMetadata(Base):
    __tablename__ = "document_metadata"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    upload_date = Column(DateTime(timezone=True), server_default=func.now())
    file_size = Column(Integer, nullable=False)
    mime_type = Column(String(100), nullable=False)
    page_count = Column(Integer, nullable=True)
    checksum = Column(String(64), nullable=False, unique=True)
    
    # Relationship back to document
    document = relationship("Document", back_populates="document_metadata", uselist=False)


class Document(Base):
    __tablename__ = "documents"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    original_name = Column(String(255), nullable=False)
    normalized_name = Column(String(255), nullable=False, index=True)
    version = Column(Integer, nullable=False, default=1)
    file_path = Column(String(500), nullable=False)
    extracted_text = Column(Text, nullable=False, default="")
    processing_status = Column(String(20), nullable=False, default="pending")
    embeddings = Column(JSON, nullable=True)  # Store as JSON array
    is_latest_version = Column(Boolean, nullable=False, default=True, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Foreign keys
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    document_metadata_id = Column(String, ForeignKey("document_metadata.id"), nullable=False)
    
    # Relationships
    user = relationship("User", back_populates="documents")
    document_metadata = relationship("DocumentMetadata", back_populates="document")
    audit_sources = relationship("DocumentSource", back_populates="document")
    document_accesses = relationship("DocumentAccess", back_populates="document")
    
    # Cross-document validation relationships
    source_inconsistencies = relationship("DocumentInconsistency", foreign_keys="DocumentInconsistency.source_document_id", back_populates="source_document")
    target_inconsistencies = relationship("DocumentInconsistency", foreign_keys="DocumentInconsistency.target_document_id", back_populates="target_document")
    outgoing_dependencies = relationship("DocumentDependency", foreign_keys="DocumentDependency.source_document_id", back_populates="source_document")
    incoming_dependencies = relationship("DocumentDependency", foreign_keys="DocumentDependency.referenced_document_id", back_populates="referenced_document")
    
    # Indexes for common queries
    __table_args__ = (
        {"sqlite_autoincrement": True}
    )