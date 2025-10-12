#!/usr/bin/env python3
"""
Test script to verify the complete upload flow including embeddings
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

async def test_upload_flow():
    """Test the complete document upload flow"""
    
    # Create a test document
    test_content = """Test Document v3
    
    This is a test document to verify that the upload flow correctly processes embeddings.
    
    Key Information:
    - Document version: 3
    - Test type: Embedding verification
    - Expected behavior: Automatic embedding processing
    
    This document should be processed and stored in both the main database and vector database.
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
            filename="TestDoc_v3.txt",
            file=BytesIO(file_content),
            size=len(file_content)
        )
        
        # Get database session
        db = next(get_db())
        
        print("Testing document upload flow...")
        print(f"File: {upload_file.filename}")
        print(f"Size: {upload_file.size} bytes")
        
        # Process the document
        result = await document_service.process_single_document(
            file=upload_file,
            user_id="demo-user",  # Use existing user
            db=db
        )
        
        print("\n=== Upload Result ===")
        print(f"Document ID: {result.document_id}")
        print(f"Original Name: {result.original_name}")
        print(f"Normalized Name: {result.normalized_name}")
        print(f"Version: {result.version}")
        print(f"Processing Status: {result.processing_status}")
        print(f"Message: {result.message}")
        
        # Check if embeddings were created
        print("\n=== Checking Vector Database ===")
        import sqlite3
        conn = sqlite3.connect('chroma_db/chroma.sqlite3')
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM embedding_metadata WHERE string_value LIKE \'%TestDoc%\' ORDER BY id')
        metadata = cursor.fetchall()
        print('TestDoc-related metadata in vector DB:')
        for meta in metadata:
            print(f'  {meta}')
        
        conn.close()
        
        if metadata:
            print("✅ SUCCESS: Embeddings were automatically processed!")
        else:
            print("❌ FAILURE: No embeddings found in vector database")
        
        db.close()
        
    finally:
        # Clean up temporary file
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)

if __name__ == "__main__":
    asyncio.run(test_upload_flow())