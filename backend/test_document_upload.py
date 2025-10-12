"""
Test script for document upload and processing functionality
"""
import asyncio
import tempfile
import os
from pathlib import Path
from fastapi.testclient import TestClient
from fastapi import UploadFile
from io import BytesIO

# Add the app directory to the path
import sys
sys.path.append(str(Path(__file__).parent / "app"))

from app.main import app
from app.services.document_service import document_service
from app.schemas.document import DocumentValidationResult


def create_test_txt_file() -> BytesIO:
    """Create a test TXT file"""
    content = """This is a test document for the audit readiness chatbot.
    
It contains multiple paragraphs with information about:
- Document processing capabilities
- Text extraction functionality
- Version management features

This document should be successfully processed by the system."""
    
    return BytesIO(content.encode('utf-8'))


def create_test_csv_file() -> BytesIO:
    """Create a test CSV file"""
    content = """Name,Department,Role,Compliance Status
John Doe,IT,Administrator,Compliant
Jane Smith,Finance,Analyst,Pending Review
Bob Johnson,HR,Manager,Compliant
Alice Brown,Legal,Counsel,Compliant"""
    
    return BytesIO(content.encode('utf-8'))


async def test_file_validation():
    """Test file validation functionality"""
    print("Testing file validation...")
    
    # Test valid TXT file
    txt_content = create_test_txt_file()
    txt_file = UploadFile(
        filename="test_document.txt",
        file=txt_content,
        size=len(txt_content.getvalue())
    )
    
    result = await document_service.validate_file(txt_file)
    print(f"TXT validation result: {result.is_valid}")
    print(f"File size: {result.file_size} bytes")
    print(f"MIME type: {result.mime_type}")
    if result.warnings:
        print(f"Warnings: {result.warnings}")
    
    # Test valid CSV file
    csv_content = create_test_csv_file()
    csv_file = UploadFile(
        filename="test_data.csv",
        file=csv_content,
        size=len(csv_content.getvalue())
    )
    
    result = await document_service.validate_file(csv_file)
    print(f"CSV validation result: {result.is_valid}")
    print(f"File size: {result.file_size} bytes")
    print(f"MIME type: {result.mime_type}")
    if result.warnings:
        print(f"Warnings: {result.warnings}")


def test_version_detection():
    """Test document version detection"""
    print("\nTesting version detection...")
    
    test_cases = [
        "document.txt",
        "document_v1.txt",
        "document_v2.txt",
        "policy_1.pdf",
        "policy_2.pdf",
        "manual v3.docx",
        "report (1).xlsx",
        "report (2).xlsx",
        "procedure.v1.txt"
    ]
    
    for filename in test_cases:
        version_info = document_service.detect_document_version(filename)
        print(f"{filename} -> base: '{version_info.base_name}', version: {version_info.version}, has_pattern: {version_info.has_version_pattern}")


def test_text_extraction():
    """Test text extraction from different file types"""
    print("\nTesting text extraction...")
    
    # Test TXT extraction
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write("This is a test text file.\nIt has multiple lines.\nAnd should be extracted correctly.")
        txt_path = Path(f.name)
    
    try:
        text, page_count = document_service.extract_text_from_txt(txt_path)
        print(f"TXT extraction successful: {len(text)} characters")
        print(f"Extracted text preview: {text[:100]}...")
    except Exception as e:
        print(f"TXT extraction failed: {e}")
    finally:
        os.unlink(txt_path)
    
    # Test CSV extraction
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        f.write("Name,Age,Department\nJohn,30,IT\nJane,25,HR\nBob,35,Finance")
        csv_path = Path(f.name)
    
    try:
        text, page_count = document_service.extract_text_from_csv(csv_path)
        print(f"CSV extraction successful: {len(text)} characters")
        print(f"Extracted text preview: {text[:100]}...")
    except Exception as e:
        print(f"CSV extraction failed: {e}")
    finally:
        os.unlink(csv_path)


def test_api_endpoints():
    """Test the FastAPI endpoints"""
    print("\nTesting API endpoints...")
    
    client = TestClient(app)
    
    # Test health check
    response = client.get("/health")
    print(f"Health check status: {response.status_code}")
    print(f"Health check response: {response.json()}")
    
    # Test document validation endpoint
    txt_content = create_test_txt_file()
    
    response = client.post(
        "/api/v1/documents/validate",
        files={"file": ("test.txt", txt_content, "text/plain")}
    )
    
    print(f"Validation endpoint status: {response.status_code}")
    if response.status_code == 200:
        result = response.json()
        print(f"Validation result: {result}")
    else:
        print(f"Validation error: {response.text}")


async def main():
    """Run all tests"""
    print("Starting document processing tests...\n")
    
    # Test file validation
    await test_file_validation()
    
    # Test version detection
    test_version_detection()
    
    # Test text extraction
    test_text_extraction()
    
    # Test API endpoints
    test_api_endpoints()
    
    print("\nAll tests completed!")


if __name__ == "__main__":
    asyncio.run(main())