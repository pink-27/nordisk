#!/usr/bin/env python3
"""
Debug script to check method signatures
"""

import sys
from pathlib import Path
import inspect

# Add the backend directory to the Python path
backend_dir = Path(__file__).parent
sys.path.insert(0, str(backend_dir))

from app.services.gap_analysis_service import GapAnalysisService

def debug_signatures():
    service = GapAnalysisService()
    
    methods_to_check = [
        'analyze_compliance_readiness',
        'identify_missing_documents',
        'detect_policy_conflicts',
        'calculate_compliance_score'
    ]
    
    for method_name in methods_to_check:
        method = getattr(service, method_name)
        sig = inspect.signature(method)
        params = list(sig.parameters.keys())
        params_without_self = params[1:]  # Skip 'self'
        
        print(f"{method_name}:")
        print(f"  All params: {params}")
        print(f"  Without self: {params_without_self}")
        print()

if __name__ == "__main__":
    debug_signatures()