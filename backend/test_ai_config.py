#!/usr/bin/env python3
"""
Test script to verify AI platform configuration
"""
import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def test_environment_variables():
    """Test that required environment variables are set"""
    required_vars = [
        'GOOGLE_CLOUD_PROJECT',
        'VERTEX_AI_LOCATION',
        'GEMINI_MODEL_NAME'
    ]
    
    print("🔍 Checking environment variables...")
    for var in required_vars:
        value = os.getenv(var)
        if value:
            print(f"✅ {var}: {value}")
        else:
            print(f"❌ {var}: Not set")
            return False
    return True

def test_google_cloud_auth():
    """Test Google Cloud authentication"""
    try:
        from google.cloud import aiplatform
        
        print("\n🔍 Testing Google Cloud authentication...")
        
        # Initialize Vertex AI
        project_id = os.getenv('GOOGLE_CLOUD_PROJECT')
        location = os.getenv('VERTEX_AI_LOCATION', 'us-central1')
        
        aiplatform.init(project=project_id, location=location)
        print(f"✅ Successfully initialized Vertex AI for project: {project_id}")
        return True
        
    except Exception as e:
        print(f"❌ Google Cloud authentication failed: {str(e)}")
        return False

def test_vertex_ai_connection():
    """Test Vertex AI model connection"""
    try:
        from vertexai.generative_models import GenerativeModel
        
        print("\n🔍 Testing Vertex AI model connection...")
        
        model_name = os.getenv('GEMINI_MODEL_NAME', 'gemini-1.5-pro')
        model = GenerativeModel(model_name)
        
        # Simple test query
        response = model.generate_content("Hello, this is a test. Please respond with 'AI configuration successful'.")
        
        if response and response.text:
            print(f"✅ Model response: {response.text.strip()}")
            return True
        else:
            print("❌ No response from model")
            return False
            
    except Exception as e:
        print(f"❌ Vertex AI connection failed: {str(e)}")
        return False

def main():
    """Run all configuration tests"""
    print("🚀 Testing AI Platform Configuration\n")
    
    tests = [
        ("Environment Variables", test_environment_variables),
        ("Google Cloud Auth", test_google_cloud_auth),
        ("Vertex AI Connection", test_vertex_ai_connection)
    ]
    
    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append(result)
        except Exception as e:
            print(f"❌ {test_name} failed with error: {str(e)}")
            results.append(False)
    
    print(f"\n📊 Test Results: {sum(results)}/{len(results)} passed")
    
    if all(results):
        print("🎉 AI platform is properly configured!")
        return 0
    else:
        print("⚠️  Some configuration issues found. Please check the errors above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())