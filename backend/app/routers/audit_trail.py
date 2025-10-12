"""
Audit Trail Router

Provides REST API endpoints for audit trail management, evidence chain tracking,
and audit report generation.
"""

from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
import io

from app.db.database import get_db
from app.services.audit_trail_service import AuditTrailService
from app.schemas.audit_log import (
    AuditLog, 
    AuditLogCreate, 
    EvidenceChain, 
    DocumentAccess,
    DocumentAccessCreate,
    AccessAction,
    DocumentSource
)


router = APIRouter(prefix="/audit", tags=["audit-trail"])


def get_audit_service(db: Session = Depends(get_db)) -> AuditTrailService:
    """Dependency to get audit trail service"""
    return AuditTrailService(db)


@router.post("/logs", response_model=AuditLog)
async def create_audit_log(
    audit_data: AuditLogCreate,
    audit_service: AuditTrailService = Depends(get_audit_service)
):
    """
    Create a new audit log entry with complete evidence chain.
    This endpoint is typically called internally by the query service.
    """
    try:
        audit_log = await audit_service.log_query(
            user_id=audit_data.user_id,
            session_id=audit_data.session_id,
            question=audit_data.query,
            response=audit_data.response,
            sources=audit_data.sources,
            confidence=audit_data.overall_confidence,
            response_time=audit_data.response_time,
            framework=audit_data.framework,
            query_metadata=audit_data.query_metadata
        )
        return audit_log
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create audit log: {str(e)}")


@router.get("/logs", response_model=Dict[str, Any])
async def get_audit_logs(
    start_date: Optional[datetime] = Query(None, description="Start date for filtering"),
    end_date: Optional[datetime] = Query(None, description="End date for filtering"),
    user_id: Optional[str] = Query(None, description="Filter by user ID"),
    session_id: Optional[str] = Query(None, description="Filter by session ID"),
    framework: Optional[str] = Query(None, description="Filter by compliance framework"),
    limit: int = Query(100, ge=1, le=1000, description="Number of records to return"),
    offset: int = Query(0, ge=0, description="Number of records to skip"),
    audit_service: AuditTrailService = Depends(get_audit_service)
):
    """
    Retrieve audit logs with filtering and pagination.
    Returns paginated list of audit logs with metadata.
    """
    try:
        audit_logs, total_count = await audit_service.get_audit_logs(
            start_date=start_date,
            end_date=end_date,
            user_id=user_id,
            session_id=session_id,
            framework=framework,
            limit=limit,
            offset=offset
        )
        
        # Convert SQLAlchemy models to Pydantic models
        audit_log_schemas = []
        for log in audit_logs:
            # Convert document sources
            source_schemas = []
            for source in log.sources:
                source_schema = DocumentSource(
                    document_id=source.document_id,
                    document_name=source.document_name,
                    document_version=int(source.document_version),
                    relevant_sections=source.relevant_sections,
                    page_numbers=source.page_numbers,
                    confidence=source.confidence
                )
                source_schemas.append(source_schema)
            
            # Convert audit log
            audit_log_schema = AuditLog(
                id=log.id,
                timestamp=log.timestamp,
                user_id=log.user_id,
                session_id=log.session_id,
                query=log.query,
                response=log.response,
                overall_confidence=log.overall_confidence,
                framework=log.framework,
                response_time=log.response_time,
                sources=source_schemas,
                query_metadata=log.query_metadata or {}
            )
            audit_log_schemas.append(audit_log_schema)
        
        return {
            "audit_logs": audit_log_schemas,
            "total_count": total_count,
            "limit": limit,
            "offset": offset,
            "has_more": offset + limit < total_count
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve audit logs: {str(e)}")


@router.get("/evidence-chain/{query_id}", response_model=EvidenceChain)
async def get_evidence_chain(
    query_id: str,
    audit_service: AuditTrailService = Depends(get_audit_service)
):
    """
    Generate complete evidence chain for a specific query.
    Shows the full path from question to document to specific sections.
    """
    try:
        evidence_chain = await audit_service.generate_evidence_chain(query_id)
        if not evidence_chain:
            raise HTTPException(status_code=404, detail="Query not found")
        return evidence_chain
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate evidence chain: {str(e)}")


@router.post("/document-access", response_model=DocumentAccess)
async def track_document_access(
    access_data: DocumentAccessCreate,
    audit_service: AuditTrailService = Depends(get_audit_service)
):
    """
    Track document access for audit purposes.
    Records all document interactions for compliance tracking.
    """
    try:
        access_record = await audit_service.track_document_access(
            document_id=access_data.document_id,
            user_id=access_data.user_id,
            action=access_data.action,
            ip_address=access_data.ip_address,
            user_agent=access_data.user_agent
        )
        return access_record
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to track document access: {str(e)}")


@router.get("/integrity/{query_id}")
async def verify_audit_integrity(
    query_id: str,
    audit_service: AuditTrailService = Depends(get_audit_service)
):
    """
    Verify the integrity of a specific audit log entry.
    Checks for potential tampering using cryptographic hashes.
    """
    try:
        integrity_result = await audit_service.verify_audit_integrity(query_id)
        return integrity_result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to verify integrity: {str(e)}")


@router.get("/report/export")
async def export_audit_report(
    format_type: str = Query("pdf", regex="^(pdf|csv)$", description="Export format: pdf or csv"),
    start_date: Optional[datetime] = Query(None, description="Start date for report"),
    end_date: Optional[datetime] = Query(None, description="End date for report"),
    user_id: Optional[str] = Query(None, description="Filter by user ID"),
    framework: Optional[str] = Query(None, description="Filter by compliance framework"),
    audit_service: AuditTrailService = Depends(get_audit_service)
):
    """
    Generate and export comprehensive audit report.
    Supports PDF and CSV formats with filtering options.
    """
    try:
        report_data = await audit_service.export_audit_report(
            start_date=start_date,
            end_date=end_date,
            user_id=user_id,
            framework=framework,
            format_type=format_type
        )
        
        # Set appropriate content type and filename
        if format_type.lower() == "pdf":
            media_type = "application/pdf"
            filename = f"audit_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        else:
            media_type = "text/csv"
            filename = f"audit_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        
        return StreamingResponse(
            io.BytesIO(report_data),
            media_type=media_type,
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to export audit report: {str(e)}")


@router.get("/stats")
async def get_audit_statistics(
    start_date: Optional[datetime] = Query(None, description="Start date for statistics"),
    end_date: Optional[datetime] = Query(None, description="End date for statistics"),
    audit_service: AuditTrailService = Depends(get_audit_service)
):
    """
    Get audit trail statistics and metrics.
    Provides insights into system usage and compliance metrics.
    """
    try:
        # Get audit logs for the period
        audit_logs, total_count = await audit_service.get_audit_logs(
            start_date=start_date,
            end_date=end_date,
            limit=10000  # Get more records for statistics
        )
        
        if not audit_logs:
            return {
                "total_queries": 0,
                "unique_users": 0,
                "unique_sessions": 0,
                "frameworks_used": [],
                "average_confidence": 0.0,
                "average_response_time": 0.0,
                "period_start": start_date,
                "period_end": end_date
            }
        
        # Calculate statistics
        unique_users = len(set(log.user_id for log in audit_logs))
        unique_sessions = len(set(log.session_id for log in audit_logs))
        frameworks_used = list(set(log.framework for log in audit_logs if log.framework))
        
        total_confidence = sum(log.overall_confidence for log in audit_logs)
        average_confidence = total_confidence / len(audit_logs) if audit_logs else 0.0
        
        total_response_time = sum(log.response_time for log in audit_logs)
        average_response_time = total_response_time / len(audit_logs) if audit_logs else 0.0
        
        return {
            "total_queries": total_count,
            "unique_users": unique_users,
            "unique_sessions": unique_sessions,
            "frameworks_used": frameworks_used,
            "average_confidence": round(average_confidence, 3),
            "average_response_time": round(average_response_time, 3),
            "period_start": start_date,
            "period_end": end_date
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get audit statistics: {str(e)}")


@router.delete("/logs/{log_id}")
async def delete_audit_log(
    log_id: str,
    audit_service: AuditTrailService = Depends(get_audit_service)
):
    """
    Delete an audit log entry (admin only).
    Note: This should be restricted to admin users in production.
    """
    try:
        # In a real implementation, you would check admin permissions here
        db = audit_service.db
        audit_log = db.query(AuditLog).filter(AuditLog.id == log_id).first()
        
        if not audit_log:
            raise HTTPException(status_code=404, detail="Audit log not found")
        
        db.delete(audit_log)
        db.commit()
        
        return {"message": "Audit log deleted successfully", "log_id": log_id}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete audit log: {str(e)}")