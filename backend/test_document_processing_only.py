"""
Test document processing functionality without database operations
"""
import asyncio
import tempfile
import os
from pathlib import Path
from io import BytesIO

# Add the app directory to the path
import sys
sys.path.append(str(Path(__file__).parent / "app"))

from app.services.document_service import document_service
from fastapi import UploadFile


def create_sample_documents():
    """Create sample documents for testing"""
    documents = {}
    
    # Simple text document
    text_content = """Company Audit Policy

1. Purpose
This policy establishes the framework for conducting internal audits.

2. Scope
This policy applies to all departments and business units.

3. Responsibilities
- Audit Committee: Oversight of audit activities
- Internal Audit: Execution of audit procedures
- Management: Implementation of audit recommendations

4. Procedures
All audit activities must follow established procedures and document findings appropriately."""
    
    documents['audit_policy.txt'] = BytesIO(text_content.encode('utf-8'))
    
    # CSV with audit findings
    csv_content = """Finding ID,Department,Risk Level,Status,Due Date
AUD-001,Finance,High,Open,2024-03-15
AUD-002,IT,Medium,In Progress,2024-02-28
AUD-003,HR,Low,Closed,2024-01-30
AUD-004,Operations,High,Open,2024-03-20
AUD-005,Legal,Medium,In Progress,2024-02-15"""
    
    documents['audit_findings.csv'] = BytesIO(csv_content.encode('utf-8'))
    
    # Version test documents
    policy_v1 = "Security Policy Version 1\nBasic security requirements."
    policy_v2 = "Security Policy Version 2\nEnhanced security requirements with new controls."
    
    documents['security_policy_v1.txt'] = BytesIO(policy_v1.encode('utf-8'))
    documents['security_policy_v2.txt'] = BytesIO(policy_v2.encode('utf-8'))
    
    return documents


async def test_document_validation():
    """Test document validation functionality"""
    print("=== Testing Document Validation ===")
    
    documents = create_sample_documents()
    
    for filename, content in documents.items():
        print(f"\nValidating: {filename}")
        
        upload_file = UploadFile(
            filename=filename,
            file=content,
            size=len(content.getvalue())
        )
        
        try:
            result = await document_service.validate_file(upload_file)
            
            print(f"  ✓ Valid: {result.is_valid}")
            print(f"  ✓ Size: {result.file_size} bytes")
            print(f"  ✓ MIME type: {result.mime_type}")
            
            if result.warnings:
                print(f"  ⚠ Warnings: {result.warnings}")
            
            if not result.is_valid:
                print(f"  ✗ Error: {result.error_message}")
                
        except Exception as e:
            print(f"  ✗ Exception during validation: {str(e)}")


def test_version_detection():
    """Test version detection from filenames"""
    print("\n=== Testing Version Detection ===")
    
    test_filenames = [
        "document.txt",
        "policy_v1.pdf",
        "policy_v2.pdf", 
        "manual_1.docx",
        "manual_2.docx",
        "report v3.xlsx",
        "procedure (1).txt",
        "procedure (2).txt",
        "guide.v1.csv",
        "guide.v10.csv"
    ]
    
    for filename in test_filenames:
        version_info = document_service.detect_document_version(filename)
        print(f"  {filename:20} -> '{version_info.base_name}' v{version_info.version} (pattern: {version_info.has_version_pattern})")


async def test_text_extraction():
    """Test text extraction from different file types"""
    print("\n=== Testing Text Extraction ===")
    
    documents = create_sample_documents()
    
    for filename, content in documents.items():
        print(f"\nExtracting text from: {filename}")
        
        # Save to temporary file
        file_ext = Path(filename).suffix
        with tempfile.NamedTemporaryFile(mode='wb', suffix=file_ext, delete=False) as temp_file:
            temp_file.write(content.getvalue())
            temp_path = Path(temp_file.name)
        
        try:
            # Determine MIME type
            if filename.endswith('.txt'):
                mime_type = 'text/plain'
            elif filename.endswith('.csv'):
                mime_type = 'text/csv'
            elif filename.endswith('.pdf'):
                mime_type = 'application/pdf'
            elif filename.endswith('.docx'):
                mime_type = 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
            elif filename.endswith('.xlsx'):
                mime_type = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            else:
                mime_type = 'application/octet-stream'
            
            # Extract text
            extracted_text, page_count = document_service.extract_document_text(temp_path, mime_type)
            
            print(f"  ✓ Extracted {len(extracted_text)} characters")
            if page_count:
                print(f"  ✓ Page count: {page_count}")
            
            # Show preview
            preview = extracted_text[:150].replace('\n', ' ').strip()
            print(f"  ✓ Preview: {preview}...")
            
        except Exception as e:
            print(f"  ✗ Extraction failed: {str(e)}")
        
        finally:
            # Clean up temp file
            if temp_path.exists():
                os.unlink(temp_path)


async def test_file_operations():
    """Test file saving and checksum calculation"""
    print("\n=== Testing File Operations ===")
    
    # Test checksum calculation
    test_content = b"This is test content for checksum calculation"
    
    with tempfile.NamedTemporaryFile(mode='wb', delete=False) as temp_file:
        temp_file.write(test_content)
        temp_path = Path(temp_file.name)
    
    try:
        checksum = document_service.calculate_checksum(temp_path)
        print(f"  ✓ Checksum calculated: {checksum}")
        
        # Verify checksum is consistent
        checksum2 = document_service.calculate_checksum(temp_path)
        if checksum == checksum2:
            print(f"  ✓ Checksum is consistent")
        else:
            print(f"  ✗ Checksum inconsistency: {checksum} != {checksum2}")
            
    except Exception as e:
        print(f"  ✗ Checksum calculation failed: {str(e)}")
    
    finally:
        if temp_path.exists():
            os.unlink(temp_path)
    
    # Test file saving
    print(f"\n  Testing file saving...")
    
    upload_file = UploadFile(
        filename="test_save.txt",
        file=BytesIO(b"Test content for file saving"),
        size=28
    )
    
    try:
        saved_path = await document_service.save_uploaded_file(upload_file, "test_user")
        print(f"  ✓ File saved to: {saved_path}")
        
        if saved_path.exists():
            print(f"  ✓ File exists on disk")
            
            # Read back content
            with open(saved_path, 'rb') as f:
                saved_content = f.read()
            
            if saved_content == b"Test content for file saving":
                print(f"  ✓ File content matches")
            else:
                print(f"  ✗ File content mismatch")
        else:
            print(f"  ✗ File does not exist on disk")
            
    except Exception as e:
        print(f"  ✗ File saving failed: {str(e)}")
    
    finally:
        # Clean up
        if 'saved_path' in locals() and saved_path.exists():
            os.unlink(saved_path)
            # Also clean up the user directory if empty
            try:
                saved_path.parent.rmdir()
            except:
                pass


async def test_error_scenarios():
    """Test various error scenarios"""
    print("\n=== Testing Error Scenarios ===")
    
    # Test empty file
    empty_file = UploadFile(
        filename="empty.txt",
        file=BytesIO(b""),
        size=0
    )
    
    result = await document_service.validate_file(empty_file)
    if not result.is_valid and "empty" in result.error_message.lower():
        print("  ✓ Empty file rejection works")
    else:
        print("  ✗ Empty file rejection failed")
    
    # Test unsupported extension
    unsupported_file = UploadFile(
        filename="test.xyz",
        file=BytesIO(b"some content"),
        size=12
    )
    
    result = await document_service.validate_file(unsupported_file)
    if not result.is_valid and "unsupported" in result.error_message.lower():
        print("  ✓ Unsupported file type rejection works")
    else:
        print("  ✗ Unsupported file type rejection failed")
    
    # Test file size limit
    original_max_size = document_service.max_file_size
    document_service.max_file_size = 5  # 5 bytes limit
    
    large_file = UploadFile(
        filename="large.txt",
        file=BytesIO(b"This content is definitely larger than 5 bytes"),
        size=45
    )
    
    result = await document_service.validate_file(large_file)
    if not result.is_valid and "exceeds maximum" in result.error_message.lower():
        print("  ✓ File size limit enforcement works")
    else:
        print("  ✗ File size limit enforcement failed")
    
    # Restore original size limit
    document_service.max_file_size = original_max_size
    
    # Test corrupted file extraction
    print("\n  Testing corrupted file handling...")
    
    # Create a fake PDF file (not actually PDF content)
    fake_pdf_content = b"This is not a real PDF file content"
    
    with tempfile.NamedTemporaryFile(mode='wb', suffix='.pdf', delete=False) as temp_file:
        temp_file.write(fake_pdf_content)
        temp_path = Path(temp_file.name)
    
    try:
        extracted_text, page_count = document_service.extract_text_from_pdf(temp_path)
        print("  ✗ Fake PDF should have failed extraction")
    except Exception as e:
        print(f"  ✓ Fake PDF correctly rejected: {str(e)[:50]}...")
    
    finally:
        if temp_path.exists():
            os.unlink(temp_path)


async def main():
    """Run all document processing tests"""
    print("Starting Document Processing Tests")
    print("=" * 50)
    
    await test_document_validation()
    test_version_detection()
    await test_text_extraction()
    await test_file_operations()
    await test_error_scenarios()
    
    print("\n" + "=" * 50)
    print("Document Processing Tests Completed!")


if __name__ == "__main__":
    asyncio.run(main())