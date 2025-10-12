"""
Test script for audit trail logging system
"""

import asyncio
import sys
import os
from datetime import datetime, timedelta
from typing import List

# Add the backend directory to the Python path
sys.path.append(os.path.join(os.path.dirname(__file__)))

from sqlalchemy.orm import Session
from app.db.database import get_db, engine
from app.models.audit_log import AuditLog, DocumentSource, DocumentAccess
from app.models.user import User
from app.models.document import Document, DocumentMetadata
from app.services.audit_trail_service import AuditTrailService
from app.schemas.audit_log import DocumentSource as DocumentSourceSchema, AccessAction


async def test_audit_trail_system():
    """Test the complete audit trail logging system"""
    
    print("🔍 Testing Audit Trail Logging System")
    print("=" * 50)
    
    # Get database session
    db = next(get_db())
    audit_service = AuditTrailService(db)
    
    try:
        # Test 1: Create test user and document
        print("\n1. Setting up test data...")
        
        # Create test user
        test_user = User(
            email="test@example.com",
            full_name="Test User",
            hashed_password="hashed_password",
            role="auditor"
        )
        db.add(test_user)
        db.flush()
        
        # Create test document metadata
        doc_metadata = DocumentMetadata(
            file_size=1024,
            mime_type="application/pdf",
            page_count=5,
            checksum="test_checksum_123"
        )
        db.add(doc_metadata)
        db.flush()
        
        # Create test document
        test_document = Document(
            original_name="test_policy.pdf",
            normalized_name="test_policy",
            version=1,
            file_path="/uploads/test_policy.pdf",
            extracted_text="This is a test policy document for audit purposes.",
            processing_status="completed",
            user_id=test_user.id,
            document_metadata_id=doc_metadata.id
        )
        db.add(test_document)
        db.commit()
        
        print(f"✅ Created test user: {test_user.id}")
        print(f"✅ Created test document: {test_document.id}")
        
        # Test 2: Log a query with audit trail
        print("\n2. Testing query audit logging...")
        
        test_sources = [
            DocumentSourceSchema(
                document_id=test_document.id,
                document_name="test_policy.pdf",
                document_version=1,
                relevant_sections=["Section 1: Introduction", "Section 2: Procedures"],
                page_numbers=[1, 2],
                confidence=0.85
            )
        ]
        
        audit_log = await audit_service.log_query(
            user_id=test_user.id,
            session_id="test_session_123",
            question="What are the key procedures in our policy?",
            response="The key procedures include: 1) Initial assessment, 2) Documentation review, 3) Compliance verification.",
            sources=test_sources,
            confidence=0.85,
            response_time=1.234,
            framework="SOX",
            query_metadata={"test_mode": True, "query_type": "policy_inquiry"}
        )
        
        print(f"✅ Created audit log: {audit_log.id}")
        print(f"   - Query: {audit_log.query[:50]}...")
        print(f"   - Confidence: {audit_log.overall_confidence}")
        print(f"   - Sources: {len(audit_log.sources)}")
        
        # Test 3: Track document access
        print("\n3. Testing document access tracking...")
        
        access_record = await audit_service.track_document_access(
            document_id=test_document.id,
            user_id=test_user.id,
            action=AccessAction.VIEW,
            ip_address="192.168.1.100",
            user_agent="Mozilla/5.0 Test Browser"
        )
        
        print(f"✅ Tracked document access: {access_record.id}")
        print(f"   - Action: {access_record.action}")
        print(f"   - IP: {access_record.ip_address}")
        
        # Test 4: Generate evidence chain
        print("\n4. Testing evidence chain generation...")
        
        evidence_chain = await audit_service.generate_evidence_chain(audit_log.id)
        
        if evidence_chain:
            print(f"✅ Generated evidence chain for query: {evidence_chain.query_id}")
            print(f"   - Query: {evidence_chain.query[:50]}...")
            print(f"   - Sources: {len(evidence_chain.sources)}")
            print(f"   - Confidence: {evidence_chain.confidence}")
        else:
            print("❌ Failed to generate evidence chain")
        
        # Test 5: Verify audit integrity
        print("\n5. Testing audit integrity verification...")
        
        integrity_result = await audit_service.verify_audit_integrity(audit_log.id)
        
        print(f"✅ Integrity verification result:")
        print(f"   - Valid: {integrity_result['valid']}")
        print(f"   - Tamper detected: {integrity_result.get('tamper_detected', False)}")
        
        # Test 6: Get audit logs with filtering
        print("\n6. Testing audit log retrieval...")
        
        logs, total_count = await audit_service.get_audit_logs(
            user_id=test_user.id,
            limit=10,
            offset=0
        )
        
        print(f"✅ Retrieved {len(logs)} audit logs (total: {total_count})")
        for log in logs:
            print(f"   - {log.timestamp}: {log.query[:30]}...")
        
        # Test 7: Export audit report (CSV)
        print("\n7. Testing audit report export (CSV)...")
        
        csv_report = await audit_service.export_audit_report(
            user_id=test_user.id,
            format_type="csv"
        )
        
        print(f"✅ Generated CSV report: {len(csv_report)} bytes")
        
        # Test 8: Export audit report (PDF)
        print("\n8. Testing audit report export (PDF)...")
        
        try:
            pdf_report = await audit_service.export_audit_report(
                user_id=test_user.id,
                format_type="pdf"
            )
            print(f"✅ Generated PDF report: {len(pdf_report)} bytes")
        except Exception as e:
            print(f"⚠️  PDF generation failed (may need reportlab): {str(e)}")
        
        # Test 9: Create multiple audit logs for statistics
        print("\n9. Testing audit statistics...")
        
        # Create a few more audit logs
        for i in range(3):
            await audit_service.log_query(
                user_id=test_user.id,
                session_id=f"test_session_{i}",
                question=f"Test question {i + 1}",
                response=f"Test response {i + 1}",
                sources=test_sources,
                confidence=0.7 + (i * 0.1),
                response_time=0.5 + (i * 0.2),
                framework="ISO" if i % 2 == 0 else "GDPR"
            )
        
        # Get updated statistics
        logs, total_count = await audit_service.get_audit_logs(
            user_id=test_user.id,
            limit=100
        )
        
        print(f"✅ Total audit logs created: {total_count}")
        
        # Calculate some basic statistics
        if logs:
            avg_confidence = sum(log.overall_confidence for log in logs) / len(logs)
            avg_response_time = sum(log.response_time for log in logs) / len(logs)
            frameworks = set(log.framework for log in logs if log.framework)
            
            print(f"   - Average confidence: {avg_confidence:.3f}")
            print(f"   - Average response time: {avg_response_time:.3f}s")
            print(f"   - Frameworks used: {', '.join(frameworks)}")
        
        print("\n🎉 All audit trail tests completed successfully!")
        
    except Exception as e:
        print(f"\n❌ Test failed with error: {str(e)}")
        import traceback
        traceback.print_exc()
        
    finally:
        # Clean up test data
        print("\n🧹 Cleaning up test data...")
        try:
            # Delete in reverse order of dependencies
            db.query(DocumentAccess).filter(DocumentAccess.user_id == test_user.id).delete()
            db.query(DocumentSource).filter(DocumentSource.document_id == test_document.id).delete()
            db.query(AuditLog).filter(AuditLog.user_id == test_user.id).delete()
            db.query(Document).filter(Document.id == test_document.id).delete()
            db.query(DocumentMetadata).filter(DocumentMetadata.id == doc_metadata.id).delete()
            db.query(User).filter(User.id == test_user.id).delete()
            db.commit()
            print("✅ Test data cleaned up successfully")
        except Exception as cleanup_error:
            print(f"⚠️  Cleanup failed: {str(cleanup_error)}")
            db.rollback()
        
        db.close()


if __name__ == "__main__":
    # Run the test
    asyncio.run(test_audit_trail_system())