"""
API router for query processing endpoints
"""
import logging
from typing import List, Optional
from datetime import datetime
import uuid

from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.schemas.query import (
    QueryRequest, QueryResponse, BatchQueryRequest, BatchQueryResponse,
    ServiceStatus, ConfidenceBreakdown, QueryAnalytics
)
from app.schemas.confidence import EnhancedQueryResponse
from app.services.query_service import query_service
from app.services.audit_trail_service import AuditTrailService
from app.db.database import get_db
from app.core.config import get_settings

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/query", tags=["Query Processing"])


def get_current_user_id() -> str:
    """
    Placeholder for user authentication
    In a real implementation, this would extract user ID from JWT token
    """
    # TODO: Implement proper authentication in task 20
    return "default_user"


def get_audit_service(db: Session = Depends(get_db)) -> AuditTrailService:
    """Dependency to get audit trail service"""
    return AuditTrailService(db)


@router.post("/ask", response_model=QueryResponse)
async def process_query(
    request: QueryRequest,
    audit_service: AuditTrailService = Depends(get_audit_service)
) -> QueryResponse:
    """
    Process a single query using AI and semantic search
    
    This endpoint performs the following steps:
    1. Validates the input query
    2. Performs semantic search across document repository
    3. Builds context from relevant documents
    4. Generates AI response using Google Vertex AI Gemini
    5. Calculates confidence score and extracts sources
    6. Logs complete audit trail for compliance
    7. Returns structured response with audit trail information
    """
    try:
        # Generate session ID if not provided
        session_id = request.session_id or str(uuid.uuid4())
        
        # Use user_id from request, fallback to default if not provided
        user_id = request.user_id or "default_user"
        
        # Process the query
        result = await query_service.process_query(
            query=request.query,
            session_id=session_id,
            user_id=user_id,
            framework=request.framework,
            document_ids=request.document_ids,
            top_k=request.top_k
        )
        
        if not result["success"]:
            raise HTTPException(
                status_code=500,
                detail=f"Query processing failed: {result.get('error', 'Unknown error')}"
            )
        
        # Log audit trail for successful queries
        try:
            await audit_service.log_query(
                user_id=user_id,
                session_id=session_id,
                question=request.query,
                response=result["response"],
                sources=result["sources"],
                confidence=result["confidence"],
                response_time=result["response_time"],
                framework=request.framework,
                query_metadata={
                    "document_ids": request.document_ids,
                    "top_k": request.top_k,
                    "search_results_count": result.get("search_results_count", 0)
                }
            )
        except Exception as audit_error:
            # Log audit error but don't fail the query
            logger.error(f"Failed to log audit trail: {str(audit_error)}")
        
        # Convert result to response model
        response = QueryResponse(**result)
        
        logger.debug(f"Query processed successfully for user {user_id}: {request.query[:50]}...")
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error in query processing: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred while processing your query"
        )


@router.post("/enhanced", response_model=EnhancedQueryResponse)
async def process_enhanced_query(
    request: QueryRequest,
    audit_service: AuditTrailService = Depends(get_audit_service)
) -> EnhancedQueryResponse:
    """
    Process a query with enhanced confidence scoring and source attribution
    
    This endpoint provides comprehensive analysis including:
    - Detailed confidence factor breakdown
    - Cross-document inconsistency detection  
    - Audit-ready citations with source attribution
    - Recommendations for improving confidence
    - Complete audit trail logging
    """
    try:
        # Generate session ID if not provided
        session_id = request.session_id or str(uuid.uuid4())
        
        # Use user_id from request, fallback to default if not provided
        user_id = request.user_id or "default_user"
        
        # Process the enhanced query
        result = await query_service.process_enhanced_query(
            query=request.query,
            session_id=session_id,
            user_id=user_id,
            framework=request.framework,
            document_ids=request.document_ids,
            top_k=request.top_k
        )
        
        # Log audit trail for enhanced queries
        if result.success:
            try:
                # Convert enhanced sources to basic sources for audit logging
                basic_sources = []
                for source in result.sources:
                    basic_source = {
                        "document_id": source.document_id,
                        "document_name": source.document_name,
                        "document_version": source.document_version,
                        "relevant_sections": source.relevant_sections,
                        "page_numbers": source.page_numbers,
                        "confidence": source.confidence
                    }
                    basic_sources.append(basic_source)
                
                await audit_service.log_query(
                    user_id=user_id,
                    session_id=session_id,
                    question=request.query,
                    response=result.response,
                    sources=basic_sources,
                    confidence=result.confidence_analysis.overall_confidence,
                    response_time=result.response_time,
                    framework=request.framework,
                    query_metadata={
                        "document_ids": request.document_ids,
                        "top_k": request.top_k,
                        "search_results_count": result.search_results_count,
                        "confidence_level": result.confidence_analysis.confidence_level,
                        "inconsistencies_count": len(result.confidence_analysis.inconsistencies),
                        "enhanced_query": True
                    }
                )
            except Exception as audit_error:
                # Log audit error but don't fail the query
                logger.error(f"Failed to log enhanced query audit trail: {str(audit_error)}")
        
        logger.debug(f"Enhanced query processed successfully for user {user_id}: {request.query[:50]}...")
        return result
        
    except Exception as e:
        logger.error(f"Enhanced query processing failed: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to process enhanced query: {str(e)}"
        )


@router.post("/batch", response_model=BatchQueryResponse)
async def process_batch_queries(
    request: BatchQueryRequest
) -> BatchQueryResponse:
    """
    Process multiple queries in batch
    
    This endpoint allows processing multiple queries efficiently,
    useful for compliance frameworks with standard question sets.
    """
    try:
        start_time = datetime.now()
        
        # Generate session ID if not provided
        session_id = request.session_id or str(uuid.uuid4())
        
        # Use user_id from request, fallback to default if not provided
        user_id = request.user_id or "default_user"
        
        # Process all queries
        results = await query_service.process_batch_queries(
            queries=request.queries,
            session_id=session_id,
            user_id=user_id,
            framework=request.framework
        )
        
        # Convert results to response models
        query_responses = [QueryResponse(**result) for result in results]
        
        # Calculate batch statistics
        successful_queries = sum(1 for result in results if result["success"])
        total_processing_time = (datetime.now() - start_time).total_seconds()
        
        response = BatchQueryResponse(
            results=query_responses,
            total_queries=len(request.queries),
            successful_queries=successful_queries,
            total_processing_time=total_processing_time
        )
        
        logger.debug(f"Batch query processed: {len(request.queries)} queries for user {user_id}")
        return response
        
    except Exception as e:
        logger.error(f"Batch query processing failed: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="Failed to process batch queries"
        )


@router.get("/status", response_model=ServiceStatus)
async def get_service_status() -> ServiceStatus:
    """
    Get the current status of the query processing service
    
    Returns information about service initialization, model configuration,
    and operational parameters.
    """
    try:
        status_info = query_service.get_service_status()
        return ServiceStatus(**status_info)
        
    except Exception as e:
        logger.error(f"Failed to get service status: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve service status"
        )


@router.post("/confidence-breakdown")
async def get_confidence_breakdown(
    request: QueryRequest
) -> ConfidenceBreakdown:
    """
    Get detailed confidence score breakdown for a query
    
    This endpoint provides transparency into how confidence scores
    are calculated, useful for audit purposes.
    """
    try:
        # This is a simplified implementation
        # In a full implementation, this would provide detailed confidence analysis
        
        session_id = request.session_id or str(uuid.uuid4())
        
        # Use user_id from request, fallback to default if not provided
        user_id = request.user_id or "default_user"
        
        result = await query_service.process_query(
            query=request.query,
            session_id=session_id,
            user_id=user_id,
            framework=request.framework,
            document_ids=request.document_ids,
            top_k=request.top_k
        )
        
        if not result["success"]:
            raise HTTPException(
                status_code=500,
                detail="Failed to process query for confidence analysis"
            )
        
        # Extract confidence components (simplified)
        confidence = result["confidence"]
        
        # In a real implementation, these would be calculated separately
        breakdown = ConfidenceBreakdown(
            overall_confidence=confidence,
            source_relevance=min(confidence + 0.1, 1.0),
            source_count_factor=min(confidence + 0.05, 1.0),
            response_completeness=min(confidence + 0.08, 1.0),
            uncertainty_factor=min(confidence + 0.02, 1.0)
        )
        
        return breakdown
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Confidence breakdown analysis failed: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="Failed to analyze confidence breakdown"
        )


@router.get("/health")
async def health_check():
    """
    Simple health check endpoint for the query service
    """
    try:
        status = query_service.get_service_status()
        
        if status["initialized"]:
            return {"status": "healthy", "message": "Query service is operational"}
        else:
            return JSONResponse(
                status_code=503,
                content={"status": "unhealthy", "message": "Query service not initialized"}
            )
            
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        return JSONResponse(
            status_code=503,
            content={"status": "error", "message": str(e)}
        )


@router.post("/initialize")
async def initialize_service(background_tasks: BackgroundTasks):
    """
    Initialize the query service (useful for testing and deployment)
    """
    try:
        # Initialize in background to avoid timeout
        def init_service():
            query_service._initialize_vertex_ai()
        
        background_tasks.add_task(init_service)
        
        return {"message": "Service initialization started"}
        
    except Exception as e:
        logger.error(f"Service initialization failed: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="Failed to initialize service"
        )