"""
Benchmarking and Comparative Analysis Service

This service handles:
- Response comparison against expected answers for standard questions
- Benchmarking system for incomplete or non-standard responses
- Improvement suggestion generation based on identified gaps
- Industry standard comparison and peer benchmarking capabilities
"""

import json
import re
from typing import List, Dict, Optional, Tuple, Any
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc
from datetime import datetime, timedelta

from app.models.benchmarking import (
    ResponseComparison as ResponseComparisonModel,
    BenchmarkResult as BenchmarkResultModel,
    ImprovementSuggestion as ImprovementSuggestionModel,
    IndustryBenchmark as IndustryBenchmarkModel,
    PeerBenchmark as PeerBenchmarkModel,
    BenchmarkReport as BenchmarkReportModel,
    ResponseAnalysis as ResponseAnalysisModel
)
from app.models.compliance import ComplianceFramework, AuditQuestion
from app.schemas.benchmarking import (
    ResponseComparison,
    BenchmarkResult,
    ImprovementSuggestion,
    ComprehensiveBenchmarkReport,
    IndustryBenchmark,
    PeerBenchmark,
    BenchmarkingRequest,
    ResponseAnalysis,
    BenchmarkType,
    CompletionLevel,
    ImprovementPriority
)
from app.schemas.compliance import Criticality

from sentence_transformers import SentenceTransformer
import numpy as np
import logging

logger = logging.getLogger(__name__)


class BenchmarkingService:
    """Service for comparative analysis and benchmarking"""
    
    def __init__(self):
        # Initialize sentence transformer for semantic analysis
        self.sentence_model = SentenceTransformer('all-MiniLM-L6-v2')
        
        # Industry benchmark data (in production, this would come from external sources)
        self.industry_benchmarks = self._load_industry_benchmarks()
        
        # Peer benchmark data (in production, this would be aggregated from peer organizations)
        self.peer_benchmarks = self._load_peer_benchmarks()
    
    async def compare_response_to_expected(
        self,
        db: Session,
        question_id: str,
        actual_response: str,
        framework_id: str
    ) -> ResponseComparison:
        """Compare actual response against expected answer elements"""
        try:
            # Get the question and its expected elements
            question = db.query(AuditQuestion).filter(
                AuditQuestion.id == question_id
            ).first()
            
            if not question:
                raise ValueError(f"Question with ID {question_id} not found")
            
            expected_elements = question.expected_elements
            
            # Analyze the response
            analysis = await self._analyze_response_content(
                actual_response, 
                expected_elements
            )
            
            # Calculate completion metrics
            completion_percentage = self._calculate_completion_percentage(
                analysis['matched_elements'],
                expected_elements
            )
            
            completion_level = self._determine_completion_level(completion_percentage)
            
            # Create comparison record
            comparison = ResponseComparisonModel(
                question_id=question_id,
                question_text=question.question,
                actual_response=actual_response,
                expected_elements=expected_elements,
                matched_elements=analysis['matched_elements'],
                missing_elements=analysis['missing_elements'],
                additional_elements=analysis['additional_elements'],
                completion_percentage=completion_percentage,
                completion_level=completion_level.value,
                confidence_score=analysis['confidence_score'],
                framework_id=framework_id
            )
            
            db.add(comparison)
            db.commit()
            db.refresh(comparison)
            
            return ResponseComparison.from_orm(comparison)
            
        except Exception as e:
            db.rollback()
            logger.error(f"Error comparing response to expected: {str(e)}")
            raise
    
    async def benchmark_against_industry_standards(
        self,
        db: Session,
        framework_id: str,
        category: str,
        organization_metrics: Dict[str, float],
        industry: str = "financial_services"
    ) -> List[BenchmarkResult]:
        """Benchmark organization metrics against industry standards"""
        try:
            benchmark_results = []
            
            # Get industry benchmarks for the category
            industry_benchmarks = db.query(IndustryBenchmarkModel).filter(
                and_(
                    IndustryBenchmarkModel.industry == industry,
                    IndustryBenchmarkModel.category == category
                )
            ).all()
            
            for metric_name, actual_value in organization_metrics.items():
                # Find matching industry benchmark
                industry_benchmark = next(
                    (ib for ib in industry_benchmarks if ib.metric_name == metric_name),
                    None
                )
                
                if industry_benchmark:
                    # Calculate variance and performance rating
                    benchmark_value = industry_benchmark.average_value
                    variance_percentage = ((actual_value - benchmark_value) / benchmark_value) * 100
                    
                    performance_rating = self._calculate_performance_rating(
                        actual_value,
                        industry_benchmark
                    )
                    
                    industry_percentile = self._calculate_percentile(
                        actual_value,
                        industry_benchmark
                    )
                    
                    # Create benchmark result
                    result = BenchmarkResultModel(
                        benchmark_type=BenchmarkType.INDUSTRY_STANDARD.value,
                        category=category,
                        metric_name=metric_name,
                        actual_value=actual_value,
                        benchmark_value=benchmark_value,
                        variance_percentage=variance_percentage,
                        performance_rating=performance_rating,
                        industry_percentile=industry_percentile,
                        framework_id=framework_id
                    )
                    
                    db.add(result)
                    benchmark_results.append(BenchmarkResult.from_orm(result))
            
            db.commit()
            return benchmark_results
            
        except Exception as e:
            db.rollback()
            logger.error(f"Error benchmarking against industry standards: {str(e)}")
            raise
    
    async def benchmark_against_peers(
        self,
        db: Session,
        framework_id: str,
        category: str,
        organization_metrics: Dict[str, float],
        peer_group: str = "mid_market",
        organization_size: str = "500-1000",
        industry_sector: str = "financial_services"
    ) -> List[BenchmarkResult]:
        """Benchmark organization metrics against peer organizations"""
        try:
            benchmark_results = []
            
            # Get peer benchmarks for the category
            peer_benchmarks = db.query(PeerBenchmarkModel).filter(
                and_(
                    PeerBenchmarkModel.peer_group == peer_group,
                    PeerBenchmarkModel.organization_size == organization_size,
                    PeerBenchmarkModel.industry_sector == industry_sector,
                    PeerBenchmarkModel.category == category
                )
            ).all()
            
            for metric_name, actual_value in organization_metrics.items():
                # Find matching peer benchmark
                peer_benchmark = next(
                    (pb for pb in peer_benchmarks if pb.metric_name == metric_name),
                    None
                )
                
                if peer_benchmark:
                    # Calculate variance and performance rating
                    benchmark_value = peer_benchmark.average_score
                    variance_percentage = ((actual_value - benchmark_value) / benchmark_value) * 100
                    
                    performance_rating = self._calculate_peer_performance_rating(
                        actual_value,
                        peer_benchmark
                    )
                    
                    # Create benchmark result
                    result = BenchmarkResultModel(
                        benchmark_type=BenchmarkType.PEER_COMPARISON.value,
                        category=category,
                        metric_name=metric_name,
                        actual_value=actual_value,
                        benchmark_value=benchmark_value,
                        variance_percentage=variance_percentage,
                        performance_rating=performance_rating,
                        framework_id=framework_id
                    )
                    
                    db.add(result)
                    benchmark_results.append(BenchmarkResult.from_orm(result))
            
            db.commit()
            return benchmark_results
            
        except Exception as e:
            db.rollback()
            logger.error(f"Error benchmarking against peers: {str(e)}")
            raise
    
    async def generate_improvement_suggestions(
        self,
        db: Session,
        framework_id: str,
        response_comparisons: List[ResponseComparison],
        benchmark_results: List[BenchmarkResult]
    ) -> List[ImprovementSuggestion]:
        """Generate improvement suggestions based on gaps and benchmarking results"""
        try:
            suggestions = []
            
            # Analyze response gaps
            for comparison in response_comparisons:
                if comparison.completion_level in [CompletionLevel.INCOMPLETE, CompletionLevel.PARTIAL]:
                    suggestion = await self._generate_response_improvement_suggestion(
                        db, framework_id, comparison
                    )
                    if suggestion:
                        suggestions.append(suggestion)
            
            # Analyze benchmark gaps
            for benchmark in benchmark_results:
                if benchmark.performance_rating in ["below_average", "poor"]:
                    suggestion = await self._generate_benchmark_improvement_suggestion(
                        db, framework_id, benchmark
                    )
                    if suggestion:
                        suggestions.append(suggestion)
            
            # Remove duplicates and prioritize
            unique_suggestions = self._deduplicate_suggestions(suggestions)
            prioritized_suggestions = self._prioritize_suggestions(unique_suggestions)
            
            # Save to database
            for suggestion in prioritized_suggestions:
                db.add(suggestion)
            
            db.commit()
            
            return [ImprovementSuggestion.from_orm(s) for s in prioritized_suggestions]
            
        except Exception as e:
            db.rollback()
            logger.error(f"Error generating improvement suggestions: {str(e)}")
            raise
    
    async def create_comprehensive_benchmark_report(
        self,
        db: Session,
        framework_id: str,
        benchmarking_request: BenchmarkingRequest
    ) -> ComprehensiveBenchmarkReport:
        """Create a comprehensive benchmarking analysis report"""
        try:
            framework = db.query(ComplianceFramework).filter(
                ComplianceFramework.id == framework_id
            ).first()
            
            if not framework:
                raise ValueError(f"Framework with ID {framework_id} not found")
            
            # Get recent response comparisons
            response_comparisons = db.query(ResponseComparisonModel).filter(
                ResponseComparisonModel.framework_id == framework_id
            ).order_by(desc(ResponseComparisonModel.created_at)).limit(100).all()
            
            # Get recent benchmark results
            benchmark_results = db.query(BenchmarkResultModel).filter(
                BenchmarkResultModel.framework_id == framework_id
            ).order_by(desc(BenchmarkResultModel.created_at)).limit(100).all()
            
            # Get improvement suggestions
            improvement_suggestions = db.query(ImprovementSuggestionModel).filter(
                ImprovementSuggestionModel.framework_id == framework_id
            ).order_by(desc(ImprovementSuggestionModel.created_at)).limit(50).all()
            
            # Calculate summary statistics
            total_questions = len(response_comparisons)
            complete_responses = len([r for r in response_comparisons if r.completion_level == "complete"])
            partial_responses = len([r for r in response_comparisons if r.completion_level == "partial"])
            incomplete_responses = len([r for r in response_comparisons if r.completion_level == "incomplete"])
            missing_responses = len([r for r in response_comparisons if r.completion_level == "missing"])
            
            # Calculate overall score
            if total_questions > 0:
                overall_score = sum(r.completion_percentage for r in response_comparisons) / total_questions
            else:
                overall_score = 0.0
            
            # Calculate category performance
            category_performance = self._calculate_category_performance(response_comparisons, framework)
            
            # Generate industry ranking and peer comparison summary
            industry_ranking = self._determine_industry_ranking(benchmark_results)
            peer_comparison_summary = self._generate_peer_comparison_summary(benchmark_results)
            
            # Create comprehensive report
            report = ComprehensiveBenchmarkReport(
                framework_id=framework_id,
                framework_name=framework.name,
                analysis_date=datetime.utcnow(),
                overall_score=overall_score,
                response_comparisons=[ResponseComparison.from_orm(r) for r in response_comparisons],
                benchmark_results=[BenchmarkResult.from_orm(b) for b in benchmark_results],
                improvement_suggestions=[ImprovementSuggestion.from_orm(s) for s in improvement_suggestions],
                total_questions_analyzed=total_questions,
                complete_responses=complete_responses,
                partial_responses=partial_responses,
                incomplete_responses=incomplete_responses,
                missing_responses=missing_responses,
                category_performance=category_performance,
                industry_ranking=industry_ranking,
                peer_comparison_summary=peer_comparison_summary
            )
            
            # Save report to database
            report_model = BenchmarkReportModel(
                framework_id=framework_id,
                framework_name=framework.name,
                overall_score=overall_score,
                total_questions_analyzed=total_questions,
                complete_responses=complete_responses,
                partial_responses=partial_responses,
                incomplete_responses=incomplete_responses,
                missing_responses=missing_responses,
                category_performance=category_performance,
                industry_ranking=industry_ranking,
                peer_comparison_summary=peer_comparison_summary
            )
            
            db.add(report_model)
            db.commit()
            
            return report
            
        except Exception as e:
            db.rollback()
            logger.error(f"Error creating comprehensive benchmark report: {str(e)}")
            raise
    
    async def _analyze_response_content(
        self,
        response: str,
        expected_elements: List[str]
    ) -> Dict[str, Any]:
        """Analyze response content against expected elements using NLP"""
        try:
            response_lower = response.lower()
            
            matched_elements = []
            missing_elements = []
            additional_elements = []
            
            # Check for expected elements using semantic similarity
            response_embedding = self.sentence_model.encode([response])
            element_embeddings = self.sentence_model.encode(expected_elements)
            
            similarities = np.dot(response_embedding, element_embeddings.T).flatten()
            
            for i, element in enumerate(expected_elements):
                similarity = similarities[i]
                
                # Use both keyword matching and semantic similarity
                keyword_match = any(
                    keyword.lower() in response_lower 
                    for keyword in element.split()
                )
                
                if similarity > 0.6 or keyword_match:
                    matched_elements.append(element)
                else:
                    missing_elements.append(element)
            
            # Identify additional concepts mentioned
            response_concepts = self._extract_key_concepts(response)
            expected_concepts = set()
            for element in expected_elements:
                expected_concepts.update(element.lower().split())
            
            additional_elements = [
                concept for concept in response_concepts
                if concept not in expected_concepts and len(concept) > 3
            ]
            
            # Calculate confidence score
            confidence_score = len(matched_elements) / max(len(expected_elements), 1)
            
            return {
                'matched_elements': matched_elements,
                'missing_elements': missing_elements,
                'additional_elements': additional_elements[:10],  # Limit to top 10
                'confidence_score': min(confidence_score, 1.0)
            }
            
        except Exception as e:
            logger.error(f"Error analyzing response content: {str(e)}")
            return {
                'matched_elements': [],
                'missing_elements': expected_elements,
                'additional_elements': [],
                'confidence_score': 0.0
            }
    
    def _calculate_completion_percentage(
        self,
        matched_elements: List[str],
        expected_elements: List[str]
    ) -> float:
        """Calculate completion percentage based on matched elements"""
        if not expected_elements:
            return 100.0
        
        return (len(matched_elements) / len(expected_elements)) * 100.0
    
    def _determine_completion_level(self, completion_percentage: float) -> CompletionLevel:
        """Determine completion level based on percentage"""
        if completion_percentage >= 90:
            return CompletionLevel.COMPLETE
        elif completion_percentage >= 60:
            return CompletionLevel.PARTIAL
        elif completion_percentage >= 20:
            return CompletionLevel.INCOMPLETE
        else:
            return CompletionLevel.MISSING
    
    def _calculate_performance_rating(
        self,
        actual_value: float,
        industry_benchmark: IndustryBenchmarkModel
    ) -> str:
        """Calculate performance rating against industry benchmark"""
        if actual_value >= industry_benchmark.percentile_75:
            return "excellent"
        elif actual_value >= industry_benchmark.median_value:
            return "above_average"
        elif actual_value >= industry_benchmark.percentile_25:
            return "average"
        else:
            return "below_average"
    
    def _calculate_percentile(
        self,
        actual_value: float,
        industry_benchmark: IndustryBenchmarkModel
    ) -> float:
        """Calculate percentile ranking"""
        if actual_value >= industry_benchmark.percentile_90:
            return 90.0
        elif actual_value >= industry_benchmark.percentile_75:
            return 75.0
        elif actual_value >= industry_benchmark.median_value:
            return 50.0
        elif actual_value >= industry_benchmark.percentile_25:
            return 25.0
        else:
            return 10.0
    
    def _calculate_peer_performance_rating(
        self,
        actual_value: float,
        peer_benchmark: PeerBenchmarkModel
    ) -> str:
        """Calculate performance rating against peer benchmark"""
        if actual_value >= peer_benchmark.top_quartile_score:
            return "top_quartile"
        elif actual_value >= peer_benchmark.median_score:
            return "above_median"
        elif actual_value >= peer_benchmark.bottom_quartile_score:
            return "below_median"
        else:
            return "bottom_quartile"
    
    async def _generate_response_improvement_suggestion(
        self,
        db: Session,
        framework_id: str,
        comparison: ResponseComparison
    ) -> Optional[ImprovementSuggestionModel]:
        """Generate improvement suggestion based on response comparison"""
        try:
            if not comparison.missing_elements:
                return None
            
            # Determine priority based on completion level and criticality
            priority = self._determine_improvement_priority(comparison)
            
            # Generate suggestion content
            gap_description = f"Response to question '{comparison.question_text}' is missing key elements"
            current_state = f"Current response covers {comparison.completion_percentage:.1f}% of expected elements"
            target_state = "Response should address all required elements comprehensively"
            
            implementation_steps = [
                f"Address missing elements: {', '.join(comparison.missing_elements)}",
                "Provide specific examples and evidence",
                "Ensure response aligns with compliance requirements",
                "Review and validate response completeness"
            ]
            
            suggestion = ImprovementSuggestionModel(
                category="Response Completeness",
                gap_description=gap_description,
                current_state=current_state,
                target_state=target_state,
                priority=priority.value,
                estimated_effort="2-4 hours",
                resources_required=["Subject matter expert", "Documentation review"],
                implementation_steps=implementation_steps,
                expected_impact="Improved compliance score and audit readiness",
                timeline="1-2 weeks",
                related_questions=[comparison.question_id],
                framework_id=framework_id
            )
            
            return suggestion
            
        except Exception as e:
            logger.error(f"Error generating response improvement suggestion: {str(e)}")
            return None
    
    async def _generate_benchmark_improvement_suggestion(
        self,
        db: Session,
        framework_id: str,
        benchmark: BenchmarkResult
    ) -> Optional[ImprovementSuggestionModel]:
        """Generate improvement suggestion based on benchmark result"""
        try:
            if benchmark.performance_rating in ["excellent", "above_average"]:
                return None
            
            # Determine priority based on variance and performance rating
            priority = self._determine_benchmark_priority(benchmark)
            
            # Generate suggestion content
            gap_description = f"Performance in {benchmark.metric_name} is below benchmark"
            current_state = f"Current score: {benchmark.actual_value:.1f} (Benchmark: {benchmark.benchmark_value:.1f})"
            target_state = f"Achieve benchmark level performance of {benchmark.benchmark_value:.1f}"
            
            implementation_steps = self._generate_benchmark_improvement_steps(benchmark)
            
            suggestion = ImprovementSuggestionModel(
                category=benchmark.category,
                gap_description=gap_description,
                current_state=current_state,
                target_state=target_state,
                priority=priority.value,
                estimated_effort=self._estimate_benchmark_effort(benchmark),
                resources_required=self._identify_required_resources(benchmark),
                implementation_steps=implementation_steps,
                expected_impact=f"Improve {benchmark.metric_name} to industry/peer standards",
                timeline=self._estimate_improvement_timeline(benchmark),
                related_questions=[],
                framework_id=framework_id
            )
            
            return suggestion
            
        except Exception as e:
            logger.error(f"Error generating benchmark improvement suggestion: {str(e)}")
            return None
    
    def _determine_improvement_priority(self, comparison: ResponseComparison) -> ImprovementPriority:
        """Determine priority for response improvement"""
        if comparison.completion_percentage < 30:
            return ImprovementPriority.CRITICAL
        elif comparison.completion_percentage < 60:
            return ImprovementPriority.HIGH
        elif comparison.completion_percentage < 80:
            return ImprovementPriority.MEDIUM
        else:
            return ImprovementPriority.LOW
    
    def _determine_benchmark_priority(self, benchmark: BenchmarkResult) -> ImprovementPriority:
        """Determine priority for benchmark improvement"""
        if benchmark.variance_percentage < -50:
            return ImprovementPriority.CRITICAL
        elif benchmark.variance_percentage < -25:
            return ImprovementPriority.HIGH
        elif benchmark.variance_percentage < -10:
            return ImprovementPriority.MEDIUM
        else:
            return ImprovementPriority.LOW
    
    def _generate_benchmark_improvement_steps(self, benchmark: BenchmarkResult) -> List[str]:
        """Generate specific improvement steps based on benchmark type and metric"""
        base_steps = [
            f"Analyze root causes of underperformance in {benchmark.metric_name}",
            "Develop action plan with specific targets and timelines",
            "Implement process improvements and controls",
            "Monitor progress and adjust approach as needed"
        ]
        
        # Add metric-specific steps
        if "control" in benchmark.metric_name.lower():
            base_steps.insert(1, "Review and strengthen internal controls")
        elif "documentation" in benchmark.metric_name.lower():
            base_steps.insert(1, "Improve documentation processes and standards")
        elif "training" in benchmark.metric_name.lower():
            base_steps.insert(1, "Enhance training programs and competency assessments")
        
        return base_steps
    
    def _estimate_benchmark_effort(self, benchmark: BenchmarkResult) -> str:
        """Estimate effort required for benchmark improvement"""
        variance = abs(benchmark.variance_percentage)
        
        if variance > 50:
            return "3-6 months"
        elif variance > 25:
            return "1-3 months"
        elif variance > 10:
            return "2-6 weeks"
        else:
            return "1-2 weeks"
    
    def _identify_required_resources(self, benchmark: BenchmarkResult) -> List[str]:
        """Identify resources required for benchmark improvement"""
        resources = ["Process improvement team", "Management support"]
        
        if "IT" in benchmark.category or "technology" in benchmark.metric_name.lower():
            resources.append("IT resources")
        
        if "training" in benchmark.metric_name.lower():
            resources.append("Training specialists")
        
        if "audit" in benchmark.metric_name.lower():
            resources.append("Internal audit team")
        
        return resources
    
    def _estimate_improvement_timeline(self, benchmark: BenchmarkResult) -> str:
        """Estimate timeline for benchmark improvement"""
        variance = abs(benchmark.variance_percentage)
        
        if variance > 50:
            return "6-12 months"
        elif variance > 25:
            return "3-6 months"
        elif variance > 10:
            return "1-3 months"
        else:
            return "2-8 weeks"
    
    def _deduplicate_suggestions(
        self,
        suggestions: List[ImprovementSuggestionModel]
    ) -> List[ImprovementSuggestionModel]:
        """Remove duplicate suggestions based on similarity"""
        unique_suggestions = []
        seen_descriptions = set()
        
        for suggestion in suggestions:
            # Simple deduplication based on gap description
            if suggestion.gap_description not in seen_descriptions:
                unique_suggestions.append(suggestion)
                seen_descriptions.add(suggestion.gap_description)
        
        return unique_suggestions
    
    def _prioritize_suggestions(
        self,
        suggestions: List[ImprovementSuggestionModel]
    ) -> List[ImprovementSuggestionModel]:
        """Prioritize suggestions by priority and impact"""
        priority_weights = {
            "critical": 4,
            "high": 3,
            "medium": 2,
            "low": 1
        }
        
        return sorted(
            suggestions,
            key=lambda s: priority_weights.get(s.priority, 1),
            reverse=True
        )
    
    def _calculate_category_performance(
        self,
        response_comparisons: List[ResponseComparisonModel],
        framework: ComplianceFramework
    ) -> Dict[str, float]:
        """Calculate performance by category"""
        category_performance = {}
        
        for category in framework.categories:
            category_comparisons = [
                r for r in response_comparisons
                if category.lower() in r.question_text.lower()
            ]
            
            if category_comparisons:
                avg_completion = sum(r.completion_percentage for r in category_comparisons) / len(category_comparisons)
                category_performance[category] = avg_completion
            else:
                category_performance[category] = 0.0
        
        return category_performance
    
    def _determine_industry_ranking(self, benchmark_results: List[BenchmarkResultModel]) -> Optional[str]:
        """Determine overall industry ranking based on benchmark results"""
        if not benchmark_results:
            return None
        
        excellent_count = len([r for r in benchmark_results if r.performance_rating == "excellent"])
        above_avg_count = len([r for r in benchmark_results if r.performance_rating == "above_average"])
        total_count = len(benchmark_results)
        
        top_performer_ratio = (excellent_count + above_avg_count) / total_count
        
        if top_performer_ratio >= 0.8:
            return "Top Quartile"
        elif top_performer_ratio >= 0.6:
            return "Above Average"
        elif top_performer_ratio >= 0.4:
            return "Average"
        else:
            return "Below Average"
    
    def _generate_peer_comparison_summary(
        self,
        benchmark_results: List[BenchmarkResultModel]
    ) -> Dict[str, Any]:
        """Generate peer comparison summary"""
        peer_results = [r for r in benchmark_results if r.benchmark_type == "peer_comparison"]
        
        if not peer_results:
            return {}
        
        top_quartile_count = len([r for r in peer_results if r.performance_rating == "top_quartile"])
        above_median_count = len([r for r in peer_results if r.performance_rating == "above_median"])
        
        return {
            "total_metrics_compared": len(peer_results),
            "top_quartile_performance": top_quartile_count,
            "above_median_performance": above_median_count,
            "peer_performance_ratio": (top_quartile_count + above_median_count) / len(peer_results)
        }
    
    def _extract_key_concepts(self, text: str) -> List[str]:
        """Extract key concepts from text using simple NLP"""
        # Remove common words and extract meaningful terms
        stop_words = {
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by',
            'is', 'are', 'was', 'were', 'be', 'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did',
            'will', 'would', 'could', 'should', 'may', 'might', 'must', 'can', 'this', 'that', 'these', 'those'
        }
        
        # Simple tokenization and filtering
        words = re.findall(r'\b[a-zA-Z]{3,}\b', text.lower())
        concepts = [word for word in words if word not in stop_words]
        
        # Return unique concepts
        return list(set(concepts))
    
    def _load_industry_benchmarks(self) -> Dict[str, Any]:
        """Load industry benchmark data (placeholder - would come from external sources)"""
        return {
            "financial_services": {
                "Internal Controls": {
                    "control_effectiveness_score": {"average": 85.0, "median": 87.0, "p25": 78.0, "p75": 92.0, "p90": 95.0},
                    "documentation_completeness": {"average": 82.0, "median": 84.0, "p25": 75.0, "p75": 90.0, "p90": 94.0},
                    "testing_coverage": {"average": 78.0, "median": 80.0, "p25": 70.0, "p75": 88.0, "p90": 92.0}
                },
                "Financial Reporting": {
                    "accuracy_score": {"average": 88.0, "median": 90.0, "p25": 82.0, "p75": 94.0, "p90": 97.0},
                    "timeliness_score": {"average": 85.0, "median": 87.0, "p25": 78.0, "p75": 92.0, "p90": 95.0}
                }
            }
        }
    
    def _load_peer_benchmarks(self) -> Dict[str, Any]:
        """Load peer benchmark data (placeholder - would be aggregated from peer organizations)"""
        return {
            "mid_market": {
                "500-1000": {
                    "financial_services": {
                        "Internal Controls": {
                            "control_effectiveness_score": {"average": 83.0, "top_quartile": 90.0, "median": 84.0, "bottom_quartile": 75.0},
                            "documentation_completeness": {"average": 80.0, "top_quartile": 88.0, "median": 82.0, "bottom_quartile": 72.0}
                        }
                    }
                }
            }
        }