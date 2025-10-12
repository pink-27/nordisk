#!/usr/bin/env python3
"""
API Test for Gap Analysis endpoints
"""

import requests
import json
import sys
from pathlib import Path

# Test configuration
BASE_URL = "http://localhost:8000/api/v1"
TEST_USER_ID = "test_user_gap_analysis"

def test_health_endpoint():
    """Test the health check endpoint"""
    try:
        response = requests.get(f"{BASE_URL}/gap-analysis/health")
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Health check passed: {data}")
            return True
        else:
            print(f"❌ Health check failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Health check error: {str(e)}")
        return False

def test_framework_requirements():
    """Test getting framework requirements"""
    try:
        framework_name = "SOX (Sarbanes-Oxley Act)"
        response = requests.get(f"{BASE_URL}/gap-analysis/frameworks/{framework_name}/requirements")
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Framework requirements retrieved:")
            print(f"   - Framework: {data['framework']['name']}")
            print(f"   - Categories: {len(data['framework']['categories'])}")
            print(f"   - Required documents: {len(data['framework']['required_documents'])}")
            print(f"   - Total questions: {data['total_questions']}")
            return True
        else:
            print(f"❌ Framework requirements failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Framework requirements error: {str(e)}")
        return False

def test_missing_documents():
    """Test missing documents detection"""
    try:
        framework_name = "SOX (Sarbanes-Oxley Act)"
        response = requests.get(
            f"{BASE_URL}/gap-analysis/missing-documents/{framework_name}",
            params={"user_id": TEST_USER_ID}
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Missing documents analysis:")
            print(f"   - Framework: {data['framework_name']}")
            print(f"   - Missing count: {data['missing_count']}")
            print(f"   - Compliance percentage: {data['compliance_percentage']:.1f}%")
            return True
        else:
            print(f"❌ Missing documents failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Missing documents error: {str(e)}")
        return False

def test_policy_conflicts():
    """Test policy conflict detection"""
    try:
        response = requests.post(
            f"{BASE_URL}/gap-analysis/detect-conflicts",
            params={"user_id": TEST_USER_ID}
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Policy conflicts analysis:")
            print(f"   - Total conflicts: {data['summary']['total_conflicts']}")
            print(f"   - Documents analyzed: {data['summary']['documents_analyzed']}")
            return True
        else:
            print(f"❌ Policy conflicts failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Policy conflicts error: {str(e)}")
        return False

def main():
    """Run all API tests"""
    print("🔍 Gap Analysis API Tests")
    print("=" * 40)
    
    tests = [
        ("Health Check", test_health_endpoint),
        ("Framework Requirements", test_framework_requirements),
        ("Missing Documents", test_missing_documents),
        ("Policy Conflicts", test_policy_conflicts),
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n📋 Testing: {test_name}")
        if test_func():
            passed += 1
        else:
            print(f"   Test failed!")
    
    print(f"\n📊 Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All API tests passed!")
        return True
    else:
        print("❌ Some API tests failed!")
        return False

if __name__ == "__main__":
    print("Starting Gap Analysis API Tests...")
    print("Make sure the FastAPI server is running on localhost:8000")
    
    success = main()
    sys.exit(0 if success else 1)