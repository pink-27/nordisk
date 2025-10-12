from pydantic import BaseModel, Field
from datetime import datetime
from typing import List, Dict, Optional, Any
from enum import Enum


class BenchmarkType(str, Enum):
    INDUSTRY_STANDARD = "industry_standard"
    PEER_COMPARISON = "peer_comparison"
    EXPECTED_ANSWER = "expected_answer"
    BEST_PRACTICE = "best_practice"


class CompletionLevel(str, Enum):
    COMPLETE = "complete"
    PARTIAL = "partial"
    INCOMPLETE = "incomplete"
    MISSING = "missing"


class ImprovementPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ResponseComparison(BaseModel):
    """Comparison of actual response against expected answer"""
    question_id: str
    question_text: str
    actual_response: str
    expected_elements: List[str]
    matched_elements: List[str] = Field(default_factory=list)
    missing_elements: List[str] = Field(default_factory=list)
    additional_elements: List[str] = Field(default_factory=list)
    completion_percentage: float = Field(ge=0.0, le=100.0)
    completion_level: CompletionLevel
    confidence_score: float = Field(ge=0.0, le=1.0)
    
    class Config:
        from_attributes = True


class BenchmarkResult(BaseModel):
    """Result of benchmarking against industry standards or peers"""
    benchmark_type: BenchmarkType
    category: str
    metric_name: str
    actual_value: float
    benchmark_value: float
    variance_percentage: float
    performance_rating: str  # "above_average", "average", "below_average"
    industry_percentile: Optional[float] = None
    
    class Config:
        from_attributes = True


class ImprovementSuggestion(BaseModel):
    """Specific improvement suggestion based on gap analysis"""
    id: str
    category: str
    gap_description: str
    current_state: str
    target_state: str
    priority: ImprovementPriority
    estimated_effort: str
    resources_required: List[str] = Field(default_factory=list)
    implementation_steps: List[str] = Field(default_factory=list)
    expected_impact: str
    timeline: str
    related_questions: List[str] = Field(default_factory=list)
    
    class Config:
        from_attributes = True


class ComprehensiveBenchmarkReport(BaseModel):
    """Complete benchmarking analysis report"""
    framework_id: str
    framework_name: str
    analysis_date: datetime
    overall_score: float = Field(ge=0.0, le=100.0)
    
    # Response comparisons
    response_comparisons: List[ResponseComparison] = Field(default_factory=list)
    
    # Benchmark results
    benchmark_results: List[BenchmarkResult] = Field(default_factory=list)
    
    # Improvement suggestions
    improvement_suggestions: List[ImprovementSuggestion] = Field(default_factory=list)
    
    # Summary statistics
    total_questions_analyzed: int
    complete_responses: int
    partial_responses: int
    incomplete_responses: int
    missing_responses: int
    
    # Category performance
    category_performance: Dict[str, float] = Field(default_factory=dict)
    
    # Industry comparison
    industry_ranking: Optional[str] = None
    peer_comparison_summary: Dict[str, Any] = Field(default_factory=dict)
    
    class Config:
        from_attributes = True


class IndustryBenchmark(BaseModel):
    """Industry benchmark data for comparison"""
    industry: str
    category: str
    metric_name: str
    average_value: float
    median_value: float
    percentile_25: float
    percentile_75: float
    percentile_90: float
    sample_size: int
    last_updated: datetime
    
    class Config:
        from_attributes = True


class PeerBenchmark(BaseModel):
    """Peer organization benchmark data"""
    peer_group: str
    organization_size: str
    industry_sector: str
    category: str
    metric_name: str
    average_score: float
    top_quartile_score: float
    median_score: float
    bottom_quartile_score: float
    sample_size: int
    
    class Config:
        from_attributes = True


class BenchmarkingRequest(BaseModel):
    """Request for benchmarking analysis"""
    framework_name: str
    include_industry_comparison: bool = True
    include_peer_comparison: bool = True
    peer_group: Optional[str] = None
    organization_size: Optional[str] = None
    industry_sector: Optional[str] = None
    
    class Config:
        from_attributes = True


class ResponseAnalysis(BaseModel):
    """Detailed analysis of a single response"""
    question_id: str
    response_text: str
    key_concepts_identified: List[str] = Field(default_factory=list)
    completeness_score: float = Field(ge=0.0, le=1.0)
    quality_score: float = Field(ge=0.0, le=1.0)
    alignment_with_standards: float = Field(ge=0.0, le=1.0)
    gaps_identified: List[str] = Field(default_factory=list)
    strengths_identified: List[str] = Field(default_factory=list)
    
    class Config:
        from_attributes = True