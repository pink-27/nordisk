#!/usr/bin/env python3
"""
Simple test for Gap Analysis Service imports and basic functionality
"""

import sys
from pathlib import Path

# Add the backend directory to the Python path
backend_dir = Path(__file__).parent
sys.path.insert(0, str(backend_dir))

def test_imports():
    """Test that all required imports work"""
    print("Testing imports...")
    
    try:
        from app.services.gap_analysis_service import GapAnalysisService
        print("✅ GapAnalysisService imported successfully")
        
        from app.schemas.compliance import ReadinessAnalysis, RemediationSuggestion, GapSeverity
        print("✅ Compliance schemas imported successfully")
        
        from app.routers.gap_analysis import router
        print("✅ Gap analysis router imported successfully")
        
        # Test service initialization
        service = GapAnalysisService()
        print("✅ GapAnalysisService initialized successfully")
        
        # Test basic methods exist
        methods_to_check = [
            'analyze_compliance_readiness',
            'identify_missing_documents', 
            'detect_policy_conflicts',
            'calculate_compliance_score',
            'generate_readiness_report',
            'suggest_remediation'
        ]
        
        for method_name in methods_to_check:
            if hasattr(service, method_name):
                print(f"✅ Method {method_name} exists")
            else:
                print(f"❌ Method {method_name} missing")
                return False
        
        print("\n🎉 All imports and basic checks passed!")
        return True
        
    except Exception as e:
        print(f"❌ Import failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_router_endpoints():
    """Test that router endpoints are properly defined"""
    print("\nTesting router endpoints...")
    
    try:
        from app.routers.gap_analysis import router
        
        # Check that router has routes
        if hasattr(router, 'routes'):
            print(f"✅ Router has {len(router.routes)} routes defined")
            
            # List the routes
            for route in router.routes:
                if hasattr(route, 'path') and hasattr(route, 'methods'):
                    methods = getattr(route, 'methods', set())
                    print(f"   - {route.path} [{', '.join(methods)}]")
        
        return True
        
    except Exception as e:
        print(f"❌ Router test failed: {str(e)}")
        return False

if __name__ == "__main__":
    print("🔍 Gap Analysis Service - Simple Tests")
    print("=" * 50)
    
    success = True
    
    # Test imports
    if not test_imports():
        success = False
    
    # Test router
    if not test_router_endpoints():
        success = False
    
    if success:
        print("\n✅ All simple tests passed!")
        sys.exit(0)
    else:
        print("\n❌ Some tests failed!")
        sys.exit(1)