"""
Query Processing Service using Google Vertex AI Gemini model
"""
import logging
from typing import List, Optional, Dict, Any, Tuple
import asyncio
from datetime import datetime
import json

from google.cloud import aiplatform
from google.cloud.aiplatform import gapic
import vertexai
from vertexai.generative_models import GenerativeModel, Part, SafetySetting, HarmCategory

from app.core.config import get_settings
from app.services.vector_service import vector_service
from app.services.embedding_service import embedding_service
from app.services.confidence_service import confidence_service
from app.schemas.vector import SearchResult
from app.schemas.audit_log import DocumentSource
from app.schemas.confidence import (
    EnhancedDocumentSource, 
    ConfidenceAnalysisResult, 
    EnhancedQueryResponse,
    ConfidenceFactorsSchema,
    InconsistencySchema,
    AuditCitationSchema
)

logger = logging.getLogger(__name__)


class QueryProcessingService:
    """Service for processing queries using Google Vertex AI Gemini model"""
    
    def __init__(self):
        """Initialize the query processing service"""
        self.settings = get_settings()
        self.model_name = self.settings.gemini_model_name
        self.location = self.settings.vertex_ai_location
        self.model: Optional[GenerativeModel] = None
        self.initialized = False
        
        # Query processing parameters
        self.max_context_length = 32000  # Gemini 1.5 Pro context window
        self.max_search_results = 10
        self.confidence_threshold = 0.3
        
        # Safety settings for Gemini
        self.safety_settings = [
            SafetySetting(
                category=HarmCategory.HARM_CATEGORY_HATE_SPEECH,
                threshold=SafetySetting.HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE
            ),
            SafetySetting(
                category=HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT,
                threshold=SafetySetting.HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE
            ),
            SafetySetting(
                category=HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT,
                threshold=SafetySetting.HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE
            ),
            SafetySetting(
                category=HarmCategory.HARM_CATEGORY_HARASSMENT,
                threshold=SafetySetting.HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE
            ),
        ]
    
    def _initialize_vertex_ai(self) -> bool:
        """Initialize Vertex AI client and model"""
        if self.initialized:
            return True
        
        try:
            # Check if required configuration is available
            if not self.settings.google_cloud_project:
                logger.error("Google Cloud project not configured")
                return False
            
            # Initialize Vertex AI
            vertexai.init(
                project=self.settings.google_cloud_project,
                location=self.location
            )
            
            # Initialize the Gemini model
            self.model = GenerativeModel(
                model_name=self.model_name,
                safety_settings=self.safety_settings
            )
            
            self.initialized = True
            logger.info(f"Vertex AI initialized successfully with model: {self.model_name}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize Vertex AI: {str(e)}")
            return False
    
    def _build_audit_prompt(
        self, 
        query: str, 
        context_chunks: List[SearchResult],
        framework: Optional[str] = None
    ) -> str:
        """
        Build audit-specific prompt for Gemini model
        
        Args:
            query: User's question
            context_chunks: Relevant document chunks from semantic search
            framework: Optional compliance framework (SOX, ISO, GDPR, etc.)
            
        Returns:
            Formatted prompt for the AI model
        """
        # Base system prompt for audit context
        system_prompt = """You are an expert audit assistant specializing in compliance and regulatory documentation analysis. Your role is to provide accurate, well-sourced answers to audit-related questions based EXCLUSIVELY on the user's uploaded documents.

CRITICAL INSTRUCTIONS:
1. Answer questions based ONLY on the provided document context from the user's uploaded files
2. Be SPECIFIC and DETAILED - include exact quotes, numbers, percentages, and findings from the documents
3. Provide precise citations with document names, sections, and page numbers when available
4. If information is incomplete or contradictory across documents, clearly state this with specifics
5. Maintain a professional, audit-ready tone with actionable insights
6. Structure responses for easy verification by auditors
7. If no relevant information is found in the uploaded documents, clearly state this rather than providing general knowledge

RESPONSE FORMAT:
- Provide a clear, direct answer with specific details from the documents
- Include exact document references, quotes, and data points
- Cite specific sections, findings, recommendations, or requirements mentioned
- Note any gaps, inconsistencies, or areas requiring further investigation
- End with a confidence assessment based on the completeness of information in the uploaded documents

IMPORTANT: Base your response ONLY on the user's uploaded documents. Do not use general knowledge or information from other sources."""

        # Add framework-specific context if provided
        if framework:
            framework_context = f"\nCOMPLIANCE FRAMEWORK: {framework}\nEnsure your response addresses {framework} compliance requirements and standards."
            system_prompt += framework_context
        
        # Build context from search results
        context_sections = []
        for i, chunk in enumerate(context_chunks, 1):
            # Handle both SearchResult objects and dictionaries
            if hasattr(chunk, 'metadata'):
                # SearchResult object
                metadata = chunk.metadata
                doc_id = chunk.document_id
                chunk_text = chunk.chunk_text
                similarity_score = chunk.similarity_score
            else:
                # Dictionary format
                metadata = chunk.get('metadata', {})
                doc_id = chunk.get('document_id', '')
                chunk_text = chunk.get('chunk_text', '')
                similarity_score = chunk.get('similarity_score', 0.0)
            
            doc_name = metadata.get('document_name', f"Document {doc_id}")
            page_info = ""
            if 'page' in metadata:
                page_info = f" (Page {metadata['page']})"
            
            context_section = f"""
DOCUMENT {i}: {doc_name}{page_info}
Relevance Score: {similarity_score:.2f}
Content: {chunk_text}
---"""
            context_sections.append(context_section)
        
        # Combine all parts
        full_prompt = f"""{system_prompt}

DOCUMENT CONTEXT:
{''.join(context_sections)}

QUESTION: {query}

Please provide a comprehensive answer based on the document context above."""
        
        return full_prompt
    
    def _extract_document_sources(
        self, 
        context_chunks: List[SearchResult],
        response_text: str
    ) -> List[DocumentSource]:
        """
        Extract document sources from context chunks and AI response
        
        Args:
            context_chunks: Original search results used for context
            response_text: AI model response text
            
        Returns:
            List of DocumentSource objects for audit trail
        """
        sources = []
        
        for chunk in context_chunks:
            # Handle both SearchResult objects and dictionaries
            if hasattr(chunk, 'metadata'):
                # SearchResult object
                metadata = chunk.metadata
                doc_id = chunk.document_id
                chunk_text = chunk.chunk_text
                similarity_score = chunk.similarity_score
            else:
                # Dictionary format
                metadata = chunk.get('metadata', {})
                doc_id = chunk.get('document_id', '')
                chunk_text = chunk.get('chunk_text', '')
                similarity_score = chunk.get('similarity_score', 0.0)
            
            # Extract document metadata
            doc_name = metadata.get('document_name', f"Document {doc_id}")
            # Clean up document name encoding issues
            doc_name = self._clean_document_name(doc_name)
            doc_version = metadata.get('version', 1)
            page_numbers = []
            
            if 'page' in metadata:
                page_numbers.append(metadata['page'])
            
            # Create cleaner relevant sections
            relevant_sections = self._create_clean_citation(chunk_text, metadata)
            
            # Create document source
            source = DocumentSource(
                document_id=doc_id,
                document_name=doc_name,
                document_version=doc_version,
                relevant_sections=relevant_sections,
                page_numbers=page_numbers,
                confidence=similarity_score
            )
            sources.append(source)
        
        return sources
    
    def _create_clean_citation(self, chunk_text: str, metadata: dict) -> List[str]:
        """
        Create clean, readable citations from chunk text and metadata
        
        Args:
            chunk_text: Raw chunk text from document
            metadata: Document metadata
            
        Returns:
            List of clean citation strings
        """
        citations = []
        
        # Get basic info
        chunk_index = metadata.get('chunk_index', 0)
        
        # For spreadsheet files, try to extract meaningful content
        if chunk_text and any(ext in metadata.get('document_name', '').lower() for ext in ['.xlsx', '.xls', '.csv']):
            # Try to extract key information from spreadsheet data
            lines = chunk_text.split('\n')
            meaningful_lines = []
            
            for line in lines:
                line = line.strip()
                # Skip sheet names and very short lines
                if line and len(line) > 15 and not line.startswith('Sheet:'):
                    # Clean up common spreadsheet artifacts
                    line = line.replace('|', ' | ')
                    # Look for structured data patterns
                    if any(keyword in line.lower() for keyword in ['action', 'finding', 'recommendation', 'issue', 'risk', 'control', 'requirement']):
                        if len(line) > 120:
                            line = line[:117] + "..."
                        meaningful_lines.append(line)
                    elif len(meaningful_lines) < 2:  # Include first few lines if no keywords found
                        if len(line) > 100:
                            line = line[:97] + "..."
                        meaningful_lines.append(line)
                
                if len(meaningful_lines) >= 2:  # Limit to 2 meaningful lines
                    break
            
            if meaningful_lines:
                # Create a single, clean citation
                main_content = meaningful_lines[0]
                citations.append(f"Reference: {main_content}")
            else:
                citations.append(f"Data table reference (Section {chunk_index + 1})")
        
        # For PDF and text files
        elif chunk_text:
            # Extract first meaningful sentence or paragraph
            clean_text = chunk_text.replace('\n', ' ').replace('\r', ' ')
            # Remove extra whitespace
            clean_text = ' '.join(clean_text.split())
            
            sentences = clean_text.split('. ')
            if sentences:
                first_sentence = sentences[0].strip()
                if len(first_sentence) > 120:
                    first_sentence = first_sentence[:117] + "..."
                elif len(sentences) > 1 and len(first_sentence) < 60:
                    # If first sentence is too short, add the second one
                    second_sentence = sentences[1].strip()
                    combined = f"{first_sentence}. {second_sentence}"
                    if len(combined) > 120:
                        combined = combined[:117] + "..."
                    first_sentence = combined
                
                citations.append(f"Reference: {first_sentence}")
        
        # Fallback
        if not citations:
            citations.append(f"Document reference (Section {chunk_index + 1})")
        
        return citations
    
    def _clean_document_name(self, doc_name: str) -> str:
        """
        Clean up document name encoding issues
        
        Args:
            doc_name: Original document name
            
        Returns:
            Cleaned document name
        """
        if not doc_name:
            return doc_name
        
        # Fix common encoding issues
        replacements = {
            'â': '–',  # En dash
            'â': '—',  # Em dash
            'â': '"',  # Left double quote
            'â': '"',  # Right double quote
            'â': ''',  # Left single quote
            'â': ''',  # Right single quote
            'â¢': '•',  # Bullet point
            'â¦': '…',  # Ellipsis
        }
        
        cleaned_name = doc_name
        for old, new in replacements.items():
            cleaned_name = cleaned_name.replace(old, new)
        
        return cleaned_name
    
    def _calculate_response_confidence(
        self, 
        context_chunks: List[SearchResult],
        response_text: str
    ) -> float:
        """
        Calculate confidence score for the response
        
        Args:
            context_chunks: Search results used for context
            response_text: AI model response
            
        Returns:
            Confidence score between 0.0 and 1.0
        """
        if not context_chunks or not response_text:
            return 0.0
        
        # Base confidence on search result quality
        similarities = []
        for chunk in context_chunks:
            if hasattr(chunk, 'similarity_score'):
                similarities.append(chunk.similarity_score)
            else:
                similarities.append(chunk.get('similarity_score', 0.0))
        avg_similarity = sum(similarities) / len(similarities) if similarities else 0.0
        
        # Adjust based on response characteristics
        confidence_factors = []
        
        # Factor 1: Average similarity of source documents
        confidence_factors.append(avg_similarity)
        
        # Factor 2: Number of sources (more sources = higher confidence, up to a point)
        source_factor = min(len(context_chunks) / 5.0, 1.0)  # Normalize to max of 5 sources
        confidence_factors.append(source_factor)
        
        # Factor 3: Response length (very short responses might indicate insufficient info)
        length_factor = min(len(response_text) / 500.0, 1.0)  # Normalize to 500 chars
        confidence_factors.append(length_factor)
        
        # Factor 4: Check for uncertainty indicators in response
        uncertainty_phrases = [
            "not clear", "unclear", "insufficient information", "cannot determine",
            "may be", "might be", "possibly", "appears to", "seems to"
        ]
        
        uncertainty_count = sum(1 for phrase in uncertainty_phrases if phrase.lower() in response_text.lower())
        uncertainty_factor = max(0.0, 1.0 - (uncertainty_count * 0.2))
        confidence_factors.append(uncertainty_factor)
        
        # Calculate weighted average
        weights = [0.4, 0.2, 0.2, 0.2]  # Prioritize similarity score
        final_confidence = sum(factor * weight for factor, weight in zip(confidence_factors, weights))
        
        return min(max(final_confidence, 0.0), 1.0)  # Ensure between 0 and 1
    
    async def process_query(
        self, 
        query: str, 
        session_id: str,
        user_id: str,
        framework: Optional[str] = None,
        document_ids: Optional[List[str]] = None,
        top_k: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Process a query using semantic search and Gemini AI
        
        Args:
            query: User's question
            session_id: Session identifier for conversation tracking
            user_id: User identifier for audit logging
            framework: Optional compliance framework context
            document_ids: Optional list of specific documents to search
            top_k: Number of search results to use for context
            
        Returns:
            Dictionary containing response, sources, and metadata
        """
        start_time = datetime.now()
        
        try:
            # Initialize Vertex AI if needed
            if not self._initialize_vertex_ai():
                # Provide a mock response when AI service is not available
                mock_response = f"Thank you for your question: '{query}'. The AI service is currently not configured, but I can see you're asking about audit-related topics. Please ensure Google Cloud credentials are properly configured to enable full AI-powered responses."
                
                return {
                    "success": True,
                    "response": mock_response,
                    "sources": [],
                    "confidence": 0.1,  # Low confidence for mock response
                    "response_time": 0.1,
                    "query": query,
                    "session_id": session_id,
                    "user_id": user_id,
                    "framework": framework or "general"
                }
            
            # Perform semantic search to get relevant context
            top_k = top_k or self.max_search_results
            search_results = vector_service.semantic_search(
                query_text=query,
                top_k=top_k,
                document_ids=document_ids,
                similarity_threshold=self.confidence_threshold,
                user_id=user_id
            )
            
            if not search_results:
                return {
                    "success": True,
                    "response": "I couldn't find any relevant information in the available documents to answer your question. Please ensure that relevant documents have been uploaded and processed.",
                    "sources": [],
                    "confidence": 0.0,
                    "response_time": (datetime.now() - start_time).total_seconds(),
                    "query": query,
                    "session_id": session_id,
                    "user_id": user_id,
                    "framework": framework
                }
            
            # Build prompt with context
            prompt = self._build_audit_prompt(query, search_results, framework)
            
            # Generate response using Gemini
            try:
                response = self.model.generate_content(
                    prompt,
                    generation_config={
                        "temperature": 0.1,  # Low temperature for consistent, factual responses
                        "top_p": 0.8,
                        "top_k": 40,
                        "max_output_tokens": 2048,
                    }
                )
                
                response_text = response.text
                
            except Exception as e:
                logger.error(f"Gemini API error: {str(e)}")
                return {
                    "success": False,
                    "error": f"AI model error: {str(e)}",
                    "response": "I encountered an error while processing your query. Please try again or contact support if the issue persists.",
                    "sources": [],
                    "confidence": 0.0,
                    "response_time": (datetime.now() - start_time).total_seconds(),
                    "query": query,
                    "session_id": session_id,
                    "user_id": user_id,
                    "framework": framework
                }
            
            # Extract sources and calculate confidence
            sources = self._extract_document_sources(search_results, response_text)
            confidence = self._calculate_response_confidence(search_results, response_text)
            
            response_time = (datetime.now() - start_time).total_seconds()
            
            return {
                "success": True,
                "response": response_text,
                "sources": sources,
                "confidence": confidence,
                "response_time": response_time,
                "query": query,
                "session_id": session_id,
                "user_id": user_id,
                "framework": framework,
                "search_results_count": len(search_results)
            }
            
        except Exception as e:
            logger.error(f"Query processing failed: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "response": "An unexpected error occurred while processing your query. Please try again.",
                "sources": [],
                "confidence": 0.0,
                "response_time": (datetime.now() - start_time).total_seconds(),
                "query": query,
                "session_id": session_id,
                "user_id": user_id,
                "framework": framework
            }
    
    async def process_enhanced_query(
        self, 
        query: str, 
        session_id: str,
        user_id: str,
        framework: Optional[str] = None,
        document_ids: Optional[List[str]] = None,
        top_k: Optional[int] = None
    ) -> EnhancedQueryResponse:
        """
        Process a query with enhanced confidence scoring and source attribution
        
        Args:
            query: User's question
            session_id: Session identifier for conversation tracking
            user_id: User identifier for audit logging
            framework: Optional compliance framework context
            document_ids: Optional list of specific documents to search
            top_k: Number of search results to use for context
            
        Returns:
            Enhanced query response with detailed confidence analysis
        """
        start_time = datetime.now()
        
        try:
            # Initialize Vertex AI if needed
            if not self._initialize_vertex_ai():
                mock_response = f"Thank you for your question: '{query}'. The AI service is currently not configured, but I can see you're asking about audit-related topics. Please ensure Google Cloud credentials are properly configured to enable full AI-powered responses."
                
                return EnhancedQueryResponse(
                    success=True,
                    response=mock_response,
                    sources=[],
                    confidence_analysis=ConfidenceAnalysisResult(
                        overall_confidence=0.1,
                        confidence_level="very_low",
                        confidence_factors=ConfidenceFactorsSchema(
                            source_relevance=0.0,
                            source_count_factor=0.0,
                            response_completeness=0.1,
                            uncertainty_factor=1.0,
                            consistency_factor=0.0,
                            recency_factor=0.0,
                            authority_factor=0.0,
                            overall_confidence=0.0
                        ),
                        inconsistencies=[],
                        explanation="Service initialization failed"
                    ),
                    response_time=0.0,
                    query=query,
                    session_id=session_id,
                    user_id=user_id,
                    framework=framework
                )
            
            # Perform semantic search to get relevant context
            top_k = top_k or self.max_search_results
            search_results = vector_service.semantic_search(
                query_text=query,
                top_k=top_k,
                document_ids=document_ids,
                similarity_threshold=self.confidence_threshold,
                user_id=user_id
            )
            
            if not search_results:
                return EnhancedQueryResponse(
                    success=True,
                    response="I couldn't find any relevant information in the available documents to answer your question. Please ensure that relevant documents have been uploaded and processed.",
                    sources=[],
                    confidence_analysis=ConfidenceAnalysisResult(
                        overall_confidence=0.0,
                        confidence_level="very_low",
                        confidence_factors=ConfidenceFactorsSchema(
                            source_relevance=0.0,
                            source_count_factor=0.0,
                            response_completeness=0.0,
                            uncertainty_factor=0.0,
                            consistency_factor=0.0,
                            recency_factor=0.0,
                            authority_factor=0.0,
                            overall_confidence=0.0
                        ),
                        inconsistencies=[],
                        explanation="No relevant documents found"
                    ),
                    response_time=(datetime.now() - start_time).total_seconds(),
                    query=query,
                    session_id=session_id,
                    user_id=user_id,
                    framework=framework
                )
            
            # Build prompt with context
            prompt = self._build_audit_prompt(query, search_results, framework)
            
            # Generate response using Gemini
            try:
                response = self.model.generate_content(
                    prompt,
                    generation_config={
                        "temperature": 0.1,  # Low temperature for consistent, factual responses
                        "top_p": 0.8,
                        "top_k": 40,
                        "max_output_tokens": 2048,
                    }
                )
                
                response_text = response.text
                
            except Exception as e:
                logger.error(f"Gemini API error: {str(e)}")
                return EnhancedQueryResponse(
                    success=False,
                    error=f"AI model error: {str(e)}",
                    response="I encountered an error while processing your query. Please try again or contact support if the issue persists.",
                    sources=[],
                    confidence_analysis=ConfidenceAnalysisResult(
                        overall_confidence=0.0,
                        confidence_level="very_low",
                        confidence_factors=ConfidenceFactorsSchema(
                            source_relevance=0.0,
                            source_count_factor=0.0,
                            response_completeness=0.0,
                            uncertainty_factor=0.0,
                            consistency_factor=0.0,
                            recency_factor=0.0,
                            authority_factor=0.0,
                            overall_confidence=0.0
                        ),
                        inconsistencies=[],
                        explanation="AI model processing failed"
                    ),
                    response_time=(datetime.now() - start_time).total_seconds(),
                    query=query,
                    session_id=session_id,
                    user_id=user_id,
                    framework=framework
                )
            
            # Calculate enhanced confidence scores
            overall_confidence, confidence_factors = confidence_service.calculate_confidence_score(
                search_results, response_text, query, framework
            )
            
            # Detect inconsistencies
            inconsistencies = confidence_service.detect_inconsistencies(search_results, response_text)
            
            # Generate audit citations
            source_confidences = []
            for result in search_results:
                if hasattr(result, 'similarity_score'):
                    source_confidences.append(result.similarity_score)
                else:
                    source_confidences.append(result.get('similarity_score', 0.0))
            citations = confidence_service.generate_audit_citations(search_results, source_confidences)
            
            # Create enhanced document sources
            enhanced_sources = []
            for result, citation in zip(search_results, citations):
                # Handle both SearchResult objects and dictionaries
                if hasattr(result, 'metadata'):
                    # SearchResult object
                    metadata = result.metadata
                    doc_id = result.document_id
                    chunk_text = result.chunk_text
                    similarity_score = result.similarity_score
                else:
                    # Dictionary format
                    metadata = result.get('metadata', {})
                    doc_id = result.get('document_id', '')
                    chunk_text = result.get('chunk_text', '')
                    similarity_score = result.get('similarity_score', 0.0)
                
                enhanced_source = EnhancedDocumentSource(
                    document_id=doc_id,
                    document_name=metadata.get('document_name', f"Document_{doc_id}"),
                    document_version=metadata.get('version', 1),
                    relevant_sections=[chunk_text[:200] + "..." if len(chunk_text) > 200 else chunk_text],
                    page_numbers=metadata.get('page_numbers', []),
                    confidence=similarity_score,
                    citation=AuditCitationSchema(
                        citation_id=citation.citation_id,
                        document_name=citation.document_name,
                        document_version=citation.document_version,
                        page_numbers=citation.page_numbers,
                        section_references=citation.section_references,
                        confidence=citation.confidence,
                        last_modified=citation.last_modified,
                        checksum=citation.checksum,
                        formatted_citation=citation.formatted_citation
                    ),
                    metadata=metadata
                )
                enhanced_sources.append(enhanced_source)
            
            # Create confidence analysis result
            confidence_level = confidence_service.get_confidence_level(overall_confidence)
            explanation = confidence_service.generate_confidence_explanation(confidence_factors, inconsistencies)
            
            # Convert inconsistencies to schema format
            inconsistency_schemas = [
                InconsistencySchema(
                    type=inc.type,
                    description=inc.description,
                    affected_documents=inc.affected_documents,
                    severity=inc.severity,
                    details=inc.details
                ) for inc in inconsistencies
            ]
            
            confidence_analysis = ConfidenceAnalysisResult(
                overall_confidence=overall_confidence,
                confidence_level=confidence_level,
                confidence_factors=ConfidenceFactorsSchema(
                    source_relevance=confidence_factors.source_relevance,
                    source_count_factor=confidence_factors.source_count_factor,
                    response_completeness=confidence_factors.response_completeness,
                    uncertainty_factor=confidence_factors.uncertainty_factor,
                    consistency_factor=confidence_factors.consistency_factor,
                    recency_factor=confidence_factors.recency_factor,
                    authority_factor=confidence_factors.authority_factor,
                    overall_confidence=overall_confidence
                ),
                inconsistencies=inconsistency_schemas,
                explanation=explanation,
                recommendations=self._generate_recommendations(confidence_factors, inconsistencies)
            )
            
            response_time = (datetime.now() - start_time).total_seconds()
            
            return EnhancedQueryResponse(
                success=True,
                response=response_text,
                sources=enhanced_sources,
                confidence_analysis=confidence_analysis,
                response_time=response_time,
                query=query,
                session_id=session_id,
                user_id=user_id,
                framework=framework,
                search_results_count=len(search_results)
            )
            
        except Exception as e:
            logger.error(f"Enhanced query processing failed: {str(e)}")
            return EnhancedQueryResponse(
                success=False,
                error=str(e),
                response="An unexpected error occurred while processing your query. Please try again.",
                sources=[],
                confidence_analysis=ConfidenceAnalysisResult(
                    overall_confidence=0.0,
                    confidence_level="very_low",
                    confidence_factors=ConfidenceFactorsSchema(
                        source_relevance=0.0,
                        source_count_factor=0.0,
                        response_completeness=0.0,
                        uncertainty_factor=0.0,
                        consistency_factor=0.0,
                        recency_factor=0.0,
                        authority_factor=0.0,
                        overall_confidence=0.0
                    ),
                    inconsistencies=[],
                    explanation="Unexpected error occurred"
                ),
                response_time=(datetime.now() - start_time).total_seconds(),
                query=query,
                session_id=session_id,
                user_id=user_id,
                framework=framework
            )
    
    def _generate_recommendations(self, confidence_factors, inconsistencies) -> List[str]:
        """Generate recommendations based on confidence factors and inconsistencies"""
        recommendations = []
        
        if confidence_factors.source_relevance < 0.6:
            recommendations.append("Consider uploading more relevant documents or refining your query")
        
        if confidence_factors.source_count_factor < 0.6:
            recommendations.append("Additional supporting documents would improve confidence")
        
        if confidence_factors.recency_factor < 0.6:
            recommendations.append("Consider updating older documents to improve recency")
        
        if confidence_factors.consistency_factor < 0.8:
            recommendations.append("Review documents for potential inconsistencies")
        
        if confidence_factors.authority_factor < 0.6:
            recommendations.append("Verify information with additional authoritative sources")
        
        if inconsistencies:
            high_severity = [inc for inc in inconsistencies if inc.severity == "high"]
            if high_severity:
                recommendations.append("Address high-severity inconsistencies before relying on this information")
            else:
                recommendations.append("Review and resolve detected inconsistencies")
        
        return recommendations

    async def process_batch_queries(
        self, 
        queries: List[str], 
        session_id: str,
        user_id: str,
        framework: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Process multiple queries in batch for efficiency
        
        Args:
            queries: List of questions to process
            session_id: Session identifier
            user_id: User identifier
            framework: Optional compliance framework
            
        Returns:
            List of query results
        """
        results = []
        
        for query in queries:
            result = await self.process_query(
                query=query,
                session_id=session_id,
                user_id=user_id,
                framework=framework
            )
            results.append(result)
        
        return results
    
    def get_service_status(self) -> Dict[str, Any]:
        """Get status information about the query service"""
        return {
            "initialized": self.initialized,
            "model_name": self.model_name,
            "google_cloud_project": self.settings.google_cloud_project,
            "max_context_length": self.max_context_length,
            "confidence_threshold": self.confidence_threshold
        }


# Global service instance
query_service = QueryProcessingService()