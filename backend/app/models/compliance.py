from sqlalchemy import Column, String, Text, Float, Integer, DateTime, JSON, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.database import Base
import uuid


class ComplianceFramework(Base):
    __tablename__ = "compliance_frameworks"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(255), nullable=False, unique=True)
    version = Column(String(50), nullable=False)
    description = Column(Text, nullable=True)
    categories = Column(JSON, nullable=False, default=list)  # List of category names
    required_documents = Column(JSON, nullable=False, default=list)  # List of required doc types
    scoring_weights = Column(JSON, nullable=False, default=dict)  # Dict of category: weight
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    questions = relationship("AuditQuestion", back_populates="framework", cascade="all, delete-orphan")
    compliance_scores = relationship("ComplianceScore", back_populates="framework")
    compliance_gaps = relationship("ComplianceGap", back_populates="framework")


class AuditQuestion(Base):
    __tablename__ = "audit_questions"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    category = Column(String(255), nullable=False, index=True)
    question = Column(Text, nullable=False)
    expected_elements = Column(JSON, nullable=False, default=list)  # List of expected answer elements
    criticality = Column(String(20), nullable=False, default="medium")
    
    # Foreign keys
    framework_id = Column(String, ForeignKey("compliance_frameworks.id"), nullable=False)
    
    # Relationships
    framework = relationship("ComplianceFramework", back_populates="questions")


class ComplianceScore(Base):
    __tablename__ = "compliance_scores"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    framework_name = Column(String(255), nullable=False)
    overall_score = Column(Float, nullable=False)
    category_scores = Column(JSON, nullable=False, default=dict)  # Dict of category: score
    missing_documents = Column(JSON, nullable=False, default=list)  # List of missing doc names
    gaps_identified = Column(Integer, nullable=False, default=0)
    last_updated = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Foreign keys
    framework_id = Column(String, ForeignKey("compliance_frameworks.id"), nullable=False)
    
    # Relationships
    framework = relationship("ComplianceFramework", back_populates="compliance_scores")


class ComplianceGap(Base):
    __tablename__ = "compliance_gaps"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    category = Column(String(255), nullable=False, index=True)
    description = Column(Text, nullable=False)
    severity = Column(String(20), nullable=False, default="moderate")
    missing_documents = Column(JSON, nullable=False, default=list)  # List of missing doc names
    recommendations = Column(JSON, nullable=False, default=list)  # List of recommendation strings
    identified_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Foreign keys
    framework_id = Column(String, ForeignKey("compliance_frameworks.id"), nullable=False)
    
    # Relationships
    framework = relationship("ComplianceFramework", back_populates="compliance_gaps")