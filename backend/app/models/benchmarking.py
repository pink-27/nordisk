from sqlalchemy import Column, String, Text, Float, Integer, DateTime, JSON, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.database import Base
import uuid


class ResponseComparison(Base):
    __tablename__ = "response_comparisons"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    question_id = Column(String, nullable=False, index=True)
    question_text = Column(Text, nullable=False)
    actual_response = Column(Text, nullable=False)
    expected_elements = Column(JSON, nullable=False, default=list)
    matched_elements = Column(JSON, nullable=False, default=list)
    missing_elements = Column(JSON, nullable=False, default=list)
    additional_elements = Column(JSON, nullable=False, default=list)
    completion_percentage = Column(Float, nullable=False, default=0.0)
    completion_level = Column(String(20), nullable=False, default="incomplete")
    confidence_score = Column(Float, nullable=False, default=0.0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Foreign keys
    framework_id = Column(String, ForeignKey("compliance_frameworks.id"), nullable=False)
    
    # Relationships
    framework = relationship("ComplianceFramework")


class BenchmarkResult(Base):
    __tablename__ = "benchmark_results"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    benchmark_type = Column(String(50), nullable=False, index=True)
    category = Column(String(255), nullable=False, index=True)
    metric_name = Column(String(255), nullable=False)
    actual_value = Column(Float, nullable=False)
    benchmark_value = Column(Float, nullable=False)
    variance_percentage = Column(Float, nullable=False)
    performance_rating = Column(String(50), nullable=False)
    industry_percentile = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Foreign keys
    framework_id = Column(String, ForeignKey("compliance_frameworks.id"), nullable=False)
    
    # Relationships
    framework = relationship("ComplianceFramework")


class ImprovementSuggestion(Base):
    __tablename__ = "improvement_suggestions"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    category = Column(String(255), nullable=False, index=True)
    gap_description = Column(Text, nullable=False)
    current_state = Column(Text, nullable=False)
    target_state = Column(Text, nullable=False)
    priority = Column(String(20), nullable=False, default="medium")
    estimated_effort = Column(String(100), nullable=False)
    resources_required = Column(JSON, nullable=False, default=list)
    implementation_steps = Column(JSON, nullable=False, default=list)
    expected_impact = Column(Text, nullable=False)
    timeline = Column(String(100), nullable=False)
    related_questions = Column(JSON, nullable=False, default=list)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Foreign keys
    framework_id = Column(String, ForeignKey("compliance_frameworks.id"), nullable=False)
    
    # Relationships
    framework = relationship("ComplianceFramework")


class IndustryBenchmark(Base):
    __tablename__ = "industry_benchmarks"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    industry = Column(String(255), nullable=False, index=True)
    category = Column(String(255), nullable=False, index=True)
    metric_name = Column(String(255), nullable=False)
    average_value = Column(Float, nullable=False)
    median_value = Column(Float, nullable=False)
    percentile_25 = Column(Float, nullable=False)
    percentile_75 = Column(Float, nullable=False)
    percentile_90 = Column(Float, nullable=False)
    sample_size = Column(Integer, nullable=False)
    last_updated = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class PeerBenchmark(Base):
    __tablename__ = "peer_benchmarks"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    peer_group = Column(String(255), nullable=False, index=True)
    organization_size = Column(String(100), nullable=False)
    industry_sector = Column(String(255), nullable=False)
    category = Column(String(255), nullable=False, index=True)
    metric_name = Column(String(255), nullable=False)
    average_score = Column(Float, nullable=False)
    top_quartile_score = Column(Float, nullable=False)
    median_score = Column(Float, nullable=False)
    bottom_quartile_score = Column(Float, nullable=False)
    sample_size = Column(Integer, nullable=False)
    last_updated = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class BenchmarkReport(Base):
    __tablename__ = "benchmark_reports"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    framework_name = Column(String(255), nullable=False)
    analysis_date = Column(DateTime(timezone=True), server_default=func.now())
    overall_score = Column(Float, nullable=False, default=0.0)
    total_questions_analyzed = Column(Integer, nullable=False, default=0)
    complete_responses = Column(Integer, nullable=False, default=0)
    partial_responses = Column(Integer, nullable=False, default=0)
    incomplete_responses = Column(Integer, nullable=False, default=0)
    missing_responses = Column(Integer, nullable=False, default=0)
    category_performance = Column(JSON, nullable=False, default=dict)
    industry_ranking = Column(String(100), nullable=True)
    peer_comparison_summary = Column(JSON, nullable=False, default=dict)
    
    # Foreign keys
    framework_id = Column(String, ForeignKey("compliance_frameworks.id"), nullable=False)
    
    # Relationships
    framework = relationship("ComplianceFramework")


class ResponseAnalysis(Base):
    __tablename__ = "response_analyses"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    question_id = Column(String, nullable=False, index=True)
    response_text = Column(Text, nullable=False)
    key_concepts_identified = Column(JSON, nullable=False, default=list)
    completeness_score = Column(Float, nullable=False, default=0.0)
    quality_score = Column(Float, nullable=False, default=0.0)
    alignment_with_standards = Column(Float, nullable=False, default=0.0)
    gaps_identified = Column(JSON, nullable=False, default=list)
    strengths_identified = Column(JSON, nullable=False, default=list)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Foreign keys
    framework_id = Column(String, ForeignKey("compliance_frameworks.id"), nullable=False)
    
    # Relationships
    framework = relationship("ComplianceFramework")