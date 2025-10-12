"""
Pydantic schemas for session management and conversation tracking
"""
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any, Union
from datetime import datetime
from enum import Enum


class SessionStatus(str, Enum):
    """Session status enumeration"""
    ACTIVE = "active"
    INACTIVE = "inactive"
    EXPIRED = "expired"


class EntryType(str, Enum):
    """Conversation entry type enumeration"""
    QUERY_RESPONSE = "query_response"
    CONTEXT_UPDATE = "context_update"
    FRAMEWORK_CHANGE = "framework_change"
    DOCUMENT_REFERENCE = "document_reference"


class ProcessingStatus(str, Enum):
    """Processing status enumeration"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class ContextType(str, Enum):
    """Context type enumeration"""
    DOCUMENT_FOCUS = "document_focus"
    TOPIC_CONTEXT = "topic_context"
    FRAMEWORK_CONTEXT = "framework_context"
    QUERY_HISTORY = "query_history"
    USER_PREFERENCES = "user_preferences"


# Base schemas for creation
class ConversationSessionCreate(BaseModel):
    """Schema for creating a new conversation session"""
    session_name: Optional[str] = Field(None, max_length=255, description="Optional user-defined session name")
    framework: Optional[str] = Field(None, max_length=50, description="Active compliance framework")
    expires_in_hours: Optional[int] = Field(24, ge=1, le=168, description="Session expiration in hours (1-168)")
    context_documents: Optional[List[str]] = Field(default_factory=list, description="Initial document context")
    session_metadata: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Additional session metadata")
    
    class Config:
        json_schema_extra = {
            "example": {
                "session_name": "SOX Compliance Review",
                "framework": "SOX",
                "expires_in_hours": 48,
                "context_documents": ["doc_123", "doc_456"],
                "session_metadata": {"department": "finance", "audit_year": "2024"}
            }
        }


class ConversationSessionUpdate(BaseModel):
    """Schema for updating a conversation session"""
    session_name: Optional[str] = Field(None, max_length=255, description="Updated session name")
    framework: Optional[str] = Field(None, max_length=50, description="Updated compliance framework")
    is_active: Optional[bool] = Field(None, description="Session active status")
    context_documents: Optional[List[str]] = Field(None, description="Updated document context")
    session_metadata: Optional[Dict[str, Any]] = Field(None, description="Updated session metadata")
    extend_hours: Optional[int] = Field(None, ge=1, le=168, description="Extend session by hours")
    
    class Config:
        json_schema_extra = {
            "example": {
                "session_name": "Updated SOX Review",
                "framework": "SOX",
                "extend_hours": 24,
                "context_documents": ["doc_123", "doc_456", "doc_789"]
            }
        }


class ConversationEntryCreate(BaseModel):
    """Schema for creating a conversation entry"""
    query_text: str = Field(..., min_length=1, max_length=2000, description="Query text")
    framework: Optional[str] = Field(None, description="Framework context for this query")
    is_follow_up: bool = Field(False, description="Whether this is a follow-up question")
    parent_entry_id: Optional[str] = Field(None, description="Parent entry ID for follow-up questions")
    entry_metadata: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Additional entry metadata")
    
    class Config:
        json_schema_extra = {
            "example": {
                "query_text": "What are the access control requirements for financial systems?",
                "framework": "SOX",
                "is_follow_up": False,
                "entry_metadata": {"query_type": "compliance_check"}
            }
        }


class ConversationEntryUpdate(BaseModel):
    """Schema for updating a conversation entry with response data"""
    response_text: str = Field(..., description="AI-generated response")
    confidence_score: Union[float, str] = Field(..., description="Confidence score for the response")
    document_sources: Optional[List[Dict[str, Any]]] = Field(default_factory=list, description="Source documents")
    search_results_count: Optional[int] = Field(None, description="Number of search results used")
    response_time: Union[float, str] = Field(..., description="Response processing time")
    processing_status: ProcessingStatus = Field(ProcessingStatus.COMPLETED, description="Processing status")
    error_message: Optional[str] = Field(None, description="Error message if processing failed")
    entry_metadata: Optional[Dict[str, Any]] = Field(None, description="Updated entry metadata")
    
    class Config:
        json_schema_extra = {
            "example": {
                "response_text": "Based on the security policy document, access control requirements include...",
                "confidence_score": 0.85,
                "document_sources": [{"document_id": "doc_123", "document_name": "Security Policy.pdf"}],
                "search_results_count": 3,
                "response_time": 2.34,
                "processing_status": "completed"
            }
        }


class SessionContextCreate(BaseModel):
    """Schema for creating session context"""
    context_type: ContextType = Field(..., description="Type of context")
    context_key: str = Field(..., max_length=255, description="Context key identifier")
    context_value: Dict[str, Any] = Field(..., description="Context value/data")
    expires_in_hours: Optional[int] = Field(None, ge=1, le=168, description="Context expiration in hours")
    priority: int = Field(0, ge=0, le=10, description="Context priority (0-10)")
    
    class Config:
        json_schema_extra = {
            "example": {
                "context_type": "document_focus",
                "context_key": "current_documents",
                "context_value": {"document_ids": ["doc_123", "doc_456"], "focus_area": "access_controls"},
                "expires_in_hours": 12,
                "priority": 5
            }
        }


# Response schemas
class ConversationEntryResponse(BaseModel):
    """Response schema for conversation entries"""
    id: str
    session_id: str
    user_id: str
    query_text: str
    query_timestamp: datetime
    response_text: Optional[str] = None
    response_timestamp: Optional[datetime] = None
    confidence_score: Optional[Union[float, str]] = None
    framework: Optional[str] = None
    document_sources: Optional[List[Dict[str, Any]]] = None
    search_results_count: Optional[int] = None
    response_time: Optional[Union[float, str]] = None
    entry_type: str
    entry_metadata: Optional[Dict[str, Any]] = None
    is_follow_up: bool
    parent_entry_id: Optional[str] = None
    processing_status: str
    error_message: Optional[str] = None
    
    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "id": "entry_123",
                "session_id": "session_456",
                "user_id": "user_789",
                "query_text": "What are the access control requirements?",
                "query_timestamp": "2024-01-15T10:30:00Z",
                "response_text": "Access control requirements include...",
                "response_timestamp": "2024-01-15T10:30:02Z",
                "confidence_score": 0.85,
                "framework": "SOX",
                "document_sources": [{"document_id": "doc_123"}],
                "search_results_count": 3,
                "response_time": 2.34,
                "entry_type": "query_response",
                "is_follow_up": False,
                "processing_status": "completed"
            }
        }


class SessionContextResponse(BaseModel):
    """Response schema for session context"""
    id: str
    session_id: str
    context_type: str
    context_key: str
    context_value: Dict[str, Any]
    created_at: datetime
    updated_at: datetime
    expires_at: Optional[datetime] = None
    priority: int
    
    class Config:
        from_attributes = True


class ConversationSessionResponse(BaseModel):
    """Response schema for conversation sessions"""
    id: str
    user_id: str
    session_name: Optional[str] = None
    framework: Optional[str] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime
    last_activity: datetime
    expires_at: Optional[datetime] = None
    total_queries: int
    context_documents: Optional[List[str]] = None
    session_metadata: Optional[Dict[str, Any]] = None
    status: SessionStatus
    
    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "id": "session_123",
                "user_id": "user_456",
                "session_name": "SOX Compliance Review",
                "framework": "SOX",
                "is_active": True,
                "created_at": "2024-01-15T10:00:00Z",
                "updated_at": "2024-01-15T10:30:00Z",
                "last_activity": "2024-01-15T10:30:00Z",
                "expires_at": "2024-01-17T10:00:00Z",
                "total_queries": 5,
                "context_documents": ["doc_123", "doc_456"],
                "session_metadata": {"department": "finance"},
                "status": "active"
            }
        }


class ConversationSessionWithEntries(ConversationSessionResponse):
    """Extended session response with conversation entries"""
    conversation_entries: List[ConversationEntryResponse] = Field(default_factory=list)
    session_contexts: List[SessionContextResponse] = Field(default_factory=list)
    
    class Config:
        from_attributes = True


class SessionListResponse(BaseModel):
    """Response schema for session lists"""
    sessions: List[ConversationSessionResponse]
    total_count: int
    active_count: int
    inactive_count: int
    
    class Config:
        json_schema_extra = {
            "example": {
                "sessions": [
                    {
                        "id": "session_123",
                        "user_id": "user_456",
                        "session_name": "SOX Review",
                        "framework": "SOX",
                        "is_active": True,
                        "status": "active",
                        "total_queries": 5
                    }
                ],
                "total_count": 10,
                "active_count": 3,
                "inactive_count": 7
            }
        }


class ContextualQueryRequest(BaseModel):
    """Request schema for contextual queries within a session"""
    query: str = Field(..., min_length=1, max_length=2000, description="The question to ask")
    is_follow_up: bool = Field(False, description="Whether this is a follow-up question")
    parent_entry_id: Optional[str] = Field(None, description="Parent entry ID for follow-up questions")
    use_session_context: bool = Field(True, description="Whether to use session context for the query")
    framework_override: Optional[str] = Field(None, description="Override session framework for this query")
    document_ids: Optional[List[str]] = Field(None, description="Specific documents to search")
    top_k: Optional[int] = Field(10, ge=1, le=50, description="Number of search results")
    
    class Config:
        json_schema_extra = {
            "example": {
                "query": "Can you elaborate on the segregation of duties mentioned earlier?",
                "is_follow_up": True,
                "parent_entry_id": "entry_123",
                "use_session_context": True,
                "framework_override": None,
                "top_k": 5
            }
        }


class ContextualQueryResponse(BaseModel):
    """Response schema for contextual queries"""
    success: bool
    entry: ConversationEntryResponse
    session_updated: bool = Field(False, description="Whether session context was updated")
    context_used: List[str] = Field(default_factory=list, description="Context keys used for the query")
    error: Optional[str] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "success": True,
                "entry": {
                    "id": "entry_456",
                    "query_text": "Can you elaborate on segregation of duties?",
                    "response_text": "Segregation of duties refers to...",
                    "confidence_score": 0.88,
                    "is_follow_up": True
                },
                "session_updated": True,
                "context_used": ["previous_query", "document_focus"]
            }
        }


class SessionSummary(BaseModel):
    """Summary schema for session analytics"""
    session_id: str
    total_queries: int
    avg_confidence: Optional[float] = None
    most_used_framework: Optional[str] = None
    document_coverage: int  # Number of unique documents referenced
    session_duration_hours: float
    last_activity_hours_ago: float
    
    class Config:
        json_schema_extra = {
            "example": {
                "session_id": "session_123",
                "total_queries": 15,
                "avg_confidence": 0.82,
                "most_used_framework": "SOX",
                "document_coverage": 8,
                "session_duration_hours": 2.5,
                "last_activity_hours_ago": 0.25
            }
        }