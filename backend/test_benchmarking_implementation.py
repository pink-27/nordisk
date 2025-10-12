"""
Test script for benchmarking and comparative analysis implementation

This script tests all the benchmarking features:
1. Response comparison against expected answers
2. Industry and peer benchmarking
3. Improvement suggestion generation
4. Comprehensive benchmarking reports
"""

import asyncio
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy.orm import Session
from app.db.database import SessionLocal, engine
from app.db.init_db import create_tables
from app.services.benchmarking_service import BenchmarkingService
from app.services.benchmark_data_loader import BenchmarkDataLoader
from app.services.compliance_service import ComplianceService
from app.models.compliance import ComplianceFramework, AuditQuestion
from app.schemas.benchmarking import BenchmarkingRequest
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def setup_test_data(db: Session):
    """Setup test data for benchmarking tests"""
    logger.info("Setting up test data...")
    
    # Create tables
    create_tables()
    
    # Load benchmark data
    data_loader = BenchmarkDataLoader()
    benchmark_counts = await data_loader.load_all_benchmarks(db)
    logger.info(f"Loaded benchmarks: {benchmark_counts}")
    
    # Load compliance frameworks
    compliance_service = ComplianceService()
    frameworks = await compliance_service.load_predefined_frameworks(db)
    logger.info(f"Loaded {len(frameworks)} compliance frameworks")
    
    # Get SOX framework for testing
    sox_framework = await compliance_service.get_framework_by_name(db, "SOX (Sarbanes-Oxley Act)")
    if not sox_framework:
        logger.error("SOX framework not found!")
        return None
    
    return sox_framework


async def test_response_comparison(db: Session, framework_id: str):
    """Test response comparison functionality"""
    logger.info("\n=== Testing Response Comparison ===")
    
    benchmarking_service = BenchmarkingService()
    
    # Get a test question
    question = db.query(AuditQuestion).filter(
        AuditQuestion.framework_id == framework_id
    ).first()
    
    if not question:
        logger.error("No questions found for framework")
        return
    
    # Test with a complete response
    complete_response = """
    Our organization has implemented comprehensive access controls including:
    - Role-based access control (RBAC) with segregation of duties
    - Multi-factor authentication for all financial systems
    - Regular access reviews and approval workflows
    - Automated monitoring of privileged access
    - Quarterly access certification process
    """
    
    comparison = await benchmarking_service.compare_response_to_expected(
        db=db,
        question_id=question.id,
        actual_response=complete_response,
        framework_id=framework_id
    )
    
    logger.info(f"Complete Response Analysis:")
    logger.info(f"  Completion: {comparison.completion_percentage:.1f}%")
    logger.info(f"  Level: {comparison.completion_level}")
    logger.info(f"  Matched elements: {len(comparison.matched_elements)}")
    logger.info(f"  Missing elements: {len(comparison.missing_elements)}")
    
    # Test with an incomplete response
    incomplete_response = "We have some access controls in place."
    
    comparison2 = await benchmarking_service.compare_response_to_expected(
        db=db,
        question_id=question.id,
        actual_response=incomplete_response,
        framework_id=framework_id
    )
    
    logger.info(f"\nIncomplete Response Analysis:")
    logger.info(f"  Completion: {comparison2.completion_percentage:.1f}%")
    logger.info(f"  Level: {comparison2.completion_level}")
    logger.info(f"  Missing elements: {comparison2.missing_elements}")


async def test_industry_benchmarking(db: Session, framework_id: str):
    """Test industry benchmarking functionality"""
    logger.info("\n=== Testing Industry Benchmarking ===")
    
    benchmarking_service = BenchmarkingService()
    
    # Sample organization metrics
    org_metrics = {
        "control_effectiveness_score": 78.0,  # Below average
        "documentation_completeness": 92.0,   # Above average
        "testing_coverage": 85.0              # Above average
    }
    
    results = await benchmarking_service.benchmark_against_industry_standards(
        db=db,
        framework_id=framework_id,
        category="Internal Controls",
        organization_metrics=org_metrics,
        industry="financial_services"
    )
    
    logger.info(f"Industry Benchmarking Results:")
    for result in results:
        logger.info(f"  {result.metric_name}:")
        logger.info(f"    Actual: {result.actual_value:.1f}")
        logger.info(f"    Benchmark: {result.benchmark_value:.1f}")
        logger.info(f"    Variance: {result.variance_percentage:.1f}%")
        logger.info(f"    Rating: {result.performance_rating}")
        logger.info(f"    Percentile: {result.industry_percentile}")


async def test_peer_benchmarking(db: Session, framework_id: str):
    """Test peer benchmarking functionality"""
    logger.info("\n=== Testing Peer Benchmarking ===")
    
    benchmarking_service = BenchmarkingService()
    
    # Sample organization metrics
    org_metrics = {
        "control_effectiveness_score": 81.0,
        "documentation_completeness": 88.0,
        "accuracy_score": 84.0
    }
    
    results = await benchmarking_service.benchmark_against_peers(
        db=db,
        framework_id=framework_id,
        category="Internal Controls",
        organization_metrics=org_metrics,
        peer_group="mid_market",
        organization_size="500-1000",
        industry_sector="financial_services"
    )
    
    logger.info(f"Peer Benchmarking Results:")
    for result in results:
        logger.info(f"  {result.metric_name}:")
        logger.info(f"    Actual: {result.actual_value:.1f}")
        logger.info(f"    Peer Average: {result.benchmark_value:.1f}")
        logger.info(f"    Variance: {result.variance_percentage:.1f}%")
        logger.info(f"    Rating: {result.performance_rating}")


async def test_improvement_suggestions(db: Session, framework_id: str):
    """Test improvement suggestion generation"""
    logger.info("\n=== Testing Improvement Suggestions ===")
    
    benchmarking_service = BenchmarkingService()
    
    # Get recent comparisons and benchmarks
    from app.models.benchmarking import ResponseComparison as ResponseComparisonModel, BenchmarkResult as BenchmarkResultModel
    from app.schemas.benchmarking import ResponseComparison, BenchmarkResult
    from sqlalchemy import desc
    
    response_comparisons = db.query(ResponseComparisonModel).filter(
        ResponseComparisonModel.framework_id == framework_id
    ).order_by(desc(ResponseComparisonModel.created_at)).limit(10).all()
    
    benchmark_results = db.query(BenchmarkResultModel).filter(
        BenchmarkResultModel.framework_id == framework_id
    ).order_by(desc(BenchmarkResultModel.created_at)).limit(10).all()
    
    # Convert to schema objects
    response_comparison_schemas = [ResponseComparison.from_orm(r) for r in response_comparisons]
    benchmark_result_schemas = [BenchmarkResult.from_orm(b) for b in benchmark_results]
    
    suggestions = await benchmarking_service.generate_improvement_suggestions(
        db=db,
        framework_id=framework_id,
        response_comparisons=response_comparison_schemas,
        benchmark_results=benchmark_result_schemas
    )
    
    logger.info(f"Generated {len(suggestions)} improvement suggestions:")
    for suggestion in suggestions:
        logger.info(f"  Priority: {suggestion.priority}")
        logger.info(f"  Category: {suggestion.category}")
        logger.info(f"  Gap: {suggestion.gap_description}")
        logger.info(f"  Timeline: {suggestion.timeline}")
        logger.info(f"  Steps: {len(suggestion.implementation_steps)}")
        logger.info("")


async def test_comprehensive_report(db: Session, framework_id: str):
    """Test comprehensive benchmarking report generation"""
    logger.info("\n=== Testing Comprehensive Report ===")
    
    benchmarking_service = BenchmarkingService()
    
    request = BenchmarkingRequest(
        framework_name="SOX (Sarbanes-Oxley Act)",
        include_industry_comparison=True,
        include_peer_comparison=True,
        peer_group="mid_market",
        organization_size="500-1000",
        industry_sector="financial_services"
    )
    
    report = await benchmarking_service.create_comprehensive_benchmark_report(
        db=db,
        framework_id=framework_id,
        benchmarking_request=request
    )
    
    logger.info(f"Comprehensive Report Generated:")
    logger.info(f"  Framework: {report.framework_name}")
    logger.info(f"  Overall Score: {report.overall_score:.1f}%")
    logger.info(f"  Total Questions Analyzed: {report.total_questions_analyzed}")
    logger.info(f"  Complete Responses: {report.complete_responses}")
    logger.info(f"  Partial Responses: {report.partial_responses}")
    logger.info(f"  Incomplete Responses: {report.incomplete_responses}")
    logger.info(f"  Response Comparisons: {len(report.response_comparisons)}")
    logger.info(f"  Benchmark Results: {len(report.benchmark_results)}")
    logger.info(f"  Improvement Suggestions: {len(report.improvement_suggestions)}")
    logger.info(f"  Industry Ranking: {report.industry_ranking}")
    
    if report.category_performance:
        logger.info(f"  Category Performance:")
        for category, score in report.category_performance.items():
            logger.info(f"    {category}: {score:.1f}%")


async def test_data_loader():
    """Test benchmark data loader"""
    logger.info("\n=== Testing Benchmark Data Loader ===")
    
    db = SessionLocal()
    try:
        data_loader = BenchmarkDataLoader()
        
        # Test getting available data
        industries = data_loader.get_available_industries()
        logger.info(f"Available industries: {industries}")
        
        peer_groups = data_loader.get_available_peer_groups()
        logger.info(f"Available peer groups: {list(peer_groups.keys())}")
        
        for group, config in peer_groups.items():
            logger.info(f"  {group}:")
            logger.info(f"    Sizes: {config['organization_sizes']}")
            logger.info(f"    Sectors: {config['industry_sectors']}")
    
    finally:
        db.close()


async def main():
    """Main test function"""
    logger.info("Starting Benchmarking Implementation Tests")
    
    db = SessionLocal()
    try:
        # Setup test data
        framework = await setup_test_data(db)
        if not framework:
            logger.error("Failed to setup test data")
            return
        
        framework_id = framework.id
        
        # Run all tests
        await test_response_comparison(db, framework_id)
        await test_industry_benchmarking(db, framework_id)
        await test_peer_benchmarking(db, framework_id)
        await test_improvement_suggestions(db, framework_id)
        await test_comprehensive_report(db, framework_id)
        
        logger.info("\n=== All Benchmarking Tests Completed Successfully! ===")
        
    except Exception as e:
        logger.error(f"Test failed: {str(e)}")
        import traceback
        traceback.print_exc()
    
    finally:
        db.close()
    
    # Test data loader separately
    await test_data_loader()


if __name__ == "__main__":
    asyncio.run(main())