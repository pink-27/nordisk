#!/usr/bin/env python3
"""
Script to process embeddings for Actions_v2.xlsx document
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.db.database import get_db
from app.services.document_service import document_service

async def main():
    """Process embeddings for Actions v2 document"""
    
    # Document ID for Actions_v2.xlsx
    document_id = "3c6929b5-b637-47ee-842f-a3908291caad"
    
    print(f"Processing embeddings for document ID: {document_id}")
    
    # Get database session
    db = next(get_db())
    
    try:
        # Process embeddings for the document
        result = await document_service.process_document_embeddings(
            document_id=document_id,
            db=db,
            force_reprocess=True  # Force reprocessing even if embeddings exist
        )
        
        print("Result:", result)
        
        if result["success"]:
            print("✅ Successfully processed embeddings for Actions_v2.xlsx")
            print(f"   - Chunks created: {result['embedding_info']['chunk_count']}")
            print(f"   - Processing time: {result['embedding_info']['processing_time']:.2f}s")
        else:
            print("❌ Failed to process embeddings:")
            print(f"   - Error: {result['message']}")
            
    except Exception as e:
        print(f"❌ Error processing embeddings: {str(e)}")
    finally:
        db.close()

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())