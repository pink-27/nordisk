#!/usr/bin/env python3
"""
Script to remove embeddings for old document versions
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.db.database import get_db
from app.services.vector_service import vector_service

def main():
    """Remove embeddings for Actions v1 document"""
    
    # Document ID for Actions_v1.xlsx (the old version)
    old_document_id = "27d26979-6325-4740-8bfe-43f9c6775289"
    
    print(f"Removing embeddings for old document ID: {old_document_id}")
    
    try:
        # Remove old document chunks from vector database
        success = vector_service.remove_document_chunks(old_document_id)
        
        if success:
            print("✅ Successfully removed embeddings for Actions_v1.xlsx")
            print("   The system will now only use Actions_v2.xlsx for queries")
        else:
            print("❌ Failed to remove embeddings for old version")
            
    except Exception as e:
        print(f"❌ Error removing embeddings: {str(e)}")

if __name__ == "__main__":
    main()