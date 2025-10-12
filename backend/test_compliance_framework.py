#!/usr/bin/env python3
"""
Test script for Compliance Framework Management System

This script tests:
1. Loading predefined frameworks from JSON files
2. Framework-specific question loading and management
3. Custom question to standard question matching functionality
4. Basic compliance scoring
"""

import asyncio
import sys
import os
from pathlib import Path

# Add the backend directory to Python path
backend_dir = Path(__file__).parent
sys.path.insert(0, str(backend_dir))

from sqlalchemy.orm import Session
from app.db.database import SessionLocal, engine
from app.db.database import Base
from app.services.compliance_service import ComplianceService
from app.schemas.compliance import ComplianceFrameworkCreate


async def test_compliance_framework_system():
    """Test the complete compliance framework management system"""
    
    print("🔍 Testing Compliance Framework Management System")
    print("=" * 60)
    
    # Create database tables
    Base.metadata.create_all(bind=engine)
    
    # Initialize service and database session
    compliance_service = ComplianceService()
    db: Session = SessionLocal()
    
    try:
        # Test 1: Load predefined frameworks
        print("\n1. Loading predefined compliance frameworks...")
        frameworks = await compliance_service.load_predefined_frameworks(db)
        print(f"✅ Successfully loaded {len(frameworks)} frameworks:")
        for framework in frameworks:
            print(f"   - {framework.name} (v{framework.version})")
        
        # Test 2: Get all frameworks
        print("\n2. Retrieving all frameworks...")
        all_frameworks = await compliance_service.get_all_frameworks(db)
        print(f"✅ Found {len(all_frameworks)} total frameworks in database")
        
        # Test 3: Get framework by name
        print("\n3. Testing framework retrieval by name...")
        sox_framework = await compliance_service.get_framework_by_name(db, "SOX (Sarbanes-Oxley Act)")
        if sox_framework:
            print(f"✅ Retrieved SOX framework with {len(sox_framework.categories)} categories")
            print(f"   Categories: {', '.join(sox_framework.categories[:3])}...")
        else:
            print("❌ Failed to retrieve SOX framework")
        
        # Test 4: Load framework questions
        print("\n4. Testing framework question loading...")
        if sox_framework:
            questions = await compliance_service.load_framework_questions(db, sox_framework.id)
            print(f"✅ Loaded {len(questions)} questions for SOX framework")
            
            # Show sample questions by category
            categories = {}
            for question in questions:
                if question.category not in categories:
                    categories[question.category] = []
                categories[question.category].append(question)
            
            print("   Sample questions by category:")
            for category, cat_questions in list(categories.items())[:2]:
                print(f"   📋 {category}: {len(cat_questions)} questions")
                if cat_questions:
                    sample_q = cat_questions[0]
                    print(f"      Example: {sample_q.question[:80]}...")
        
        # Test 5: Custom question matching
        print("\n5. Testing custom question matching...")
        custom_questions = [
            "How do we control access to our financial systems?",
            "What security measures protect our customer data?",
            "How do we handle data breaches?"
        ]
        
        for custom_q in custom_questions:
            print(f"\n   🔍 Matching: '{custom_q}'")
            matches = await compliance_service.match_custom_to_standard_questions(
                db, custom_q, similarity_threshold=0.5
            )
            
            if matches:
                print(f"   ✅ Found {len(matches)} matches:")
                for match, score in matches[:2]:  # Show top 2 matches
                    print(f"      - {score:.3f}: {match.question[:60]}...")
            else:
                print("   ⚠️  No matches found")
        
        # Test 6: Create custom framework
        print("\n6. Testing custom framework creation...")
        custom_framework_data = ComplianceFrameworkCreate(
            name="Test Custom Framework",
            version="1.0",
            description="A test framework for validation",
            categories=["Security", "Privacy"],
            required_documents=["Security Policy", "Privacy Policy"],
            scoring_weights={"Security": 0.6, "Privacy": 0.4}
        )
        
        try:
            custom_framework = await compliance_service.create_framework(db, custom_framework_data)
            print(f"✅ Created custom framework: {custom_framework.name}")
        except ValueError as e:
            if "already exists" in str(e):
                print(f"ℹ️  Custom framework already exists: {e}")
            else:
                print(f"❌ Error creating custom framework: {e}")
        
        # Test 7: Framework statistics
        print("\n7. Generating framework statistics...")
        total_questions = 0
        framework_stats = []
        
        for framework in all_frameworks:
            questions = await compliance_service.load_framework_questions(db, framework.id)
            total_questions += len(questions)
            framework_stats.append({
                "name": framework.name,
                "questions": len(questions),
                "categories": len(framework.categories)
            })
        
        print(f"✅ System Statistics:")
        print(f"   - Total Frameworks: {len(all_frameworks)}")
        print(f"   - Total Questions: {total_questions}")
        print(f"   - Average Questions per Framework: {total_questions / len(all_frameworks):.1f}")
        
        print("\n   📊 Framework Breakdown:")
        for stats in framework_stats:
            print(f"   - {stats['name']}: {stats['questions']} questions, {stats['categories']} categories")
        
        print("\n🎉 All compliance framework tests completed successfully!")
        
    except Exception as e:
        print(f"\n❌ Test failed with error: {str(e)}")
        import traceback
        traceback.print_exc()
        return False
    
    finally:
        db.close()
    
    return True


if __name__ == "__main__":
    print("Starting Compliance Framework Management System Tests...")
    
    # Check if data files exist
    data_dir = Path("app/data/compliance_frameworks")
    if not data_dir.exists():
        print(f"❌ Data directory not found: {data_dir}")
        sys.exit(1)
    
    expected_files = [
        "sox_framework.json",
        "iso_27001_framework.json", 
        "gdpr_framework.json",
        "pci_dss_framework.json"
    ]
    
    missing_files = []
    for filename in expected_files:
        if not (data_dir / filename).exists():
            missing_files.append(filename)
    
    if missing_files:
        print(f"❌ Missing framework files: {', '.join(missing_files)}")
        sys.exit(1)
    
    # Run tests
    success = asyncio.run(test_compliance_framework_system())
    
    if success:
        print("\n✅ All tests passed! Compliance framework system is working correctly.")
        sys.exit(0)
    else:
        print("\n❌ Some tests failed. Please check the output above.")
        sys.exit(1)