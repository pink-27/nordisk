"""
Gap Analysis API Router

Provides endpoints for:
- Compliance readiness analysis
- Missing document detection
- Policy conflict detection
- Compliance scoring
- Readiness report generation
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Dict, Any, Optional
from datetime import datetime
import logging

from app.db.database import get_db
from app.services.gap_analysis_service import GapAnalysisService
from app.services.document_service import document_service
from app.schemas.compliance import ReadinessAnalysis, RemediationSuggestion, ComplianceScore
from app.models.document import Document

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/gap-analysis", tags=["gap-analysis"])


@router.post("/analyze-readiness/{framework_name}", response_model=ReadinessAnalysis)
async def analyze_compliance_readiness(
    framework_name: str,
    user_id: str = Query(..., description="User ID for document access"),
    db: Session = Depends(get_db)
):
    """
    Perform comprehensive compliance readiness analysis for a specific framework
    
    Requirements: 11.1, 11.2, 11.3, 11.4, 11.5
    """
    try:
        gap_service = GapAnalysisService()
        
        # Get user's documents
        documents = await document_service.get_user_documents(db, user_id, latest_only=True)
        
        if not documents:
            raise HTTPException(
                status_code=400, 
                detail="No documents found for analysis. Please upload documents first."
            )
        
        # Perform readiness analysis
        analysis = await gap_service.analyze_compliance_readiness(
            db, documents, framework_name, user_id
        )
        
        logger.info(f"Compliance readiness analysis completed for user {user_id}, framework {framework_name}")
        return analysis
        
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error in compliance readiness analysis: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error during analysis")


@router.get("/missing-documents/{framework_name}")
async def get_missing_documents(
    framework_name: str,
    user_id: str = Query(..., description="User ID for document access"),
    db: Session = Depends(get_db)
) -> Dict[str, List[str]]:
    """
    Identify missing documents based on framework requirements
    
    Requirements: 11.2
    """
    try:
        gap_service = GapAnalysisService()
        
        # Get framework and user documents
        framework = await gap_service.compliance_service.get_framework_by_name(db, framework_name)
        if not framework:
            raise HTTPException(status_code=404, detail=f"Framework '{framework_name}' not found")
        
        documents = await document_service.get_user_documents(db, user_id, latest_only=True)
        
        # Identify missing documents
        missing_documents = await gap_service.identify_missing_documents(db, documents, framework)
        
        return {
            "framework_name": framework_name,
            "required_documents": framework.required_documents,
            "missing_documents": missing_documents,
            "missing_count": len(missing_documents),
            "compliance_percentage": ((len(framework.required_documents) - len(missing_documents)) / 
                                    len(framework.required_documents) * 100) if framework.required_documents else 100
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error identifying missing documents: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/detect-conflicts")
async def detect_policy_conflicts(
    user_id: str = Query(..., description="User ID for document access"),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Detect policy conflicts across multiple documents
    
    Requirements: 8.1, 8.2, 8.3, 8.4, 8.5
    """
    try:
        gap_service = GapAnalysisService()
        
        # Get user's documents
        documents = await document_service.get_user_documents(db, user_id, latest_only=True)
        
        if len(documents) < 2:
            return {
                "conflicts": [],
                "message": "At least 2 documents are required for conflict detection",
                "documents_analyzed": len(documents)
            }
        
        # Detect conflicts
        conflicts = await gap_service.detect_policy_conflicts(db, documents)
        
        # Categorize conflicts
        conflict_summary = {
            "total_conflicts": len(conflicts),
            "by_severity": {},
            "by_type": {},
            "documents_analyzed": len(documents)
        }
        
        for conflict in conflicts:
            severity = conflict.get('severity', 'unknown')
            conflict_type = conflict.get('type', 'unknown')
            
            conflict_summary["by_severity"][severity] = conflict_summary["by_severity"].get(severity, 0) + 1
            conflict_summary["by_type"][conflict_type] = conflict_summary["by_type"].get(conflict_type, 0) + 1
        
        return {
            "conflicts": conflicts,
            "summary": conflict_summary,
            "analysis_date": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error detecting policy conflicts: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error during conflict detection")


@router.post("/calculate-score/{framework_name}", response_model=ComplianceScore)
async def calculate_compliance_score(
    framework_name: str,
    user_id: str = Query(..., description="User ID for document access"),
    db: Session = Depends(get_db)
):
    """
    Calculate detailed compliance score with category-specific weighting
    
    Requirements: 11.4, 11.5
    """
    try:
        gap_service = GapAnalysisService()
        
        # Get user's documents
        documents = await document_service.get_user_documents(db, user_id, latest_only=True)
        
        if not documents:
            raise HTTPException(
                status_code=400, 
                detail="No documents found for scoring. Please upload documents first."
            )
        
        # Calculate compliance score
        score = await gap_service.calculate_compliance_score(
            db, documents, framework_name, user_id
        )
        
        logger.info(f"Compliance score calculated for user {user_id}, framework {framework_name}: {score.overall_score:.1f}%")
        return score
        
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error calculating compliance score: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error during scoring")


@router.post("/readiness-report/{framework_name}")
async def generate_readiness_report(
    framework_name: str,
    user_id: str = Query(..., description="User ID for document access"),
    include_remediation: bool = Query(True, description="Include remediation suggestions"),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Generate comprehensive readiness report with actionable recommendations
    
    Requirements: 11.5
    """
    try:
        gap_service = GapAnalysisService()
        
        # Get user's documents
        documents = await document_service.get_user_documents(db, user_id, latest_only=True)
        
        if not documents:
            raise HTTPException(
                status_code=400, 
                detail="No documents found for report generation. Please upload documents first."
            )
        
        # Generate comprehensive report
        report = await gap_service.generate_readiness_report(
            db, framework_name, documents, user_id
        )
        
        # Optionally exclude remediation details for lighter response
        if not include_remediation:
            if 'recommendations' in report and 'remediation_plan' in report['recommendations']:
                report['recommendations']['remediation_plan'] = []
        
        logger.info(f"Readiness report generated for user {user_id}, framework {framework_name}")
        return report
        
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error generating readiness report: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error during report generation")


@router.post("/remediation-suggestions")
async def get_remediation_suggestions(
    framework_name: str,
    user_id: str = Query(..., description="User ID for document access"),
    db: Session = Depends(get_db)
) -> List[RemediationSuggestion]:
    """
    Get actionable remediation suggestions for identified compliance gaps
    
    Requirements: 11.5
    """
    try:
        gap_service = GapAnalysisService()
        
        # Get user's documents
        documents = await document_service.get_user_documents(db, user_id, latest_only=True)
        
        # Perform readiness analysis to identify gaps
        analysis = await gap_service.analyze_compliance_readiness(
            db, documents, framework_name, user_id
        )
        
        # Generate remediation suggestions
        suggestions = await gap_service.suggest_remediation(analysis.gaps)
        
        logger.info(f"Generated {len(suggestions)} remediation suggestions for user {user_id}")
        return suggestions
        
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error generating remediation suggestions: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/frameworks/{framework_name}/requirements")
async def get_framework_requirements(
    framework_name: str,
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get detailed requirements for a specific compliance framework
    """
    try:
        gap_service = GapAnalysisService()
        
        # Get framework details
        framework = await gap_service.compliance_service.get_framework_by_name(db, framework_name)
        if not framework:
            raise HTTPException(status_code=404, detail=f"Framework '{framework_name}' not found")
        
        # Get framework questions
        questions = await gap_service.compliance_service.load_framework_questions(db, framework.id)
        
        # Organize questions by category
        questions_by_category = {}
        for question in questions:
            if question.category not in questions_by_category:
                questions_by_category[question.category] = []
            questions_by_category[question.category].append({
                "id": question.id,
                "question": question.question,
                "expected_elements": question.expected_elements,
                "criticality": question.criticality
            })
        
        return {
            "framework": {
                "name": framework.name,
                "version": framework.version,
                "description": framework.description,
                "categories": framework.categories,
                "required_documents": framework.required_documents,
                "scoring_weights": framework.scoring_weights
            },
            "questions_by_category": questions_by_category,
            "total_questions": len(questions),
            "total_categories": len(framework.categories)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting framework requirements: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/health")
async def health_check():
    """Health check endpoint for gap analysis service"""
    return {
        "status": "healthy",
        "service": "gap-analysis",
        "timestamp": datetime.utcnow().isoformat()
    }