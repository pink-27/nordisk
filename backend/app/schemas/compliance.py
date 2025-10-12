from pydantic import BaseModel, Field
from datetime import datetime
from typing import List, Dict, Optional
from enum import Enum


class Criticality(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class GapSeverity(str, Enum):
    MINOR = "minor"
    MODERATE = "moderate"
    MAJOR = "major"
    CRITICAL = "critical"


class AuditQuestion(BaseModel):
    id: str
    category: str
    question: str
    expected_elements: List[str] = Field(default_factory=list)
    criticality: Criticality
    framework_id: str
    
    class Config:
        from_attributes = True


class ComplianceFrameworkBase(BaseModel):
    name: str
    version: str
    description: Optional[str] = None


class ComplianceFrameworkCreate(ComplianceFrameworkBase):
    categories: List[str] = Field(default_factory=list)
    required_documents: List[str] = Field(default_factory=list)
    scoring_weights: Dict[str, float] = Field(default_factory=dict)


class ComplianceFramework(ComplianceFrameworkBase):
    id: str
    categories: List[str]
    questions: List[AuditQuestion] = Field(default_factory=list)
    required_documents: List[str]
    scoring_weights: Dict[str, float]
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class ComplianceScore(BaseModel):
    framework_id: str
    framework_name: str
    overall_score: float = Field(ge=0.0, le=100.0)
    category_scores: Dict[str, float] = Field(default_factory=dict)
    missing_documents: List[str] = Field(default_factory=list)
    gaps_identified: int = Field(ge=0)
    last_updated: datetime
    
    class Config:
        from_attributes = True


class ComplianceGap(BaseModel):
    id: str
    framework_id: str
    category: str
    description: str
    severity: GapSeverity
    missing_documents: List[str] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)
    identified_at: datetime
    
    class Config:
        from_attributes = True


class ReadinessAnalysis(BaseModel):
    """Comprehensive compliance readiness analysis"""
    framework_id: str
    framework_name: str
    overall_readiness_percentage: float = Field(ge=0.0, le=100.0)
    category_readiness: Dict[str, float] = Field(default_factory=dict)
    total_questions: int
    answered_questions: int
    gaps: List[ComplianceGap] = Field(default_factory=list)
    missing_documents: List[str] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)
    analysis_date: datetime
    
    class Config:
        from_attributes = True


class RemediationSuggestion(BaseModel):
    gap_id: str
    priority: Criticality
    action_required: str
    estimated_effort: str
    resources_needed: List[str] = Field(default_factory=list)
    
    class Config:
        from_attributes = True