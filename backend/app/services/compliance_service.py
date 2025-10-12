"""
Compliance Framework Management Service

This service handles:
- Loading and managing compliance frameworks
- Pre-built question libraries for various standards (SOX, ISO, GDPR, etc.)
- Custom question to standard question matching
- Framework-specific question loading and management
"""

import json
import os
from typing import List, Optional, Dict, Any, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from app.models.compliance import ComplianceFramework, AuditQuestion, ComplianceScore, ComplianceGap
from app.schemas.compliance import (
    ComplianceFrameworkCreate, 
    ComplianceFramework as ComplianceFrameworkSchema,
    AuditQuestion as AuditQuestionSchema,
    ReadinessAnalysis,
    RemediationSuggestion,
    Criticality,
    GapSeverity
)
from app.models.document import Document
from sentence_transformers import SentenceTransformer
import numpy as np
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class ComplianceService:
    """Service for managing compliance frameworks and audit questions"""
    
    def __init__(self):
        # Initialize sentence transformer for question matching
        self.sentence_model = SentenceTransformer('all-MiniLM-L6-v2')
        self.frameworks_data_path = "app/data/compliance_frameworks"
        
    async def load_framework_questions(
        self, 
        db: Session, 
        framework_id: str
    ) -> List[AuditQuestionSchema]:
        """Load all questions for a specific compliance framework"""
        try:
            questions = db.query(AuditQuestion).filter(
                AuditQuestion.framework_id == framework_id
            ).all()
            
            return [AuditQuestionSchema.from_orm(q) for q in questions]
        except Exception as e:
            logger.error(f"Error loading framework questions: {str(e)}")
            raise
    
    async def get_framework_by_name(
        self, 
        db: Session, 
        framework_name: str
    ) -> Optional[ComplianceFrameworkSchema]:
        """Get a compliance framework by name"""
        try:
            framework = db.query(ComplianceFramework).filter(
                ComplianceFramework.name == framework_name
            ).first()
            
            if framework:
                return ComplianceFrameworkSchema.from_orm(framework)
            return None
        except Exception as e:
            logger.error(f"Error getting framework by name: {str(e)}")
            raise
    
    async def get_all_frameworks(self, db: Session) -> List[ComplianceFrameworkSchema]:
        """Get all available compliance frameworks"""
        try:
            frameworks = db.query(ComplianceFramework).all()
            return [ComplianceFrameworkSchema.from_orm(f) for f in frameworks]
        except Exception as e:
            logger.error(f"Error getting all frameworks: {str(e)}")
            raise
    
    async def create_framework(
        self, 
        db: Session, 
        framework_data: ComplianceFrameworkCreate
    ) -> ComplianceFrameworkSchema:
        """Create a new compliance framework"""
        try:
            # Check if framework already exists
            existing = db.query(ComplianceFramework).filter(
                ComplianceFramework.name == framework_data.name
            ).first()
            
            if existing:
                raise ValueError(f"Framework '{framework_data.name}' already exists")
            
            # Create new framework
            framework = ComplianceFramework(
                name=framework_data.name,
                version=framework_data.version,
                description=framework_data.description,
                categories=framework_data.categories,
                required_documents=framework_data.required_documents,
                scoring_weights=framework_data.scoring_weights
            )
            
            db.add(framework)
            db.commit()
            db.refresh(framework)
            
            return ComplianceFrameworkSchema.from_orm(framework)
        except Exception as e:
            db.rollback()
            logger.error(f"Error creating framework: {str(e)}")
            raise
    
    async def load_predefined_frameworks(self, db: Session) -> List[ComplianceFrameworkSchema]:
        """Load all predefined compliance frameworks from JSON files"""
        try:
            frameworks = []
            framework_files = [
                "sox_framework.json",
                "iso_27001_framework.json", 
                "gdpr_framework.json",
                "pci_dss_framework.json"
            ]
            
            for filename in framework_files:
                filepath = os.path.join(self.frameworks_data_path, filename)
                if os.path.exists(filepath):
                    framework = await self._load_framework_from_file(db, filepath)
                    if framework:
                        frameworks.append(framework)
            
            return frameworks
        except Exception as e:
            logger.error(f"Error loading predefined frameworks: {str(e)}")
            raise
    
    async def _load_framework_from_file(
        self, 
        db: Session, 
        filepath: str
    ) -> Optional[ComplianceFrameworkSchema]:
        """Load a single framework from JSON file"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Check if framework already exists
            existing = db.query(ComplianceFramework).filter(
                ComplianceFramework.name == data['name']
            ).first()
            
            if existing:
                logger.info(f"Framework '{data['name']}' already exists, skipping")
                return ComplianceFrameworkSchema.from_orm(existing)
            
            # Create framework
            framework = ComplianceFramework(
                name=data['name'],
                version=data['version'],
                description=data.get('description', ''),
                categories=data.get('categories', []),
                required_documents=data.get('required_documents', []),
                scoring_weights=data.get('scoring_weights', {})
            )
            
            db.add(framework)
            db.flush()  # Get the ID without committing
            
            # Add questions
            for question_data in data.get('questions', []):
                question = AuditQuestion(
                    category=question_data['category'],
                    question=question_data['question'],
                    expected_elements=question_data.get('expected_elements', []),
                    criticality=question_data.get('criticality', 'medium'),
                    framework_id=framework.id
                )
                db.add(question)
            
            db.commit()
            db.refresh(framework)
            
            logger.info(f"Successfully loaded framework: {data['name']}")
            return ComplianceFrameworkSchema.from_orm(framework)
            
        except Exception as e:
            db.rollback()
            logger.error(f"Error loading framework from file {filepath}: {str(e)}")
            return None
    
    async def suggest_questions_for_documents(
        self, 
        db: Session, 
        documents: List[Document], 
        framework_name: Optional[str] = None
    ) -> List[AuditQuestionSchema]:
        """Suggest relevant audit questions based on document content"""
        try:
            # Get framework
            if framework_name:
                framework = await self.get_framework_by_name(db, framework_name)
                if not framework:
                    raise ValueError(f"Framework '{framework_name}' not found")
                frameworks = [framework]
            else:
                frameworks = await self.get_all_frameworks(db)
            
            # Extract document content for analysis
            document_texts = []
            for doc in documents:
                if doc.extracted_text:
                    document_texts.append(doc.extracted_text.lower())
            
            if not document_texts:
                return []
            
            combined_text = " ".join(document_texts)
            
            # Find relevant questions based on content
            relevant_questions = []
            
            for framework in frameworks:
                questions = await self.load_framework_questions(db, framework.id)
                
                for question in questions:
                    # Simple keyword matching for now
                    # In production, this could use more sophisticated NLP
                    question_keywords = self._extract_keywords_from_question(question.question)
                    
                    if any(keyword in combined_text for keyword in question_keywords):
                        relevant_questions.append(question)
            
            # Remove duplicates and sort by criticality
            unique_questions = {q.id: q for q in relevant_questions}.values()
            sorted_questions = sorted(
                unique_questions, 
                key=lambda x: self._criticality_weight(x.criticality),
                reverse=True
            )
            
            return list(sorted_questions)[:20]  # Return top 20 suggestions
            
        except Exception as e:
            logger.error(f"Error suggesting questions for documents: {str(e)}")
            raise
    
    async def match_custom_to_standard_questions(
        self, 
        db: Session, 
        custom_question: str, 
        framework_name: Optional[str] = None,
        similarity_threshold: float = 0.7
    ) -> List[Tuple[AuditQuestionSchema, float]]:
        """Match a custom question to standard audit questions using semantic similarity"""
        try:
            # Get questions from framework(s)
            if framework_name:
                framework = await self.get_framework_by_name(db, framework_name)
                if not framework:
                    raise ValueError(f"Framework '{framework_name}' not found")
                questions = await self.load_framework_questions(db, framework.id)
            else:
                # Get questions from all frameworks
                frameworks = await self.get_all_frameworks(db)
                questions = []
                for framework in frameworks:
                    framework_questions = await self.load_framework_questions(db, framework.id)
                    questions.extend(framework_questions)
            
            if not questions:
                return []
            
            # Generate embeddings
            custom_embedding = self.sentence_model.encode([custom_question])
            question_texts = [q.question for q in questions]
            question_embeddings = self.sentence_model.encode(question_texts)
            
            # Calculate similarities
            similarities = np.dot(custom_embedding, question_embeddings.T).flatten()
            
            # Filter by threshold and sort
            matches = []
            for i, similarity in enumerate(similarities):
                if similarity >= similarity_threshold:
                    matches.append((questions[i], float(similarity)))
            
            # Sort by similarity score (descending)
            matches.sort(key=lambda x: x[1], reverse=True)
            
            return matches[:10]  # Return top 10 matches
            
        except Exception as e:
            logger.error(f"Error matching custom question: {str(e)}")
            raise
    
    async def calculate_compliance_score(
        self, 
        db: Session, 
        documents: List[Document], 
        framework_name: str
    ) -> ComplianceScore:
        """Calculate compliance score for documents against a framework"""
        try:
            framework = await self.get_framework_by_name(db, framework_name)
            if not framework:
                raise ValueError(f"Framework '{framework_name}' not found")
            
            questions = await self.load_framework_questions(db, framework.id)
            
            # Simple scoring logic - in production this would be more sophisticated
            total_questions = len(questions)
            if total_questions == 0:
                overall_score = 0.0
            else:
                # For now, assume 70% compliance based on document presence
                # This would be replaced with actual question answering logic
                document_coverage = min(len(documents) / max(len(framework.required_documents), 1), 1.0)
                overall_score = document_coverage * 70.0  # Base score of 70%
            
            # Calculate category scores
            category_scores = {}
            for category in framework.categories:
                category_questions = [q for q in questions if q.category == category]
                if category_questions:
                    # Simple category scoring
                    category_scores[category] = overall_score * 0.9  # Slightly lower than overall
            
            # Identify missing documents
            existing_doc_names = {doc.original_name.lower() for doc in documents}
            missing_documents = [
                req_doc for req_doc in framework.required_documents
                if not any(req_doc.lower() in doc_name for doc_name in existing_doc_names)
            ]
            
            # Create compliance score record
            score_record = ComplianceScore(
                framework_id=framework.id,
                framework_name=framework.name,
                overall_score=overall_score,
                category_scores=category_scores,
                missing_documents=missing_documents,
                gaps_identified=len(missing_documents)
            )
            
            db.add(score_record)
            db.commit()
            db.refresh(score_record)
            
            return score_record
            
        except Exception as e:
            db.rollback()
            logger.error(f"Error calculating compliance score: {str(e)}")
            raise
    
    def _extract_keywords_from_question(self, question: str) -> List[str]:
        """Extract relevant keywords from a question for document matching"""
        # Simple keyword extraction - could be enhanced with NLP
        stop_words = {'what', 'how', 'when', 'where', 'why', 'who', 'is', 'are', 'the', 'a', 'an'}
        words = question.lower().split()
        keywords = [word.strip('?.,!') for word in words if word not in stop_words and len(word) > 3]
        return keywords
    
    def _criticality_weight(self, criticality: str) -> int:
        """Convert criticality to numeric weight for sorting"""
        weights = {
            'critical': 4,
            'high': 3,
            'medium': 2,
            'low': 1
        }
        return weights.get(criticality.lower(), 2)