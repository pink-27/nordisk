#!/usr/bin/env python3
"""
Verification script for FastAPI project setup
"""

import sys
import importlib
from pathlib import Path

def check_import(module_name, description):
    """Check if a module can be imported"""
    try:
        importlib.import_module(module_name)
        print(f"✓ {description}")
        return True
    except ImportError as e:
        print(f"✗ {description}: {e}")
        return False

def check_file_structure():
    """Check if the project structure is correct"""
    required_files = [
        "app/__init__.py",
        "app/main.py",
        "app/core/__init__.py",
        "app/core/config.py",
        "app/models/__init__.py",
        "app/services/__init__.py",
        "app/routers/__init__.py",
        "app/db/__init__.py",
        "tests/__init__.py",
        "tests/test_main.py",
        "requirements.txt",
        "run.py",
        ".env.example"
    ]
    
    all_exist = True
    for file_path in required_files:
        if Path(file_path).exists():
            print(f"✓ {file_path}")
        else:
            print(f"✗ {file_path} - Missing")
            all_exist = False
    
    return all_exist

def main():
    """Main verification function"""
    print("FastAPI Project Setup Verification")
    print("=" * 40)
    
    print("\n1. Checking project structure:")
    structure_ok = check_file_structure()
    
    print("\n2. Checking core dependencies:")
    deps_ok = all([
        check_import("fastapi", "FastAPI framework"),
        check_import("uvicorn", "Uvicorn ASGI server"),
        check_import("pydantic", "Pydantic data validation"),
        check_import("pydantic_settings", "Pydantic settings"),
        check_import("dotenv", "Python-dotenv"),
    ])
    
    print("\n3. Checking application imports:")
    app_ok = all([
        check_import("app.main", "Main FastAPI application"),
        check_import("app.core.config", "Configuration module"),
    ])
    
    print("\n4. Testing FastAPI app creation:")
    try:
        from app.main import app
        print("✓ FastAPI app created successfully")
        app_creation_ok = True
    except Exception as e:
        print(f"✗ FastAPI app creation failed: {e}")
        app_creation_ok = False
    
    print("\n" + "=" * 40)
    if all([structure_ok, deps_ok, app_ok, app_creation_ok]):
        print("✓ All checks passed! Setup is complete.")
        return 0
    else:
        print("✗ Some checks failed. Please review the errors above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())