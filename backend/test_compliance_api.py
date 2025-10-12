#!/usr/bin/env python3
"""
Test script for Compliance Framework API endpoints

This script tests the REST API endpoints for compliance framework management.
"""

import asyncio
import sys
import os
from pathlib import Path

# Add the backend directory to Python path
backend_dir = Path(__file__).parent
sys.path.insert(0, str(backend_dir))

from fastapi.testclient import TestClient
from app.main import app
from app.db.database import SessionLocal, engine
from app.db.database import Base

def test_compliance_api():
    """Test the compliance framework API endpoints"""
    
    print("🔍 Testing Compliance Framework API Endpoints")
    print("=" * 60)
    
    # Create database tables
    Base.metadata.create_all(bind=engine)
    
    # Create test client
    client = TestClient(app)
    
    try:
        # Test 1: Load predefined frameworks
        print("\n1. Testing framework loading API...")
        response = client.post("/api/v1/compliance/frameworks/load-predefined")
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            frameworks = response.json()
            print(f"✅ Loaded {len(frameworks)} frameworks via API")
            for framework in frameworks:
                print(f"   - {framework['name']} (v{framework['version']})")
        else:
            print(f"❌ Failed to load frameworks: {response.text}")
            return False
        
        # Test 2: Get all frameworks
        print("\n2. Testing get all frameworks API...")
        response = client.get("/api/v1/compliance/frameworks")
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            frameworks = response.json()
            print(f"✅ Retrieved {len(frameworks)} frameworks via API")
        else:
            print(f"❌ Failed to get frameworks: {response.text}")
            return False
        
        # Test 3: Get specific framework
        print("\n3. Testing get framework by name API...")
        framework_name = "SOX (Sarbanes-Oxley Act)"
        response = client.get(f"/api/v1/compliance/frameworks/{framework_name}")
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            framework = response.json()
            print(f"✅ Retrieved framework: {framework['name']}")
            print(f"   Categories: {len(framework['categories'])}")
            framework_id = framework['id']
        else:
            print(f"❌ Failed to get framework: {response.text}")
            return False
        
        # Test 4: Get framework questions
        print("\n4. Testing get framework questions API...")
        response = client.get(f"/api/v1/compliance/frameworks/{framework_id}/questions")
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            questions = response.json()
            print(f"✅ Retrieved {len(questions)} questions for framework")
            if questions:
                sample_q = questions[0]
                print(f"   Sample: {sample_q['question'][:60]}...")
        else:
            print(f"❌ Failed to get questions: {response.text}")
            return False
        
        # Test 5: Custom question matching
        print("\n5. Testing custom question matching API...")
        custom_question = "How do we control access to financial data?"
        response = client.post(
            "/api/v1/compliance/questions/match",
            params={
                "custom_question": custom_question,
                "similarity_threshold": 0.5,
                "max_results": 5
            }
        )
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            matches = result['matches']
            print(f"✅ Found {len(matches)} matches for custom question")
            if matches:
                top_match = matches[0]
                print(f"   Best match ({top_match['similarity_score']:.3f}): {top_match['question']['question'][:60]}...")
        else:
            print(f"❌ Failed to match question: {response.text}")
            return False
        
        # Test 6: Framework categories
        print("\n6. Testing get framework categories API...")
        response = client.get(f"/api/v1/compliance/frameworks/{framework_name}/categories")
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            categories = result['categories']
            print(f"✅ Retrieved {len(categories)} categories")
            if categories:
                sample_cat = categories[0]
                print(f"   Sample: {sample_cat['name']} ({sample_cat['question_count']} questions)")
        else:
            print(f"❌ Failed to get categories: {response.text}")
            return False
        
        # Test 7: Search questions
        print("\n7. Testing question search API...")
        response = client.get(
            "/api/v1/compliance/search/questions",
            params={
                "query": "access control",
                "limit": 5
            }
        )
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            questions = result['questions']
            print(f"✅ Found {result['total_results']} questions matching search")
            print(f"   Returned: {len(questions)} questions")
        else:
            print(f"❌ Failed to search questions: {response.text}")
            return False
        
        # Test 8: Compliance statistics
        print("\n8. Testing compliance statistics API...")
        response = client.get("/api/v1/compliance/stats")
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            stats = response.json()
            print(f"✅ Retrieved compliance statistics:")
            print(f"   - Total Frameworks: {stats['total_frameworks']}")
            print(f"   - Total Questions: {stats['total_questions']}")
            print(f"   - Category Distribution: {len(stats['category_distribution'])} categories")
        else:
            print(f"❌ Failed to get statistics: {response.text}")
            return False
        
        # Test 9: Create custom framework
        print("\n9. Testing create custom framework API...")
        custom_framework = {
            "name": "API Test Framework",
            "version": "1.0",
            "description": "A test framework created via API",
            "categories": ["Testing", "Validation"],
            "required_documents": ["Test Policy", "Validation Procedures"],
            "scoring_weights": {"Testing": 0.7, "Validation": 0.3}
        }
        
        response = client.post("/api/v1/compliance/frameworks", json=custom_framework)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            framework = response.json()
            print(f"✅ Created custom framework: {framework['name']}")
        elif response.status_code == 400 and "already exists" in response.text:
            print(f"ℹ️  Framework already exists (expected on re-run)")
        else:
            print(f"❌ Failed to create framework: {response.text}")
            return False
        
        print("\n🎉 All compliance API tests completed successfully!")
        return True
        
    except Exception as e:
        print(f"\n❌ API test failed with error: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    print("Starting Compliance Framework API Tests...")
    
    success = test_compliance_api()
    
    if success:
        print("\n✅ All API tests passed! Compliance framework API is working correctly.")
        sys.exit(0)
    else:
        print("\n❌ Some API tests failed. Please check the output above.")
        sys.exit(1)