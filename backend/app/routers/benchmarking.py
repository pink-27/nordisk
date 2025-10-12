"""
Benchmarking and Comparative Analysis API Router

This router provides endpoints for:
- Response comparison against expected answers
- Industry and peer benchmarking
- Improvement suggestion generation
- Comprehensive benchmarking reports
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Dict, Optional

from app.db.database import get_db
from app.services.benchmarking_service import BenchmarkingService
from app.schemas.benchmarking import (
    ResponseComparison,
    BenchmarkResult,
    ImprovementSuggestion,
    ComprehensiveBenchmarkReport,
    BenchmarkingRequest,
    ResponseAnalysis
)

router = APIRouter(prefix="/benchmarking", tags=["benchmarking"])
benchmarking_service = BenchmarkingService()


@router.post("/compare-response", response_model=ResponseComparison)
async def compare_response_to_expected(
    question_id: str,
    actual_response: str,
    framework_id: str,
    db: Session = Depends(get_db)
):
    """
    Compare an actual response against expected answer elements for a specific question.
    
    This endpoint analyzes how well a response addresses the expected elements of an audit question,
    providing detailed feedback on completeness and identifying gaps.
    """
    try:
        return await benchmarking_service.compare_response_to_expected(
            db=db,
            question_id=question_id,
            actual_response=actual_response,
            framework_id=framework_id
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error comparing response: {str(e)}"
        )


@router.post("/benchmark-industry", response_model=List[BenchmarkResult])
async def benchmark_against_industry_standards(
    framework_id: str,
    category: str,
    organization_metrics: Dict[str, float],
    industry: str = "financial_services",
    db: Session = Depends(get_db)
):
    """
    Benchmark organization metrics against industry standards.
    
    Compares your organization's performance metrics against industry averages
    and percentiles to identify areas of strength and improvement opportunities.
    """
    try:
        return await benchmarking_service.benchmark_against_industry_standards(
            db=db,
            framework_id=framework_id,
            category=category,
            organization_metrics=organization_metrics,
            industry=industry
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error benchmarking against industry standards: {str(e)}"
        )


@router.post("/benchmark-peers", response_model=List[BenchmarkResult])
async def benchmark_against_peers(
    framework_id: str,
    category: str,
    organization_metrics: Dict[str, float],
    peer_group: str = "mid_market",
    organization_size: str = "500-1000",
    industry_sector: str = "financial_services",
    db: Session = Depends(get_db)
):
    """
    Benchmark organization metrics against peer organizations.
    
    Compares your organization's performance against similar organizations
    in terms of size, industry, and peer group characteristics.
    """
    try:
        return await benchmarking_service.benchmark_against_peers(
            db=db,
            framework_id=framework_id,
            category=category,
            organization_metrics=organization_metrics,
            peer_group=peer_group,
            organization_size=organization_size,
            industry_sector=industry_sector
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error benchmarking against peers: {str(e)}"
        )


@router.post("/improvement-suggestions", response_model=List[ImprovementSuggestion])
async def generate_improvement_suggestions(
    framework_id: str,
    db: Session = Depends(get_db)
):
    """
    Generate improvement suggestions based on recent response comparisons and benchmark results.
    
    Analyzes gaps identified in response comparisons and benchmarking results to provide
    actionable improvement recommendations with priorities and implementation guidance.
    """
    try:
        # Get recent response comparisons and benchmark results
        from app.models.benchmarking import ResponseComparison as ResponseComparisonModel, BenchmarkResult as BenchmarkResultModel
        from sqlalchemy import desc
        
        response_comparisons = db.query(ResponseComparisonModel).filter(
            ResponseComparisonModel.framework_id == framework_id
        ).order_by(desc(ResponseComparisonModel.created_at)).limit(50).all()
        
        benchmark_results = db.query(BenchmarkResultModel).filter(
            BenchmarkResultModel.framework_id == framework_id
        ).order_by(desc(BenchmarkResultModel.created_at)).limit(50).all()
        
        # Convert to schema objects
        response_comparison_schemas = [ResponseComparison.from_orm(r) for r in response_comparisons]
        benchmark_result_schemas = [BenchmarkResult.from_orm(b) for b in benchmark_results]
        
        return await benchmarking_service.generate_improvement_suggestions(
            db=db,
            framework_id=framework_id,
            response_comparisons=response_comparison_schemas,
            benchmark_results=benchmark_result_schemas
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error generating improvement suggestions: {str(e)}"
        )


@router.post("/comprehensive-report", response_model=ComprehensiveBenchmarkReport)
async def create_comprehensive_benchmark_report(
    framework_id: str,
    benchmarking_request: BenchmarkingRequest,
    db: Session = Depends(get_db)
):
    """
    Create a comprehensive benchmarking analysis report.
    
    Generates a complete analysis including response comparisons, industry and peer benchmarking,
    improvement suggestions, and summary statistics for audit readiness assessment.
    """
    try:
        return await benchmarking_service.create_comprehensive_benchmark_report(
            db=db,
            framework_id=framework_id,
            benchmarking_request=benchmarking_request
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error creating comprehensive benchmark report: {str(e)}"
        )


@router.get("/response-comparisons/{framework_id}", response_model=List[ResponseComparison])
async def get_response_comparisons(
    framework_id: str,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    """
    Get recent response comparisons for a specific framework.
    
    Retrieves the most recent response comparison results for analysis and review.
    """
    try:
        from app.models.benchmarking import ResponseComparison as ResponseComparisonModel
        from sqlalchemy import desc
        
        comparisons = db.query(ResponseComparisonModel).filter(
            ResponseComparisonModel.framework_id == framework_id
        ).order_by(desc(ResponseComparisonModel.created_at)).limit(limit).all()
        
        return [ResponseComparison.from_orm(c) for c in comparisons]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving response comparisons: {str(e)}"
        )


@router.get("/benchmark-results/{framework_id}", response_model=List[BenchmarkResult])
async def get_benchmark_results(
    framework_id: str,
    benchmark_type: Optional[str] = None,
    category: Optional[str] = None,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    """
    Get recent benchmark results for a specific framework.
    
    Retrieves benchmark results with optional filtering by type and category.
    """
    try:
        from app.models.benchmarking import BenchmarkResult as BenchmarkResultModel
        from sqlalchemy import desc, and_
        
        query = db.query(BenchmarkResultModel).filter(
            BenchmarkResultModel.framework_id == framework_id
        )
        
        if benchmark_type:
            query = query.filter(BenchmarkResultModel.benchmark_type == benchmark_type)
        
        if category:
            query = query.filter(BenchmarkResultModel.category == category)
        
        results = query.order_by(desc(BenchmarkResultModel.created_at)).limit(limit).all()
        
        return [BenchmarkResult.from_orm(r) for r in results]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving benchmark results: {str(e)}"
        )


@router.get("/improvement-suggestions/{framework_id}", response_model=List[ImprovementSuggestion])
async def get_improvement_suggestions(
    framework_id: str,
    priority: Optional[str] = None,
    category: Optional[str] = None,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    """
    Get improvement suggestions for a specific framework.
    
    Retrieves improvement suggestions with optional filtering by priority and category.
    """
    try:
        from app.models.benchmarking import ImprovementSuggestion as ImprovementSuggestionModel
        from sqlalchemy import desc, and_
        
        query = db.query(ImprovementSuggestionModel).filter(
            ImprovementSuggestionModel.framework_id == framework_id
        )
        
        if priority:
            query = query.filter(ImprovementSuggestionModel.priority == priority)
        
        if category:
            query = query.filter(ImprovementSuggestionModel.category == category)
        
        suggestions = query.order_by(desc(ImprovementSuggestionModel.created_at)).limit(limit).all()
        
        return [ImprovementSuggestion.from_orm(s) for s in suggestions]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving improvement suggestions: {str(e)}"
        )


@router.delete("/response-comparison/{comparison_id}")
async def delete_response_comparison(
    comparison_id: str,
    db: Session = Depends(get_db)
):
    """
    Delete a specific response comparison record.
    """
    try:
        from app.models.benchmarking import ResponseComparison as ResponseComparisonModel
        
        comparison = db.query(ResponseComparisonModel).filter(
            ResponseComparisonModel.id == comparison_id
        ).first()
        
        if not comparison:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Response comparison not found"
            )
        
        db.delete(comparison)
        db.commit()
        
        return {"message": "Response comparison deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error deleting response comparison: {str(e)}"
        )


@router.get("/performance-summary/{framework_id}")
async def get_performance_summary(
    framework_id: str,
    db: Session = Depends(get_db)
):
    """
    Get a summary of performance metrics for a framework.
    
    Provides high-level statistics and trends for benchmarking performance.
    """
    try:
        from app.models.benchmarking import (
            ResponseComparison as ResponseComparisonModel,
            BenchmarkResult as BenchmarkResultModel,
            ImprovementSuggestion as ImprovementSuggestionModel
        )
        from sqlalchemy import func, desc
        
        # Get response comparison statistics
        response_stats = db.query(
            func.count(ResponseComparisonModel.id).label('total_responses'),
            func.avg(ResponseComparisonModel.completion_percentage).label('avg_completion'),
            func.count().filter(ResponseComparisonModel.completion_level == 'complete').label('complete_count'),
            func.count().filter(ResponseComparisonModel.completion_level == 'partial').label('partial_count'),
            func.count().filter(ResponseComparisonModel.completion_level == 'incomplete').label('incomplete_count')
        ).filter(ResponseComparisonModel.framework_id == framework_id).first()
        
        # Get benchmark performance statistics
        benchmark_stats = db.query(
            func.count(BenchmarkResultModel.id).label('total_benchmarks'),
            func.count().filter(BenchmarkResultModel.performance_rating == 'excellent').label('excellent_count'),
            func.count().filter(BenchmarkResultModel.performance_rating == 'above_average').label('above_avg_count'),
            func.count().filter(BenchmarkResultModel.performance_rating == 'below_average').label('below_avg_count')
        ).filter(BenchmarkResultModel.framework_id == framework_id).first()
        
        # Get improvement suggestion statistics
        suggestion_stats = db.query(
            func.count(ImprovementSuggestionModel.id).label('total_suggestions'),
            func.count().filter(ImprovementSuggestionModel.priority == 'critical').label('critical_count'),
            func.count().filter(ImprovementSuggestionModel.priority == 'high').label('high_count')
        ).filter(ImprovementSuggestionModel.framework_id == framework_id).first()
        
        return {
            "framework_id": framework_id,
            "response_analysis": {
                "total_responses": response_stats.total_responses or 0,
                "average_completion": round(response_stats.avg_completion or 0, 2),
                "complete_responses": response_stats.complete_count or 0,
                "partial_responses": response_stats.partial_count or 0,
                "incomplete_responses": response_stats.incomplete_count or 0
            },
            "benchmark_performance": {
                "total_benchmarks": benchmark_stats.total_benchmarks or 0,
                "excellent_performance": benchmark_stats.excellent_count or 0,
                "above_average_performance": benchmark_stats.above_avg_count or 0,
                "below_average_performance": benchmark_stats.below_avg_count or 0
            },
            "improvement_opportunities": {
                "total_suggestions": suggestion_stats.total_suggestions or 0,
                "critical_priority": suggestion_stats.critical_count or 0,
                "high_priority": suggestion_stats.high_count or 0
            }
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving performance summary: {str(e)}"
        )