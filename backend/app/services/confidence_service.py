"""
Confidence Scoring and Source Attribution Service

This service implements sophisticated confidence scoring algorithms and source attribution
tracking for audit-ready responses. It provides detailed confidence breakdowns,
cross-document consistency detection, and audit-ready citation generation.
"""
import logging
from typing import List, Dict, Any, Optional, Tuple, Set
from datetime import datetime
import re
import hashlib
from dataclasses import dataclass
from enum import Enum

from app.schemas.vector import SearchResult
from typing import Union
from app.schemas.audit_log import DocumentSource

logger = logging.getLogger(__name__)


class ConfidenceLevel(str, Enum):
    """Confidence level categories for responses"""
    HIGH = "high"          # 0.8 - 1.0
    MEDIUM = "medium"      # 0.6 - 0.8
    LOW = "low"           # 0.4 - 0.6
    VERY_LOW = "very_low" # 0.0 - 0.4


class InconsistencyType(str, Enum):
    """Types of inconsistencies that can be detected"""
    CONTRADICTORY = "contradictory"
    OUTDATED = "outdated"
    INCOMPLETE = "incomplete"
    CONFLICTING_VERSIONS = "conflicting_versions"
    MISSING_REFERENCE = "missing_reference"


@dataclass
class ConfidenceFactors:
    """Detailed breakdown of confidence scoring factors"""
    source_relevance: float
    source_count_factor: float
    response_completeness: float
    uncertainty_factor: float
    consistency_factor: float
    recency_factor: float
    authority_factor: float
    
    def calculate_overall(self, weights: Optional[Dict[str, float]] = None) -> float:
        """Calculate overall confidence with weighted factors"""
        if weights is None:
            weights = {
                'source_relevance': 0.25,
                'source_count_factor': 0.15,
                'response_completeness': 0.15,
                'uncertainty_factor': 0.15,
                'consistency_factor': 0.15,
                'recency_factor': 0.10,
                'authority_factor': 0.05
            }
        
        factors = [
            self.source_relevance,
            self.source_count_factor,
            self.response_completeness,
            self.uncertainty_factor,
            self.consistency_factor,
            self.recency_factor,
            self.authority_factor
        ]
        
        factor_weights = list(weights.values())
        
        return sum(factor * weight for factor, weight in zip(factors, factor_weights))


@dataclass
class Inconsistency:
    """Represents an inconsistency found between documents"""
    type: InconsistencyType
    description: str
    affected_documents: List[str]
    severity: str  # "high", "medium", "low"
    details: Dict[str, Any]


@dataclass
class AuditCitation:
    """Audit-ready citation with complete source information"""
    citation_id: str
    document_name: str
    document_version: int
    page_numbers: List[int]
    section_references: List[str]
    confidence: float
    last_modified: Optional[datetime]
    checksum: Optional[str]
    formatted_citation: str


class ConfidenceService:
    """Service for calculating confidence scores and managing source attribution"""
    
    def __init__(self):
        """Initialize the confidence service"""
        self.uncertainty_phrases = [
            "not clear", "unclear", "insufficient information", "cannot determine",
            "may be", "might be", "possibly", "appears to", "seems to", "likely",
            "probably", "potentially", "could be", "suggests", "indicates",
            "uncertain", "ambiguous", "vague", "incomplete", "partial"
        ]
        
        self.authority_keywords = [
            "policy", "procedure", "standard", "regulation", "requirement",
            "mandate", "compliance", "audit", "control", "framework",
            "guideline", "specification", "documentation"
        ]
        
        self.contradiction_patterns = [
            (r"not\s+(?:allowed|permitted|authorized|required)", r"(?:allowed|permitted|authorized|required)"),
            (r"(?:prohibited|forbidden|banned)", r"(?:required|mandatory|must)"),
            (r"shall\s+not", r"shall"),
            (r"must\s+not", r"must"),
            (r"cannot", r"can"),
            (r"no\s+access", r"access\s+(?:granted|allowed)"),
            (r"is\s+not\s+required", r"is\s+required"),
            (r"not\s+(?:needed|necessary)", r"(?:needed|necessary|required)")
        ]
    
    def _extract_result_data(self, result: Union[SearchResult, Dict[str, Any]]) -> Dict[str, Any]:
        """Extract data from either SearchResult object or dictionary"""
        if hasattr(result, 'metadata'):
            # SearchResult object
            return {
                'document_id': result.document_id,
                'chunk_text': result.chunk_text,
                'similarity_score': result.similarity_score,
                'metadata': result.metadata
            }
        else:
            # Dictionary format
            return {
                'document_id': result.get('document_id', ''),
                'chunk_text': result.get('chunk_text', ''),
                'similarity_score': result.get('similarity_score', 0.0),
                'metadata': result.get('metadata', {})
            }
    
    def calculate_confidence_score(
        self,
        search_results: List[Union[SearchResult, Dict[str, Any]]],
        response_text: str,
        query: str,
        framework: Optional[str] = None
    ) -> Tuple[float, ConfidenceFactors]:
        """
        Calculate comprehensive confidence score with detailed factor breakdown
        
        Args:
            search_results: Search results used for context
            response_text: AI model response
            query: Original query text
            framework: Optional compliance framework context
            
        Returns:
            Tuple of (overall_confidence, confidence_factors)
        """
        if not search_results or not response_text:
            return 0.0, ConfidenceFactors(0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
        
        # Factor 1: Source relevance (average similarity scores)
        source_relevance = self._calculate_source_relevance(search_results)
        
        # Factor 2: Source count factor (more diverse sources = higher confidence)
        source_count_factor = self._calculate_source_count_factor(search_results)
        
        # Factor 3: Response completeness
        response_completeness = self._calculate_response_completeness(
            response_text, query, search_results
        )
        
        # Factor 4: Uncertainty factor (presence of uncertainty indicators)
        uncertainty_factor = self._calculate_uncertainty_factor(response_text)
        
        # Factor 5: Consistency factor (cross-document consistency)
        consistency_factor = self._calculate_consistency_factor(search_results, response_text)
        
        # Factor 6: Recency factor (how recent are the source documents)
        recency_factor = self._calculate_recency_factor(search_results)
        
        # Factor 7: Authority factor (document authority and type)
        authority_factor = self._calculate_authority_factor(search_results, framework)
        
        factors = ConfidenceFactors(
            source_relevance=source_relevance,
            source_count_factor=source_count_factor,
            response_completeness=response_completeness,
            uncertainty_factor=uncertainty_factor,
            consistency_factor=consistency_factor,
            recency_factor=recency_factor,
            authority_factor=authority_factor
        )
        
        overall_confidence = factors.calculate_overall()
        
        return min(max(overall_confidence, 0.0), 1.0), factors   
 
    def _calculate_source_relevance(self, search_results: List[Union[SearchResult, Dict[str, Any]]]) -> float:
        """Calculate average relevance of source documents"""
        if not search_results:
            return 0.0
        
        # Weight higher-ranked results more heavily
        weighted_scores = []
        for i, result in enumerate(search_results):
            result_data = self._extract_result_data(result)
            # Exponential decay for ranking weight
            rank_weight = 1.0 / (1.0 + i * 0.2)
            weighted_scores.append(result_data['similarity_score'] * rank_weight)
        
        return sum(weighted_scores) / len(weighted_scores)
    
    def _calculate_source_count_factor(self, search_results: List[Union[SearchResult, Dict[str, Any]]]) -> float:
        """Calculate factor based on number and diversity of sources"""
        if not search_results:
            return 0.0
        
        # Count unique documents
        unique_docs = set(self._extract_result_data(result)['document_id'] for result in search_results)
        unique_count = len(unique_docs)
        
        # Optimal range is 3-7 sources
        if unique_count >= 3 and unique_count <= 7:
            base_score = 1.0
        elif unique_count < 3:
            base_score = unique_count / 3.0
        else:
            # Diminishing returns for too many sources
            base_score = 1.0 - ((unique_count - 7) * 0.05)
        
        # Bonus for diversity in document types
        doc_types = set()
        for result in search_results:
            result_data = self._extract_result_data(result)
            doc_name = result_data['metadata'].get('document_name', '').lower()
            if 'policy' in doc_name:
                doc_types.add('policy')
            elif 'procedure' in doc_name:
                doc_types.add('procedure')
            elif 'standard' in doc_name:
                doc_types.add('standard')
            else:
                doc_types.add('other')
        
        diversity_bonus = min(len(doc_types) * 0.1, 0.2)
        
        return min(base_score + diversity_bonus, 1.0)
    
    def _calculate_response_completeness(
        self,
        response_text: str,
        query: str,
        search_results: List[Union[SearchResult, Dict[str, Any]]]
    ) -> float:
        """Calculate completeness of the response"""
        if not response_text:
            return 0.0
        
        # Base score on response length (normalized)
        length_score = min(len(response_text) / 500.0, 1.0)
        
        # Check for structured response elements
        structure_indicators = [
            r'\d+\.',  # Numbered lists
            r'•',      # Bullet points
            r'-\s',    # Dash lists
            r':\s*\n', # Colons followed by explanations
            r'(?:first|second|third|finally|additionally|furthermore)',  # Sequence words
        ]
        
        structure_score = 0.0
        for pattern in structure_indicators:
            if re.search(pattern, response_text, re.IGNORECASE):
                structure_score += 0.2
        
        structure_score = min(structure_score, 1.0)
        
        # Check if response addresses key query terms
        query_terms = set(re.findall(r'\b\w+\b', query.lower()))
        response_terms = set(re.findall(r'\b\w+\b', response_text.lower()))
        
        # Remove common stop words
        stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'is', 'are', 'was', 'were', 'what', 'how', 'when', 'where', 'why'}
        query_terms -= stop_words
        
        if query_terms:
            coverage_score = len(query_terms & response_terms) / len(query_terms)
        else:
            coverage_score = 0.5
        
        # Weighted combination
        return (length_score * 0.4 + structure_score * 0.3 + coverage_score * 0.3)
    
    def _calculate_uncertainty_factor(self, response_text: str) -> float:
        """Calculate factor based on uncertainty indicators in response"""
        if not response_text:
            return 0.0
        
        response_lower = response_text.lower()
        uncertainty_count = 0
        
        for phrase in self.uncertainty_phrases:
            uncertainty_count += len(re.findall(r'\b' + re.escape(phrase) + r'\b', response_lower))
        
        # Normalize by response length (per 100 words)
        word_count = len(response_text.split())
        if word_count > 0:
            uncertainty_density = (uncertainty_count / word_count) * 100
        else:
            uncertainty_density = 0
        
        # Convert to confidence factor (inverse of uncertainty)
        if uncertainty_density <= 1:
            return 1.0
        elif uncertainty_density <= 3:
            return 1.0 - (uncertainty_density - 1) * 0.2
        else:
            return max(0.4, 1.0 - uncertainty_density * 0.1)
    
    def _calculate_consistency_factor(
        self,
        search_results: List[Union[SearchResult, Dict[str, Any]]],
        response_text: str
    ) -> float:
        """Calculate consistency across source documents"""
        if len(search_results) < 2:
            return 1.0  # Can't check consistency with single source
        
        # Check for contradictory patterns in source texts
        source_texts = [self._extract_result_data(result)['chunk_text'] for result in search_results]
        contradictions = self._detect_contradictions(source_texts)
        
        if not contradictions:
            return 1.0
        
        # Reduce confidence based on number and severity of contradictions
        contradiction_penalty = min(len(contradictions) * 0.2, 0.6)
        return max(0.4, 1.0 - contradiction_penalty)
    
    def _calculate_recency_factor(self, search_results: List[Union[SearchResult, Dict[str, Any]]]) -> float:
        """Calculate factor based on document recency"""
        if not search_results:
            return 0.0
        
        current_time = datetime.now()
        recency_scores = []
        
        for result in search_results:
            result_data = self._extract_result_data(result)
            # Try to get document date from metadata
            doc_date = result_data['metadata'].get('upload_date') or result_data['metadata'].get('created_at')
            
            if doc_date:
                if isinstance(doc_date, str):
                    try:
                        doc_date = datetime.fromisoformat(doc_date.replace('Z', '+00:00'))
                    except:
                        doc_date = None
                
                if doc_date:
                    days_old = (current_time - doc_date).days
                    
                    # Scoring based on age
                    if days_old <= 30:
                        recency_scores.append(1.0)
                    elif days_old <= 90:
                        recency_scores.append(0.9)
                    elif days_old <= 365:
                        recency_scores.append(0.7)
                    elif days_old <= 730:
                        recency_scores.append(0.5)
                    else:
                        recency_scores.append(0.3)
                else:
                    recency_scores.append(0.6)  # Unknown date
            else:
                recency_scores.append(0.6)  # No date information
        
        return sum(recency_scores) / len(recency_scores) if recency_scores else 0.6
    
    def _calculate_authority_factor(
        self,
        search_results: List[Union[SearchResult, Dict[str, Any]]],
        framework: Optional[str] = None
    ) -> float:
        """Calculate factor based on document authority and type"""
        if not search_results:
            return 0.0
        
        authority_scores = []
        
        for result in search_results:
            result_data = self._extract_result_data(result)
            doc_name = result_data['metadata'].get('document_name', '').lower()
            doc_text = result_data['chunk_text'].lower()
            
            score = 0.5  # Base score
            
            # Check for authority keywords in document name
            for keyword in self.authority_keywords:
                if keyword in doc_name:
                    score += 0.1
            
            # Check for authority indicators in content
            if any(phrase in doc_text for phrase in ['shall', 'must', 'required', 'mandatory']):
                score += 0.2
            
            # Framework-specific authority
            if framework and framework.lower() in doc_name:
                score += 0.2
            
            # Document type bonuses
            if 'policy' in doc_name or 'standard' in doc_name:
                score += 0.15
            elif 'procedure' in doc_name or 'guideline' in doc_name:
                score += 0.1
            
            authority_scores.append(min(score, 1.0))
        
        return sum(authority_scores) / len(authority_scores)
    
    def _detect_contradictions(self, source_texts: List[str]) -> List[Dict[str, Any]]:
        """Detect contradictions between source documents"""
        contradictions = []
        
        for i, text1 in enumerate(source_texts):
            for j, text2 in enumerate(source_texts[i+1:], i+1):
                # Check for direct contradictions using patterns
                for neg_pattern, pos_pattern in self.contradiction_patterns:
                    # Check text1 negative vs text2 positive
                    neg_matches1 = re.findall(neg_pattern, text1, re.IGNORECASE)
                    pos_matches2 = re.findall(pos_pattern, text2, re.IGNORECASE)
                    
                    if neg_matches1 and pos_matches2:
                        contradictions.append({
                            'source_indices': [i, j],
                            'type': 'direct_contradiction',
                            'negative_text': neg_matches1[0],
                            'positive_text': pos_matches2[0],
                            'direction': 'text1_neg_text2_pos'
                        })
                    
                    # Check text2 negative vs text1 positive (reverse)
                    neg_matches2 = re.findall(neg_pattern, text2, re.IGNORECASE)
                    pos_matches1 = re.findall(pos_pattern, text1, re.IGNORECASE)
                    
                    if neg_matches2 and pos_matches1:
                        contradictions.append({
                            'source_indices': [i, j],
                            'type': 'direct_contradiction',
                            'negative_text': neg_matches2[0],
                            'positive_text': pos_matches1[0],
                            'direction': 'text2_neg_text1_pos'
                        })
        
        return contradictions
    
    def detect_inconsistencies(
        self,
        search_results: List[Union[SearchResult, Dict[str, Any]]],
        response_text: str
    ) -> List[Inconsistency]:
        """
        Detect various types of inconsistencies across documents
        
        Args:
            search_results: Search results from multiple documents
            response_text: Generated response text
            
        Returns:
            List of detected inconsistencies
        """
        inconsistencies = []
        
        if not search_results:
            return inconsistencies
        
        # Group results by document
        doc_groups = {}
        for result in search_results:
            result_data = self._extract_result_data(result)
            doc_id = result_data['document_id']
            if doc_id not in doc_groups:
                doc_groups[doc_id] = []
            doc_groups[doc_id].append(result)
        
        # Check for contradictory information (requires multiple documents)
        if len(search_results) >= 2:
            contradictions = self._find_contradictory_statements(doc_groups)
            inconsistencies.extend(contradictions)
        
        # Check for version conflicts (requires multiple documents)
        if len(search_results) >= 2:
            version_conflicts = self._find_version_conflicts(doc_groups)
            inconsistencies.extend(version_conflicts)
        
        # Check for incomplete information (can work with single document)
        incomplete_info = self._find_incomplete_information(doc_groups, response_text)
        inconsistencies.extend(incomplete_info)
        
        # Check for outdated information (can work with single document)
        outdated_info = self._find_outdated_information(doc_groups)
        inconsistencies.extend(outdated_info)
        
        return inconsistencies
    
    def _find_contradictory_statements(self, doc_groups: Dict[str, List[Union[SearchResult, Dict[str, Any]]]]) -> List[Inconsistency]:
        """Find contradictory statements between documents"""
        inconsistencies = []
        doc_ids = list(doc_groups.keys())
        
        for i, doc_id1 in enumerate(doc_ids):
            for doc_id2 in doc_ids[i+1:]:
                # Compare content between document groups
                texts1 = [self._extract_result_data(result)['chunk_text'] for result in doc_groups[doc_id1]]
                texts2 = [self._extract_result_data(result)['chunk_text'] for result in doc_groups[doc_id2]]
                
                contradictions = self._detect_contradictions(texts1 + texts2)
                
                if contradictions:
                    doc_names = [
                        doc_groups[doc_id1][0].metadata.get('document_name', doc_id1),
                        doc_groups[doc_id2][0].metadata.get('document_name', doc_id2)
                    ]
                    
                    inconsistency = Inconsistency(
                        type=InconsistencyType.CONTRADICTORY,
                        description=f"Contradictory statements found between {doc_names[0]} and {doc_names[1]}",
                        affected_documents=[doc_id1, doc_id2],
                        severity="high",
                        details={
                            'contradictions': contradictions,
                            'document_names': doc_names
                        }
                    )
                    inconsistencies.append(inconsistency)
        
        return inconsistencies
    
    def _find_version_conflicts(self, doc_groups: Dict[str, List[Union[SearchResult, Dict[str, Any]]]]) -> List[Inconsistency]:
        """Find conflicts between different versions of documents"""
        inconsistencies = []
        
        # Group by normalized document name to find different versions
        name_groups = {}
        for doc_id, results in doc_groups.items():
            if results:
                doc_name = results[0].metadata.get('document_name', '')
                # Extract base name (remove version indicators and file extensions)
                base_name = doc_name.lower()
                # Remove file extensions
                base_name = re.sub(r'\.(pdf|docx?|txt|xlsx?)$', '', base_name)
                # Remove version patterns like _v1, _v2.1, etc.
                base_name = re.sub(r'_v?\d+(\.\d+)*$', '', base_name)
                
                if base_name not in name_groups:
                    name_groups[base_name] = []
                name_groups[base_name].append((doc_id, results))
        
        # Check for conflicts between versions
        for base_name, doc_list in name_groups.items():
            if len(doc_list) > 1:
                # Multiple versions found
                versions = []
                for doc_id, results in doc_list:
                    version = results[0].metadata.get('version', 1)
                    versions.append((doc_id, version, results))
                
                # Sort by version
                versions.sort(key=lambda x: x[1], reverse=True)
                
                # Check if non-latest versions are being used
                latest_version = versions[0][1]
                for doc_id, version, results in versions[1:]:
                    if any(not self._extract_result_data(result)['metadata'].get('is_latest_version', True) for result in results):
                        doc_name = self._extract_result_data(results[0])['metadata'].get('document_name', doc_id)
                        
                        inconsistency = Inconsistency(
                            type=InconsistencyType.CONFLICTING_VERSIONS,
                            description=f"Using outdated version {version} of {base_name} (latest: {latest_version})",
                            affected_documents=[doc_id],
                            severity="medium",
                            details={
                                'base_name': base_name,
                                'current_version': version,
                                'latest_version': latest_version,
                                'document_name': doc_name
                            }
                        )
                        inconsistencies.append(inconsistency)
        
        return inconsistencies
    
    def _find_incomplete_information(
        self,
        doc_groups: Dict[str, List[Union[SearchResult, Dict[str, Any]]]],
        response_text: str
    ) -> List[Inconsistency]:
        """Find cases where information appears incomplete"""
        inconsistencies = []
        
        # Check for incomplete indicators in response
        incomplete_indicators = [
            "partial", "incomplete", "limited information", "not fully specified",
            "additional details needed", "see also", "refer to", "contact",
            "for more information", "details not provided"
        ]
        
        response_lower = response_text.lower()
        found_indicators = [ind for ind in incomplete_indicators if ind in response_lower]
        
        if found_indicators:
            affected_docs = list(doc_groups.keys())
            
            inconsistency = Inconsistency(
                type=InconsistencyType.INCOMPLETE,
                description="Response indicates incomplete information available",
                affected_documents=affected_docs,
                severity="medium",
                details={
                    'indicators_found': found_indicators,
                    'response_excerpt': response_text[:200] + "..." if len(response_text) > 200 else response_text
                }
            )
            inconsistencies.append(inconsistency)
        
        return inconsistencies
    
    def _find_outdated_information(self, doc_groups: Dict[str, List[Union[SearchResult, Dict[str, Any]]]]) -> List[Inconsistency]:
        """Find potentially outdated information"""
        inconsistencies = []
        current_time = datetime.now()
        
        for doc_id, results in doc_groups.items():
            if not results:
                continue
            
            # Check document age
            doc_date = results[0].metadata.get('upload_date') or results[0].metadata.get('created_at')
            
            if doc_date:
                if isinstance(doc_date, str):
                    try:
                        doc_date = datetime.fromisoformat(doc_date.replace('Z', '+00:00'))
                    except:
                        continue
                
                days_old = (current_time - doc_date).days
                
                # Flag documents older than 2 years as potentially outdated
                if days_old > 730:
                    doc_name = results[0].metadata.get('document_name', doc_id)
                    
                    inconsistency = Inconsistency(
                        type=InconsistencyType.OUTDATED,
                        description=f"Document {doc_name} is {days_old} days old and may be outdated",
                        affected_documents=[doc_id],
                        severity="low" if days_old < 1095 else "medium",  # 3 years = medium severity
                        details={
                            'document_name': doc_name,
                            'days_old': days_old,
                            'last_updated': doc_date.isoformat()
                        }
                    )
                    inconsistencies.append(inconsistency)
        
        return inconsistencies    

    def generate_audit_citations(
        self,
        search_results: List[Union[SearchResult, Dict[str, Any]]],
        confidence_scores: List[float]
    ) -> List[AuditCitation]:
        """
        Generate audit-ready citations with complete source information
        
        Args:
            search_results: Search results used for response
            confidence_scores: Confidence scores for each source
            
        Returns:
            List of formatted audit citations
        """
        citations = []
        
        for i, (result, confidence) in enumerate(zip(search_results, confidence_scores)):
            result_data = self._extract_result_data(result)
            # Generate unique citation ID
            citation_content = f"{result_data['document_id']}_{result_data['metadata'].get('version', 1)}_{i}"
            citation_id = hashlib.md5(citation_content.encode()).hexdigest()[:8]
            
            # Extract document information
            doc_name = result_data['metadata'].get('document_name', f"Document_{result_data['document_id']}")
            doc_version = result_data['metadata'].get('version', 1)
            page_numbers = result_data['metadata'].get('page_numbers', [])
            if isinstance(page_numbers, int):
                page_numbers = [page_numbers]
            
            # Extract section references from chunk text
            section_refs = self._extract_section_references(result_data['chunk_text'])
            
            # Get document metadata
            last_modified = result_data['metadata'].get('upload_date') or result_data['metadata'].get('created_at')
            if isinstance(last_modified, str):
                try:
                    last_modified = datetime.fromisoformat(last_modified.replace('Z', '+00:00'))
                except:
                    last_modified = None
            
            checksum = result_data['metadata'].get('checksum')
            
            # Format citation according to audit standards
            formatted_citation = self._format_audit_citation(
                doc_name, doc_version, page_numbers, section_refs, last_modified, citation_id
            )
            
            citation = AuditCitation(
                citation_id=citation_id,
                document_name=doc_name,
                document_version=doc_version,
                page_numbers=page_numbers,
                section_references=section_refs,
                confidence=confidence,
                last_modified=last_modified,
                checksum=checksum,
                formatted_citation=formatted_citation
            )
            
            citations.append(citation)
        
        return citations
    
    def _extract_section_references(self, chunk_text: str) -> List[str]:
        """Extract section references from document text"""
        section_patterns = [
            r'Section\s+(\d+(?:\.\d+)*)',
            r'§\s*(\d+(?:\.\d+)*)',
            r'Article\s+(\d+(?:\.\d+)*)',
            r'Chapter\s+(\d+(?:\.\d+)*)',
            r'Part\s+(\d+(?:\.\d+)*)',
            r'Clause\s+(\d+(?:\.\d+)*)'
        ]
        
        sections = []
        for pattern in section_patterns:
            matches = re.findall(pattern, chunk_text, re.IGNORECASE)
            for match in matches:
                sections.append(f"Section {match}")
        
        # Remove duplicates while preserving order
        seen = set()
        unique_sections = []
        for section in sections:
            if section not in seen:
                seen.add(section)
                unique_sections.append(section)
        
        return unique_sections[:5]  # Limit to 5 most relevant sections
    
    def _format_audit_citation(
        self,
        doc_name: str,
        doc_version: int,
        page_numbers: List[int],
        section_refs: List[str],
        last_modified: Optional[datetime],
        citation_id: str
    ) -> str:
        """Format citation according to audit documentation standards"""
        
        # Base citation with document name and version
        citation = f"{doc_name} (v{doc_version})"
        
        # Add page numbers if available
        if page_numbers:
            if len(page_numbers) == 1:
                citation += f", p. {page_numbers[0]}"
            elif len(page_numbers) <= 3:
                citation += f", pp. {', '.join(map(str, page_numbers))}"
            else:
                citation += f", pp. {page_numbers[0]}-{page_numbers[-1]}"
        
        # Add section references if available
        if section_refs:
            citation += f", {', '.join(section_refs)}"
        
        # Add last modified date if available
        if last_modified:
            date_str = last_modified.strftime("%Y-%m-%d")
            citation += f", last modified {date_str}"
        
        # Add citation ID for tracking
        citation += f" [Ref: {citation_id}]"
        
        return citation
    
    def get_confidence_level(self, confidence_score: float) -> ConfidenceLevel:
        """Convert numeric confidence score to categorical level"""
        if confidence_score >= 0.8:
            return ConfidenceLevel.HIGH
        elif confidence_score >= 0.6:
            return ConfidenceLevel.MEDIUM
        elif confidence_score >= 0.4:
            return ConfidenceLevel.LOW
        else:
            return ConfidenceLevel.VERY_LOW
    
    def generate_confidence_explanation(
        self,
        confidence_factors: ConfidenceFactors,
        inconsistencies: List[Inconsistency]
    ) -> str:
        """Generate human-readable explanation of confidence score"""
        
        explanations = []
        
        # Source relevance
        if confidence_factors.source_relevance >= 0.8:
            explanations.append("High relevance of source documents")
        elif confidence_factors.source_relevance >= 0.6:
            explanations.append("Moderate relevance of source documents")
        else:
            explanations.append("Limited relevance of available source documents")
        
        # Source count
        if confidence_factors.source_count_factor >= 0.8:
            explanations.append("Good diversity and number of sources")
        elif confidence_factors.source_count_factor >= 0.6:
            explanations.append("Adequate number of sources")
        else:
            explanations.append("Limited number of source documents")
        
        # Consistency
        if confidence_factors.consistency_factor < 0.8:
            explanations.append("Some inconsistencies detected between sources")
        
        # Uncertainty
        if confidence_factors.uncertainty_factor < 0.8:
            explanations.append("Response contains uncertainty indicators")
        
        # Recency
        if confidence_factors.recency_factor < 0.6:
            explanations.append("Some source documents may be outdated")
        
        # Inconsistencies
        if inconsistencies:
            high_severity = [inc for inc in inconsistencies if inc.severity == "high"]
            if high_severity:
                explanations.append(f"{len(high_severity)} high-severity inconsistencies found")
            else:
                explanations.append(f"{len(inconsistencies)} inconsistencies detected")
        
        if not explanations:
            explanations.append("All confidence factors are within acceptable ranges")
        
        return "; ".join(explanations)


# Global service instance
confidence_service = ConfidenceService()