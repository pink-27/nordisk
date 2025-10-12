"""
Compliance Framework API Router

Provides endpoints for:
- Managing compliance frameworks
- Loading pre-built question libraries
- Matching custom questions to standard questions
- Framework-specific question management
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from app.db.database import get_db
from app.services.compliance_service import ComplianceService
from app.schemas.compliance import (
    ComplianceFramework,
    ComplianceFrameworkCreate,
    AuditQuestion,
    ComplianceScore,
    ReadinessAnalysis
)
from app.models.document import Document
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/compliance", tags=["compliance"])
compliance_service = ComplianceService()


@router.get("/frameworks", response_model=List[ComplianceFramework])
async def get_all_frameworks(db: Session = Depends(get_db)):
    """Get all available compliance frameworks"""
    try:
        frameworks = await compliance_service.get_all_frameworks(db)
        return frameworks
    except Exception as e:
        logger.error(f"Error getting frameworks: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/frameworks/{framework_name}", response_model=ComplianceFramework)
async def get_framework_by_name(
    framework_name: str,
    db: Session = Depends(get_db)
):
    """Get a specific compliance framework by name"""
    try:
        framework = await compliance_service.get_framework_by_name(db, framework_name)
        if not framework:
            raise HTTPException(status_code=404, detail=f"Framework '{framework_name}' not found")
        return framework
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting framework {framework_name}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/frameworks", response_model=ComplianceFramework)
async def create_framework(
    framework_data: ComplianceFrameworkCreate,
    db: Session = Depends(get_db)
):
    """Create a new compliance framework"""
    try:
        framework = await compliance_service.create_framework(db, framework_data)
        return framework
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error creating framework: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/frameworks/load-predefined", response_model=List[ComplianceFramework])
async def load_predefined_frameworks(db: Session = Depends(get_db)):
    """Load all predefined compliance frameworks from JSON files"""
    try:
        frameworks = await compliance_service.load_predefined_frameworks(db)
        return frameworks
    except Exception as e:
        logger.error(f"Error loading predefined frameworks: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/frameworks/{framework_id}/questions", response_model=List[AuditQuestion])
async def get_framework_questions(
    framework_id: str,
    category: Optional[str] = Query(None, description="Filter by category"),
    criticality: Optional[str] = Query(None, description="Filter by criticality"),
    db: Session = Depends(get_db)
):
    """Get all questions for a specific compliance framework"""
    try:
        questions = await compliance_service.load_framework_questions(db, framework_id)
        
        # Apply filters if provided
        if category:
            questions = [q for q in questions if q.category.lower() == category.lower()]
        
        if criticality:
            questions = [q for q in questions if q.criticality.lower() == criticality.lower()]
        
        return questions
    except Exception as e:
        logger.error(f"Error getting framework questions: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/questions/suggest")
async def suggest_questions_for_documents(
    document_ids: List[str],
    framework_name: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Suggest relevant audit questions based on document content"""
    try:
        # Get documents
        documents = db.query(Document).filter(Document.id.in_(document_ids)).all()
        
        if not documents:
            raise HTTPException(status_code=404, detail="No documents found with provided IDs")
        
        questions = await compliance_service.suggest_questions_for_documents(
            db, documents, framework_name
        )
        
        return {
            "suggested_questions": questions,
            "total_suggestions": len(questions),
            "framework_used": framework_name or "all_frameworks",
            "documents_analyzed": len(documents)
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error suggesting questions: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/questions/match")
async def match_custom_question(
    custom_question: str,
    framework_name: Optional[str] = None,
    similarity_threshold: float = Query(0.7, ge=0.0, le=1.0),
    max_results: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db)
):
    """Match a custom question to standard audit questions using semantic similarity"""
    try:
        matches = await compliance_service.match_custom_to_standard_questions(
            db, custom_question, framework_name, similarity_threshold
        )
        
        # Limit results
        limited_matches = matches[:max_results]
        
        return {
            "custom_question": custom_question,
            "matches": [
                {
                    "question": match[0],
                    "similarity_score": match[1]
                }
                for match in limited_matches
            ],
            "total_matches": len(matches),
            "similarity_threshold": similarity_threshold,
            "framework_used": framework_name or "all_frameworks"
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error matching custom question: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/frameworks/{framework_name}/score", response_model=ComplianceScore)
async def calculate_compliance_score(
    framework_name: str,
    document_ids: List[str],
    db: Session = Depends(get_db)
):
    """Calculate compliance score for documents against a framework"""
    try:
        # Get documents
        documents = db.query(Document).filter(Document.id.in_(document_ids)).all()
        
        if not documents:
            raise HTTPException(status_code=404, detail="No documents found with provided IDs")
        
        score = await compliance_service.calculate_compliance_score(
            db, documents, framework_name
        )
        
        return score
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error calculating compliance score: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/frameworks/{framework_name}/categories")
async def get_framework_categories(
    framework_name: str,
    db: Session = Depends(get_db)
):
    """Get all categories for a specific compliance framework"""
    try:
        framework = await compliance_service.get_framework_by_name(db, framework_name)
        if not framework:
            raise HTTPException(status_code=404, detail=f"Framework '{framework_name}' not found")
        
        questions = await compliance_service.load_framework_questions(db, framework.id)
        
        # Group questions by category
        categories = {}
        for question in questions:
            if question.category not in categories:
                categories[question.category] = {
                    "name": question.category,
                    "question_count": 0,
                    "criticality_breakdown": {"low": 0, "medium": 0, "high": 0, "critical": 0}
                }
            
            categories[question.category]["question_count"] += 1
            categories[question.category]["criticality_breakdown"][question.criticality] += 1
        
        return {
            "framework_name": framework_name,
            "categories": list(categories.values()),
            "total_categories": len(categories),
            "total_questions": len(questions)
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting framework categories: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/search/questions")
async def search_questions(
    query: str,
    framework_name: Optional[str] = None,
    category: Optional[str] = None,
    criticality: Optional[str] = None,
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """Search for questions across frameworks using text search"""
    try:
        # Get frameworks to search
        if framework_name:
            framework = await compliance_service.get_framework_by_name(db, framework_name)
            if not framework:
                raise HTTPException(status_code=404, detail=f"Framework '{framework_name}' not found")
            frameworks = [framework]
        else:
            frameworks = await compliance_service.get_all_frameworks(db)
        
        # Search questions
        all_questions = []
        for framework in frameworks:
            questions = await compliance_service.load_framework_questions(db, framework.id)
            all_questions.extend(questions)
        
        # Apply filters
        filtered_questions = []
        query_lower = query.lower()
        
        for question in all_questions:
            # Text search in question content
            if (query_lower in question.question.lower() or 
                any(query_lower in element.lower() for element in question.expected_elements)):
                
                # Apply additional filters
                if category and question.category.lower() != category.lower():
                    continue
                if criticality and question.criticality.lower() != criticality.lower():
                    continue
                
                filtered_questions.append(question)
        
        # Limit results
        limited_questions = filtered_questions[:limit]
        
        return {
            "query": query,
            "questions": limited_questions,
            "total_results": len(filtered_questions),
            "frameworks_searched": len(frameworks),
            "filters_applied": {
                "framework": framework_name,
                "category": category,
                "criticality": criticality
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error searching questions: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats")
async def get_compliance_stats(db: Session = Depends(get_db)):
    """Get overall compliance system statistics"""
    try:
        frameworks = await compliance_service.get_all_frameworks(db)
        
        total_questions = 0
        category_counts = {}
        criticality_counts = {"low": 0, "medium": 0, "high": 0, "critical": 0}
        
        for framework in frameworks:
            questions = await compliance_service.load_framework_questions(db, framework.id)
            total_questions += len(questions)
            
            for question in questions:
                # Count categories
                if question.category not in category_counts:
                    category_counts[question.category] = 0
                category_counts[question.category] += 1
                
                # Count criticality levels
                if question.criticality in criticality_counts:
                    criticality_counts[question.criticality] += 1
        
        return {
            "total_frameworks": len(frameworks),
            "total_questions": total_questions,
            "frameworks": [
                {
                    "name": f.name,
                    "version": f.version,
                    "categories": len(f.categories),
                    "required_documents": len(f.required_documents)
                }
                for f in frameworks
            ],
            "category_distribution": category_counts,
            "criticality_distribution": criticality_counts
        }
    except Exception as e:
        logger.error(f"Error getting compliance stats: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))