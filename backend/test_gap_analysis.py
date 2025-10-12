#!/usr/bin/env python3
"""
Test script for Gap Analysis and Compliance Scoring Engine

This script tests the implementation of task 10:
- Compliance readiness analysis algorithms
- Missing document detection based on framework requirements
- Policy conflict detection across multiple documents
- Compliance score calculation with category-specific weighting
- Readiness report generation with actionable recommendations
"""

import asyncio
import sys
import os
from pathlib import Path

# Add the backend directory to the Python path
backend_dir = Path(__file__).parent
sys.path.insert(0, str(backend_dir))

from sqlalchemy.orm import Session
from app.db.database import SessionLocal, engine
from app.models.compliance import ComplianceFramework, AuditQuestion, ComplianceScore, ComplianceGap
from app.models.document import Document, DocumentMetadata
from app.models.user import User
from app.services.gap_analysis_service import GapAnalysisService
from app.services.compliance_service import ComplianceService
from app.services.document_service import document_service
from app.schemas.compliance import ReadinessAnalysis, RemediationSuggestion
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def test_gap_analysis_service():
    """Test the gap analysis service functionality"""
    
    print("🔍 Testing Gap Analysis and Compliance Scoring Engine")
    print("=" * 60)
    
    # Create database session
    db = SessionLocal()
    
    try:
        # Initialize services
        gap_service = GapAnalysisService()
        compliance_service = ComplianceService()
        
        print("✅ Services initialized successfully")
        
        # Test 1: Load compliance frameworks
        print("\n📋 Test 1: Loading compliance frameworks...")
        frameworks = await compliance_service.load_predefined_frameworks(db)
        print(f"✅ Loaded {len(frameworks)} compliance frameworks")
        
        if not frameworks:
            print("❌ No frameworks loaded. Creating test framework...")
            await create_test_framework(db, compliance_service)
            frameworks = await compliance_service.get_all_frameworks(db)
        
        # Test 2: Create test documents
        print("\n📄 Test 2: Creating test documents...")
        test_user_id = "test_user_gap_analysis"
        documents = await create_test_documents(db, test_user_id)
        print(f"✅ Created {len(documents)} test documents")
        
        # Test 3: Missing document detection
        print("\n🔍 Test 3: Testing missing document detection...")
        framework_name = frameworks[0].name
        framework = await compliance_service.get_framework_by_name(db, framework_name)
        
        missing_docs = await gap_service.identify_missing_documents(db, documents, framework)
        print(f"✅ Identified {len(missing_docs)} missing documents:")
        for doc in missing_docs[:5]:  # Show first 5
            print(f"   - {doc}")
        
        # Test 4: Policy conflict detection
        print("\n⚠️  Test 4: Testing policy conflict detection...")
        conflicts = await gap_service.detect_policy_conflicts(db, documents)
        print(f"✅ Detected {len(conflicts)} policy conflicts:")
        for conflict in conflicts[:3]:  # Show first 3
            print(f"   - {conflict.get('type', 'Unknown')}: {conflict.get('description', 'No description')}")
        
        # Test 5: Compliance score calculation
        print("\n📊 Test 5: Testing compliance score calculation...")
        score = await gap_service.calculate_compliance_score(db, documents, framework_name, test_user_id)
        print(f"✅ Compliance score calculated: {score.overall_score:.1f}%")
        print(f"   - Framework: {score.framework_name}")
        print(f"   - Missing documents: {len(score.missing_documents)}")
        print(f"   - Gaps identified: {score.gaps_identified}")
        
        # Test 6: Compliance readiness analysis
        print("\n🎯 Test 6: Testing compliance readiness analysis...")
        analysis = await gap_service.analyze_compliance_readiness(db, documents, framework_name, test_user_id)
        print(f"✅ Readiness analysis completed:")
        print(f"   - Overall readiness: {analysis.overall_readiness_percentage:.1f}%")
        print(f"   - Questions answered: {analysis.answered_questions}/{analysis.total_questions}")
        print(f"   - Gaps identified: {len(analysis.gaps)}")
        print(f"   - Missing documents: {len(analysis.missing_documents)}")
        
        # Test 7: Readiness report generation
        print("\n📋 Test 7: Testing readiness report generation...")
        report = await gap_service.generate_readiness_report(db, framework_name, documents, test_user_id)
        print(f"✅ Readiness report generated:")
        print(f"   - Executive summary: {len(report['executive_summary'])} metrics")
        print(f"   - Recommendations: {len(report['recommendations']['immediate_actions'])} actions")
        print(f"   - Risk assessment: {len(report['risk_assessment']['high_risk_areas'])} high-risk areas")
        
        # Test 8: Remediation suggestions
        print("\n🔧 Test 8: Testing remediation suggestions...")
        suggestions = await gap_service.suggest_remediation(analysis.gaps)
        print(f"✅ Generated {len(suggestions)} remediation suggestions:")
        for i, suggestion in enumerate(suggestions[:3]):  # Show first 3
            print(f"   {i+1}. Priority: {suggestion.priority.value}")
            print(f"      Action: {suggestion.action_required}")
            print(f"      Effort: {suggestion.estimated_effort}")
        
        print("\n🎉 All gap analysis tests completed successfully!")
        
        # Display summary
        print("\n📊 SUMMARY")
        print("=" * 40)
        print(f"Framework tested: {framework_name}")
        print(f"Documents analyzed: {len(documents)}")
        print(f"Overall readiness: {analysis.overall_readiness_percentage:.1f}%")
        print(f"Compliance score: {score.overall_score:.1f}%")
        print(f"Missing documents: {len(missing_docs)}")
        print(f"Policy conflicts: {len(conflicts)}")
        print(f"Compliance gaps: {len(analysis.gaps)}")
        print(f"Remediation actions: {len(suggestions)}")
        
        return True
        
    except Exception as e:
        logger.error(f"Test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False
        
    finally:
        db.close()


async def create_test_framework(db: Session, compliance_service: ComplianceService):
    """Create a test compliance framework"""
    from app.schemas.compliance import ComplianceFrameworkCreate
    
    framework_data = ComplianceFrameworkCreate(
        name="Test Compliance Framework",
        version="1.0",
        description="Test framework for gap analysis",
        categories=["Security", "Documentation", "Procedures"],
        required_documents=[
            "Security Policy",
            "Access Control Procedure",
            "Data Protection Policy",
            "Incident Response Plan",
            "Risk Management Framework"
        ],
        scoring_weights={
            "Security": 0.4,
            "Documentation": 0.3,
            "Procedures": 0.3
        }
    )
    
    framework = await compliance_service.create_framework(db, framework_data)
    
    # Add test questions
    test_questions = [
        {
            "category": "Security",
            "question": "What security controls are in place to protect sensitive data?",
            "expected_elements": ["encryption", "access controls", "monitoring"],
            "criticality": "high"
        },
        {
            "category": "Documentation",
            "question": "Are all security policies documented and up to date?",
            "expected_elements": ["policy documents", "review dates", "approval"],
            "criticality": "medium"
        },
        {
            "category": "Procedures",
            "question": "What procedures exist for incident response?",
            "expected_elements": ["response plan", "escalation", "communication"],
            "criticality": "high"
        }
    ]
    
    for q_data in test_questions:
        question = AuditQuestion(
            category=q_data["category"],
            question=q_data["question"],
            expected_elements=q_data["expected_elements"],
            criticality=q_data["criticality"],
            framework_id=framework.id
        )
        db.add(question)
    
    db.commit()
    return framework


async def create_test_documents(db: Session, user_id: str) -> list:
    """Create test documents for gap analysis"""
    
    # Ensure user exists
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        user = User(id=user_id, email=f"{user_id}@test.com", hashed_password="test")
        db.add(user)
        db.commit()
    
    test_documents = [
        {
            "name": "Security_Policy_v2.pdf",
            "content": "This document outlines our security policy including access controls, encryption requirements, and monitoring procedures. All sensitive data must be encrypted at rest and in transit. Access controls must follow the principle of least privilege."
        },
        {
            "name": "Access_Control_Procedure.docx", 
            "content": "Access control procedures require dual authorization for administrative access. All access must be logged and monitored. Regular access reviews are conducted quarterly."
        },
        {
            "name": "Incident_Response_Draft.txt",
            "content": "Draft incident response plan includes escalation procedures and communication protocols. Response team must be notified within 1 hour of incident detection."
        },
        {
            "name": "Old_Security_Policy_v1.pdf",
            "content": "Outdated security policy from 2020. This version allows single authorization for some administrative tasks and has less stringent encryption requirements."
        }
    ]
    
    documents = []
    
    for doc_data in test_documents:
        # Create metadata
        metadata = DocumentMetadata(
            file_size=len(doc_data["content"]),
            mime_type="application/pdf" if doc_data["name"].endswith(".pdf") else "text/plain",
            checksum=f"test_checksum_{doc_data['name']}"
        )
        db.add(metadata)
        db.flush()
        
        # Create document
        document = Document(
            original_name=doc_data["name"],
            normalized_name=doc_data["name"].lower().replace(" ", "_"),
            version=2 if "v2" in doc_data["name"] else 1,
            file_path=f"/test/path/{doc_data['name']}",
            extracted_text=doc_data["content"],
            processing_status="completed",
            is_latest_version=not ("v1" in doc_data["name"] or "draft" in doc_data["name"].lower()),
            user_id=user_id,
            document_metadata_id=metadata.id
        )
        
        db.add(document)
        documents.append(document)
    
    db.commit()
    
    # Refresh documents to get IDs
    for doc in documents:
        db.refresh(doc)
    
    return documents


if __name__ == "__main__":
    print("Starting Gap Analysis Service Tests...")
    
    # Run the async test
    success = asyncio.run(test_gap_analysis_service())
    
    if success:
        print("\n✅ All tests passed!")
        sys.exit(0)
    else:
        print("\n❌ Tests failed!")
        sys.exit(1)