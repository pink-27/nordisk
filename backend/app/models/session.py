"""
Session management models for conversation tracking and context preservation
"""
from sqlalchemy import Column, String, DateTime, Text, Boolean, Integer, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from sqlalchemy import ForeignKey
from app.db.database import Base
import uuid
from datetime import datetime, timedelta


class ConversationSession(Base):
    """Model for tracking conversation sessions"""
    __tablename__ = "conversation_sessions"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    session_name = Column(String(255), nullable=True)  # Optional user-defined name
    framework = Column(String(50), nullable=True)  # Active compliance framework
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    last_activity = Column(DateTime(timezone=True), server_default=func.now())
    expires_at = Column(DateTime(timezone=True), nullable=True)  # Optional session expiration
    
    # Session metadata
    total_queries = Column(Integer, nullable=False, default=0)
    context_documents = Column(JSON, nullable=True)  # List of document IDs referenced in session
    session_metadata = Column(JSON, nullable=True)  # Additional session data
    
    # Relationships
    user = relationship("User", back_populates="conversation_sessions")
    conversation_entries = relationship("ConversationEntry", back_populates="session", cascade="all, delete-orphan")
    
    def is_expired(self) -> bool:
        """Check if session has expired"""
        if self.expires_at is None:
            return False
        return datetime.now() > self.expires_at
    
    def extend_session(self, hours: int = 24):
        """Extend session expiration"""
        self.expires_at = datetime.now() + timedelta(hours=hours)
        self.last_activity = datetime.now()


class ConversationEntry(Base):
    """Model for individual conversation entries (query-response pairs)"""
    __tablename__ = "conversation_entries"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = Column(String, ForeignKey("conversation_sessions.id"), nullable=False, index=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    
    # Query information
    query_text = Column(Text, nullable=False)
    query_timestamp = Column(DateTime(timezone=True), server_default=func.now())
    
    # Response information
    response_text = Column(Text, nullable=True)
    response_timestamp = Column(DateTime(timezone=True), nullable=True)
    confidence_score = Column(String, nullable=True)  # Store as string to handle different formats
    
    # Context information
    framework = Column(String(50), nullable=True)
    document_sources = Column(JSON, nullable=True)  # List of source documents used
    search_results_count = Column(Integer, nullable=True)
    response_time = Column(String, nullable=True)  # Store as string for flexibility
    
    # Entry metadata
    entry_type = Column(String(50), nullable=False, default="query_response")  # query_response, context_update, etc.
    entry_metadata = Column(JSON, nullable=True)
    is_follow_up = Column(Boolean, nullable=False, default=False)
    parent_entry_id = Column(String, ForeignKey("conversation_entries.id"), nullable=True)
    
    # Processing status
    processing_status = Column(String(50), nullable=False, default="completed")  # pending, processing, completed, failed
    error_message = Column(Text, nullable=True)
    
    # Relationships
    session = relationship("ConversationSession", back_populates="conversation_entries")
    user = relationship("User")
    parent_entry = relationship("ConversationEntry", remote_side=[id])
    child_entries = relationship("ConversationEntry", remote_side=[parent_entry_id], overlaps="parent_entry")


class SessionContext(Base):
    """Model for storing session context and state"""
    __tablename__ = "session_contexts"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = Column(String, ForeignKey("conversation_sessions.id"), nullable=False, index=True)
    
    # Context data
    context_type = Column(String(50), nullable=False)  # document_focus, topic_context, framework_context
    context_key = Column(String(255), nullable=False)  # Key for the context item
    context_value = Column(JSON, nullable=False)  # Value/data for the context
    
    # Context metadata
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    expires_at = Column(DateTime(timezone=True), nullable=True)
    priority = Column(Integer, nullable=False, default=0)  # Higher priority contexts are preserved longer
    
    # Relationships
    session = relationship("ConversationSession")
    
    def is_expired(self) -> bool:
        """Check if context has expired"""
        if self.expires_at is None:
            return False
        return datetime.now() > self.expires_at