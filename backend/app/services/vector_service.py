"""
Vector Database Service using ChromaDB for semantic search capabilities
"""
from typing import List, Optional, Dict, Any, Tuple
import chromadb
from chromadb.config import Settings
from chromadb.utils import embedding_functions
import uuid
from pathlib import Path
import json

from app.core.config import get_settings
from app.services.embedding_service import embedding_service


class VectorDatabaseService:
    """Service for managing vector storage and semantic search using ChromaDB"""
    
    def __init__(self, persist_directory: Optional[str] = None):
        """
        Initialize the vector database service
        
        Args:
            persist_directory: Directory to persist ChromaDB data
        """
        self.settings = get_settings()
        
        # Set up persistence directory
        if persist_directory is None:
            persist_directory = getattr(self.settings, 'VECTOR_DB_PATH', './chroma_db')
        
        self.persist_directory = Path(persist_directory)
        self.persist_directory.mkdir(parents=True, exist_ok=True)
        
        # Initialize ChromaDB client
        self.client: Optional[chromadb.Client] = None
        self.collection_name = "document_chunks"
        self.collection: Optional[chromadb.Collection] = None
        
        # Search parameters
        self.default_top_k = 10
        self.default_similarity_threshold = 0.3
        
    def _get_client(self) -> chromadb.Client:
        """Get or create ChromaDB client"""
        if self.client is None:
            try:
                # Create client with persistence
                self.client = chromadb.PersistentClient(
                    path=str(self.persist_directory),
                    settings=Settings(
                        anonymized_telemetry=False,
                        allow_reset=True
                    )
                )
                
            except Exception as e:
                raise RuntimeError(f"Could not initialize vector database: {str(e)}")
        
        return self.client
    
    def _get_collection(self) -> chromadb.Collection:
        """Get or create the document chunks collection"""
        if self.collection is None:
            client = self._get_client()
            
            try:
                # Try to get existing collection
                self.collection = client.get_collection(
                    name=self.collection_name,
                    embedding_function=None  # We'll provide embeddings manually
                )
                
            except Exception:
                # Create new collection if it doesn't exist
                try:
                    self.collection = client.create_collection(
                        name=self.collection_name,
                        embedding_function=None,  # We'll provide embeddings manually
                        metadata={"description": "Document chunks for semantic search"}
                    )
                    
                except Exception as e:
                    raise RuntimeError(f"Could not create vector collection: {str(e)}")
        
        return self.collection
    
    def add_document_chunks(
        self, 
        document_id: str, 
        chunks: List[str], 
        embeddings: List[List[float]],
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Add document chunks and their embeddings to the vector database
        
        Args:
            document_id: Unique document identifier
            chunks: List of text chunks
            embeddings: List of embedding vectors for each chunk
            metadata: Optional metadata for the document
            
        Returns:
            True if successful, False otherwise
        """
        if not chunks or not embeddings or len(chunks) != len(embeddings):
            return False
        
        try:
            collection = self._get_collection()
            
            # Prepare data for ChromaDB
            chunk_ids = []
            chunk_metadata = []
            
            base_metadata = metadata or {}
            base_metadata.update({
                "document_id": document_id,
                "total_chunks": len(chunks)
            })
            
            for i, chunk in enumerate(chunks):
                chunk_id = f"{document_id}_chunk_{i}"
                chunk_ids.append(chunk_id)
                
                chunk_meta = base_metadata.copy()
                chunk_meta.update({
                    "chunk_index": i,
                    "chunk_length": len(chunk)
                })
                chunk_metadata.append(chunk_meta)
            
            # Add to collection
            collection.add(
                ids=chunk_ids,
                embeddings=embeddings,
                documents=chunks,
                metadatas=chunk_metadata
            )
            
            return True
            
        except Exception as e:
            return False
    
    def update_document_chunks(
        self, 
        document_id: str, 
        chunks: List[str], 
        embeddings: List[List[float]],
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Update document chunks in the vector database
        
        Args:
            document_id: Unique document identifier
            chunks: List of text chunks
            embeddings: List of embedding vectors for each chunk
            metadata: Optional metadata for the document
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Remove existing chunks for this document
            self.remove_document_chunks(document_id)
            
            # Add new chunks
            return self.add_document_chunks(document_id, chunks, embeddings, metadata)
            
        except Exception as e:
            return False
    
    def remove_document_chunks(self, document_id: str) -> bool:
        """
        Remove all chunks for a specific document from the vector database
        
        Args:
            document_id: Unique document identifier
            
        Returns:
            True if successful, False otherwise
        """
        try:
            collection = self._get_collection()
            
            # Query for all chunks belonging to this document
            results = collection.get(
                where={"document_id": document_id},
                include=["metadatas"]
            )
            
            if results['ids']:
                collection.delete(ids=results['ids'])
            
            return True
            
        except Exception as e:
            return False
    
    def semantic_search(
        self, 
        query_text: str, 
        top_k: Optional[int] = None,
        document_ids: Optional[List[str]] = None,
        similarity_threshold: Optional[float] = None,
        user_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Perform semantic search across document chunks
        
        Args:
            query_text: Search query text
            top_k: Number of top results to return
            document_ids: Optional list of document IDs to search within
            similarity_threshold: Minimum similarity threshold
            user_id: Optional user ID to filter results to specific user's documents
            
        Returns:
            List of search results with chunks, scores, and metadata
        """
        if not query_text or not query_text.strip():
            return []
        
        top_k = top_k or self.default_top_k
        similarity_threshold = similarity_threshold or self.default_similarity_threshold
        
        try:
            collection = self._get_collection()
            
            # Generate embedding for query
            query_embeddings = embedding_service.generate_embeddings([query_text])
            if not query_embeddings:
                return []
            
            query_embedding = query_embeddings[0]
            
            # Prepare where clause for filtering
            where_clause = {}
            
            # Filter by user_id if provided
            if user_id:
                where_clause["user_id"] = user_id
            
            # Filter by document IDs if provided
            if document_ids:
                where_clause["document_id"] = {"$in": document_ids}
            
            # Use None if no filters
            where_clause = where_clause if where_clause else None
            
            # Perform search
            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
                where=where_clause,
                include=["documents", "metadatas", "distances"]
            )
            
            # Process results
            search_results = []
            
            if results['ids'] and results['ids'][0]:  # ChromaDB returns nested lists
                for i in range(len(results['ids'][0])):
                    # Convert distance to similarity (ChromaDB uses L2 distance)
                    distance = results['distances'][0][i]
                    similarity = 1 / (1 + distance)  # Convert distance to similarity
                    
                    if similarity >= similarity_threshold:
                        result = {
                            "chunk_id": results['ids'][0][i],
                            "document_id": results['metadatas'][0][i]['document_id'],
                            "chunk_text": results['documents'][0][i],
                            "similarity_score": similarity,
                            "chunk_index": results['metadatas'][0][i].get('chunk_index', 0),
                            "metadata": results['metadatas'][0][i]
                        }
                        search_results.append(result)
            
            return search_results
            
        except Exception as e:
            return []
    
    def search_by_embedding(
        self, 
        query_embedding: List[float], 
        top_k: Optional[int] = None,
        document_ids: Optional[List[str]] = None,
        similarity_threshold: Optional[float] = None
    ) -> List[Dict[str, Any]]:
        """
        Perform search using a pre-computed embedding
        
        Args:
            query_embedding: Query embedding vector
            top_k: Number of top results to return
            document_ids: Optional list of document IDs to search within
            similarity_threshold: Minimum similarity threshold
            
        Returns:
            List of search results with chunks, scores, and metadata
        """
        if not query_embedding:
            return []
        
        top_k = top_k or self.default_top_k
        similarity_threshold = similarity_threshold or self.default_similarity_threshold
        
        try:
            collection = self._get_collection()
            
            # Prepare where clause for filtering by document IDs
            where_clause = None
            if document_ids:
                where_clause = {"document_id": {"$in": document_ids}}
            
            # Perform search
            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
                where=where_clause,
                include=["documents", "metadatas", "distances"]
            )
            
            # Process results (same as semantic_search)
            search_results = []
            
            if results['ids'] and results['ids'][0]:
                for i in range(len(results['ids'][0])):
                    distance = results['distances'][0][i]
                    similarity = 1 / (1 + distance)
                    
                    if similarity >= similarity_threshold:
                        result = {
                            "chunk_id": results['ids'][0][i],
                            "document_id": results['metadatas'][0][i]['document_id'],
                            "chunk_text": results['documents'][0][i],
                            "similarity_score": similarity,
                            "chunk_index": results['metadatas'][0][i].get('chunk_index', 0),
                            "metadata": results['metadatas'][0][i]
                        }
                        search_results.append(result)
            
            return search_results
            
        except Exception as e:
            return []
    
    def get_document_chunks(self, document_id: str) -> List[Dict[str, Any]]:
        """
        Get all chunks for a specific document
        
        Args:
            document_id: Unique document identifier
            
        Returns:
            List of chunks with metadata
        """
        try:
            collection = self._get_collection()
            
            results = collection.get(
                where={"document_id": document_id},
                include=["documents", "metadatas"]
            )
            
            chunks = []
            if results['ids']:
                for i in range(len(results['ids'])):
                    chunk = {
                        "chunk_id": results['ids'][i],
                        "chunk_text": results['documents'][i],
                        "chunk_index": results['metadatas'][i].get('chunk_index', 0),
                        "metadata": results['metadatas'][i]
                    }
                    chunks.append(chunk)
            
            # Sort by chunk index
            chunks.sort(key=lambda x: x['chunk_index'])
            return chunks
            
        except Exception as e:
            return []
    
    def get_collection_stats(self) -> Dict[str, Any]:
        """Get statistics about the vector database collection"""
        try:
            collection = self._get_collection()
            
            # Get collection count
            count = collection.count()
            
            # Get sample of documents to analyze
            sample_results = collection.peek(limit=100)
            
            document_ids = set()
            if sample_results['metadatas']:
                for metadata in sample_results['metadatas']:
                    if 'document_id' in metadata:
                        document_ids.add(metadata['document_id'])
            
            return {
                "total_chunks": count,
                "unique_documents_sample": len(document_ids),
                "collection_name": self.collection_name,
                "persist_directory": str(self.persist_directory)
            }
            
        except Exception as e:
            return {"error": str(e)}
    
    def reset_collection(self) -> bool:
        """
        Reset the entire collection (delete all data)
        WARNING: This will delete all stored vectors!
        
        Returns:
            True if successful, False otherwise
        """
        try:
            client = self._get_client()
            
            # Delete existing collection
            try:
                client.delete_collection(name=self.collection_name)
            except Exception:
                pass  # Collection might not exist
            
            # Reset collection reference
            self.collection = None
            
            # Create new collection
            self._get_collection()
            
            return True
            
        except Exception as e:
            return False


# Global service instance
vector_service = VectorDatabaseService()