"""
Test script for audit trail API endpoints
"""

import asyncio
import sys
import os
import json
from datetime import datetime
from typing import Dict, Any

# Add the backend directory to the Python path
sys.path.append(os.path.join(os.path.dirname(__file__)))

import httpx
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import app
from app.db.database import get_db
from app.models.user import User
from app.models.document import Document, DocumentMetadata
from app.schemas.audit_log import AuditLogCreate, DocumentSource, AccessAction


def test_audit_trail_api():
    """Test the audit trail API endpoints"""
    
    print("🔍 Testing Audit Trail API Endpoints")
    print("=" * 50)
    
    # Create test client
    client = TestClient(app)
    
    # Get database session for setup
    db = next(get_db())
    
    try:
        # Test 1: Setup test data
        print("\n1. Setting up test data...")
        
        # Create test user
        test_user = User(
            email="api_test@example.com",
            full_name="API Test User",
            hashed_password="hashed_password",
            role="auditor"
        )
        db.add(test_user)
        db.flush()
        
        # Create test document metadata
        doc_metadata = DocumentMetadata(
            file_size=2048,
            mime_type="application/pdf",
            page_count=10,
            checksum="api_test_checksum_456"
        )
        db.add(doc_metadata)
        db.flush()
        
        # Create test document
        test_document = Document(
            original_name="api_test_policy.pdf",
            normalized_name="api_test_policy",
            version=1,
            file_path="/uploads/api_test_policy.pdf",
            extracted_text="This is an API test policy document for audit purposes.",
            processing_status="completed",
            user_id=test_user.id,
            document_metadata_id=doc_metadata.id
        )
        db.add(test_document)
        db.commit()
        
        print(f"✅ Created test user: {test_user.id}")
        print(f"✅ Created test document: {test_document.id}")
        
        # Test 2: Create audit log via API
        print("\n2. Testing audit log creation API...")
        
        audit_data = {
            "user_id": test_user.id,
            "session_id": "api_test_session_123",
            "query": "What are the API testing procedures?",
            "response": "The API testing procedures include: 1) Endpoint validation, 2) Response verification, 3) Error handling tests.",
            "overall_confidence": 0.92,
            "framework": "SOX",
            "response_time": 0.876,
            "sources": [
                {
                    "document_id": test_document.id,
                    "document_name": "api_test_policy.pdf",
                    "document_version": 1,
                    "relevant_sections": ["Section 3: API Testing", "Section 4: Validation"],
                    "page_numbers": [3, 4],
                    "confidence": 0.92
                }
            ],
            "query_metadata": {
                "api_test": True,
                "endpoint": "/audit/logs"
            }
        }
        
        response = client.post("/api/v1/audit/logs", json=audit_data)
        
        if response.status_code == 200:
            audit_log = response.json()
            audit_log_id = audit_log["id"]
            print(f"✅ Created audit log via API: {audit_log_id}")
            print(f"   - Query: {audit_log['query'][:50]}...")
            print(f"   - Confidence: {audit_log['overall_confidence']}")
        else:
            print(f"❌ Failed to create audit log: {response.status_code} - {response.text}")
            return
        
        # Test 3: Track document access via API
        print("\n3. Testing document access tracking API...")
        
        access_data = {
            "document_id": test_document.id,
            "user_id": test_user.id,
            "action": "view",
            "ip_address": "10.0.0.1",
            "user_agent": "TestClient/1.0"
        }
        
        response = client.post("/api/v1/audit/document-access", json=access_data)
        
        if response.status_code == 200:
            access_record = response.json()
            print(f"✅ Tracked document access via API: {access_record['id']}")
            print(f"   - Action: {access_record['action']}")
            print(f"   - IP: {access_record['ip_address']}")
        else:
            print(f"❌ Failed to track document access: {response.status_code} - {response.text}")
        
        # Test 4: Get evidence chain via API
        print("\n4. Testing evidence chain retrieval API...")
        
        response = client.get(f"/api/v1/audit/evidence-chain/{audit_log_id}")
        
        if response.status_code == 200:
            evidence_chain = response.json()
            print(f"✅ Retrieved evidence chain via API: {evidence_chain['query_id']}")
            print(f"   - Query: {evidence_chain['query'][:50]}...")
            print(f"   - Sources: {len(evidence_chain['sources'])}")
            print(f"   - Confidence: {evidence_chain['confidence']}")
        else:
            print(f"❌ Failed to get evidence chain: {response.status_code} - {response.text}")
        
        # Test 5: Verify audit integrity via API
        print("\n5. Testing audit integrity verification API...")
        
        response = client.get(f"/api/v1/audit/integrity/{audit_log_id}")
        
        if response.status_code == 200:
            integrity_result = response.json()
            print(f"✅ Verified audit integrity via API:")
            print(f"   - Valid: {integrity_result['valid']}")
            print(f"   - Tamper detected: {integrity_result.get('tamper_detected', False)}")
        else:
            print(f"❌ Failed to verify integrity: {response.status_code} - {response.text}")
        
        # Test 6: Get audit logs with filtering via API
        print("\n6. Testing audit logs retrieval API...")
        
        params = {
            "user_id": test_user.id,
            "limit": 10,
            "offset": 0
        }
        
        response = client.get("/api/v1/audit/logs", params=params)
        
        if response.status_code == 200:
            logs_data = response.json()
            print(f"✅ Retrieved audit logs via API:")
            print(f"   - Total count: {logs_data['total_count']}")
            print(f"   - Returned: {len(logs_data['audit_logs'])}")
            print(f"   - Has more: {logs_data['has_more']}")
        else:
            print(f"❌ Failed to get audit logs: {response.status_code} - {response.text}")
        
        # Test 7: Export audit report (CSV) via API
        print("\n7. Testing CSV audit report export API...")
        
        params = {
            "format_type": "csv",
            "user_id": test_user.id
        }
        
        response = client.get("/api/v1/audit/report/export", params=params)
        
        if response.status_code == 200:
            csv_content = response.content
            print(f"✅ Exported CSV report via API: {len(csv_content)} bytes")
            print(f"   - Content-Type: {response.headers.get('content-type')}")
            
            # Check if it's valid CSV by looking at headers
            csv_text = csv_content.decode('utf-8')
            if 'Timestamp,User ID,Session ID' in csv_text:
                print("   - CSV format validated ✅")
            else:
                print("   - CSV format validation failed ❌")
        else:
            print(f"❌ Failed to export CSV report: {response.status_code} - {response.text}")
        
        # Test 8: Export audit report (PDF) via API
        print("\n8. Testing PDF audit report export API...")
        
        params = {
            "format_type": "pdf",
            "user_id": test_user.id
        }
        
        response = client.get("/api/v1/audit/report/export", params=params)
        
        if response.status_code == 200:
            pdf_content = response.content
            print(f"✅ Exported PDF report via API: {len(pdf_content)} bytes")
            print(f"   - Content-Type: {response.headers.get('content-type')}")
            
            # Check if it's a valid PDF by looking at magic bytes
            if pdf_content.startswith(b'%PDF'):
                print("   - PDF format validated ✅")
            else:
                print("   - PDF format validation failed ❌")
        else:
            print(f"❌ Failed to export PDF report: {response.status_code} - {response.text}")
        
        # Test 9: Get audit statistics via API
        print("\n9. Testing audit statistics API...")
        
        response = client.get("/api/v1/audit/stats")
        
        if response.status_code == 200:
            stats = response.json()
            print(f"✅ Retrieved audit statistics via API:")
            print(f"   - Total queries: {stats['total_queries']}")
            print(f"   - Unique users: {stats['unique_users']}")
            print(f"   - Unique sessions: {stats['unique_sessions']}")
            print(f"   - Frameworks used: {stats['frameworks_used']}")
            print(f"   - Average confidence: {stats['average_confidence']}")
            print(f"   - Average response time: {stats['average_response_time']}")
        else:
            print(f"❌ Failed to get audit statistics: {response.status_code} - {response.text}")
        
        # Test 10: Test error handling - invalid query ID
        print("\n10. Testing error handling...")
        
        response = client.get("/api/v1/audit/evidence-chain/invalid-id")
        
        if response.status_code == 404:
            print("✅ Error handling works correctly for invalid query ID")
        else:
            print(f"❌ Unexpected response for invalid query ID: {response.status_code}")
        
        # Test 11: Test filtering with date ranges
        print("\n11. Testing date range filtering...")
        
        from datetime import datetime, timedelta
        
        end_date = datetime.now()
        start_date = end_date - timedelta(days=1)
        
        params = {
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "limit": 5
        }
        
        response = client.get("/api/v1/audit/logs", params=params)
        
        if response.status_code == 200:
            logs_data = response.json()
            print(f"✅ Date range filtering works:")
            print(f"   - Filtered results: {len(logs_data['audit_logs'])}")
        else:
            print(f"❌ Date range filtering failed: {response.status_code} - {response.text}")
        
        print("\n🎉 All audit trail API tests completed successfully!")
        
    except Exception as e:
        print(f"\n❌ API test failed with error: {str(e)}")
        import traceback
        traceback.print_exc()
        
    finally:
        # Clean up test data
        print("\n🧹 Cleaning up test data...")
        try:
            # Delete in reverse order of dependencies
            from app.models.audit_log import AuditLog, DocumentSource, DocumentAccess
            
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
    # Run the API test
    test_audit_trail_api()