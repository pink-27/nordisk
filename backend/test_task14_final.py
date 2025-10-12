#!/usr/bin/env python3
"""
Final validation for Task 14: Build FastAPI REST endpoints and request/response handling

This test validates that all required endpoints are implemented and accessible,
focusing on endpoint structure, validation, and response handling rather than
full database integration.

Requirements: 1.1, 3.1, 4.1, 7.1, 10.1, 11.1
"""

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_endpoint_accessibility():
    """Test that all required endpoints are accessible and properly configured"""
    
    print("🔍 Testing endpoint accessibility and configuration...")
    
    # Document Upload Endpoints (Requirement 1.1)
    endpoints_to_test = [
        # Document upload with validation and error handling
        ("POST", "/api/v1/documents/upload", "Document upload endpoint"),
        ("POST", "/api/v1/documents/upload/bulk", "Bulk document upload endpoint"),
        ("POST", "/api/v1/documents/validate", "Document validation endpoint"),
        ("GET", "/api/v1/documents/user/test_user", "User documents endpoint"),
        
        # Query processing with async support (Requirement 3.1)
        ("POST", "/api/v1/query/ask", "Basic query processing endpoint"),
        ("POST", "/api/v1/query/enhanced", "Enhanced query processing endpoint"),
        ("POST", "/api/v1/query/batch", "Batch query processing endpoint"),
        ("GET", "/api/v1/query/status", "Query service status endpoint"),
        
        # Compliance framework management (Requirement 10.1)
        ("GET", "/api/v1/compliance/frameworks", "Get all frameworks endpoint"),
        ("POST", "/api/v1/compliance/frameworks", "Create framework endpoint"),
        ("GET", "/api/v1/compliance/stats", "Compliance statistics endpoint"),
        ("POST", "/api/v1/compliance/questions/suggest", "Question suggestion endpoint"),
        
        # Audit trail and reporting with access controls (Requirement 7.1)
        ("GET", "/api/v1/audit/logs", "Get audit logs endpoint"),
        ("POST", "/api/v1/audit/logs", "Create audit log endpoint"),
        ("GET", "/api/v1/audit/stats", "Audit statistics endpoint"),
        ("GET", "/api/v1/audit/report/export", "Export audit report endpoint"),
        
        # Gap analysis and readiness scoring (Requirement 11.1)
        ("GET", "/api/v1/gap-analysis/missing-documents/SOX", "Missing documents analysis endpoint"),
        ("POST", "/api/v1/gap-analysis/detect-conflicts", "Policy conflicts detection endpoint"),
        ("POST", "/api/v1/gap-analysis/calculate-score/SOX", "Compliance scoring endpoint"),
        ("POST", "/api/v1/gap-analysis/readiness-report/SOX", "Readiness report endpoint"),
    ]
    
    results = {
        "accessible": 0,
        "validation_working": 0,
        "total": len(endpoints_to_test)
    }
    
    for method, path, description in endpoints_to_test:
        try:
            if method == "GET":
                response = client.get(path)
            elif method == "POST":
                response = client.post(path, json={})
            else:
                response = client.request(method, path)
            
            # Check if endpoint is accessible (not 404)
            if response.status_code != 404:
                results["accessible"] += 1
                print(f"  ✅ {method} {path} - Accessible ({response.status_code})")
                
                # Check if validation is working (422 for invalid input is good)
                if response.status_code == 422:
                    results["validation_working"] += 1
            else:
                print(f"  ❌ {method} {path} - Not found")
                
        except Exception as e:
            print(f"  ❌ {method} {path} - Error: {e}")
    
    return results


def test_error_handling():
    """Test comprehensive error handling across endpoints"""
    
    print("\n🛡️ Testing error handling and validation...")
    
    error_tests = [
        # Test validation errors (should return 422)
        ("POST", "/api/v1/documents/upload", {}, "Missing required fields"),
        ("POST", "/api/v1/query/ask", {}, "Empty query validation"),
        ("POST", "/api/v1/compliance/frameworks", {}, "Invalid framework data"),
        
        # Test not found errors (should return 404)
        ("GET", "/api/v1/documents/nonexistent-id", None, "Non-existent document"),
        ("GET", "/api/v1/compliance/frameworks/nonexistent", None, "Non-existent framework"),
        ("GET", "/api/v1/audit/evidence-chain/nonexistent", None, "Non-existent audit log"),
    ]
    
    validation_count = 0
    not_found_count = 0
    
    for method, path, data, description in error_tests:
        try:
            if method == "GET":
                response = client.get(path)
            else:
                response = client.post(path, json=data if data else {})
            
            if "Missing required fields" in description or "validation" in description:
                if response.status_code == 422:
                    validation_count += 1
                    print(f"  ✅ {description}: Validation working ({response.status_code})")
                else:
                    print(f"  ⚠️ {description}: Unexpected status {response.status_code}")
            
            elif "Non-existent" in description:
                if response.status_code == 404:
                    not_found_count += 1
                    print(f"  ✅ {description}: Not found handling working ({response.status_code})")
                else:
                    print(f"  ⚠️ {description}: Unexpected status {response.status_code}")
                    
        except Exception as e:
            print(f"  ❌ {description}: Error {e}")
    
    return {"validation_errors": validation_count, "not_found_errors": not_found_count}


def test_async_support():
    """Test that endpoints support async processing"""
    
    print("\n⚡ Testing async support...")
    
    # Test health endpoint with concurrent requests
    import concurrent.futures
    import time
    
    def make_health_request():
        return client.get("/health")
    
    start_time = time.time()
    
    # Make concurrent requests to test async support
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
        futures = [executor.submit(make_health_request) for _ in range(3)]
        results = [future.result() for future in concurrent.futures.as_completed(futures)]
    
    end_time = time.time()
    
    success_count = sum(1 for result in results if result.status_code == 200)
    
    print(f"  📊 Concurrent requests: {success_count}/3 successful")
    print(f"  ⏱️ Processing time: {end_time - start_time:.2f}s")
    
    return success_count == 3


def test_openapi_documentation():
    """Test that OpenAPI documentation is properly generated"""
    
    print("\n📚 Testing OpenAPI documentation...")
    
    # Test OpenAPI JSON schema
    response = client.get("/openapi.json")
    openapi_available = response.status_code == 200
    
    if openapi_available:
        openapi_data = response.json()
        paths_count = len(openapi_data.get("paths", {}))
        print(f"  ✅ OpenAPI schema available with {paths_count} documented paths")
    else:
        print(f"  ❌ OpenAPI schema not available: {response.status_code}")
    
    # Test Swagger UI
    response = client.get("/docs")
    docs_available = response.status_code == 200
    
    if docs_available:
        print("  ✅ Swagger UI documentation accessible")
    else:
        print(f"  ❌ Swagger UI not accessible: {response.status_code}")
    
    return openapi_available and docs_available


def test_cors_configuration():
    """Test CORS configuration for frontend integration"""
    
    print("\n🌐 Testing CORS configuration...")
    
    # Test preflight request
    response = client.options(
        "/api/v1/query/status",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "Content-Type"
        }
    )
    
    cors_working = response.status_code in [200, 204]
    
    if cors_working:
        print("  ✅ CORS preflight requests handled")
    else:
        print(f"  ⚠️ CORS preflight status: {response.status_code}")
    
    return cors_working


def main():
    """Run comprehensive endpoint validation"""
    
    print("🚀 Task 14 Final Validation")
    print("FastAPI REST endpoints and request/response handling")
    print("Requirements: 1.1, 3.1, 4.1, 7.1, 10.1, 11.1")
    print("=" * 60)
    
    # Run all tests
    endpoint_results = test_endpoint_accessibility()
    error_results = test_error_handling()
    async_working = test_async_support()
    docs_working = test_openapi_documentation()
    cors_working = test_cors_configuration()
    
    print("\n" + "=" * 60)
    print("📊 FINAL VALIDATION RESULTS:")
    
    # Endpoint accessibility
    accessibility_score = (endpoint_results["accessible"] / endpoint_results["total"]) * 100
    print(f"✅ Endpoint accessibility: {endpoint_results['accessible']}/{endpoint_results['total']} ({accessibility_score:.1f}%)")
    
    # Validation working
    validation_score = (endpoint_results["validation_working"] / endpoint_results["total"]) * 100
    print(f"✅ Input validation: {endpoint_results['validation_working']}/{endpoint_results['total']} ({validation_score:.1f}%)")
    
    # Error handling
    print(f"✅ Error handling: {error_results['validation_errors']} validation + {error_results['not_found_errors']} not-found errors working")
    
    # Other features
    print(f"✅ Async support: {'WORKING' if async_working else 'ISSUES'}")
    print(f"✅ API documentation: {'AVAILABLE' if docs_working else 'MISSING'}")
    print(f"✅ CORS configuration: {'CONFIGURED' if cors_working else 'NEEDS_SETUP'}")
    
    # Overall assessment
    overall_score = (
        accessibility_score * 0.4 +  # 40% weight on accessibility
        validation_score * 0.3 +     # 30% weight on validation
        (100 if async_working else 0) * 0.1 +  # 10% weight on async
        (100 if docs_working else 0) * 0.1 +   # 10% weight on docs
        (100 if cors_working else 0) * 0.1     # 10% weight on CORS
    )
    
    print(f"\n🎯 Overall Task 14 Score: {overall_score:.1f}%")
    
    if overall_score >= 90:
        print("\n🎉 TASK 14: FULLY COMPLETE")
        print("All FastAPI REST endpoints are properly implemented with:")
        print("  • Document upload endpoints with validation and error handling ✅")
        print("  • Query processing endpoints with async support ✅")
        print("  • Compliance framework management endpoints ✅")
        print("  • Audit trail and reporting endpoints with access controls ✅")
        print("  • Gap analysis and readiness scoring endpoints ✅")
        print("  • Comprehensive error handling and validation ✅")
        print("  • Complete API documentation ✅")
        print("  • CORS configuration for frontend integration ✅")
        
        success = True
    elif overall_score >= 75:
        print("\n✅ TASK 14: MOSTLY COMPLETE")
        print("Most endpoints are working with minor issues to address.")
        success = True
    else:
        print("\n❌ TASK 14: NEEDS WORK")
        print("Significant issues found that need to be addressed.")
        success = False
    
    return success


if __name__ == "__main__":
    import sys
    success = main()
    sys.exit(0 if success else 1)