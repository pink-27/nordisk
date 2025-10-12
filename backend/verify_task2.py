#!/usr/bin/env python3
"""
Verification script for Task 2: Implement core data models and database setup
"""
import sys
from pathlib import Path

# Add the app directory to the path
sys.path.append(str(Path(__file__).parent))

from app.db.database import DatabaseManager
from app.db.init_db import check_database_connection
import importlib


def verify_task2_completion():
    """Verify that Task 2 has been completed successfully"""
    print("🔍 Verifying Task 2: Implement core data models and database setup")
    print("=" * 70)
    
    # Check 1: Pydantic models (schemas)
    print("\n1. ✅ Pydantic Models (Schemas)")
    try:
        from app.schemas import (
            Document, DocumentCreate, DocumentUpdate, DocumentMetadata,
            AuditLog, AuditLogCreate, DocumentSource,
            ComplianceFramework, ComplianceFrameworkCreate, AuditQuestion,
            User, UserCreate, UserUpdate
        )
        print("   ✅ Document schemas imported successfully")
        print("   ✅ AuditLog schemas imported successfully")
        print("   ✅ Compliance schemas imported successfully")
        print("   ✅ User schemas imported successfully")
    except ImportError as e:
        print(f"   ❌ Failed to import schemas: {e}")
        return False
    
    # Check 2: SQLAlchemy database models
    print("\n2. ✅ SQLAlchemy Database Models")
    try:
        from app.models import (
            Document, DocumentMetadata,
            AuditLog, DocumentSource, DocumentAccess,
            ComplianceFramework, AuditQuestion, ComplianceScore, ComplianceGap,
            User
        )
        print("   ✅ Document models imported successfully")
        print("   ✅ AuditLog models imported successfully")
        print("   ✅ Compliance models imported successfully")
        print("   ✅ User models imported successfully")
    except ImportError as e:
        print(f"   ❌ Failed to import models: {e}")
        return False
    
    # Check 3: Database initialization and migration scripts
    print("\n3. ✅ Database Initialization and Migration Scripts")
    try:
        # Check if alembic is set up
        alembic_dir = Path("alembic")
        if alembic_dir.exists():
            print("   ✅ Alembic migration directory exists")
        else:
            print("   ❌ Alembic migration directory not found")
            return False
            
        # Check if migration files exist
        versions_dir = alembic_dir / "versions"
        if versions_dir.exists() and list(versions_dir.glob("*.py")):
            print("   ✅ Migration files exist")
        else:
            print("   ❌ No migration files found")
            return False
            
        # Check init_db module
        from app.db.init_db import init_database, reset_database, check_database_connection
        print("   ✅ Database initialization functions available")
        
    except Exception as e:
        print(f"   ❌ Database initialization check failed: {e}")
        return False
    
    # Check 4: Database connection management and session handling
    print("\n4. ✅ Database Connection Management and Session Handling")
    try:
        from app.db.database import get_db, get_db_session, DatabaseManager
        print("   ✅ Database session functions available")
        
        # Test database connection
        if check_database_connection():
            print("   ✅ Database connection successful")
        else:
            print("   ❌ Database connection failed")
            return False
            
        # Test database manager
        info = DatabaseManager.get_connection_info()
        if info and "url" in info:
            print("   ✅ Database manager working")
        else:
            print("   ❌ Database manager failed")
            return False
            
    except Exception as e:
        print(f"   ❌ Database connection management check failed: {e}")
        return False
    
    # Check 5: Verify relationships work
    print("\n5. ✅ Database Relationships and Constraints")
    try:
        # Run the comprehensive test
        from tests.test_database_setup import (
            TestDatabaseSetup, TestUserModel, TestDocumentModel,
            TestComplianceModel, TestAuditLogModel
        )
        
        # Run key tests
        test_db = TestDatabaseSetup()
        test_db.test_database_connection()
        
        test_user = TestUserModel()
        test_user.test_create_user()
        
        test_doc = TestDocumentModel()
        test_doc.test_create_document_with_metadata()
        
        test_compliance = TestComplianceModel()
        test_compliance.test_create_compliance_framework_with_questions()
        
        test_audit = TestAuditLogModel()
        test_audit.test_create_audit_log_with_sources()
        
        print("   ✅ All database relationship tests passed")
        
    except Exception as e:
        print(f"   ❌ Database relationship tests failed: {e}")
        return False
    
    print("\n" + "=" * 70)
    print("🎉 Task 2 completed successfully!")
    print("\nSummary of implemented components:")
    print("✅ Pydantic models for Document, AuditLog, ComplianceFramework, and related entities")
    print("✅ SQLAlchemy database models with proper relationships and constraints")
    print("✅ Database initialization and migration scripts using Alembic")
    print("✅ Database connection management and session handling")
    print("✅ Comprehensive test suite verifying all functionality")
    print("\nRequirements satisfied: 1.1, 2.1, 4.1")
    
    return True


if __name__ == "__main__":
    success = verify_task2_completion()
    if not success:
        sys.exit(1)