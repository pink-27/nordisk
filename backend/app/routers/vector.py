"""
API endpoints for vector database and embedding operations
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
import time

from app.db.database import get_db
from app.schemas.vector import (
    EmbeddingRequest, EmbeddingResponse, DocumentEmbeddingInfo,
    SemanticSearchRequest, SemanticSearchResponse, SearchResult,
    VectorStoreStats, DocumentChunksResponse, ChunkInfo,
    EmbeddingProcessingRequest, EmbeddingProcessingResponse
)
from app.services.embedding_service import embedding_service
from app.services.vector_service import vector_service
from app.services.document_service import document_service
from app.models.document import Document

router = APIRouter(prefix="/vector", tags=["Vector Database & Embeddings"])


@router.post("/embeddings/generate", response_model=EmbeddingResponse)
async def generate_embeddings(request: EmbeddingRequest):
    """
    Generate embeddings for a list of texts
    """
    try:
        start_time = time.time()
        
        embeddings = embedding_service.generate_embeddings(request.texts)
        
        if not embeddings:
            raise HTTPException(status_code=400, detail="Failed to generate embeddings")
        
        processing_time = time.time() - start_time
        
        return EmbeddingResponse(
            embeddings=embeddings,
            dimension=embedding_service.embedding_dimension,
            model_name=embedding_service.model_name
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Embedding generation failed: {str(e)}")


@router.post("/documents/{document_id}/embeddings", response_model=EmbeddingProcessingResponse)
async def process_document_embeddings(
    document_id: str,
    force_reprocess: bool = Query(False, description="Force reprocessing even if embeddings exist"),
    db: Session = Depends(get_db)
):
    """
    Process embeddings for a specific document
    """
    try:
        result = await document_service.process_document_embeddings(
            document_id=document_id,
            db=db,
            force_reprocess=force_reprocess
        )
        
        return EmbeddingProcessingResponse(**result)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Document embedding processing failed: {str(e)}")


@router.post("/documents/batch/embeddings")
async def process_batch_embeddings(
    user_id: str = Query(..., description="User ID to process documents for"),
    force_reprocess: bool = Query(False, description="Force reprocessing even if embeddings exist"),
    db: Session = Depends(get_db)
):
    """
    Process embeddings for all latest version documents for a user
    """
    try:
        result = await document_service.process_embeddings_for_latest_documents(
            db=db,
            user_id=user_id,
            force_reprocess=force_reprocess
        )
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Batch embedding processing failed: {str(e)}")


@router.post("/search", response_model=SemanticSearchResponse)
async def semantic_search(request: SemanticSearchRequest):
    """
    Perform semantic search across document chunks
    """
    try:
        start_time = time.time()
        
        results = vector_service.semantic_search(
            query_text=request.query,
            top_k=request.top_k,
            document_ids=request.document_ids,
            similarity_threshold=request.similarity_threshold
        )
        
        search_time = time.time() - start_time
        
        # Convert results to SearchResult objects
        search_results = [
            SearchResult(
                chunk_id=result["chunk_id"],
                document_id=result["document_id"],
                chunk_text=result["chunk_text"],
                similarity_score=result["similarity_score"],
                chunk_index=result["chunk_index"],
                metadata=result["metadata"]
            )
            for result in results
        ]
        
        return SemanticSearchResponse(
            query=request.query,
            results=search_results,
            total_results=len(search_results),
            search_time=search_time
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Semantic search failed: {str(e)}")


@router.get("/documents/{document_id}/chunks", response_model=DocumentChunksResponse)
async def get_document_chunks(document_id: str):
    """
    Get all chunks for a specific document from the vector database
    """
    try:
        chunks_data = vector_service.get_document_chunks(document_id)
        
        chunks = [
            ChunkInfo(
                chunk_id=chunk["chunk_id"],
                chunk_text=chunk["chunk_text"],
                chunk_index=chunk["chunk_index"],
                chunk_length=len(chunk["chunk_text"]),
                metadata=chunk["metadata"]
            )
            for chunk in chunks_data
        ]
        
        return DocumentChunksResponse(
            document_id=document_id,
            chunks=chunks,
            total_chunks=len(chunks)
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get document chunks: {str(e)}")


@router.get("/stats", response_model=VectorStoreStats)
async def get_vector_store_stats():
    """
    Get statistics about the vector store
    """
    try:
        stats = vector_service.get_collection_stats()
        embedding_stats = embedding_service.get_embedding_stats()
        
        return VectorStoreStats(
            total_chunks=stats.get("total_chunks", 0),
            unique_documents=stats.get("unique_documents_sample"),
            collection_name=stats.get("collection_name", "document_chunks"),
            embedding_dimension=embedding_stats["embedding_dimension"]
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get vector store stats: {str(e)}")



@router.delete("/documents/{document_id}/chunks")
async def remove_document_chunks(document_id: str):
    """
    Remove all chunks for a specific document from the vector database
    """
    try:
        success = vector_service.remove_document_chunks(document_id)
        
        if success:
            return {"message": f"Successfully removed chunks for document {document_id}"}
        else:
            raise HTTPException(status_code=500, detail="Failed to remove document chunks")
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to remove document chunks: {str(e)}")


@router.post("/collection/reset")
async def reset_vector_collection():
    """
    Reset the entire vector collection (WARNING: This deletes all data!)
    """
    try:
        success = vector_service.reset_collection()
        
        if success:
            return {"message": "Vector collection reset successfully"}
        else:
            raise HTTPException(status_code=500, detail="Failed to reset vector collection")
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to reset vector collection: {str(e)}")


@router.get("/health")
async def vector_health_check():
    """
    Health check for vector database and embedding services
    """
    try:
        # Test embedding service
        test_embeddings = embedding_service.generate_embeddings(["test"])
        embedding_healthy = len(test_embeddings) > 0
        
        # Test vector service
        vector_stats = vector_service.get_collection_stats()
        vector_healthy = "error" not in vector_stats
        
        return {
            "embedding_service": {
                "healthy": embedding_healthy,
                "model_name": embedding_service.model_name,
                "dimension": embedding_service.embedding_dimension
            },
            "vector_service": {
                "healthy": vector_healthy,
                "stats": vector_stats
            },
            "overall_healthy": embedding_healthy and vector_healthy
        }
        
    except Exception as e:
        return {
            "embedding_service": {"healthy": False, "error": str(e)},
            "vector_service": {"healthy": False, "error": str(e)},
            "overall_healthy": False
        }