"""
Pydantic schemas for vector database and embedding operations
"""
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime


class EmbeddingRequest(BaseModel):
    """Request schema for generating embeddings"""
    texts: List[str] = Field(..., description="List of texts to embed")
    
    class Config:
        json_schema_extra = {
            "example": {
                "texts": ["This is a sample document text", "Another piece of text"]
            }
        }


class EmbeddingResponse(BaseModel):
    """Response schema for embedding generation"""
    embeddings: List[List[float]] = Field(..., description="List of embedding vectors")
    dimension: int = Field(..., description="Dimension of each embedding vector")
    model_name: str = Field(..., description="Name of the model used for embedding")
    
    class Config:
        json_schema_extra = {
            "example": {
                "embeddings": [[0.1, 0.2, 0.3], [0.4, 0.5, 0.6]],
                "dimension": 384,
                "model_name": "all-MiniLM-L6-v2"
            }
        }


class DocumentEmbeddingInfo(BaseModel):
    """Information about document embeddings"""
    document_id: str = Field(..., description="Unique document identifier")
    chunk_count: int = Field(..., description="Number of text chunks")
    embedding_dimension: int = Field(..., description="Dimension of embedding vectors")
    total_characters: int = Field(..., description="Total characters in all chunks")
    processing_time: Optional[float] = Field(None, description="Time taken to process embeddings")
    
    class Config:
        json_schema_extra = {
            "example": {
                "document_id": "doc_123",
                "chunk_count": 5,
                "embedding_dimension": 384,
                "total_characters": 2500,
                "processing_time": 1.23
            }
        }


class SemanticSearchRequest(BaseModel):
    """Request schema for semantic search"""
    query: str = Field(..., description="Search query text")
    top_k: Optional[int] = Field(10, ge=1, le=100, description="Number of top results to return")
    document_ids: Optional[List[str]] = Field(None, description="Optional list of document IDs to search within")
    similarity_threshold: Optional[float] = Field(0.3, ge=0.0, le=1.0, description="Minimum similarity threshold")
    
    class Config:
        json_schema_extra = {
            "example": {
                "query": "What are the security policies?",
                "top_k": 5,
                "document_ids": ["doc_123", "doc_456"],
                "similarity_threshold": 0.4
            }
        }


class SearchResult(BaseModel):
    """Individual search result"""
    chunk_id: str = Field(..., description="Unique chunk identifier")
    document_id: str = Field(..., description="Document identifier")
    chunk_text: str = Field(..., description="Text content of the chunk")
    similarity_score: float = Field(..., ge=0.0, le=1.0, description="Similarity score")
    chunk_index: int = Field(..., description="Index of chunk within document")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")
    
    class Config:
        json_schema_extra = {
            "example": {
                "chunk_id": "doc_123_chunk_0",
                "document_id": "doc_123",
                "chunk_text": "This document outlines the security policies...",
                "similarity_score": 0.85,
                "chunk_index": 0,
                "metadata": {"document_name": "Security Policy.pdf", "page": 1}
            }
        }


class SemanticSearchResponse(BaseModel):
    """Response schema for semantic search"""
    query: str = Field(..., description="Original search query")
    results: List[SearchResult] = Field(..., description="List of search results")
    total_results: int = Field(..., description="Total number of results found")
    search_time: Optional[float] = Field(None, description="Time taken for search")
    
    class Config:
        json_schema_extra = {
            "example": {
                "query": "What are the security policies?",
                "results": [
                    {
                        "chunk_id": "doc_123_chunk_0",
                        "document_id": "doc_123",
                        "chunk_text": "This document outlines the security policies...",
                        "similarity_score": 0.85,
                        "chunk_index": 0,
                        "metadata": {"document_name": "Security Policy.pdf"}
                    }
                ],
                "total_results": 1,
                "search_time": 0.15
            }
        }


class VectorStoreStats(BaseModel):
    """Statistics about the vector store"""
    total_chunks: int = Field(..., description="Total number of chunks stored")
    unique_documents: Optional[int] = Field(None, description="Number of unique documents")
    collection_name: str = Field(..., description="Name of the vector collection")
    embedding_dimension: int = Field(..., description="Dimension of stored embeddings")
    
    class Config:
        json_schema_extra = {
            "example": {
                "total_chunks": 1250,
                "unique_documents": 45,
                "collection_name": "document_chunks",
                "embedding_dimension": 384
            }
        }


class ChunkInfo(BaseModel):
    """Information about a document chunk"""
    chunk_id: str = Field(..., description="Unique chunk identifier")
    chunk_text: str = Field(..., description="Text content of the chunk")
    chunk_index: int = Field(..., description="Index of chunk within document")
    chunk_length: int = Field(..., description="Length of chunk in characters")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")
    
    class Config:
        json_schema_extra = {
            "example": {
                "chunk_id": "doc_123_chunk_0",
                "chunk_text": "This is the first chunk of the document...",
                "chunk_index": 0,
                "chunk_length": 512,
                "metadata": {"document_name": "Policy.pdf", "page": 1}
            }
        }


class DocumentChunksResponse(BaseModel):
    """Response schema for document chunks"""
    document_id: str = Field(..., description="Document identifier")
    chunks: List[ChunkInfo] = Field(..., description="List of document chunks")
    total_chunks: int = Field(..., description="Total number of chunks")
    
    class Config:
        json_schema_extra = {
            "example": {
                "document_id": "doc_123",
                "chunks": [
                    {
                        "chunk_id": "doc_123_chunk_0",
                        "chunk_text": "This is the first chunk...",
                        "chunk_index": 0,
                        "chunk_length": 512,
                        "metadata": {}
                    }
                ],
                "total_chunks": 1
            }
        }


class EmbeddingProcessingRequest(BaseModel):
    """Request to process embeddings for a document"""
    document_id: str = Field(..., description="Document identifier to process")
    force_reprocess: Optional[bool] = Field(False, description="Force reprocessing even if embeddings exist")
    
    class Config:
        json_schema_extra = {
            "example": {
                "document_id": "doc_123",
                "force_reprocess": False
            }
        }


class EmbeddingProcessingResponse(BaseModel):
    """Response for embedding processing"""
    document_id: str = Field(..., description="Document identifier")
    success: bool = Field(..., description="Whether processing was successful")
    message: str = Field(..., description="Processing result message")
    embedding_info: Optional[DocumentEmbeddingInfo] = Field(None, description="Embedding information if successful")
    
    class Config:
        json_schema_extra = {
            "example": {
                "document_id": "doc_123",
                "success": True,
                "message": "Document embeddings processed successfully",
                "embedding_info": {
                    "document_id": "doc_123",
                    "chunk_count": 5,
                    "embedding_dimension": 384,
                    "total_characters": 2500,
                    "processing_time": 1.23
                }
            }
        }