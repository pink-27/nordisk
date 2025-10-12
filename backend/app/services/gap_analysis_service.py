"""
Gap Analysis and Compliance Scoring Service

This service handles:
- Compliance readiness analysis algorithms
- Missing document detection based on framework requirements
- Policy conflict detection across multiple documents
- Compliance score calculation with category-specific weighting
- Readiness report generation with actionable recommendations
"""

import re
from typing import List, Dict, Optional, Tuple, Any
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func
from datetime import datetime, timedelta
from collections import defaultdict
import logging

from app.models.compliance import ComplianceFramework, AuditQuestion, ComplianceScore, ComplianceGap
from app.models.document import Document
from app.schemas.compliance import (
    ReadinessAnalysis,
    RemediationSuggestion,
    ComplianceGap as ComplianceGapSchema,
    GapSeverity,
    Criticality
)
from app.services.compliance_service import ComplianceService
from app.services.query_service import QueryProcessingService
from sentence_transformers import SentenceTransformer
import numpy as np

logger = logging.getLogger(__name__)


class GapAnalysisService:
    """Service for comprehensive compliance gap analysis and scoring"""
    
    def __init__(self):
        self.compliance_service = ComplianceService()
        self.query_service = QueryProcessingService()
        self.sentence_model = SentenceTransformer('all-MiniLM-L6-v2')
        
        # Thresholds for analysis
        self.CONFIDENCE_THRESHOLD = 0.7
        self.SIMILARITY_THRESHOLD = 0.8
        self.DOCUMENT_AGE_THRESHOLD_DAYS = 365  # Flag documents older than 1 year
        
    async def analyze_compliance_readiness(
        self, 
        db: Session, 
        documents: List[Document], 
        framework_name: str,
        user_id: str
    ) -> ReadinessAnalysis:
        """
        Perform comprehensive compliance readiness analysis
        
        Requirements: 11.1, 11.2, 11.3, 11.4, 11.5
        """
        try:
            logger.info(f"Starting compliance readiness analysis for framework: {framework_name}")
            
            # Get framework and questions
            framework = await self.compliance_service.get_framework_by_name(db, framework_name)
            if not framework:
                raise ValueError(f"Framework '{framework_name}' not found")
            
            questions = await self.compliance_service.load_framework_questions(db, framework.id)
            
            # Analyze document coverage
            answered_questions = 0
            category_readiness = {}
            gaps = []
            
            # Group questions by category
            questions_by_category = defaultdict(list)
            for question in questions:
                questions_by_category[question.category].append(question)
            
            # Analyze each category
            for category, category_questions in questions_by_category.items():
                category_answered = 0
                category_gaps = []
                
                for question in category_questions:
                    # Check if question can be answered with available documents
                    can_answer, confidence, missing_elements = await self._can_answer_question(
                        db, question, documents, user_id
                    )
                    
                    if can_answer and confidence >= self.CONFIDENCE_THRESHOLD:
                        category_answered += 1
                        answered_questions += 1
                    else:
                        # Create gap for unanswered question
                        gap = await self._create_compliance_gap(
                            db, framework.id, question, missing_elements, confidence
                        )
                        category_gaps.append(gap)
                        gaps.append(gap)
                
                # Calculate category readiness percentage
                if category_questions:
                    category_readiness[category] = (category_answered / len(category_questions)) * 100
                else:
                    category_readiness[category] = 0.0
            
            # Calculate overall readiness
            total_questions = len(questions)
            overall_readiness = (answered_questions / total_questions * 100) if total_questions > 0 else 0.0
            
            # Identify missing documents
            missing_documents = await self.identify_missing_documents(db, documents, framework)
            
            # Generate recommendations
            recommendations = await self._generate_recommendations(gaps, missing_documents, framework)
            
            # Create readiness analysis
            analysis = ReadinessAnalysis(
                framework_id=framework.id,
                framework_name=framework.name,
                overall_readiness_percentage=overall_readiness,
                category_readiness=category_readiness,
                total_questions=total_questions,
                answered_questions=answered_questions,
                gaps=[ComplianceGapSchema.from_orm(gap) for gap in gaps],
                missing_documents=missing_documents,
                recommendations=recommendations,
                analysis_date=datetime.utcnow()
            )
            
            logger.info(f"Compliance readiness analysis completed. Overall readiness: {overall_readiness:.1f}%")
            return analysis
            
        except Exception as e:
            logger.error(f"Error in compliance readiness analysis: {str(e)}")
            raise
    
    async def identify_missing_documents(
        self, 
        db: Session, 
        documents: List[Document], 
        framework: Any
    ) -> List[str]:
        """
        Identify missing documents based on framework requirements
        
        Requirements: 11.2
        """
        try:
            # Get existing document names (normalized)
            existing_doc_names = set()
            for doc in documents:
                # Add various forms of the document name
                existing_doc_names.add(doc.original_name.lower())
                existing_doc_names.add(doc.normalized_name.lower())
                
                # Extract key terms from document names
                name_terms = re.findall(r'\b\w+\b', doc.original_name.lower())
                existing_doc_names.update(name_terms)
            
            # Check required documents
            missing_documents = []
            
            for required_doc in framework.required_documents:
                required_terms = re.findall(r'\b\w+\b', required_doc.lower())
                
                # Check if any required terms match existing documents
                has_match = False
                for term in required_terms:
                    if len(term) > 3:  # Skip short words
                        if any(term in existing_name for existing_name in existing_doc_names):
                            has_match = True
                            break
                
                if not has_match:
                    missing_documents.append(required_doc)
            
            return missing_documents
            
        except Exception as e:
            logger.error(f"Error identifying missing documents: {str(e)}")
            raise
    
    async def detect_policy_conflicts(
        self, 
        db: Session, 
        documents: List[Document]
    ) -> List[Dict[str, Any]]:
        """
        Detect policy conflicts across multiple documents
        
        Requirements: 8.1, 8.2, 8.3, 8.4, 8.5
        """
        try:
            logger.info("Starting policy conflict detection")
            conflicts = []
            
            # Define conflict detection patterns
            conflict_patterns = {
                'access_control': [
                    r'access.*(?:granted|denied|restricted|allowed)',
                    r'permission.*(?:required|not required|optional)',
                    r'authorization.*(?:needed|unnecessary|mandatory)'
                ],
                'approval_process': [
                    r'approval.*(?:required|not required|optional|mandatory)',
                    r'sign.*off.*(?:needed|unnecessary|required)',
                    r'authorization.*(?:single|dual|multiple|none)'
                ],
                'retention_period': [
                    r'retain.*(?:\d+\s*(?:years?|months?|days?))',
                    r'keep.*(?:\d+\s*(?:years?|months?|days?))',
                    r'store.*(?:\d+\s*(?:years?|months?|days?))'
                ],
                'frequency': [
                    r'(?:daily|weekly|monthly|quarterly|annually|never)',
                    r'every.*(?:\d+\s*(?:days?|weeks?|months?|years?))',
                    r'(?:once|twice).*(?:per|a).*(?:day|week|month|year)'
                ]
            }
            
            # Extract policy statements from documents
            document_policies = {}
            for doc in documents:
                if doc.extracted_text:
                    policies = self._extract_policy_statements(doc.extracted_text, conflict_patterns)
                    document_policies[doc.id] = {
                        'document': doc,
                        'policies': policies
                    }
            
            # Compare policies across documents
            for policy_type, pattern_list in conflict_patterns.items():
                type_conflicts = self._detect_conflicts_by_type(
                    document_policies, policy_type
                )
                conflicts.extend(type_conflicts)
            
            # Detect outdated documents
            outdated_conflicts = await self._detect_outdated_documents(documents)
            conflicts.extend(outdated_conflicts)
            
            logger.info(f"Policy conflict detection completed. Found {len(conflicts)} conflicts")
            return conflicts
            
        except Exception as e:
            logger.error(f"Error detecting policy conflicts: {str(e)}")
            raise
    
    async def calculate_compliance_score(
        self, 
        db: Session, 
        documents: List[Document], 
        framework_name: str,
        user_id: str
    ) -> ComplianceScore:
        """
        Calculate detailed compliance score with category-specific weighting
        
        Requirements: 11.4, 11.5
        """
        try:
            logger.info(f"Calculating compliance score for framework: {framework_name}")
            
            # Get framework
            framework = await self.compliance_service.get_framework_by_name(db, framework_name)
            if not framework:
                raise ValueError(f"Framework '{framework_name}' not found")
            
            questions = await self.compliance_service.load_framework_questions(db, framework.id)
            
            # Calculate category scores
            category_scores = {}
            questions_by_category = defaultdict(list)
            
            for question in questions:
                questions_by_category[question.category].append(question)
            
            total_weighted_score = 0.0
            total_weight = 0.0
            
            for category, category_questions in questions_by_category.items():
                category_answered = 0
                category_total_confidence = 0.0
                
                for question in category_questions:
                    can_answer, confidence, _ = await self._can_answer_question(
                        db, question, documents, user_id
                    )
                    
                    if can_answer:
                        category_answered += 1
                        category_total_confidence += confidence
                
                # Calculate category score
                if category_questions:
                    coverage_score = (category_answered / len(category_questions)) * 100
                    avg_confidence = (category_total_confidence / len(category_questions)) * 100
                    category_score = (coverage_score * 0.7) + (avg_confidence * 0.3)
                else:
                    category_score = 0.0
                
                category_scores[category] = category_score
                
                # Apply category weight to overall score
                weight = framework.scoring_weights.get(category, 1.0 / len(questions_by_category))
                total_weighted_score += category_score * weight
                total_weight += weight
            
            # Calculate overall score
            overall_score = total_weighted_score / total_weight if total_weight > 0 else 0.0
            
            # Identify missing documents
            missing_documents = await self.identify_missing_documents(db, documents, framework)
            
            # Apply penalties for missing critical documents
            critical_missing = len([doc for doc in missing_documents 
                                 if any(term in doc.lower() for term in ['policy', 'procedure', 'control'])])
            
            penalty = min(critical_missing * 5, 20)  # Max 20% penalty
            overall_score = max(0, overall_score - penalty)
            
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
            
            logger.info(f"Compliance score calculated: {overall_score:.1f}%")
            return score_record
            
        except Exception as e:
            db.rollback()
            logger.error(f"Error calculating compliance score: {str(e)}")
            raise
    
    async def generate_readiness_report(
        self, 
        db: Session, 
        framework_name: str, 
        documents: List[Document],
        user_id: str
    ) -> Dict[str, Any]:
        """
        Generate comprehensive readiness report with actionable recommendations
        
        Requirements: 11.5
        """
        try:
            logger.info(f"Generating readiness report for framework: {framework_name}")
            
            # Perform readiness analysis
            analysis = await self.analyze_compliance_readiness(db, documents, framework_name, user_id)
            
            # Calculate compliance score
            score = await self.calculate_compliance_score(db, documents, framework_name, user_id)
            
            # Detect policy conflicts
            conflicts = await self.detect_policy_conflicts(db, documents)
            
            # Generate remediation suggestions
            remediation_suggestions = await self.suggest_remediation(analysis.gaps)
            
            # Create comprehensive report
            report = {
                'framework_name': framework_name,
                'analysis_date': datetime.utcnow().isoformat(),
                'executive_summary': {
                    'overall_readiness': analysis.overall_readiness_percentage,
                    'compliance_score': score.overall_score,
                    'total_gaps': len(analysis.gaps),
                    'critical_gaps': len([gap for gap in analysis.gaps if gap.severity == GapSeverity.CRITICAL]),
                    'missing_documents': len(analysis.missing_documents),
                    'policy_conflicts': len(conflicts)
                },
                'detailed_analysis': {
                    'category_readiness': analysis.category_readiness,
                    'category_scores': score.category_scores,
                    'answered_questions': analysis.answered_questions,
                    'total_questions': analysis.total_questions
                },
                'gaps_and_issues': {
                    'compliance_gaps': [gap.dict() for gap in analysis.gaps],
                    'missing_documents': analysis.missing_documents,
                    'policy_conflicts': conflicts
                },
                'recommendations': {
                    'immediate_actions': analysis.recommendations[:5],
                    'remediation_plan': [suggestion.dict() for suggestion in remediation_suggestions],
                    'priority_documents': self._prioritize_missing_documents(analysis.missing_documents)
                },
                'risk_assessment': {
                    'high_risk_areas': self._identify_high_risk_areas(analysis, score),
                    'compliance_trend': 'stable',  # Would be calculated from historical data
                    'audit_readiness': self._assess_audit_readiness(analysis, score)
                }
            }
            
            logger.info("Readiness report generated successfully")
            return report
            
        except Exception as e:
            logger.error(f"Error generating readiness report: {str(e)}")
            raise
    
    async def suggest_remediation(
        self, 
        gaps: List[ComplianceGapSchema]
    ) -> List[RemediationSuggestion]:
        """
        Generate actionable remediation suggestions for identified gaps
        
        Requirements: 11.5
        """
        try:
            suggestions = []
            
            for gap in gaps:
                # Determine priority based on severity
                priority = self._map_severity_to_priority(gap.severity)
                
                # Generate action based on gap type
                action_required = self._generate_remediation_action(gap)
                
                # Estimate effort
                effort = self._estimate_remediation_effort(gap)
                
                # Identify resources needed
                resources = self._identify_required_resources(gap)
                
                suggestion = RemediationSuggestion(
                    gap_id=gap.id,
                    priority=priority,
                    action_required=action_required,
                    estimated_effort=effort,
                    resources_needed=resources
                )
                
                suggestions.append(suggestion)
            
            # Sort by priority (critical first)
            priority_order = {Criticality.CRITICAL: 0, Criticality.HIGH: 1, 
                            Criticality.MEDIUM: 2, Criticality.LOW: 3}
            suggestions.sort(key=lambda x: priority_order.get(x.priority, 4))
            
            return suggestions
            
        except Exception as e:
            logger.error(f"Error generating remediation suggestions: {str(e)}")
            raise
    
    # Private helper methods
    
    async def _can_answer_question(
        self, 
        db: Session, 
        question: Any, 
        documents: List[Document], 
        user_id: str
    ) -> Tuple[bool, float, List[str]]:
        """Check if a question can be answered with available documents"""
        try:
            # Use query service to attempt answering the question
            document_ids = [doc.id for doc in documents]
            
            response = await self.query_service.process_query(
                query=question.question,
                session_id=f"gap_analysis_{user_id}",
                user_id=user_id,
                document_ids=document_ids,
                top_k=5
            )
            
            if response.get('success', False):
                confidence = response.get('confidence', 0.0)
                can_answer = confidence >= self.CONFIDENCE_THRESHOLD
                
                # Check for missing expected elements
                missing_elements = []
                answer_text = response.get('response', '').lower()
                for element in question.expected_elements:
                    if element.lower() not in answer_text:
                        missing_elements.append(element)
                
                return can_answer, confidence, missing_elements
            else:
                # Fallback: simple keyword matching
                combined_text = " ".join([doc.extracted_text.lower() for doc in documents if doc.extracted_text])
                
                # Check if question keywords appear in documents
                question_keywords = question.question.lower().split()
                keyword_matches = sum(1 for keyword in question_keywords if keyword in combined_text)
                confidence = keyword_matches / len(question_keywords) if question_keywords else 0.0
                
                # Check expected elements
                missing_elements = []
                for element in question.expected_elements:
                    if element.lower() not in combined_text:
                        missing_elements.append(element)
                
                can_answer = confidence >= 0.5 and len(missing_elements) < len(question.expected_elements) / 2
                
                return can_answer, confidence, missing_elements
                
        except Exception as e:
            logger.error(f"Error checking if question can be answered: {str(e)}")
            # Fallback to simple text analysis
            combined_text = " ".join([doc.extracted_text.lower() for doc in documents if doc.extracted_text])
            
            question_keywords = question.question.lower().split()
            keyword_matches = sum(1 for keyword in question_keywords if keyword in combined_text)
            confidence = keyword_matches / len(question_keywords) if question_keywords else 0.0
            
            missing_elements = []
            for element in question.expected_elements:
                if element.lower() not in combined_text:
                    missing_elements.append(element)
            
            can_answer = confidence >= 0.3 and len(missing_elements) < len(question.expected_elements) / 2
            return can_answer, confidence, missing_elements
    
    async def _create_compliance_gap(
        self, 
        db: Session, 
        framework_id: str, 
        question: Any, 
        missing_elements: List[str], 
        confidence: float
    ) -> ComplianceGap:
        """Create a compliance gap record"""
        try:
            # Determine severity based on question criticality and confidence
            if question.criticality == 'critical' or confidence < 0.3:
                severity = GapSeverity.CRITICAL
            elif question.criticality == 'high' or confidence < 0.5:
                severity = GapSeverity.MAJOR
            elif confidence < 0.7:
                severity = GapSeverity.MODERATE
            else:
                severity = GapSeverity.MINOR
            
            # Generate description
            description = f"Insufficient information to answer: {question.question}"
            if missing_elements:
                description += f" Missing elements: {', '.join(missing_elements)}"
            
            # Generate recommendations
            recommendations = [
                f"Provide documentation addressing: {', '.join(missing_elements[:3])}" if missing_elements else "Provide relevant documentation",
                f"Ensure {question.category.lower()} procedures are documented",
                "Review and update existing policies if necessary"
            ]
            
            gap = ComplianceGap(
                framework_id=framework_id,
                category=question.category,
                description=description,
                severity=severity.value,
                missing_documents=[],  # Will be populated separately
                recommendations=recommendations
            )
            
            db.add(gap)
            db.flush()  # Get ID without committing
            
            return gap
            
        except Exception as e:
            logger.error(f"Error creating compliance gap: {str(e)}")
            raise
    
    def _extract_policy_statements(
        self, 
        text: str, 
        patterns: Dict[str, List[str]]
    ) -> Dict[str, List[str]]:
        """Extract policy statements from document text"""
        policies = defaultdict(list)
        
        for policy_type, pattern_list in patterns.items():
            for pattern in pattern_list:
                matches = re.finditer(pattern, text, re.IGNORECASE)
                for match in matches:
                    # Extract surrounding context
                    start = max(0, match.start() - 100)
                    end = min(len(text), match.end() + 100)
                    context = text[start:end].strip()
                    policies[policy_type].append(context)
        
        return dict(policies)
    
    def _detect_conflicts_by_type(
        self, 
        document_policies: Dict[str, Dict], 
        policy_type: str
    ) -> List[Dict[str, Any]]:
        """Detect conflicts for a specific policy type"""
        conflicts = []
        
        # Get all policies of this type
        type_policies = []
        for doc_id, doc_data in document_policies.items():
            if policy_type in doc_data['policies']:
                for policy in doc_data['policies'][policy_type]:
                    type_policies.append({
                        'document_id': doc_id,
                        'document_name': doc_data['document'].original_name,
                        'policy': policy
                    })
        
        # Compare policies for conflicts
        for i, policy1 in enumerate(type_policies):
            for policy2 in type_policies[i+1:]:
                if policy1['document_id'] != policy2['document_id']:
                    conflict_score = self._calculate_conflict_score(
                        policy1['policy'], policy2['policy']
                    )
                    
                    if conflict_score > 0.7:  # High conflict threshold
                        conflicts.append({
                            'type': 'policy_conflict',
                            'policy_type': policy_type,
                            'severity': 'high' if conflict_score > 0.8 else 'medium',
                            'document1': policy1['document_name'],
                            'document2': policy2['document_name'],
                            'description': f"Conflicting {policy_type} policies detected",
                            'details': {
                                'policy1': policy1['policy'][:200] + "...",
                                'policy2': policy2['policy'][:200] + "...",
                                'conflict_score': conflict_score
                            }
                        })
        
        return conflicts
    
    async def _detect_outdated_documents(self, documents: List[Document]) -> List[Dict[str, Any]]:
        """Detect outdated documents based on age and version"""
        conflicts = []
        threshold_date = datetime.utcnow() - timedelta(days=self.DOCUMENT_AGE_THRESHOLD_DAYS)
        
        for doc in documents:
            if doc.created_at < threshold_date:
                conflicts.append({
                    'type': 'outdated_document',
                    'severity': 'medium',
                    'document': doc.original_name,
                    'description': f"Document is over {self.DOCUMENT_AGE_THRESHOLD_DAYS} days old",
                    'details': {
                        'created_date': doc.created_at.isoformat(),
                        'age_days': (datetime.utcnow() - doc.created_at).days,
                        'version': doc.version
                    }
                })
        
        return conflicts
    
    def _calculate_conflict_score(self, policy1: str, policy2: str) -> float:
        """Calculate conflict score between two policies"""
        try:
            # Use sentence transformers to compare semantic similarity
            embeddings = self.sentence_model.encode([policy1, policy2])
            similarity = np.dot(embeddings[0], embeddings[1]) / (
                np.linalg.norm(embeddings[0]) * np.linalg.norm(embeddings[1])
            )
            
            # Look for contradictory keywords
            contradictory_pairs = [
                ('required', 'not required'), ('mandatory', 'optional'),
                ('allowed', 'prohibited'), ('must', 'may not'),
                ('always', 'never'), ('all', 'none')
            ]
            
            conflict_indicators = 0
            for word1, word2 in contradictory_pairs:
                if (word1 in policy1.lower() and word2 in policy2.lower()) or \
                   (word2 in policy1.lower() and word1 in policy2.lower()):
                    conflict_indicators += 1
            
            # High similarity with contradictory terms indicates conflict
            if similarity > 0.7 and conflict_indicators > 0:
                return 0.8 + (conflict_indicators * 0.1)
            elif conflict_indicators > 1:
                return 0.7
            else:
                return 0.0
                
        except Exception:
            return 0.0
    
    async def _generate_recommendations(
        self, 
        gaps: List[ComplianceGap], 
        missing_documents: List[str], 
        framework: Any
    ) -> List[str]:
        """Generate actionable recommendations"""
        recommendations = []
        
        # Recommendations for missing documents
        if missing_documents:
            recommendations.append(f"Create or upload {len(missing_documents)} missing required documents")
            
            # Prioritize critical documents
            critical_docs = [doc for doc in missing_documents 
                           if any(term in doc.lower() for term in ['policy', 'procedure', 'control'])]
            if critical_docs:
                recommendations.append(f"Priority: Create {critical_docs[0]} document")
        
        # Recommendations for gaps by severity
        critical_gaps = [gap for gap in gaps if gap.severity == 'critical']
        if critical_gaps:
            recommendations.append(f"Address {len(critical_gaps)} critical compliance gaps immediately")
        
        # Category-specific recommendations
        gap_categories = set(gap.category for gap in gaps)
        for category in gap_categories:
            category_gaps = [gap for gap in gaps if gap.category == category]
            if len(category_gaps) > 2:
                recommendations.append(f"Focus on improving {category} documentation and procedures")
        
        return recommendations[:10]  # Limit to top 10 recommendations
    
    def _map_severity_to_priority(self, severity: GapSeverity) -> Criticality:
        """Map gap severity to remediation priority"""
        mapping = {
            GapSeverity.CRITICAL: Criticality.CRITICAL,
            GapSeverity.MAJOR: Criticality.HIGH,
            GapSeverity.MODERATE: Criticality.MEDIUM,
            GapSeverity.MINOR: Criticality.LOW
        }
        return mapping.get(severity, Criticality.MEDIUM)
    
    def _generate_remediation_action(self, gap: ComplianceGapSchema) -> str:
        """Generate specific remediation action for a gap"""
        if gap.missing_documents:
            return f"Create or update documentation for: {', '.join(gap.missing_documents[:2])}"
        elif 'policy' in gap.description.lower():
            return f"Develop comprehensive {gap.category.lower()} policy document"
        elif 'procedure' in gap.description.lower():
            return f"Document detailed {gap.category.lower()} procedures"
        else:
            return f"Address {gap.category.lower()} compliance requirements"
    
    def _estimate_remediation_effort(self, gap: ComplianceGapSchema) -> str:
        """Estimate effort required for remediation"""
        if gap.severity == GapSeverity.CRITICAL:
            return "High (2-4 weeks)"
        elif gap.severity == GapSeverity.MAJOR:
            return "Medium (1-2 weeks)"
        elif gap.severity == GapSeverity.MODERATE:
            return "Low (3-5 days)"
        else:
            return "Minimal (1-2 days)"
    
    def _identify_required_resources(self, gap: ComplianceGapSchema) -> List[str]:
        """Identify resources needed for remediation"""
        resources = ["Compliance team", "Documentation specialist"]
        
        if 'IT' in gap.category or 'technical' in gap.description.lower():
            resources.append("IT security team")
        
        if 'financial' in gap.category.lower() or 'audit' in gap.description.lower():
            resources.append("Finance team")
        
        if gap.severity in [GapSeverity.CRITICAL, GapSeverity.MAJOR]:
            resources.append("Senior management approval")
        
        return resources
    
    def _prioritize_missing_documents(self, missing_documents: List[str]) -> List[Dict[str, str]]:
        """Prioritize missing documents by importance"""
        priority_keywords = {
            'critical': ['policy', 'control', 'security'],
            'high': ['procedure', 'process', 'management'],
            'medium': ['guideline', 'standard', 'framework'],
            'low': ['template', 'form', 'checklist']
        }
        
        prioritized = []
        for doc in missing_documents:
            doc_lower = doc.lower()
            priority = 'low'
            
            for level, keywords in priority_keywords.items():
                if any(keyword in doc_lower for keyword in keywords):
                    priority = level
                    break
            
            prioritized.append({
                'document': doc,
                'priority': priority,
                'rationale': f"Required for compliance framework"
            })
        
        # Sort by priority
        priority_order = {'critical': 0, 'high': 1, 'medium': 2, 'low': 3}
        prioritized.sort(key=lambda x: priority_order.get(x['priority'], 4))
        
        return prioritized
    
    def _identify_high_risk_areas(self, analysis: ReadinessAnalysis, score: ComplianceScore) -> List[str]:
        """Identify high-risk compliance areas"""
        high_risk = []
        
        # Categories with low readiness
        for category, readiness in analysis.category_readiness.items():
            if readiness < 50:
                high_risk.append(f"{category} (Readiness: {readiness:.1f}%)")
        
        # Categories with many critical gaps
        critical_gaps_by_category = defaultdict(int)
        for gap in analysis.gaps:
            if gap.severity == GapSeverity.CRITICAL:
                critical_gaps_by_category[gap.category] += 1
        
        for category, count in critical_gaps_by_category.items():
            if count > 1:
                high_risk.append(f"{category} ({count} critical gaps)")
        
        return high_risk[:5]  # Top 5 high-risk areas
    
    def _assess_audit_readiness(self, analysis: ReadinessAnalysis, score: ComplianceScore) -> str:
        """Assess overall audit readiness"""
        if analysis.overall_readiness_percentage >= 90 and score.overall_score >= 85:
            return "Audit Ready"
        elif analysis.overall_readiness_percentage >= 75 and score.overall_score >= 70:
            return "Mostly Ready (Minor gaps)"
        elif analysis.overall_readiness_percentage >= 60 and score.overall_score >= 60:
            return "Partially Ready (Significant gaps)"
        else:
            return "Not Ready (Major gaps)"