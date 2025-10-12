"""
Embedding Service for generating document embeddings using sentence-transformers
"""
from typing import List, Optional, Dict, Any, Tuple
import numpy as np
from sentence_transformers import SentenceTransformer
import re
from pathlib import Path

from app.core.config import get_settings


class EmbeddingService:
    """Service for generating and managing document embeddings"""
    
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        """
        Initialize the embedding service with a sentence transformer model
        
        Args:
            model_name: Name of the sentence transformer model to use
                       Default: all-MiniLM-L6-v2 (384 dimensions, good balance of speed/quality)
        """
        self.settings = get_settings()
        self.model_name = model_name
        self.model: Optional[SentenceTransformer] = None
        self.embedding_dimension = 384  # Default for all-MiniLM-L6-v2
        
        # Text chunking parameters
        self.chunk_size = 512  # Characters per chunk
        self.chunk_overlap = 50  # Overlap between chunks
        self.min_chunk_size = 100  # Minimum chunk size to process
        
    def _load_model(self) -> SentenceTransformer:
        """Lazy load the sentence transformer model"""
        if self.model is None:
            try:
                self.model = SentenceTransformer(self.model_name)
                
                # Update embedding dimension based on actual model
                test_embedding = self.model.encode(["test"])
                self.embedding_dimension = len(test_embedding[0])
                
            except Exception as e:
                raise RuntimeError(f"Could not load embedding model: {str(e)}")
        
        return self.model
    
    def preprocess_text(self, text: str) -> str:
        """
        Preprocess text for better embedding quality
        
        Args:
            text: Raw text to preprocess
            
        Returns:
            Cleaned and normalized text
        """
        if not text or not text.strip():
            return ""
        
        # Remove excessive whitespace and normalize
        text = re.sub(r'\s+', ' ', text.strip())
        
        # Remove control characters but keep basic punctuation
        text = re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]', '', text)
        
        # Normalize quotes and dashes
        text = text.replace('"', '"').replace('"', '"')
        text = text.replace(''', "'").replace(''', "'")
        text = text.replace('–', '-').replace('—', '-')
        
        return text
    
    def chunk_text(self, text: str) -> List[str]:
        """
        Split text into overlapping chunks for better semantic coverage
        
        Args:
            text: Text to chunk
            
        Returns:
            List of text chunks
        """
        if not text or len(text) < self.min_chunk_size:
            return [text] if text else []
        
        chunks = []
        start = 0
        
        while start < len(text):
            # Calculate end position
            end = start + self.chunk_size
            
            # If this is not the last chunk, try to break at sentence boundary
            if end < len(text):
                # Look for sentence endings within the last 100 characters
                sentence_end = -1
                for i in range(max(0, end - 100), end):
                    if text[i] in '.!?':
                        # Make sure it's not an abbreviation (simple heuristic)
                        if i + 1 < len(text) and text[i + 1].isspace():
                            sentence_end = i + 1
                
                if sentence_end > start:
                    end = sentence_end
            
            chunk = text[start:end].strip()
            if len(chunk) >= self.min_chunk_size:
                chunks.append(chunk)
            
            # Move start position with overlap
            start = max(start + 1, end - self.chunk_overlap)
            
            # Prevent infinite loop
            if start >= len(text):
                break
        
        return chunks
    
    def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for a list of texts
        
        Args:
            texts: List of texts to embed
            
        Returns:
            List of embedding vectors
        """
        if not texts:
            return []
        
        model = self._load_model()
        
        try:
            # Preprocess texts
            processed_texts = [self.preprocess_text(text) for text in texts]
            
            # Filter out empty texts
            valid_texts = [text for text in processed_texts if text.strip()]
            
            if not valid_texts:
                return []
            
            # Generate embeddings
            embeddings = model.encode(
                valid_texts,
                convert_to_numpy=True,
                show_progress_bar=len(valid_texts) > 10
            )
            
            # Convert to list of lists for JSON serialization
            return [embedding.tolist() for embedding in embeddings]
            
        except Exception as e:
            raise RuntimeError(f"Embedding generation failed: {str(e)}")
    
    def generate_document_embeddings(self, document_text: str) -> Dict[str, Any]:
        """
        Generate embeddings for a document with chunking
        
        Args:
            document_text: Full document text
            
        Returns:
            Dictionary containing chunks and their embeddings
        """
        if not document_text or not document_text.strip():
            return {
                "chunks": [],
                "embeddings": [],
                "chunk_count": 0,
                "embedding_dimension": self.embedding_dimension
            }
        
        try:
            # Split document into chunks
            chunks = self.chunk_text(document_text)
            
            if not chunks:
                return {
                    "chunks": [],
                    "embeddings": [],
                    "chunk_count": 0,
                    "embedding_dimension": self.embedding_dimension
                }
            
            # Generate embeddings for chunks
            embeddings = self.generate_embeddings(chunks)
            
            return {
                "chunks": chunks,
                "embeddings": embeddings,
                "chunk_count": len(chunks),
                "embedding_dimension": self.embedding_dimension
            }
            
        except Exception as e:
            raise RuntimeError(f"Document embedding generation failed: {str(e)}")
    
    def calculate_similarity(self, embedding1: List[float], embedding2: List[float]) -> float:
        """
        Calculate cosine similarity between two embeddings
        
        Args:
            embedding1: First embedding vector
            embedding2: Second embedding vector
            
        Returns:
            Cosine similarity score (0-1)
        """
        try:
            vec1 = np.array(embedding1)
            vec2 = np.array(embedding2)
            
            # Calculate cosine similarity
            dot_product = np.dot(vec1, vec2)
            norm1 = np.linalg.norm(vec1)
            norm2 = np.linalg.norm(vec2)
            
            if norm1 == 0 or norm2 == 0:
                return 0.0
            
            similarity = dot_product / (norm1 * norm2)
            
            # Ensure result is between 0 and 1
            return max(0.0, min(1.0, similarity))
            
        except Exception as e:
            return 0.0
    
    def find_most_similar_chunks(
        self, 
        query_embedding: List[float], 
        document_embeddings: List[List[float]], 
        chunks: List[str],
        top_k: int = 5,
        min_similarity: float = 0.3
    ) -> List[Tuple[str, float, int]]:
        """
        Find the most similar chunks to a query embedding
        
        Args:
            query_embedding: Query embedding vector
            document_embeddings: List of document chunk embeddings
            chunks: List of text chunks corresponding to embeddings
            top_k: Number of top results to return
            min_similarity: Minimum similarity threshold
            
        Returns:
            List of tuples (chunk_text, similarity_score, chunk_index)
        """
        if not document_embeddings or not chunks:
            return []
        
        similarities = []
        
        for i, doc_embedding in enumerate(document_embeddings):
            if i < len(chunks):  # Ensure we have corresponding chunk
                similarity = self.calculate_similarity(query_embedding, doc_embedding)
                if similarity >= min_similarity:
                    similarities.append((chunks[i], similarity, i))
        
        # Sort by similarity score (descending)
        similarities.sort(key=lambda x: x[1], reverse=True)
        
        return similarities[:top_k]
    
    def get_embedding_stats(self) -> Dict[str, Any]:
        """Get statistics about the embedding service"""
        return {
            "model_name": self.model_name,
            "embedding_dimension": self.embedding_dimension,
            "chunk_size": self.chunk_size,
            "chunk_overlap": self.chunk_overlap,
            "min_chunk_size": self.min_chunk_size,
            "model_loaded": self.model is not None
        }


# Global service instance
embedding_service = EmbeddingService()