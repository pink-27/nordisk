"""
Session Management Service for conversation tracking and context preservation
"""
import logging
from typing import List, Optional, Dict, Any, Tuple
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc, func
import json
import uuid

from app.models.session import ConversationSession, ConversationEntry, SessionContext
from app.schemas.session import (
    ConversationSessionCreate, ConversationSessionUpdate, ConversationSessionResponse,
    ConversationEntryCreate, ConversationEntryUpdate, ConversationEntryResponse,
    SessionContextCreate, SessionContextResponse, ConversationSessionWithEntries,
    SessionListResponse, ContextualQueryRequest, ContextualQueryResponse,
    SessionSummary, SessionStatus, ContextType, ProcessingStatus
)

logger = logging.getLogger(__name__)


class SessionManagementService:
    """Service for managing conversation sessions and context"""
    
    def __init__(self):
        """Initialize the session management service"""
        self.default_session_hours = 24
        self.max_session_hours = 168  # 7 days
        self.max_context_items = 100  # Maximum context items per session
        self.context_cleanup_threshold = 50  # Clean up when exceeding this
    
    # Session Management Methods
    
    async def create_session(
        self, 
        db: Session, 
        user_id: str, 
        session_data: ConversationSessionCreate
    ) -> ConversationSessionResponse:
        """
        Create a new conversation session
        
        Args:
            db: Database session
            user_id: User identifier
            session_data: Session creation data
            
        Returns:
            Created session response
        """
        try:
            # Calculate expiration time
            expires_in_hours = session_data.expires_in_hours or self.default_session_hours
            expires_at = datetime.now() + timedelta(hours=expires_in_hours)
            
            # Create session
            session = ConversationSession(
                user_id=user_id,
                session_name=session_data.session_name,
                framework=session_data.framework,
                expires_at=expires_at,
                context_documents=session_data.context_documents,
                session_metadata=session_data.session_metadata or {}
            )
            
            db.add(session)
            db.commit()
            db.refresh(session)
            
            # Initialize default context if documents provided
            if session_data.context_documents:
                await self._initialize_document_context(db, session.id, session_data.context_documents)
            
            logger.info(f"Created session {session.id} for user {user_id}")
            
            return self._convert_session_to_response(session)
            
        except Exception as e:
            logger.error(f"Failed to create session for user {user_id}: {str(e)}")
            db.rollback()
            raise
    
    async def get_session(
        self, 
        db: Session, 
        session_id: str, 
        user_id: str,
        include_entries: bool = False
    ) -> Optional[ConversationSessionResponse]:
        """
        Get a conversation session by ID
        
        Args:
            db: Database session
            session_id: Session identifier
            user_id: User identifier (for security)
            include_entries: Whether to include conversation entries
            
        Returns:
            Session response or None if not found
        """
        try:
            session = db.query(ConversationSession).filter(
                and_(
                    ConversationSession.id == session_id,
                    ConversationSession.user_id == user_id
                )
            ).first()
            
            if not session:
                return None
            
            if include_entries:
                return self._convert_session_with_entries(session)
            else:
                return self._convert_session_to_response(session)
                
        except Exception as e:
            logger.error(f"Failed to get session {session_id}: {str(e)}")
            raise
    
    async def update_session(
        self, 
        db: Session, 
        session_id: str, 
        user_id: str, 
        update_data: ConversationSessionUpdate
    ) -> Optional[ConversationSessionResponse]:
        """
        Update a conversation session
        
        Args:
            db: Database session
            session_id: Session identifier
            user_id: User identifier
            update_data: Update data
            
        Returns:
            Updated session response or None if not found
        """
        try:
            session = db.query(ConversationSession).filter(
                and_(
                    ConversationSession.id == session_id,
                    ConversationSession.user_id == user_id
                )
            ).first()
            
            if not session:
                return None
            
            # Update fields
            if update_data.session_name is not None:
                session.session_name = update_data.session_name
            if update_data.framework is not None:
                session.framework = update_data.framework
            if update_data.is_active is not None:
                session.is_active = update_data.is_active
            if update_data.context_documents is not None:
                session.context_documents = update_data.context_documents
                # Update document context
                await self._update_document_context(db, session_id, update_data.context_documents)
            if update_data.session_metadata is not None:
                session.session_metadata = update_data.session_metadata
            
            # Extend session if requested
            if update_data.extend_hours:
                session.extend_session(update_data.extend_hours)
            
            session.updated_at = datetime.now()
            session.last_activity = datetime.now()
            
            db.commit()
            db.refresh(session)
            
            logger.info(f"Updated session {session_id}")
            
            return self._convert_session_to_response(session)
            
        except Exception as e:
            logger.error(f"Failed to update session {session_id}: {str(e)}")
            db.rollback()
            raise
    
    async def list_user_sessions(
        self, 
        db: Session, 
        user_id: str,
        active_only: bool = False,
        limit: int = 50,
        offset: int = 0
    ) -> SessionListResponse:
        """
        List conversation sessions for a user
        
        Args:
            db: Database session
            user_id: User identifier
            active_only: Whether to return only active sessions
            limit: Maximum number of sessions to return
            offset: Offset for pagination
            
        Returns:
            List of sessions with counts
        """
        try:
            query = db.query(ConversationSession).filter(
                ConversationSession.user_id == user_id
            )
            
            if active_only:
                query = query.filter(ConversationSession.is_active == True)
            
            # Get total counts
            total_count = query.count()
            active_count = db.query(ConversationSession).filter(
                and_(
                    ConversationSession.user_id == user_id,
                    ConversationSession.is_active == True
                )
            ).count()
            inactive_count = total_count - active_count
            
            # Get paginated results
            sessions = query.order_by(desc(ConversationSession.last_activity)).offset(offset).limit(limit).all()
            
            session_responses = [self._convert_session_to_response(session) for session in sessions]
            
            return SessionListResponse(
                sessions=session_responses,
                total_count=total_count,
                active_count=active_count,
                inactive_count=inactive_count
            )
            
        except Exception as e:
            logger.error(f"Failed to list sessions for user {user_id}: {str(e)}")
            raise
    
    async def delete_session(
        self, 
        db: Session, 
        session_id: str, 
        user_id: str
    ) -> bool:
        """
        Delete a conversation session and all related data
        
        Args:
            db: Database session
            session_id: Session identifier
            user_id: User identifier
            
        Returns:
            True if deleted, False if not found
        """
        try:
            session = db.query(ConversationSession).filter(
                and_(
                    ConversationSession.id == session_id,
                    ConversationSession.user_id == user_id
                )
            ).first()
            
            if not session:
                return False
            
            db.delete(session)
            db.commit()
            
            logger.info(f"Deleted session {session_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to delete session {session_id}: {str(e)}")
            db.rollback()
            raise
    
    # Conversation Entry Methods
    
    async def create_conversation_entry(
        self, 
        db: Session, 
        session_id: str, 
        user_id: str, 
        entry_data: ConversationEntryCreate
    ) -> ConversationEntryResponse:
        """
        Create a new conversation entry (query)
        
        Args:
            db: Database session
            session_id: Session identifier
            user_id: User identifier
            entry_data: Entry creation data
            
        Returns:
            Created entry response
        """
        try:
            # Verify session exists and belongs to user
            session = db.query(ConversationSession).filter(
                and_(
                    ConversationSession.id == session_id,
                    ConversationSession.user_id == user_id,
                    ConversationSession.is_active == True
                )
            ).first()
            
            if not session:
                raise ValueError(f"Session {session_id} not found or inactive")
            
            # Create entry
            entry = ConversationEntry(
                session_id=session_id,
                user_id=user_id,
                query_text=entry_data.query_text,
                framework=entry_data.framework or session.framework,
                is_follow_up=entry_data.is_follow_up,
                parent_entry_id=entry_data.parent_entry_id,
                entry_metadata=entry_data.entry_metadata or {},
                processing_status=ProcessingStatus.PENDING
            )
            
            db.add(entry)
            
            # Update session activity
            session.last_activity = datetime.now()
            session.total_queries += 1
            
            db.commit()
            db.refresh(entry)
            
            logger.info(f"Created conversation entry {entry.id} in session {session_id}")
            
            return self._convert_entry_to_response(entry)
            
        except Exception as e:
            logger.error(f"Failed to create conversation entry: {str(e)}")
            db.rollback()
            raise
    
    async def update_conversation_entry(
        self, 
        db: Session, 
        entry_id: str, 
        user_id: str, 
        update_data: ConversationEntryUpdate
    ) -> Optional[ConversationEntryResponse]:
        """
        Update a conversation entry with response data
        
        Args:
            db: Database session
            entry_id: Entry identifier
            user_id: User identifier
            update_data: Update data
            
        Returns:
            Updated entry response or None if not found
        """
        try:
            entry = db.query(ConversationEntry).filter(
                and_(
                    ConversationEntry.id == entry_id,
                    ConversationEntry.user_id == user_id
                )
            ).first()
            
            if not entry:
                return None
            
            # Update entry fields
            entry.response_text = update_data.response_text
            entry.response_timestamp = datetime.now()
            entry.confidence_score = str(update_data.confidence_score)
            entry.document_sources = update_data.document_sources
            entry.search_results_count = update_data.search_results_count
            entry.response_time = str(update_data.response_time)
            entry.processing_status = update_data.processing_status
            entry.error_message = update_data.error_message
            
            if update_data.entry_metadata:
                entry.entry_metadata = {**(entry.entry_metadata or {}), **update_data.entry_metadata}
            
            # Update session activity
            session = db.query(ConversationSession).filter(
                ConversationSession.id == entry.session_id
            ).first()
            if session:
                session.last_activity = datetime.now()
                # Update context documents if new sources were used
                if update_data.document_sources:
                    await self._update_session_document_context(db, session, update_data.document_sources)
            
            db.commit()
            db.refresh(entry)
            
            logger.info(f"Updated conversation entry {entry_id}")
            
            return self._convert_entry_to_response(entry)
            
        except Exception as e:
            logger.error(f"Failed to update conversation entry {entry_id}: {str(e)}")
            db.rollback()
            raise
    
    async def get_conversation_history(
        self, 
        db: Session, 
        session_id: str, 
        user_id: str,
        limit: int = 50,
        include_context: bool = False
    ) -> List[ConversationEntryResponse]:
        """
        Get conversation history for a session
        
        Args:
            db: Database session
            session_id: Session identifier
            user_id: User identifier
            limit: Maximum number of entries to return
            include_context: Whether to include context information
            
        Returns:
            List of conversation entries
        """
        try:
            entries = db.query(ConversationEntry).filter(
                and_(
                    ConversationEntry.session_id == session_id,
                    ConversationEntry.user_id == user_id
                )
            ).order_by(ConversationEntry.query_timestamp).limit(limit).all()
            
            return [self._convert_entry_to_response(entry) for entry in entries]
            
        except Exception as e:
            logger.error(f"Failed to get conversation history for session {session_id}: {str(e)}")
            raise
    
    # Context Management Methods
    
    async def add_session_context(
        self, 
        db: Session, 
        session_id: str, 
        context_data: SessionContextCreate
    ) -> SessionContextResponse:
        """
        Add context to a session
        
        Args:
            db: Database session
            session_id: Session identifier
            context_data: Context data
            
        Returns:
            Created context response
        """
        try:
            # Calculate expiration if specified
            expires_at = None
            if context_data.expires_in_hours:
                expires_at = datetime.now() + timedelta(hours=context_data.expires_in_hours)
            
            # Create context
            context = SessionContext(
                session_id=session_id,
                context_type=context_data.context_type,
                context_key=context_data.context_key,
                context_value=context_data.context_value,
                expires_at=expires_at,
                priority=context_data.priority
            )
            
            db.add(context)
            
            # Clean up old contexts if needed
            await self._cleanup_session_contexts(db, session_id)
            
            db.commit()
            db.refresh(context)
            
            logger.info(f"Added context {context.id} to session {session_id}")
            
            return self._convert_context_to_response(context)
            
        except Exception as e:
            logger.error(f"Failed to add context to session {session_id}: {str(e)}")
            db.rollback()
            raise
    
    async def get_session_context(
        self, 
        db: Session, 
        session_id: str,
        context_type: Optional[ContextType] = None,
        active_only: bool = True
    ) -> List[SessionContextResponse]:
        """
        Get session context
        
        Args:
            db: Database session
            session_id: Session identifier
            context_type: Optional context type filter
            active_only: Whether to return only non-expired contexts
            
        Returns:
            List of session contexts
        """
        try:
            query = db.query(SessionContext).filter(
                SessionContext.session_id == session_id
            )
            
            if context_type:
                query = query.filter(SessionContext.context_type == context_type)
            
            if active_only:
                now = datetime.now()
                query = query.filter(
                    or_(
                        SessionContext.expires_at.is_(None),
                        SessionContext.expires_at > now
                    )
                )
            
            contexts = query.order_by(desc(SessionContext.priority), desc(SessionContext.created_at)).all()
            
            return [self._convert_context_to_response(context) for context in contexts]
            
        except Exception as e:
            logger.error(f"Failed to get context for session {session_id}: {str(e)}")
            raise
    
    async def clear_session_context(
        self, 
        db: Session, 
        session_id: str,
        context_type: Optional[ContextType] = None
    ) -> int:
        """
        Clear session context
        
        Args:
            db: Database session
            session_id: Session identifier
            context_type: Optional context type to clear (clears all if None)
            
        Returns:
            Number of contexts cleared
        """
        try:
            query = db.query(SessionContext).filter(
                SessionContext.session_id == session_id
            )
            
            if context_type:
                query = query.filter(SessionContext.context_type == context_type)
            
            count = query.count()
            query.delete(synchronize_session=False)
            
            db.commit()
            
            logger.info(f"Cleared {count} contexts from session {session_id}")
            return count
            
        except Exception as e:
            logger.error(f"Failed to clear context for session {session_id}: {str(e)}")
            db.rollback()
            raise
    
    # Contextual Query Processing
    
    async def build_contextual_prompt(
        self, 
        db: Session, 
        session_id: str, 
        query: str,
        use_history: bool = True,
        history_limit: int = 5
    ) -> Tuple[str, List[str]]:
        """
        Build a contextual prompt using session history and context
        
        Args:
            db: Database session
            session_id: Session identifier
            query: Current query
            use_history: Whether to include conversation history
            history_limit: Maximum number of previous entries to include
            
        Returns:
            Tuple of (enhanced_prompt, context_keys_used)
        """
        try:
            context_used = []
            prompt_parts = []
            
            # Get session information
            session = db.query(ConversationSession).filter(
                ConversationSession.id == session_id
            ).first()
            
            if not session:
                return query, context_used
            
            # Add framework context if available
            if session.framework:
                prompt_parts.append(f"COMPLIANCE FRAMEWORK: {session.framework}")
                context_used.append("framework_context")
            
            # Add conversation history if requested
            if use_history:
                recent_entries = db.query(ConversationEntry).filter(
                    and_(
                        ConversationEntry.session_id == session_id,
                        ConversationEntry.processing_status == ProcessingStatus.COMPLETED
                    )
                ).order_by(desc(ConversationEntry.query_timestamp)).limit(history_limit).all()
                
                if recent_entries:
                    history_text = "CONVERSATION HISTORY:\n"
                    for entry in reversed(recent_entries):  # Reverse to show chronological order
                        history_text += f"Q: {entry.query_text}\n"
                        if entry.response_text:
                            # Truncate long responses
                            response = entry.response_text[:200] + "..." if len(entry.response_text) > 200 else entry.response_text
                            history_text += f"A: {response}\n\n"
                    
                    prompt_parts.append(history_text)
                    context_used.append("conversation_history")
            
            # Add session contexts
            contexts = await self.get_session_context(db, session_id, active_only=True)
            for context in contexts:
                if context.context_type == ContextType.DOCUMENT_FOCUS:
                    prompt_parts.append(f"DOCUMENT FOCUS: {json.dumps(context.context_value)}")
                    context_used.append("document_focus")
                elif context.context_type == ContextType.TOPIC_CONTEXT:
                    prompt_parts.append(f"TOPIC CONTEXT: {json.dumps(context.context_value)}")
                    context_used.append("topic_context")
            
            # Build final prompt
            if prompt_parts:
                enhanced_prompt = "\n\n".join(prompt_parts) + f"\n\nCURRENT QUESTION: {query}"
            else:
                enhanced_prompt = query
            
            return enhanced_prompt, context_used
            
        except Exception as e:
            logger.error(f"Failed to build contextual prompt for session {session_id}: {str(e)}")
            return query, []
    
    async def get_session_summary(
        self, 
        db: Session, 
        session_id: str, 
        user_id: str
    ) -> Optional[SessionSummary]:
        """
        Get session summary with analytics
        
        Args:
            db: Database session
            session_id: Session identifier
            user_id: User identifier
            
        Returns:
            Session summary or None if not found
        """
        try:
            session = db.query(ConversationSession).filter(
                and_(
                    ConversationSession.id == session_id,
                    ConversationSession.user_id == user_id
                )
            ).first()
            
            if not session:
                return None
            
            # Get entry statistics
            entries = db.query(ConversationEntry).filter(
                ConversationEntry.session_id == session_id
            ).all()
            
            # Calculate metrics
            total_queries = len(entries)
            
            # Average confidence (handle string storage)
            confidences = []
            for entry in entries:
                if entry.confidence_score:
                    try:
                        conf = float(entry.confidence_score)
                        confidences.append(conf)
                    except (ValueError, TypeError):
                        pass
            
            avg_confidence = sum(confidences) / len(confidences) if confidences else None
            
            # Most used framework
            frameworks = [entry.framework for entry in entries if entry.framework]
            most_used_framework = max(set(frameworks), key=frameworks.count) if frameworks else session.framework
            
            # Document coverage
            all_sources = []
            for entry in entries:
                if entry.document_sources:
                    for source in entry.document_sources:
                        if isinstance(source, dict) and 'document_id' in source:
                            all_sources.append(source['document_id'])
            
            document_coverage = len(set(all_sources))
            
            # Time calculations
            now = datetime.now()
            session_duration_hours = (now - session.created_at).total_seconds() / 3600
            last_activity_hours_ago = (now - session.last_activity).total_seconds() / 3600
            
            return SessionSummary(
                session_id=session_id,
                total_queries=total_queries,
                avg_confidence=avg_confidence,
                most_used_framework=most_used_framework,
                document_coverage=document_coverage,
                session_duration_hours=round(session_duration_hours, 2),
                last_activity_hours_ago=round(last_activity_hours_ago, 2)
            )
            
        except Exception as e:
            logger.error(f"Failed to get session summary for {session_id}: {str(e)}")
            raise
    
    # Helper Methods
    
    def _convert_session_to_response(self, session: ConversationSession) -> ConversationSessionResponse:
        """Convert session model to response schema"""
        # Determine status
        if not session.is_active:
            status = SessionStatus.INACTIVE
        elif session.is_expired():
            status = SessionStatus.EXPIRED
        else:
            status = SessionStatus.ACTIVE
        
        return ConversationSessionResponse(
            id=session.id,
            user_id=session.user_id,
            session_name=session.session_name,
            framework=session.framework,
            is_active=session.is_active,
            created_at=session.created_at,
            updated_at=session.updated_at,
            last_activity=session.last_activity,
            expires_at=session.expires_at,
            total_queries=session.total_queries,
            context_documents=session.context_documents,
            session_metadata=session.session_metadata,
            status=status
        )
    
    def _convert_session_with_entries(self, session: ConversationSession) -> ConversationSessionWithEntries:
        """Convert session model to response with entries"""
        base_response = self._convert_session_to_response(session)
        
        entries = [self._convert_entry_to_response(entry) for entry in session.conversation_entries]
        
        return ConversationSessionWithEntries(
            **base_response.dict(),
            conversation_entries=entries,
            session_contexts=[]  # Could be populated if needed
        )
    
    def _convert_entry_to_response(self, entry: ConversationEntry) -> ConversationEntryResponse:
        """Convert entry model to response schema"""
        return ConversationEntryResponse(
            id=entry.id,
            session_id=entry.session_id,
            user_id=entry.user_id,
            query_text=entry.query_text,
            query_timestamp=entry.query_timestamp,
            response_text=entry.response_text,
            response_timestamp=entry.response_timestamp,
            confidence_score=entry.confidence_score,
            framework=entry.framework,
            document_sources=entry.document_sources,
            search_results_count=entry.search_results_count,
            response_time=entry.response_time,
            entry_type=entry.entry_type,
            entry_metadata=entry.entry_metadata,
            is_follow_up=entry.is_follow_up,
            parent_entry_id=entry.parent_entry_id,
            processing_status=entry.processing_status,
            error_message=entry.error_message
        )
    
    def _convert_context_to_response(self, context: SessionContext) -> SessionContextResponse:
        """Convert context model to response schema"""
        return SessionContextResponse(
            id=context.id,
            session_id=context.session_id,
            context_type=context.context_type,
            context_key=context.context_key,
            context_value=context.context_value,
            created_at=context.created_at,
            updated_at=context.updated_at,
            expires_at=context.expires_at,
            priority=context.priority
        )
    
    async def _initialize_document_context(self, db: Session, session_id: str, document_ids: List[str]):
        """Initialize document context for a session"""
        if not document_ids:
            return
        
        context_data = SessionContextCreate(
            context_type=ContextType.DOCUMENT_FOCUS,
            context_key="initial_documents",
            context_value={"document_ids": document_ids, "focus_type": "initial_upload"},
            priority=5
        )
        
        await self.add_session_context(db, session_id, context_data)
    
    async def _update_document_context(self, db: Session, session_id: str, document_ids: List[str]):
        """Update document context for a session"""
        # Clear existing document focus
        await self.clear_session_context(db, session_id, ContextType.DOCUMENT_FOCUS)
        
        # Add new document context
        if document_ids:
            await self._initialize_document_context(db, session_id, document_ids)
    
    async def _update_session_document_context(self, db: Session, session: ConversationSession, document_sources: List[Dict[str, Any]]):
        """Update session document context based on query results"""
        if not document_sources:
            return
        
        # Extract document IDs from sources
        doc_ids = []
        for source in document_sources:
            if isinstance(source, dict) and 'document_id' in source:
                doc_ids.append(source['document_id'])
        
        if doc_ids:
            # Update session context documents
            current_docs = session.context_documents or []
            updated_docs = list(set(current_docs + doc_ids))
            session.context_documents = updated_docs
    
    async def _cleanup_session_contexts(self, db: Session, session_id: str):
        """Clean up old or expired contexts"""
        # Remove expired contexts
        now = datetime.now()
        db.query(SessionContext).filter(
            and_(
                SessionContext.session_id == session_id,
                SessionContext.expires_at.isnot(None),
                SessionContext.expires_at <= now
            )
        ).delete(synchronize_session=False)
        
        # Check if we need to clean up by count
        context_count = db.query(SessionContext).filter(
            SessionContext.session_id == session_id
        ).count()
        
        if context_count > self.max_context_items:
            # Keep only the highest priority and most recent contexts
            contexts_to_keep = db.query(SessionContext).filter(
                SessionContext.session_id == session_id
            ).order_by(
                desc(SessionContext.priority),
                desc(SessionContext.created_at)
            ).limit(self.context_cleanup_threshold).all()
            
            keep_ids = [ctx.id for ctx in contexts_to_keep]
            
            db.query(SessionContext).filter(
                and_(
                    SessionContext.session_id == session_id,
                    ~SessionContext.id.in_(keep_ids)
                )
            ).delete(synchronize_session=False)


# Create service instance
session_service = SessionManagementService()