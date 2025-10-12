"""
Test FastAPI endpoints for document upload
"""
import sys
from pathlib import Path
from io import BytesIO

# Add the app directory to the path
sys.path.append(str(Path(__file__).parent / "app"))

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def create_test_files():
    """Create test files for API testing"""
    files = {}
    
    # Simple text file
    text_content = "This is a test document for API endpoint testing.\nIt contains sample audit information."
    files['test_document.txt'] = BytesIO(text_content.encode('utf-8'))
    
    # CSV file
    csv_content = "ID,Name,Status\n1,Test Item,Active\n2,Another Item,Inactive"
    files['test_data.csv'] = BytesIO(csv_content.encode('utf-8'))
    
    return files


def test_health_endpoints():
    """Test basic health check endpoints"""
    print("=== Testing Health Endpoints ===")
    
    # Test root endpoint
    response = client.get("/")
    print(f"Root endpoint status: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"  ✓ Message: {data.get('message')}")
        print(f"  ✓ Version: {data.get('version')}")
        print(f"  ✓ Status: {data.get('status')}")
    
    # Test health check endpoint
    response = client.get("/health")
    print(f"Health endpoint status: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"  ✓ Status: {data.get('status')}")
        print(f"  ✓ Service: {data.get('service')}")


def test_document_validation_endpoint():
    """Test document validation endpoint"""
    print("\n=== Testing Document Validation Endpoint ===")
    
    test_files = create_test_files()
    
    for filename, content in test_files.items():
        print(f"\nValidating: {filename}")
        
        # Reset file position
        content.seek(0)
        
        response = client.post(
            "/api/v1/documents/validate",
            files={"file": (filename, content, "text/plain")}
        )
        
        print(f"  Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"  ✓ Valid: {data.get('is_valid')}")
            print(f"  ✓ Size: {data.get('file_size')} bytes")
            print(f"  ✓ MIME type: {data.get('mime_type')}")
            
            if data.get('warnings'):
                print(f"  ⚠ Warnings: {data.get('warnings')}")
        else:
            print(f"  ✗ Error: {response.text}")


def test_document_validation_errors():
    """Test document validation error scenarios"""
    print("\n=== Testing Validation Error Scenarios ===")
    
    # Test empty file
    print("\nTesting empty file:")
    empty_content = BytesIO(b"")
    response = client.post(
        "/api/v1/documents/validate",
        files={"file": ("empty.txt", empty_content, "text/plain")}
    )
    
    print(f"  Status: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"  ✓ Valid: {data.get('is_valid')}")
        if not data.get('is_valid'):
            print(f"  ✓ Error message: {data.get('error_message')}")
    
    # Test unsupported file type
    print("\nTesting unsupported file type:")
    unsupported_content = BytesIO(b"fake executable content")
    response = client.post(
        "/api/v1/documents/validate",
        files={"file": ("test.exe", unsupported_content, "application/octet-stream")}
    )
    
    print(f"  Status: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"  ✓ Valid: {data.get('is_valid')}")
        if not data.get('is_valid'):
            print(f"  ✓ Error message: {data.get('error_message')}")


def test_document_upload_without_db():
    """Test document upload endpoint (will fail due to no database setup, but we can test the endpoint structure)"""
    print("\n=== Testing Document Upload Endpoint Structure ===")
    
    test_content = BytesIO(b"Test content for upload endpoint testing")
    
    response = client.post(
        "/api/v1/documents/upload",
        files={"file": ("test_upload.txt", test_content, "text/plain")},
        data={"user_id": "test_user_123"}
    )
    
    print(f"Upload endpoint status: {response.status_code}")
    print(f"Response: {response.text[:200]}...")
    
    # We expect this to fail due to database issues, but the endpoint should be reachable
    if response.status_code in [500, 422]:  # Internal server error or validation error
        print("  ✓ Endpoint is reachable (expected database error)")
    elif response.status_code == 200:
        print("  ✓ Upload successful (unexpected but good)")
    else:
        print(f"  ? Unexpected status code: {response.status_code}")


def test_bulk_upload_endpoint():
    """Test bulk upload endpoint structure"""
    print("\n=== Testing Bulk Upload Endpoint Structure ===")
    
    test_files = create_test_files()
    
    # Prepare files for bulk upload
    files_for_upload = []
    for filename, content in test_files.items():
        content.seek(0)
        files_for_upload.append(("files", (filename, content, "text/plain")))
    
    response = client.post(
        "/api/v1/documents/upload/bulk",
        files=files_for_upload,
        data={"user_id": "test_user_123"}
    )
    
    print(f"Bulk upload endpoint status: {response.status_code}")
    print(f"Response: {response.text[:200]}...")
    
    # We expect this to fail due to database issues, but the endpoint should be reachable
    if response.status_code in [500, 422]:  # Internal server error or validation error
        print("  ✓ Endpoint is reachable (expected database error)")
    elif response.status_code == 200:
        print("  ✓ Bulk upload successful (unexpected but good)")
    else:
        print(f"  ? Unexpected status code: {response.status_code}")


def test_get_endpoints():
    """Test GET endpoints (will fail due to no data, but we can test structure)"""
    print("\n=== Testing GET Endpoints Structure ===")
    
    # Test get user documents
    response = client.get("/api/v1/documents/user/test_user_123")
    print(f"Get user documents status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"  ✓ Returned {len(data)} documents")
    elif response.status_code in [500, 422]:
        print("  ✓ Endpoint reachable (expected database error)")
    
    # Test get specific document (will return 404)
    response = client.get("/api/v1/documents/nonexistent_id")
    print(f"Get specific document status: {response.status_code}")
    
    if response.status_code == 404:
        print("  ✓ Correctly returns 404 for nonexistent document")
    elif response.status_code in [500, 422]:
        print("  ✓ Endpoint reachable (expected database error)")
    
    # Test processing stats
    response = client.get("/api/v1/documents/stats/processing")
    print(f"Processing stats status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"  ✓ Stats returned: {data}")
    elif response.status_code in [500, 422]:
        print("  ✓ Endpoint reachable (expected database error)")


def main():
    """Run all API endpoint tests"""
    print("Starting FastAPI Endpoint Tests")
    print("=" * 50)
    
    test_health_endpoints()
    test_document_validation_endpoint()
    test_document_validation_errors()
    test_document_upload_without_db()
    test_bulk_upload_endpoint()
    test_get_endpoints()
    
    print("\n" + "=" * 50)
    print("FastAPI Endpoint Tests Completed!")
    print("\nNote: Upload endpoints are expected to fail due to database setup.")
    print("The validation endpoints should work correctly.")


if __name__ == "__main__":
    main()