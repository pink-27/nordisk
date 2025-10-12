from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
import logging

from app.db.database import get_db
from app.schemas.validation import (
    CrossDocumentValidationRequest, CrossDocumentValidationResponse,
    ValidationSummary, DocumentInconsistency, DocumentDependency,
    InconsistencyResolutionRequest, DependencyVerificationRequest,
    ValidationMetrics
)
from app.services.cross_document_validation_service import cross_document_validation_service
from app.models.validation import DocumentInconsistency as DocumentInconsistencyModel
from app.models.validation import DocumentDependency as DocumentDependencyModel
from app.models.validation import ValidationReport

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/validation", tags=["Cross-Document Validation"])


@router.post("/validate", response_model=CrossDocumentValidationResponse)
async def validate_documents(
    request: CrossDocumentValidationRequest,
    db: Session = Depends(get_db)
):
    """
    Perform cross-document validation for a user's documents
    
    This endpoint analyzes documents for:
    - Policy conflicts and contradictions
    - Document dependencies and broken references  
    - Outdated documents based on timestamps
    - Version mismatches and inconsistencies
    """
    try:
        result = await cross_document_validation_service.validate_documents(
            db=db,
            user_id=request.user_id,
            document_ids=request.document_ids
        )
        return result
        
    except Exception as e:
        logger.error(f"Document validation failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Validation failed: {str(e)}")


@router.get("/inconsistencies/{user_id}", response_model=List[DocumentInconsistency])
async def get_user_inconsistencies(
    user_id: str,
    include_resolved: bool = Query(False, description="Include resolved inconsistencies"),
    severity: Optional[str] = Query(None, description="Filter by severity (low, medium, high, critical)"),
    inconsistency_type: Optional[str] = Query(None, description="Filter by inconsistency type"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of results"),
    offset: int = Query(0, ge=0, description="Number of results to skip"),
    db: Session = Depends(get_db)
):
    """Get inconsistencies found for a user's documents"""
    try:
        query = db.query(DocumentInconsistencyModel).filter(
            DocumentInconsistencyModel.user_id == user_id
        )
        
        if not include_resolved:
            query = query.filter(DocumentInconsistencyModel.is_resolved == False)
        
        if severity:
            query = query.filter(DocumentInconsistencyModel.severity == severity)
        
        if inconsistency_type:
            query = query.filter(DocumentInconsistencyModel.inconsistency_type == inconsistency_type)
        
        inconsistencies = query.order_by(
            DocumentInconsistencyModel.severity.desc(),
            DocumentInconsistencyModel.detected_at.desc()
        ).offset(offset).limit(limit).all()
        
        return inconsistencies
        
    except Exception as e:
        logger.error(f"Failed to get inconsistencies: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve inconsistencies: {str(e)}")


@router.get("/dependencies/{user_id}", response_model=List[DocumentDependency])
async def get_user_dependencies(
    user_id: str,
    broken_only: bool = Query(False, description="Show only broken dependencies"),
    unverified_only: bool = Query(False, description="Show only unverified dependencies"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of results"),
    offset: int = Query(0, ge=0, description="Number of results to skip"),
    db: Session = Depends(get_db)
):
    """Get document dependencies found for a user's documents"""
    try:
        query = db.query(DocumentDependencyModel).filter(
            DocumentDependencyModel.user_id == user_id
        )
        
        if broken_only:
            query = query.filter(DocumentDependencyModel.is_broken == True)
        
        if unverified_only:
            query = query.filter(DocumentDependencyModel.is_verified == False)
        
        dependencies = query.order_by(
            DocumentDependencyModel.is_broken.desc(),
            DocumentDependencyModel.detected_at.desc()
        ).offset(offset).limit(limit).all()
        
        return dependencies
        
    except Exception as e:
        logger.error(f"Failed to get dependencies: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve dependencies: {str(e)}")


@router.post("/inconsistencies/{inconsistency_id}/resolve")
async def resolve_inconsistency(
    inconsistency_id: str,
    request: InconsistencyResolutionRequest,
    db: Session = Depends(get_db)
):
    """Mark an inconsistency as resolved with resolution notes"""
    try:
        success = await cross_document_validation_service.resolve_inconsistency(
            db=db,
            inconsistency_id=inconsistency_id,
            resolution_notes=request.resolution_notes,
            resolved_by=request.resolved_by
        )
        
        if not success:
            raise HTTPException(status_code=404, detail="Inconsistency not found")
        
        return {"message": "Inconsistency resolved successfully", "inconsistency_id": inconsistency_id}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to resolve inconsistency: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to resolve inconsistency: {str(e)}")


@router.post("/dependencies/{dependency_id}/verify")
async def verify_dependency(
    dependency_id: str,
    request: DependencyVerificationRequest,
    db: Session = Depends(get_db)
):
    """Verify a document dependency and optionally link to actual document"""
    try:
        success = await cross_document_validation_service.verify_dependency(
            db=db,
            dependency_id=dependency_id,
            referenced_document_id=request.referenced_document_id
        )
        
        if not success:
            raise HTTPException(status_code=404, detail="Dependency not found")
        
        return {"message": "Dependency verified successfully", "dependency_id": dependency_id}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to verify dependency: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to verify dependency: {str(e)}")


@router.get("/summary/{user_id}", response_model=ValidationSummary)
async def get_validation_summary(
    user_id: str,
    db: Session = Depends(get_db)
):
    """Get a summary of validation results for a user"""
    try:
        # Get latest validation report
        latest_report = db.query(ValidationReport).filter(
            ValidationReport.user_id == user_id
        ).order_by(ValidationReport.created_at.desc()).first()
        
        if not latest_report:
            # Return empty summary if no validation has been run
            return ValidationSummary(
                total_documents=0,
                total_inconsistencies=0,
                total_dependencies=0,
                broken_dependencies=0,
                severity_breakdown={},
                inconsistency_types={},
                most_problematic_documents=[],
                recommendations=["Run validation to see results"]
            )
        
        # Get current inconsistencies and dependencies
        inconsistencies = db.query(DocumentInconsistencyModel).filter(
            DocumentInconsistencyModel.user_id == user_id,
            DocumentInconsistencyModel.is_resolved == False
        ).all()
        
        dependencies = db.query(DocumentDependencyModel).filter(
            DocumentDependencyModel.user_id == user_id
        ).all()
        
        # Create summary from current data
        from collections import Counter, defaultdict
        
        severity_breakdown = Counter([inc.severity.value for inc in inconsistencies])
        inconsistency_types = Counter([inc.inconsistency_type.value for inc in inconsistencies])
        broken_dependencies = len([dep for dep in dependencies if dep.is_broken])
        
        # Find most problematic documents
        doc_issue_counts = defaultdict(int)
        for inc in inconsistencies:
            doc_issue_counts[inc.source_document_id] += 1
            if inc.target_document_id:
                doc_issue_counts[inc.target_document_id] += 1
        
        most_problematic = []
        for doc_id, issue_count in doc_issue_counts.items():
            if issue_count > 0:
                # Get document info
                from app.models.document import Document
                doc = db.query(Document).filter(Document.id == doc_id).first()
                if doc:
                    most_problematic.append({
                        "document_id": doc_id,
                        "document_name": doc.normalized_name,
                        "issue_count": issue_count
                    })
        
        most_problematic.sort(key=lambda x: x["issue_count"], reverse=True)
        
        # Generate recommendations
        recommendations = []
        critical_count = severity_breakdown.get("critical", 0)
        high_count = severity_breakdown.get("high", 0)
        
        if critical_count > 0:
            recommendations.append(f"Address {critical_count} critical inconsistencies immediately")
        if high_count > 0:
            recommendations.append(f"Review and resolve {high_count} high-priority inconsistencies")
        if broken_dependencies > 0:
            recommendations.append(f"Fix {broken_dependencies} broken document references")
        
        if not recommendations:
            recommendations.append("No critical issues found. Continue regular validation monitoring.")
        
        return ValidationSummary(
            total_documents=latest_report.total_documents_analyzed,
            total_inconsistencies=len(inconsistencies),
            total_dependencies=len(dependencies),
            broken_dependencies=broken_dependencies,
            severity_breakdown=dict(severity_breakdown),
            inconsistency_types=dict(inconsistency_types),
            most_problematic_documents=most_problematic[:5],
            recommendations=recommendations
        )
        
    except Exception as e:
        logger.error(f"Failed to get validation summary: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve validation summary: {str(e)}")


@router.get("/metrics/{user_id}", response_model=ValidationMetrics)
async def get_validation_metrics(
    user_id: str,
    db: Session = Depends(get_db)
):
    """Get validation metrics and statistics for a user"""
    try:
        # Get all validation reports for the user
        reports = db.query(ValidationReport).filter(
            ValidationReport.user_id == user_id
        ).all()
        
        if not reports:
            return ValidationMetrics(
                total_validations_run=0,
                average_processing_time=0.0,
                most_common_inconsistency_types={},
                resolution_rate=0.0,
                documents_with_issues=0,
                clean_documents=0
            )
        
        # Calculate metrics
        total_validations = len(reports)
        avg_processing_time = sum(r.processing_time_seconds for r in reports) / total_validations
        
        # Get all inconsistencies for type analysis
        all_inconsistencies = db.query(DocumentInconsistencyModel).filter(
            DocumentInconsistencyModel.user_id == user_id
        ).all()
        
        resolved_inconsistencies = [inc for inc in all_inconsistencies if inc.is_resolved]
        resolution_rate = len(resolved_inconsistencies) / len(all_inconsistencies) if all_inconsistencies else 0.0
        
        # Most common inconsistency types
        from collections import Counter
        inconsistency_types = Counter([inc.inconsistency_type.value for inc in all_inconsistencies])
        
        # Documents with/without issues
        docs_with_issues = set()
        for inc in all_inconsistencies:
            docs_with_issues.add(inc.source_document_id)
            if inc.target_document_id:
                docs_with_issues.add(inc.target_document_id)
        
        # Get total document count for user
        from app.models.document import Document
        total_docs = db.query(Document).filter(
            Document.user_id == user_id,
            Document.is_latest_version == True
        ).count()
        
        clean_documents = max(0, total_docs - len(docs_with_issues))
        
        return ValidationMetrics(
            total_validations_run=total_validations,
            average_processing_time=avg_processing_time,
            most_common_inconsistency_types=dict(inconsistency_types.most_common(5)),
            resolution_rate=resolution_rate,
            documents_with_issues=len(docs_with_issues),
            clean_documents=clean_documents
        )
        
    except Exception as e:
        logger.error(f"Failed to get validation metrics: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve validation metrics: {str(e)}")


@router.delete("/inconsistencies/{user_id}/resolved")
async def cleanup_resolved_inconsistencies(
    user_id: str,
    older_than_days: int = Query(30, ge=1, description="Delete resolved inconsistencies older than this many days"),
    db: Session = Depends(get_db)
):
    """Clean up resolved inconsistencies older than specified days"""
    try:
        from datetime import datetime, timedelta
        
        cutoff_date = datetime.utcnow() - timedelta(days=older_than_days)
        
        deleted_count = db.query(DocumentInconsistencyModel).filter(
            DocumentInconsistencyModel.user_id == user_id,
            DocumentInconsistencyModel.is_resolved == True,
            DocumentInconsistencyModel.resolved_at < cutoff_date
        ).delete(synchronize_session=False)
        
        db.commit()
        
        return {
            "message": f"Cleaned up {deleted_count} resolved inconsistencies",
            "deleted_count": deleted_count,
            "cutoff_date": cutoff_date.isoformat()
        }
        
    except Exception as e:
        logger.error(f"Failed to cleanup resolved inconsistencies: {str(e)}")
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Cleanup failed: {str(e)}")


@router.get("/reports/{user_id}")
async def get_validation_reports(
    user_id: str,
    limit: int = Query(10, ge=1, le=100, description="Maximum number of reports"),
    offset: int = Query(0, ge=0, description="Number of reports to skip"),
    db: Session = Depends(get_db)
):
    """Get validation reports for a user"""
    try:
        reports = db.query(ValidationReport).filter(
            ValidationReport.user_id == user_id
        ).order_by(ValidationReport.created_at.desc()).offset(offset).limit(limit).all()
        
        return reports
        
    except Exception as e:
        logger.error(f"Failed to get validation reports: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve validation reports: {str(e)}")