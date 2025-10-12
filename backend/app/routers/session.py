"""
Session Management API endpoints for conversation tracking and context preservation
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
import logging

from app.db.database import get_db
from app.services.session_service import session_service
from app.schemas.session import (
    ConversationSessionCreate, ConversationSessionUpdate, ConversationSessionResponse,
    ConversationEntryCreate, ConversationEntryUpdate, ConversationEntryResponse,
    SessionContextCreate, SessionContextResponse, ConversationSessionWithEntries,
    SessionListResponse, ContextualQueryRequest, ContextualQueryResponse,
    SessionSummary, ContextType
)
from app.schemas.query import QueryRequest, QueryResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/sessions", tags=["Session Management"])


# Session Management Endpoints

@router.post("/", response_model=ConversationSessionResponse)
async def create_session(
    session_data: ConversationSessionCreate,
    user_id: str = Query(..., description="User identifier"),
    db: Session = Depends(get_db)
):
    """
    Create a new conversation session
    
    Creates a new conversation session for tracking queries and maintaining context.
    Sessions can have optional names, compliance frameworks, and document contexts.
    """
    try:
        return await session_service.create_session(db, user_id, session_data)
    except Exception as e:
        logger.error(f"Failed to create session: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to create session: {str(e)}")


@router.get("/", response_model=SessionListResponse)
async def list_sessions(
    user_id: str = Query(..., description="User identifier"),
    active_only: bool = Query(False, description="Return only active sessions"),
    limit: int = Query(50, ge=1, le=100, description="Maximum number of sessions to return"),
    offset: int = Query(0, ge=0, description="Offset for pagination"),
    db: Session = Depends(get_db)
):
    """
    List conversation sessions for a user
    
    Returns a paginated list of conversation sessions with summary information
    and counts of active/inactive sessions.
    """
    try:
        return await session_service.list_user_sessions(db, user_id, active_only, limit, offset)
    except Exception as e:
        logger.error(f"Failed to list sessions: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to list sessions: {str(e)}")


@router.get("/{session_id}", response_model=ConversationSessionResponse)
async def get_session(
    session_id: str,
    user_id: str = Query(..., description="User identifier"),
    include_entries: bool = Query(False, description="Include conversation entries"),
    db: Session = Depends(get_db)
):
    """
    Get a specific conversation session
    
    Returns detailed information about a conversation session, optionally
    including all conversation entries and context data.
    """
    try:
        session = await session_service.get_session(db, session_id, user_id, include_entries)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        return session
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get session {session_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get session: {str(e)}")


@router.put("/{session_id}", response_model=ConversationSessionResponse)
async def update_session(
    session_id: str,
    update_data: ConversationSessionUpdate,
    user_id: str = Query(..., description="User identifier"),
    db: Session = Depends(get_db)
):
    """
    Update a conversation session
    
    Updates session properties such as name, framework, active status,
    document context, or extends the session expiration time.
    """
    try:
        session = await session_service.update_session(db, session_id, user_id, update_data)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        return session
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update session {session_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to update session: {str(e)}")


@router.delete("/{session_id}")
async def delete_session(
    session_id: str,
    user_id: str = Query(..., description="User identifier"),
    db: Session = Depends(get_db)
):
    """
    Delete a conversation session
    
    Permanently deletes a conversation session and all associated
    conversation entries and context data.
    """
    try:
        deleted = await session_service.delete_session(db, session_id, user_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Session not found")
        return {"message": "Session deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete session {session_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to delete session: {str(e)}")


@router.get("/{session_id}/summary", response_model=SessionSummary)
async def get_session_summary(
    session_id: str,
    user_id: str = Query(..., description="User identifier"),
    db: Session = Depends(get_db)
):
    """
    Get session summary with analytics
    
    Returns analytical information about the session including query counts,
    average confidence scores, document coverage, and activity metrics.
    """
    try:
        summary = await session_service.get_session_summary(db, session_id, user_id)
        if not summary:
            raise HTTPException(status_code=404, detail="Session not found")
        return summary
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get session summary {session_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get session summary: {str(e)}")


# Conversation Entry Endpoints

@router.post("/{session_id}/entries", response_model=ConversationEntryResponse)
async def create_conversation_entry(
    session_id: str,
    entry_data: ConversationEntryCreate,
    user_id: str = Query(..., description="User identifier"),
    db: Session = Depends(get_db)
):
    """
    Create a new conversation entry (query)
    
    Creates a new query entry in the conversation session. This is typically
    called before processing a query to establish the conversation context.
    """
    try:
        return await session_service.create_conversation_entry(db, session_id, user_id, entry_data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to create conversation entry: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to create conversation entry: {str(e)}")


@router.put("/entries/{entry_id}", response_model=ConversationEntryResponse)
async def update_conversation_entry(
    entry_id: str,
    update_data: ConversationEntryUpdate,
    user_id: str = Query(..., description="User identifier"),
    db: Session = Depends(get_db)
):
    """
    Update a conversation entry with response data
    
    Updates a conversation entry with the AI response, confidence scores,
    source documents, and other processing results.
    """
    try:
        entry = await session_service.update_conversation_entry(db, entry_id, user_id, update_data)
        if not entry:
            raise HTTPException(status_code=404, detail="Conversation entry not found")
        return entry
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update conversation entry {entry_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to update conversation entry: {str(e)}")


@router.get("/{session_id}/entries", response_model=List[ConversationEntryResponse])
async def get_conversation_history(
    session_id: str,
    user_id: str = Query(..., description="User identifier"),
    limit: int = Query(50, ge=1, le=100, description="Maximum number of entries to return"),
    include_context: bool = Query(False, description="Include context information"),
    db: Session = Depends(get_db)
):
    """
    Get conversation history for a session
    
    Returns the conversation history (queries and responses) for a session
    in chronological order.
    """
    try:
        return await session_service.get_conversation_history(db, session_id, user_id, limit, include_context)
    except Exception as e:
        logger.error(f"Failed to get conversation history: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get conversation history: {str(e)}")


# Context Management Endpoints

@router.post("/{session_id}/context", response_model=SessionContextResponse)
async def add_session_context(
    session_id: str,
    context_data: SessionContextCreate,
    db: Session = Depends(get_db)
):
    """
    Add context to a session
    
    Adds contextual information to a session that can be used to enhance
    future queries. Context can include document focus, topic context,
    or user preferences.
    """
    try:
        return await session_service.add_session_context(db, session_id, context_data)
    except Exception as e:
        logger.error(f"Failed to add session context: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to add session context: {str(e)}")


@router.get("/{session_id}/context", response_model=List[SessionContextResponse])
async def get_session_context(
    session_id: str,
    context_type: Optional[ContextType] = Query(None, description="Filter by context type"),
    active_only: bool = Query(True, description="Return only non-expired contexts"),
    db: Session = Depends(get_db)
):
    """
    Get session context
    
    Returns contextual information stored for a session, optionally
    filtered by context type and expiration status.
    """
    try:
        return await session_service.get_session_context(db, session_id, context_type, active_only)
    except Exception as e:
        logger.error(f"Failed to get session context: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get session context: {str(e)}")


@router.delete("/{session_id}/context")
async def clear_session_context(
    session_id: str,
    context_type: Optional[ContextType] = Query(None, description="Context type to clear (all if not specified)"),
    db: Session = Depends(get_db)
):
    """
    Clear session context
    
    Clears contextual information from a session. Can clear all context
    or filter by specific context type.
    """
    try:
        count = await session_service.clear_session_context(db, session_id, context_type)
        return {"message": f"Cleared {count} context items"}
    except Exception as e:
        logger.error(f"Failed to clear session context: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to clear session context: {str(e)}")


# Contextual Query Processing

@router.post("/{session_id}/contextual-prompt")
async def build_contextual_prompt(
    session_id: str,
    query: str = Query(..., description="Query text"),
    use_history: bool = Query(True, description="Include conversation history"),
    history_limit: int = Query(5, ge=1, le=20, description="Maximum history entries to include"),
    db: Session = Depends(get_db)
):
    """
    Build a contextual prompt for a query
    
    Enhances a query with session context including conversation history,
    framework information, and session-specific context data.
    """
    try:
        enhanced_prompt, context_used = await session_service.build_contextual_prompt(
            db, session_id, query, use_history, history_limit
        )
        return {
            "original_query": query,
            "enhanced_prompt": enhanced_prompt,
            "context_used": context_used
        }
    except Exception as e:
        logger.error(f"Failed to build contextual prompt: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to build contextual prompt: {str(e)}")


@router.post("/{session_id}/query", response_model=ContextualQueryResponse)
async def process_contextual_query(
    session_id: str,
    request: ContextualQueryRequest,
    user_id: str = Query(..., description="User identifier"),
    db: Session = Depends(get_db)
):
    """
    Process a contextual query within a session
    
    This endpoint combines session management with query processing to provide
    contextual responses that take into account conversation history, session
    framework, and document focus.
    """
    try:
        # Import query service here to avoid circular imports
        from app.services.query_service import query_service
        from app.services.audit_trail_service import AuditTrailService
        
        # Create conversation entry for the query
        entry_data = ConversationEntryCreate(
            query_text=request.query,
            framework=request.framework_override,
            is_follow_up=request.is_follow_up,
            parent_entry_id=request.parent_entry_id,
            entry_metadata={"contextual_query": True, "use_session_context": request.use_session_context}
        )
        
        entry = await session_service.create_conversation_entry(db, session_id, user_id, entry_data)
        
        # Build contextual prompt if requested
        enhanced_query = request.query
        context_used = []
        
        if request.use_session_context:
            enhanced_query, context_used = await session_service.build_contextual_prompt(
                db, session_id, request.query, use_history=True, history_limit=5
            )
        
        # Get session information for framework context
        session = await session_service.get_session(db, session_id, user_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Determine framework to use
        framework = request.framework_override or session.framework
        
        # Process the query using the enhanced prompt
        result = await query_service.process_query(
            query=enhanced_query,
            session_id=session_id,
            user_id=user_id,
            framework=framework,
            document_ids=request.document_ids,
            top_k=request.top_k
        )
        
        if not result["success"]:
            # Update entry with error
            error_update = ConversationEntryUpdate(
                response_text="Failed to process query",
                confidence_score=0.0,
                response_time=0.0,
                processing_status=ProcessingStatus.FAILED,
                error_message=result.get("error", "Unknown error")
            )
            await session_service.update_conversation_entry(db, entry.id, user_id, error_update)
            
            return ContextualQueryResponse(
                success=False,
                entry=entry,
                error=result.get("error", "Query processing failed")
            )
        
        # Update conversation entry with response
        entry_update = ConversationEntryUpdate(
            response_text=result["response"],
            confidence_score=result["confidence"],
            document_sources=result["sources"],
            search_results_count=result.get("search_results_count"),
            response_time=result["response_time"],
            processing_status=ProcessingStatus.COMPLETED,
            entry_metadata={"context_used": context_used, "enhanced_query_used": enhanced_query != request.query}
        )
        
        updated_entry = await session_service.update_conversation_entry(db, entry.id, user_id, entry_update)
        
        # Log audit trail
        try:
            audit_service = AuditTrailService(db)
            await audit_service.log_query(
                user_id=user_id,
                session_id=session_id,
                question=request.query,
                response=result["response"],
                sources=result["sources"],
                confidence=result["confidence"],
                response_time=result["response_time"],
                framework=framework,
                query_metadata={
                    "contextual_query": True,
                    "context_used": context_used,
                    "is_follow_up": request.is_follow_up,
                    "parent_entry_id": request.parent_entry_id,
                    "enhanced_query_used": enhanced_query != request.query
                }
            )
        except Exception as audit_error:
            logger.error(f"Failed to log contextual query audit trail: {str(audit_error)}")
        
        # Update session context if new documents were referenced
        session_updated = False
        if result["sources"]:
            # Add topic context based on the query
            topic_context = SessionContextCreate(
                context_type=ContextType.TOPIC_CONTEXT,
                context_key=f"query_topic_{entry.id}",
                context_value={
                    "query": request.query,
                    "response_summary": result["response"][:200],
                    "confidence": result["confidence"],
                    "timestamp": entry.query_timestamp.isoformat()
                },
                expires_in_hours=24,
                priority=3
            )
            
            try:
                await session_service.add_session_context(db, session_id, topic_context)
                session_updated = True
            except Exception as context_error:
                logger.error(f"Failed to update session context: {str(context_error)}")
        
        return ContextualQueryResponse(
            success=True,
            entry=updated_entry,
            session_updated=session_updated,
            context_used=context_used
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to process contextual query: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to process contextual query: {str(e)}")


# Session Utilities

@router.post("/{session_id}/extend")
async def extend_session(
    session_id: str,
    hours: int = Query(..., ge=1, le=168, description="Hours to extend session"),
    user_id: str = Query(..., description="User identifier"),
    db: Session = Depends(get_db)
):
    """
    Extend session expiration
    
    Extends the expiration time of a session by the specified number of hours.
    """
    try:
        update_data = ConversationSessionUpdate(extend_hours=hours)
        session = await session_service.update_session(db, session_id, user_id, update_data)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        return {"message": f"Session extended by {hours} hours", "new_expiration": session.expires_at}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to extend session {session_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to extend session: {str(e)}")


@router.post("/{session_id}/activate")
async def activate_session(
    session_id: str,
    user_id: str = Query(..., description="User identifier"),
    db: Session = Depends(get_db)
):
    """
    Activate a session
    
    Reactivates an inactive session and updates the last activity timestamp.
    """
    try:
        update_data = ConversationSessionUpdate(is_active=True)
        session = await session_service.update_session(db, session_id, user_id, update_data)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        return {"message": "Session activated", "session": session}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to activate session {session_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to activate session: {str(e)}")


@router.post("/{session_id}/deactivate")
async def deactivate_session(
    session_id: str,
    user_id: str = Query(..., description="User identifier"),
    db: Session = Depends(get_db)
):
    """
    Deactivate a session
    
    Deactivates a session while preserving all conversation data.
    Deactivated sessions can be reactivated later.
    """
    try:
        update_data = ConversationSessionUpdate(is_active=False)
        session = await session_service.update_session(db, session_id, user_id, update_data)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        return {"message": "Session deactivated", "session": session}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to deactivate session {session_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to deactivate session: {str(e)}")