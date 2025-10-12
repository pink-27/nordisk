from sqlalchemy import Column, String, Text, Float, DateTime, JSON, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.database import Base
import uuid


class AuditLog(Base):
    __tablename__ = "audit_logs"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    session_id = Column(String(255), nullable=False, index=True)
    query = Column(Text, nullable=False)
    response = Column(Text, nullable=False)
    overall_confidence = Column(Float, nullable=False)
    framework = Column(String(100), nullable=True)
    response_time = Column(Float, nullable=False)
    query_metadata = Column(JSON, nullable=True)
    
    # Foreign keys
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    
    # Relationships
    user = relationship("User", back_populates="audit_logs")
    sources = relationship("DocumentSource", back_populates="audit_log", cascade="all, delete-orphan")


class DocumentSource(Base):
    __tablename__ = "document_sources"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    document_name = Column(String(255), nullable=False)
    document_version = Column(String(20), nullable=False)
    relevant_sections = Column(JSON, nullable=False, default=list)  # List of strings
    page_numbers = Column(JSON, nullable=False, default=list)  # List of integers
    confidence = Column(Float, nullable=False)
    
    # Foreign keys
    audit_log_id = Column(String, ForeignKey("audit_logs.id"), nullable=False)
    document_id = Column(String, ForeignKey("documents.id"), nullable=False)
    
    # Relationships
    audit_log = relationship("AuditLog", back_populates="sources")
    document = relationship("Document", back_populates="audit_sources")


class DocumentAccess(Base):
    __tablename__ = "document_accesses"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    action = Column(String(50), nullable=False)
    ip_address = Column(String(45), nullable=True)  # IPv6 compatible
    user_agent = Column(Text, nullable=True)
    
    # Foreign keys
    document_id = Column(String, ForeignKey("documents.id"), nullable=False)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    
    # Relationships
    document = relationship("Document", back_populates="document_accesses")
    user = relationship("User", back_populates="document_accesses")