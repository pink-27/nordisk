"""
Pydantic schemas for query processing and AI responses
"""
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
from app.schemas.audit_log import DocumentSource


class QueryRequest(BaseModel):
    """Request schema for processing a query"""
    query: str = Field(..., min_length=1, max_length=2000, description="The question to ask")
    user_id: Optional[str] = Field(None, description="User identifier for filtering documents")
    session_id: Optional[str] = Field(None, description="Session identifier for conversation tracking")
    framework: Optional[str] = Field(None, description="Compliance framework context (SOX, ISO, GDPR, etc.)")
    document_ids: Optional[List[str]] = Field(None, description="Optional list of specific documents to search")
    top_k: Optional[int] = Field(10, ge=1, le=50, description="Number of search results to use for context")
    
    class Config:
        json_schema_extra = {
            "example": {
                "query": "What are the access control requirements for financial systems?",
                "user_id": "demo-user",
                "session_id": "session_123",
                "framework": "SOX",
                "document_ids": ["doc_123", "doc_456"],
                "top_k": 5
            }
        }


class QueryResponse(BaseModel):
    """Response schema for query processing"""
    success: bool = Field(..., description="Whether the query was processed successfully")
    response: str = Field(..., description="AI-generated response to the query")
    sources: List[DocumentSource] = Field(default_factory=list, description="Source documents used for the response")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score for the response")
    response_time: float = Field(..., ge=0.0, description="Time taken to process the query in seconds")
    query: str = Field(..., description="Original query text")
    session_id: Optional[str] = Field(None, description="Session identifier")
    user_id: str = Field(..., description="User who made the query")
    framework: Optional[str] = Field(None, description="Compliance framework used")
    search_results_count: Optional[int] = Field(None, description="Number of search results used for context")
    error: Optional[str] = Field(None, description="Error message if query failed")
    
    class Config:
        json_schema_extra = {
            "example": {
                "success": True,
                "response": "Based on the security policy document, access control requirements include...",
                "sources": [
                    {
                        "document_id": "doc_123",
                        "document_name": "Security Policy.pdf",
                        "document_version": 1,
                        "relevant_sections": ["Access control requirements are defined..."],
                        "page_numbers": [5],
                        "confidence": 0.85
                    }
                ],
                "confidence": 0.82,
                "response_time": 2.34,
                "query": "What are the access control requirements?",
                "session_id": "session_123",
                "user_id": "user_456",
                "framework": "SOX",
                "search_results_count": 3
            }
        }


class BatchQueryRequest(BaseModel):
    """Request schema for processing multiple queries"""
    queries: List[str] = Field(..., min_items=1, max_items=10, description="List of questions to process")
    user_id: Optional[str] = Field(None, description="User identifier for filtering documents")
    session_id: Optional[str] = Field(None, description="Session identifier for conversation tracking")
    framework: Optional[str] = Field(None, description="Compliance framework context")
    
    class Config:
        json_schema_extra = {
            "example": {
                "queries": [
                    "What are the access control requirements?",
                    "How is data backup handled?",
                    "What are the incident response procedures?"
                ],
                "session_id": "session_123",
                "framework": "SOX"
            }
        }


class BatchQueryResponse(BaseModel):
    """Response schema for batch query processing"""
    results: List[QueryResponse] = Field(..., description="List of query results")
    total_queries: int = Field(..., description="Total number of queries processed")
    successful_queries: int = Field(..., description="Number of successfully processed queries")
    total_processing_time: float = Field(..., description="Total time for all queries")
    
    class Config:
        json_schema_extra = {
            "example": {
                "results": [
                    {
                        "success": True,
                        "response": "Access control requirements include...",
                        "sources": [],
                        "confidence": 0.85,
                        "response_time": 1.2,
                        "query": "What are the access control requirements?",
                        "user_id": "user_456"
                    }
                ],
                "total_queries": 1,
                "successful_queries": 1,
                "total_processing_time": 1.2
            }
        }


class ConfidenceBreakdown(BaseModel):
    """Detailed breakdown of confidence scoring factors"""
    overall_confidence: float = Field(..., ge=0.0, le=1.0, description="Overall confidence score")
    source_relevance: float = Field(..., ge=0.0, le=1.0, description="Average relevance of source documents")
    source_count_factor: float = Field(..., ge=0.0, le=1.0, description="Factor based on number of sources")
    response_completeness: float = Field(..., ge=0.0, le=1.0, description="Factor based on response completeness")
    uncertainty_factor: float = Field(..., ge=0.0, le=1.0, description="Factor based on uncertainty indicators")
    
    class Config:
        json_schema_extra = {
            "example": {
                "overall_confidence": 0.82,
                "source_relevance": 0.85,
                "source_count_factor": 0.8,
                "response_completeness": 0.9,
                "uncertainty_factor": 0.95
            }
        }


class QueryAnalytics(BaseModel):
    """Analytics information for a query"""
    query_id: str = Field(..., description="Unique query identifier")
    processing_steps: List[str] = Field(..., description="Steps taken during query processing")
    search_time: float = Field(..., description="Time spent on semantic search")
    ai_processing_time: float = Field(..., description="Time spent on AI processing")
    context_length: int = Field(..., description="Length of context provided to AI model")
    tokens_used: Optional[int] = Field(None, description="Number of tokens used by AI model")
    
    class Config:
        json_schema_extra = {
            "example": {
                "query_id": "query_789",
                "processing_steps": [
                    "Semantic search completed",
                    "Context built from 3 documents",
                    "AI response generated",
                    "Confidence calculated"
                ],
                "search_time": 0.15,
                "ai_processing_time": 1.8,
                "context_length": 2500,
                "tokens_used": 1200
            }
        }


class ServiceStatus(BaseModel):
    """Status information for the query service"""
    initialized: bool = Field(..., description="Whether the service is initialized")
    model_name: str = Field(..., description="Name of the AI model being used")
    google_cloud_project: str = Field(..., description="Google Cloud project ID")
    max_context_length: int = Field(..., description="Maximum context length for AI model")
    confidence_threshold: float = Field(..., description="Minimum confidence threshold for search results")
    
    class Config:
        json_schema_extra = {
            "example": {
                "initialized": True,
                "model_name": "gemini-1.5-pro",
                "google_cloud_project": "my-audit-project",
                "max_context_length": 32000,
                "confidence_threshold": 0.3
            }
        }


class PromptTemplate(BaseModel):
    """Template for AI prompts"""
    template_id: str = Field(..., description="Unique template identifier")
    name: str = Field(..., description="Human-readable template name")
    framework: Optional[str] = Field(None, description="Associated compliance framework")
    system_prompt: str = Field(..., description="System prompt template")
    user_prompt_template: str = Field(..., description="User prompt template with placeholders")
    variables: List[str] = Field(default_factory=list, description="List of template variables")
    
    class Config:
        json_schema_extra = {
            "example": {
                "template_id": "sox_audit_template",
                "name": "SOX Compliance Audit Template",
                "framework": "SOX",
                "system_prompt": "You are a SOX compliance expert...",
                "user_prompt_template": "Based on the following documents: {context}\n\nQuestion: {query}",
                "variables": ["context", "query"]
            }
        }


class ConversationContext(BaseModel):
    """Context for maintaining conversation history"""
    session_id: str = Field(..., description="Session identifier")
    user_id: str = Field(..., description="User identifier")
    conversation_history: List[Dict[str, Any]] = Field(default_factory=list, description="Previous queries and responses")
    context_documents: List[str] = Field(default_factory=list, description="Documents referenced in this conversation")
    framework: Optional[str] = Field(None, description="Active compliance framework")
    created_at: datetime = Field(default_factory=datetime.now, description="When the conversation started")
    last_activity: datetime = Field(default_factory=datetime.now, description="Last activity timestamp")
    
    class Config:
        json_schema_extra = {
            "example": {
                "session_id": "session_123",
                "user_id": "user_456",
                "conversation_history": [
                    {
                        "query": "What are the access controls?",
                        "response": "Access controls include...",
                        "timestamp": "2024-01-15T10:30:00Z"
                    }
                ],
                "context_documents": ["doc_123", "doc_456"],
                "framework": "SOX",
                "created_at": "2024-01-15T10:00:00Z",
                "last_activity": "2024-01-15T10:30:00Z"
            }
        }