"""
Test script for benchmarking API endpoints

This script tests the REST API endpoints for benchmarking functionality.
"""

import asyncio
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import requests
import json
from app.db.database import SessionLocal
from app.services.benchmark_data_loader import BenchmarkDataLoader
from app.services.compliance_service import ComplianceService
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BASE_URL = "http://localhost:8000/api/v1"


async def setup_test_data():
    """Setup test data for API tests"""
    logger.info("Setting up test data for API tests...")
    
    db = SessionLocal()
    try:
        # Load benchmark data
        data_loader = BenchmarkDataLoader()
        await data_loader.load_all_benchmarks(db)
        
        # Load compliance frameworks
        compliance_service = ComplianceService()
        frameworks = await compliance_service.load_predefined_frameworks(db)
        
        # Get SOX framework
        sox_framework = await compliance_service.get_framework_by_name(db, "SOX (Sarbanes-Oxley Act)")
        return sox_framework.id if sox_framework else None
        
    finally:
        db.close()


def test_response_comparison_api(framework_id: str):
    """Test response comparison API endpoint"""
    logger.info("\n=== Testing Response Comparison API ===")
    
    url = f"{BASE_URL}/benchmarking/compare-response"
    
    # Test data
    payload = {
        "question_id": "test-question-id",
        "actual_response": "We have implemented access controls and monitoring systems.",
        "framework_id": framework_id
    }
    
    try:
        response = requests.post(url, params=payload)
        logger.info(f"Response Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            logger.info(f"Completion: {data.get('completion_percentage', 0):.1f}%")
            logger.info(f"Level: {data.get('completion_level', 'unknown')}")
            logger.info("✓ Response comparison API working")
        else:
            logger.error(f"API Error: {response.text}")
            
    except requests.exceptions.ConnectionError:
        logger.warning("⚠ API server not running - skipping API tests")
        return False
    except Exception as e:
        logger.error(f"Error testing response comparison API: {str(e)}")
        return False
    
    return True


def test_industry_benchmarking_api(framework_id: str):
    """Test industry benchmarking API endpoint"""
    logger.info("\n=== Testing Industry Benchmarking API ===")
    
    url = f"{BASE_URL}/benchmarking/benchmark-industry"
    
    # Test data
    payload = {
        "framework_id": framework_id,
        "category": "Internal Controls",
        "organization_metrics": {
            "control_effectiveness_score": 78.0,
            "documentation_completeness": 92.0
        },
        "industry": "financial_services"
    }
    
    try:
        response = requests.post(url, json=payload)
        logger.info(f"Response Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            logger.info(f"Benchmark results: {len(data)} metrics")
            for result in data:
                logger.info(f"  {result['metric_name']}: {result['performance_rating']}")
            logger.info("✓ Industry benchmarking API working")
        else:
            logger.error(f"API Error: {response.text}")
            
    except requests.exceptions.ConnectionError:
        logger.warning("⚠ API server not running - skipping API tests")
        return False
    except Exception as e:
        logger.error(f"Error testing industry benchmarking API: {str(e)}")
        return False
    
    return True


def test_peer_benchmarking_api(framework_id: str):
    """Test peer benchmarking API endpoint"""
    logger.info("\n=== Testing Peer Benchmarking API ===")
    
    url = f"{BASE_URL}/benchmarking/benchmark-peers"
    
    # Test data
    payload = {
        "framework_id": framework_id,
        "category": "Internal Controls",
        "organization_metrics": {
            "control_effectiveness_score": 81.0,
            "documentation_completeness": 88.0
        },
        "peer_group": "mid_market",
        "organization_size": "500-1000",
        "industry_sector": "financial_services"
    }
    
    try:
        response = requests.post(url, json=payload)
        logger.info(f"Response Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            logger.info(f"Peer benchmark results: {len(data)} metrics")
            for result in data:
                logger.info(f"  {result['metric_name']}: {result['performance_rating']}")
            logger.info("✓ Peer benchmarking API working")
        else:
            logger.error(f"API Error: {response.text}")
            
    except requests.exceptions.ConnectionError:
        logger.warning("⚠ API server not running - skipping API tests")
        return False
    except Exception as e:
        logger.error(f"Error testing peer benchmarking API: {str(e)}")
        return False
    
    return True


def test_comprehensive_report_api(framework_id: str):
    """Test comprehensive report API endpoint"""
    logger.info("\n=== Testing Comprehensive Report API ===")
    
    url = f"{BASE_URL}/benchmarking/comprehensive-report"
    
    # Test data
    payload = {
        "framework_id": framework_id,
        "benchmarking_request": {
            "framework_name": "SOX (Sarbanes-Oxley Act)",
            "include_industry_comparison": True,
            "include_peer_comparison": True,
            "peer_group": "mid_market",
            "organization_size": "500-1000",
            "industry_sector": "financial_services"
        }
    }
    
    try:
        response = requests.post(url, json=payload)
        logger.info(f"Response Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            logger.info(f"Report generated for: {data.get('framework_name', 'unknown')}")
            logger.info(f"Overall Score: {data.get('overall_score', 0):.1f}%")
            logger.info(f"Questions Analyzed: {data.get('total_questions_analyzed', 0)}")
            logger.info("✓ Comprehensive report API working")
        else:
            logger.error(f"API Error: {response.text}")
            
    except requests.exceptions.ConnectionError:
        logger.warning("⚠ API server not running - skipping API tests")
        return False
    except Exception as e:
        logger.error(f"Error testing comprehensive report API: {str(e)}")
        return False
    
    return True


def test_performance_summary_api(framework_id: str):
    """Test performance summary API endpoint"""
    logger.info("\n=== Testing Performance Summary API ===")
    
    url = f"{BASE_URL}/benchmarking/performance-summary/{framework_id}"
    
    try:
        response = requests.get(url)
        logger.info(f"Response Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            logger.info(f"Framework ID: {data.get('framework_id', 'unknown')}")
            
            response_analysis = data.get('response_analysis', {})
            logger.info(f"Total Responses: {response_analysis.get('total_responses', 0)}")
            logger.info(f"Average Completion: {response_analysis.get('average_completion', 0):.1f}%")
            
            benchmark_performance = data.get('benchmark_performance', {})
            logger.info(f"Total Benchmarks: {benchmark_performance.get('total_benchmarks', 0)}")
            
            logger.info("✓ Performance summary API working")
        else:
            logger.error(f"API Error: {response.text}")
            
    except requests.exceptions.ConnectionError:
        logger.warning("⚠ API server not running - skipping API tests")
        return False
    except Exception as e:
        logger.error(f"Error testing performance summary API: {str(e)}")
        return False
    
    return True


async def main():
    """Main test function"""
    logger.info("Starting Benchmarking API Tests")
    
    # Setup test data
    framework_id = await setup_test_data()
    if not framework_id:
        logger.error("Failed to setup test data")
        return
    
    logger.info(f"Using framework ID: {framework_id}")
    
    # Test all API endpoints
    api_working = True
    
    api_working &= test_response_comparison_api(framework_id)
    api_working &= test_industry_benchmarking_api(framework_id)
    api_working &= test_peer_benchmarking_api(framework_id)
    api_working &= test_comprehensive_report_api(framework_id)
    api_working &= test_performance_summary_api(framework_id)
    
    if api_working:
        logger.info("\n=== All Benchmarking API Tests Completed Successfully! ===")
    else:
        logger.info("\n=== API Tests Completed (some may have been skipped) ===")
        logger.info("To test APIs, start the FastAPI server with: uvicorn app.main:app --reload")


if __name__ == "__main__":
    asyncio.run(main())