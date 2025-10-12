"""
FastAPI router for confidence scoring and source attribution endpoints
"""
from fastapi import APIRouter, HTTPException, Depends, status
from typing import List, Optional
import logging

from app.services.confidence_service import confidence_service
from app.services.query_service import query_service
from app.services.vector_service import vector_service
from app.schemas.confidence import (
    SourceAttributionRequest,
    InconsistencyDetectionRequest,
    InconsistencyDetectionResponse,
    ConfidenceAnalysisResult,
    EnhancedQueryResponse,
    AuditCitationSchema,
    InconsistencySchema
)
from app.schemas.query import QueryRequest

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/confidence", tags=["confidence"])


@router.post("/enhanced-query", response_model=EnhancedQueryResponse)
async def process_enhanced_query(request: QueryRequest):
    """
    Process a query with enhanced confidence scoring and source attribution
    
    This endpoint provides comprehensive confidence analysis including:
    - Detailed confidence factor breakdown
    - Cross-document inconsistency detection
    - Audit-ready citations with source attribution
    - Recommendations for improving confidence
    """
    try:
        result = await query_service.process_enhanced_query(
            query=request.query,
            session_id=request.session_id or "default",
            user_id="system",  # TODO: Get from authentication
            framework=request.framework,
            document_ids=request.document_ids,
            top_k=request.top_k
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Enhanced query processing failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process enhanced query: {str(e)}"
        )


@router.post("/analyze-sources", response_model=List[AuditCitationSchema])
async def analyze_source_attribution(request: SourceAttributionRequest):
    """
    Generate detailed source attribution and audit citations for given documents
    
    This endpoint analyzes the specified documents and generates:
    - Audit-ready citations with proper formatting
    - Source confidence scores
    - Document metadata and references
    """
    try:
        # Get search results for the specified documents
        search_results = vector_service.semantic_search(
            query_text=request.query,
            top_k=len(request.document_ids),
            document_ids=request.document_ids,
            similarity_threshold=0.0  # Include all specified documents
        )
        
        if not search_results:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No documents found for the specified IDs"
            )
        
        # Calculate confidence scores for each source
        source_confidences = []
        for result in search_results:
            _, confidence_factors = confidence_service.calculate_confidence_score(
                [result], request.response_text, request.query, request.framework
            )
            source_confidences.append(confidence_factors.calculate_overall())
        
        # Generate audit citations
        citations = confidence_service.generate_audit_citations(search_results, source_confidences)
        
        # Convert to schema format
        citation_schemas = [
            AuditCitationSchema(
                citation_id=citation.citation_id,
                document_name=citation.document_name,
                document_version=citation.document_version,
                page_numbers=citation.page_numbers,
                section_references=citation.section_references,
                confidence=citation.confidence,
                last_modified=citation.last_modified,
                checksum=citation.checksum,
                formatted_citation=citation.formatted_citation
            ) for citation in citations
        ]
        
        return citation_schemas
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Source attribution analysis failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to analyze source attribution: {str(e)}"
        )


@router.post("/detect-inconsistencies", response_model=InconsistencyDetectionResponse)
async def detect_document_inconsistencies(request: InconsistencyDetectionRequest):
    """
    Detect inconsistencies across multiple documents
    
    This endpoint analyzes the specified documents for:
    - Contradictory statements
    - Version conflicts
    - Outdated information
    - Incomplete information
    - Missing references
    """
    try:
        # Get search results for all specified documents
        search_results = []
        
        for doc_id in request.document_ids:
            # Get multiple chunks from each document for comprehensive analysis
            doc_results = vector_service.semantic_search(
                query_text=request.query or "document content analysis",
                top_k=5,  # Get multiple chunks per document
                document_ids=[doc_id],
                similarity_threshold=0.0  # Include all content
            )
            search_results.extend(doc_results)
        
        if not search_results:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No content found for the specified document IDs"
            )
        
        # Detect inconsistencies
        inconsistencies = confidence_service.detect_inconsistencies(
            search_results, 
            request.query or ""
        )
        
        # Convert to schema format
        inconsistency_schemas = [
            InconsistencySchema(
                type=inc.type,
                description=inc.description,
                affected_documents=inc.affected_documents,
                severity=inc.severity,
                details=inc.details
            ) for inc in inconsistencies
        ]
        
        # Generate analysis summary
        total_docs = len(set(request.document_ids))
        high_severity_count = len([inc for inc in inconsistencies if inc.severity == "high"])
        medium_severity_count = len([inc for inc in inconsistencies if inc.severity == "medium"])
        low_severity_count = len([inc for inc in inconsistencies if inc.severity == "low"])
        
        if inconsistencies:
            summary = f"Found {len(inconsistencies)} inconsistencies across {total_docs} documents: "
            summary += f"{high_severity_count} high, {medium_severity_count} medium, {low_severity_count} low severity"
        else:
            summary = f"No inconsistencies detected across {total_docs} documents"
        
        # Generate recommendations
        recommendations = []
        if high_severity_count > 0:
            recommendations.append("Immediately review and resolve high-severity inconsistencies")
        if medium_severity_count > 0:
            recommendations.append("Schedule review of medium-severity inconsistencies")
        if any(inc.type.value == "conflicting_versions" for inc in inconsistencies):
            recommendations.append("Ensure all references use the latest document versions")
        if any(inc.type.value == "outdated" for inc in inconsistencies):
            recommendations.append("Update outdated documents to current standards")
        if any(inc.type.value == "contradictory" for inc in inconsistencies):
            recommendations.append("Reconcile contradictory statements between documents")
        
        if not recommendations:
            recommendations.append("Document set appears consistent - continue regular review cycle")
        
        return InconsistencyDetectionResponse(
            inconsistencies=inconsistency_schemas,
            total_documents_analyzed=total_docs,
            analysis_summary=summary,
            recommendations=recommendations
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Inconsistency detection failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to detect inconsistencies: {str(e)}"
        )


@router.get("/confidence-factors/{query_id}")
async def get_confidence_factors(query_id: str):
    """
    Get detailed confidence factor breakdown for a specific query
    
    This endpoint retrieves the detailed confidence analysis for a previously
    processed query, including all factor scores and explanations.
    """
    # TODO: Implement query result storage and retrieval
    # For now, return a placeholder response
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Query result storage not yet implemented"
    )


@router.get("/citation/{citation_id}")
async def get_citation_details(citation_id: str):
    """
    Get detailed information about a specific citation
    
    This endpoint retrieves complete citation information including
    document metadata, verification checksums, and audit trail data.
    """
    # TODO: Implement citation storage and retrieval
    # For now, return a placeholder response
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Citation storage not yet implemented"
    )


@router.post("/validate-citations")
async def validate_citations(citation_ids: List[str]):
    """
    Validate the integrity and accuracy of multiple citations
    
    This endpoint verifies that citations are still valid by checking:
    - Document checksums
    - Version consistency
    - Reference accuracy
    """
    # TODO: Implement citation validation
    # For now, return a placeholder response
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Citation validation not yet implemented"
    )


@router.get("/service-status")
async def get_confidence_service_status():
    """
    Get the current status of the confidence scoring service
    
    Returns information about service health, configuration, and capabilities.
    """
    try:
        return {
            "service": "confidence_scoring",
            "status": "operational",
            "features": {
                "confidence_scoring": True,
                "source_attribution": True,
                "inconsistency_detection": True,
                "audit_citations": True,
                "cross_document_analysis": True
            },
            "configuration": {
                "uncertainty_phrases_count": len(confidence_service.uncertainty_phrases),
                "authority_keywords_count": len(confidence_service.authority_keywords),
                "contradiction_patterns_count": len(confidence_service.contradiction_patterns)
            }
        }
    except Exception as e:
        logger.error(f"Failed to get service status: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get service status: {str(e)}"
        )