#!/usr/bin/env python3
"""
Test script to simulate uploading Actions_v3.xlsx and verify version cleanup
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import asyncio
import tempfile
from fastapi import UploadFile
from io import BytesIO

from app.db.database import get_db
from app.services.document_service import document_service

async def test_actions_v3_upload():
    """Test uploading Actions v3 and verify old versions are cleaned up"""
    
    # Create a test Actions v3 document
    test_content = """Actions_v3 Document
    
    This is the new version 3 of the Actions document.
    
    Updated Actions:
    - Action ID: AS-V3-2025-001
    - Document Version: 3.0
    - Status: Active
    - Priority: High
    
    New Requirements:
    - Enhanced compliance tracking
    - Automated reporting
    - Real-time monitoring
    
    This version supersedes all previous versions.
    """
    
    # Create a temporary file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write(test_content)
        temp_file_path = f.name
    
    try:
        # Create an UploadFile object
        with open(temp_file_path, 'rb') as f:
            file_content = f.read()
        
        upload_file = UploadFile(
            filename="Actions_v3.txt",  # Simulate v3 upload
            file=BytesIO(file_content),
            size=len(file_content)
        )
        
        # Get database session
        db = next(get_db())
        
        print("=== Before Upload ===")
        print("Checking current Actions documents in vector DB...")
        import sqlite3
        conn = sqlite3.connect('chroma_db/chroma.sqlite3')
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM embedding_metadata WHERE string_value LIKE \'%Actions_v%\' ORDER BY id')
        metadata_before = cursor.fetchall()
        print('Actions version-specific metadata BEFORE:')
        for meta in metadata_before:
            print(f'  {meta}')
        
        conn.close()
        
        print(f"\n=== Uploading Actions v3 ===")
        print(f"File: {upload_file.filename}")
        print(f"Size: {upload_file.size} bytes")
        
        # Process the document
        result = await document_service.process_single_document(
            file=upload_file,
            user_id="demo-user",
            db=db
        )
        
        print("\n=== Upload Result ===")
        print(f"Document ID: {result.document_id}")
        print(f"Original Name: {result.original_name}")
        print(f"Normalized Name: {result.normalized_name}")
        print(f"Version: {result.version}")
        print(f"Processing Status: {result.processing_status}")
        print(f"Message: {result.message}")
        
        print("\n=== After Upload ===")
        print("Checking Actions documents in vector DB...")
        conn = sqlite3.connect('chroma_db/chroma.sqlite3')
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM embedding_metadata WHERE string_value LIKE \'%Actions_v%\' ORDER BY id')
        metadata_after = cursor.fetchall()
        print('Actions version-specific metadata AFTER:')
        for meta in metadata_after:
            print(f'  {meta}')
        
        conn.close()
        
        # Check main database
        print("\n=== Main Database State ===")
        conn = sqlite3.connect('audit_chatbot.db')
        cursor = conn.cursor()
        
        cursor.execute('SELECT original_name, version, is_latest_version FROM documents WHERE normalized_name = \'Actions\' ORDER BY version')
        docs = cursor.fetchall()
        print('Actions documents in main DB:')
        for doc in docs:
            print(f'  {doc[0]} - Version {doc[1]} - Latest: {doc[2]}')
        
        conn.close()
        
        # Verify cleanup worked
        v2_still_exists = any('Actions_v2' in str(meta) for meta in metadata_after)
        v3_exists = any('Actions_v3' in str(meta) for meta in metadata_after)
        
        print(f"\n=== Verification ===")
        print(f"Actions_v2 still in vector DB: {v2_still_exists}")
        print(f"Actions_v3 in vector DB: {v3_exists}")
        
        if not v2_still_exists and v3_exists:
            print("✅ SUCCESS: Version cleanup worked! Old v2 removed, new v3 added.")
        elif v2_still_exists and v3_exists:
            print("⚠️  PARTIAL: v3 added but v2 not removed - cleanup may need improvement")
        elif not v3_exists:
            print("❌ FAILURE: v3 embeddings not created")
        else:
            print("❓ UNKNOWN: Unexpected state")
        
        db.close()
        
    finally:
        # Clean up temporary file
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)

if __name__ == "__main__":
    asyncio.run(test_actions_v3_upload())