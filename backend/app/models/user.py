from sqlalchemy import Column, String, Boolean, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.database import Base
import uuid


class User(Base):
    __tablename__ = "users"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    email = Column(String(255), unique=True, nullable=False, index=True)
    full_name = Column(String(255), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(50), nullable=False, default="viewer")
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    last_login = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    documents = relationship("Document", back_populates="user")
    audit_logs = relationship("AuditLog", back_populates="user")
    document_accesses = relationship("DocumentAccess", back_populates="user")
    
    # Cross-document validation relationships
    document_inconsistencies = relationship("DocumentInconsistency", back_populates="user")
    document_dependencies = relationship("DocumentDependency", back_populates="user")
    validation_reports = relationship("ValidationReport", back_populates="user")
    
    # Session management relationships
    conversation_sessions = relationship("ConversationSession", back_populates="user")