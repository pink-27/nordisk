import re
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple, Set
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func
import difflib
from collections import defaultdict, Counter
import time

from app.models.document import Document
from app.models.validation import (
    DocumentInconsistency, DocumentDependency, ValidationReport,
    InconsistencyType, InconsistencySeverity
)
from app.schemas.validation import (
    DocumentInconsistencyCreate, DocumentDependencyCreate, ValidationReportCreate,
    ValidationSummary, CrossDocumentValidationResponse
)

logger = logging.getLogger(__name__)


class CrossDocumentValidationService:
    """Service for cross-document validation and inconsistency detection"""
    
    def __init__(self):
        # Configuration for validation algorithms
        self.similarity_threshold = 0.8  # Threshold for detecting similar content
        self.conflict_keywords = [
            "must", "shall", "required", "mandatory", "prohibited", "forbidden",
            "not allowed", "cannot", "should not", "must not", "always", "never"
        ]
        
        # Document reference patterns - more specific to avoid capturing too much text
        self.reference_patterns = [
            r'(?:see|refer to|as per|according to|defined in)\s+(?:the\s+)?([A-Za-z][A-Za-z0-9\s\-_]*?(?:Policy|Procedure|Document|Manual|Guide|Standard))',
            r'([A-Za-z][A-Za-z0-9\s\-_]*?(?:Policy|Procedure|Document|Manual|Guide|Standard))\s+(?:section|chapter|page)',
            r'(?:the\s+)?([A-Za-z][A-Za-z0-9\s\-_]*?(?:Policy|Procedure|Document|Manual|Guide|Standard))(?:\s+for|\s+section|\.|,|$)',
        ]
        
        # Outdated document thresholds (in days)
        self.outdated_thresholds = {
            "policy": 365,      # 1 year
            "procedure": 180,   # 6 months
            "manual": 730,      # 2 years
            "guide": 365,       # 1 year
            "standard": 1095,   # 3 years
        }
    
    async def validate_documents(
        self, 
        db: Session, 
        user_id: str, 
        document_ids: Optional[List[str]] = None
    ) -> CrossDocumentValidationResponse:
        """
        Perform comprehensive cross-document validation
        
        Args:
            db: Database session
            user_id: User identifier
            document_ids: Optional list of specific document IDs to validate
            
        Returns:
            Validation response with all findings
        """
        start_time = time.time()
        
        try:
            # Get documents to validate
            if document_ids:
                documents = db.query(Document).filter(
                    and_(
                        Document.id.in_(document_ids),
                        Document.user_id == user_id,
                        Document.is_latest_version == True
                    )
                ).all()
            else:
                documents = db.query(Document).filter(
                    and_(
                        Document.user_id == user_id,
                        Document.is_latest_version == True
                    )
                ).all()
            
            if not documents:
                return self._create_empty_response(user_id, time.time() - start_time)
            
            # Clear existing validation results for these documents
            self._clear_existing_validations(db, user_id, [doc.id for doc in documents])
            
            # Perform different types of validation
            inconsistencies = []
            dependencies = []
            
            # 1. Detect policy conflicts and contradictions
            policy_conflicts = await self._detect_policy_conflicts(db, documents)
            inconsistencies.extend(policy_conflicts)
            
            # 2. Detect document dependencies and broken references
            doc_dependencies = await self._detect_document_dependencies(db, documents)
            dependencies.extend(doc_dependencies)
            
            # 3. Detect outdated documents
            outdated_docs = await self._detect_outdated_documents(db, documents)
            inconsistencies.extend(outdated_docs)
            
            # 4. Detect version mismatches
            version_mismatches = await self._detect_version_mismatches(db, documents)
            inconsistencies.extend(version_mismatches)
            
            # Save all findings to database
            saved_inconsistencies = []
            for inconsistency_data in inconsistencies:
                inconsistency = DocumentInconsistency(**inconsistency_data.dict())
                db.add(inconsistency)
                db.flush()
                saved_inconsistencies.append(inconsistency)
            
            saved_dependencies = []
            for dependency_data in dependencies:
                dependency = DocumentDependency(**dependency_data.dict())
                db.add(dependency)
                db.flush()
                saved_dependencies.append(dependency)
            
            # Create validation report
            processing_time = time.time() - start_time
            report_data = self._create_validation_report(
                user_id, documents, saved_inconsistencies, saved_dependencies, processing_time
            )
            
            report = ValidationReport(**report_data.dict())
            db.add(report)
            db.commit()
            
            # Create response
            summary = self._create_validation_summary(documents, saved_inconsistencies, saved_dependencies)
            recommendations = self._generate_recommendations(saved_inconsistencies, saved_dependencies)
            
            return CrossDocumentValidationResponse(
                validation_id=report.id,
                status="completed",
                summary=summary,
                inconsistencies=[self._convert_to_schema(inc) for inc in saved_inconsistencies],
                dependencies=[self._convert_to_schema(dep) for dep in saved_dependencies],
                processing_time=processing_time,
                recommendations=recommendations
            )
            
        except Exception as e:
            logger.error(f"Cross-document validation failed: {str(e)}")
            db.rollback()
            raise
    
    async def _detect_policy_conflicts(
        self, 
        db: Session, 
        documents: List[Document]
    ) -> List[DocumentInconsistencyCreate]:
        """Detect conflicts and contradictions between documents"""
        conflicts = []
        
        # Group documents by type for more targeted analysis
        policy_docs = [doc for doc in documents if "policy" in doc.normalized_name.lower()]
        procedure_docs = [doc for doc in documents if "procedure" in doc.normalized_name.lower()]
        
        # Analyze policy documents for conflicts
        conflicts.extend(await self._analyze_document_group_conflicts(policy_docs, "policy"))
        
        # Analyze procedure documents for conflicts
        conflicts.extend(await self._analyze_document_group_conflicts(procedure_docs, "procedure"))
        
        # Cross-analyze between policies and procedures
        conflicts.extend(await self._analyze_cross_group_conflicts(policy_docs, procedure_docs))
        
        return conflicts
    
    async def _analyze_document_group_conflicts(
        self, 
        documents: List[Document], 
        doc_type: str
    ) -> List[DocumentInconsistencyCreate]:
        """Analyze conflicts within a group of similar documents"""
        conflicts = []
        
        for i, doc1 in enumerate(documents):
            for doc2 in documents[i+1:]:
                # Extract policy statements from both documents
                statements1 = self._extract_policy_statements(doc1.extracted_text)
                statements2 = self._extract_policy_statements(doc2.extracted_text)
                
                # Compare statements for conflicts
                for stmt1 in statements1:
                    for stmt2 in statements2:
                        conflict = self._detect_statement_conflict(stmt1, stmt2)
                        if conflict:
                            conflicts.append(DocumentInconsistencyCreate(
                                inconsistency_type=InconsistencyType.POLICY_CONFLICT,
                                severity=self._determine_conflict_severity(conflict),
                                title=f"Policy conflict between {doc1.normalized_name} and {doc2.normalized_name}",
                                description=conflict["description"],
                                source_document_id=doc1.id,
                                target_document_id=doc2.id,
                                source_section=stmt1["text"][:500],
                                target_section=stmt2["text"][:500],
                                context={
                                    "conflict_type": conflict["type"],
                                    "keywords": conflict["keywords"],
                                    "similarity_score": conflict["similarity"]
                                },
                                confidence_score=conflict["confidence"],
                                user_id=doc1.user_id
                            ))
        
        return conflicts
    
    async def _analyze_cross_group_conflicts(
        self, 
        group1: List[Document], 
        group2: List[Document]
    ) -> List[DocumentInconsistencyCreate]:
        """Analyze conflicts between different document groups"""
        conflicts = []
        
        for doc1 in group1:
            for doc2 in group2:
                # First check for policy conflicts (similar to within-group analysis)
                statements1 = self._extract_policy_statements(doc1.extracted_text)
                statements2 = self._extract_policy_statements(doc2.extracted_text)
                
                # Compare statements for conflicts
                for stmt1 in statements1:
                    for stmt2 in statements2:
                        conflict = self._detect_statement_conflict(stmt1, stmt2)
                        if conflict:
                            conflicts.append(DocumentInconsistencyCreate(
                                inconsistency_type=InconsistencyType.POLICY_CONFLICT,
                                severity=self._determine_conflict_severity(conflict),
                                title=f"Policy conflict between {doc1.normalized_name} and {doc2.normalized_name}",
                                description=conflict["description"],
                                source_document_id=doc1.id,
                                target_document_id=doc2.id,
                                source_section=stmt1["text"][:500],
                                target_section=stmt2["text"][:500],
                                context={
                                    "conflict_type": conflict["type"],
                                    "keywords": conflict["keywords"],
                                    "similarity_score": conflict["similarity"]
                                },
                                confidence_score=conflict["confidence"],
                                user_id=doc1.user_id
                            ))
                
                # Also look for general contradictory information
                contradictions = self._find_contradictory_information(
                    doc1.extracted_text, doc2.extracted_text
                )
                
                for contradiction in contradictions:
                    conflicts.append(DocumentInconsistencyCreate(
                        inconsistency_type=InconsistencyType.CONTRADICTORY_INFORMATION,
                        severity=contradiction["severity"],
                        title=f"Contradiction between {doc1.normalized_name} and {doc2.normalized_name}",
                        description=contradiction["description"],
                        source_document_id=doc1.id,
                        target_document_id=doc2.id,
                        source_section=contradiction["source_text"],
                        target_section=contradiction["target_text"],
                        context=contradiction["context"],
                        confidence_score=contradiction["confidence"],
                        user_id=doc1.user_id
                    ))
        
        return conflicts
    
    def _extract_policy_statements(self, text: str) -> List[Dict[str, Any]]:
        """Extract policy statements from document text"""
        statements = []
        
        # Split text into sentences
        sentences = re.split(r'[.!?]+', text)
        
        for sentence in sentences:
            sentence = sentence.strip()
            if len(sentence) < 10:  # Skip very short sentences
                continue
            
            # Check if sentence contains policy keywords
            has_policy_keywords = any(keyword in sentence.lower() for keyword in self.conflict_keywords)
            
            if has_policy_keywords:
                statements.append({
                    "text": sentence,
                    "keywords": [kw for kw in self.conflict_keywords if kw in sentence.lower()],
                    "type": self._classify_statement_type(sentence)
                })
        
        return statements
    
    def _classify_statement_type(self, statement: str) -> str:
        """Classify the type of policy statement"""
        statement_lower = statement.lower()
        
        if any(word in statement_lower for word in ["must", "shall", "required", "mandatory"]):
            return "requirement"
        elif any(word in statement_lower for word in ["prohibited", "forbidden", "not allowed", "cannot", "must not"]):
            return "prohibition"
        elif any(word in statement_lower for word in ["should", "recommended", "advised"]):
            return "recommendation"
        else:
            return "general"
    
    def _detect_statement_conflict(self, stmt1: Dict, stmt2: Dict) -> Optional[Dict[str, Any]]:
        """Detect if two statements conflict with each other"""
        # Calculate text similarity
        similarity = difflib.SequenceMatcher(None, stmt1["text"].lower(), stmt2["text"].lower()).ratio()
        
        # If statements are similar enough, check for conflicts
        # Lower threshold for certain conflict types
        min_similarity = 0.6 if any(word in stmt1["text"].lower() + stmt2["text"].lower() 
                                   for word in ["mandatory", "required", "must"]) else self.similarity_threshold
        
        if similarity > min_similarity:
            # Check for direct keyword conflicts
            conflicting_pairs = [
                (["must", "shall", "required"], ["must not", "shall not", "prohibited"]),
                (["allowed", "permitted"], ["not allowed", "prohibited", "forbidden"]),
                (["always"], ["never"]),
                (["mandatory"], ["recommended", "optional", "not mandatory"]),
            ]
            
            for positive_words, negative_words in conflicting_pairs:
                has_positive_1 = any(word in stmt1["text"].lower() for word in positive_words)
                has_negative_1 = any(word in stmt1["text"].lower() for word in negative_words)
                has_positive_2 = any(word in stmt2["text"].lower() for word in positive_words)
                has_negative_2 = any(word in stmt2["text"].lower() for word in negative_words)
                
                # Check for conflicts: positive in one, negative in other
                if (has_positive_1 and has_negative_2) or (has_negative_1 and has_positive_2):
                    return {
                        "type": "policy_conflict",
                        "description": f"Conflicting requirements found: '{stmt1['text'][:100]}...' vs '{stmt2['text'][:100]}...'",
                        "keywords": list(set(stmt1["keywords"] + stmt2["keywords"])),
                        "similarity": similarity,
                        "confidence": min(0.9, similarity + 0.1)
                    }
            
            # Check for numerical conflicts (different numbers in similar contexts)
            numbers1 = re.findall(r'\d+', stmt1["text"])
            numbers2 = re.findall(r'\d+', stmt2["text"])
            
            if numbers1 and numbers2 and numbers1 != numbers2:
                # Check if the context is similar (remove numbers and compare)
                context1 = re.sub(r'\d+', 'X', stmt1["text"].lower())
                context2 = re.sub(r'\d+', 'X', stmt2["text"].lower())
                context_similarity = difflib.SequenceMatcher(None, context1, context2).ratio()
                
                if context_similarity > 0.8:  # Similar context but different numbers
                    return {
                        "type": "numerical_conflict",
                        "description": f"Conflicting numerical values: '{stmt1['text'][:100]}...' vs '{stmt2['text'][:100]}...'",
                        "keywords": list(set(stmt1["keywords"] + stmt2["keywords"])),
                        "similarity": similarity,
                        "confidence": min(0.8, context_similarity)
                    }
        
        return None
    
    def _determine_conflict_severity(self, conflict: Dict[str, Any]) -> InconsistencySeverity:
        """Determine the severity of a detected conflict"""
        if conflict["confidence"] > 0.8:
            return InconsistencySeverity.HIGH
        elif conflict["confidence"] > 0.6:
            return InconsistencySeverity.MEDIUM
        else:
            return InconsistencySeverity.LOW
    
    def _find_contradictory_information(self, text1: str, text2: str) -> List[Dict[str, Any]]:
        """Find contradictory information between two documents"""
        contradictions = []
        
        # Extract key facts and statements from both documents
        facts1 = self._extract_key_facts(text1)
        facts2 = self._extract_key_facts(text2)
        
        # Compare facts for contradictions
        for fact1 in facts1:
            for fact2 in facts2:
                if self._are_facts_contradictory(fact1, fact2):
                    contradictions.append({
                        "description": f"Contradictory information found: {fact1['summary']} vs {fact2['summary']}",
                        "source_text": fact1["text"],
                        "target_text": fact2["text"],
                        "severity": InconsistencySeverity.MEDIUM,
                        "context": {
                            "fact1_type": fact1["type"],
                            "fact2_type": fact2["type"]
                        },
                        "confidence": 0.7
                    })
        
        return contradictions
    
    def _extract_key_facts(self, text: str) -> List[Dict[str, Any]]:
        """Extract key facts from document text"""
        facts = []
        
        # Look for numerical facts, dates, and specific statements
        patterns = [
            (r'(\d+(?:\.\d+)?)\s*(percent|%|days?|hours?|minutes?|years?|months?)', "numerical"),
            (r'(effective|valid|expires?)\s+(?:on\s+)?(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})', "date"),
            (r'(maximum|minimum|at least|no more than|up to)\s+(\d+)', "limit"),
        ]
        
        for pattern, fact_type in patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                context_start = max(0, match.start() - 100)
                context_end = min(len(text), match.end() + 100)
                context = text[context_start:context_end]
                
                facts.append({
                    "text": context,
                    "type": fact_type,
                    "value": match.group(),
                    "summary": f"{fact_type}: {match.group()}"
                })
        
        return facts
    
    def _are_facts_contradictory(self, fact1: Dict, fact2: Dict) -> bool:
        """Check if two facts are contradictory"""
        if fact1["type"] != fact2["type"]:
            return False
        
        # Simple contradiction detection for numerical facts
        if fact1["type"] == "numerical":
            # Extract numbers from both facts
            nums1 = re.findall(r'\d+(?:\.\d+)?', fact1["value"])
            nums2 = re.findall(r'\d+(?:\.\d+)?', fact2["value"])
            
            if nums1 and nums2:
                # If the numbers are significantly different, it might be a contradiction
                try:
                    val1, val2 = float(nums1[0]), float(nums2[0])
                    if abs(val1 - val2) / max(val1, val2) > 0.2:  # 20% difference threshold
                        return True
                except ValueError:
                    pass
        
        return False
    
    async def _detect_document_dependencies(
        self, 
        db: Session, 
        documents: List[Document]
    ) -> List[DocumentDependencyCreate]:
        """Detect document dependencies and broken references"""
        dependencies = []
        
        for document in documents:
            # Find all document references in the text
            references = self._find_document_references(document.extracted_text)
            
            for reference in references:
                # Try to find the referenced document
                referenced_doc = self._find_referenced_document(db, reference, document.user_id)
                
                dependency = DocumentDependencyCreate(
                    source_document_id=document.id,
                    referenced_document_name=reference["name"],
                    referenced_document_id=referenced_doc.id if referenced_doc else None,
                    reference_context=reference["context"],
                    reference_type=reference["type"],
                    user_id=document.user_id
                )
                
                dependencies.append(dependency)
        
        return dependencies
    
    def _find_document_references(self, text: str) -> List[Dict[str, Any]]:
        """Find references to other documents in text"""
        references = []
        seen_names = set()  # Track seen names to avoid duplicates
        
        for pattern in self.reference_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                context_start = max(0, match.start() - 50)
                context_end = min(len(text), match.end() + 50)
                context = text[context_start:context_end]
                
                # Extract the document name and ensure it's not too long
                doc_name = match.group(1).strip()
                if len(doc_name) > 255:
                    doc_name = doc_name[:255]  # Truncate to fit schema constraint
                
                # Skip if the extracted name is too short, seems invalid, or already seen
                if len(doc_name) < 3 or doc_name.lower() in seen_names:
                    continue
                
                # Skip names that contain common words that aren't document names
                skip_words = ['refer to the', 'see also', 'according to', 'as per', 'defined in']
                if any(skip_word in doc_name.lower() for skip_word in skip_words):
                    continue
                
                seen_names.add(doc_name.lower())
                references.append({
                    "name": doc_name,
                    "context": context,
                    "type": self._classify_reference_type(match.group()),
                    "position": match.start()
                })
        
        return references
    
    def _classify_reference_type(self, reference_text: str) -> str:
        """Classify the type of document reference"""
        reference_lower = reference_text.lower()
        
        if "policy" in reference_lower:
            return "policy_reference"
        elif "procedure" in reference_lower:
            return "procedure_reference"
        elif "document" in reference_lower:
            return "document_reference"
        elif "manual" in reference_lower:
            return "manual_reference"
        elif "guide" in reference_lower:
            return "guide_reference"
        else:
            return "general_reference"
    
    def _find_referenced_document(
        self, 
        db: Session, 
        reference: Dict[str, Any], 
        user_id: str
    ) -> Optional[Document]:
        """Try to find the actual document being referenced"""
        ref_name = reference["name"].lower()
        
        # Try exact match first
        document = db.query(Document).filter(
            and_(
                Document.user_id == user_id,
                Document.is_latest_version == True,
                func.lower(Document.normalized_name) == ref_name
            )
        ).first()
        
        if document:
            return document
        
        # Try partial match
        document = db.query(Document).filter(
            and_(
                Document.user_id == user_id,
                Document.is_latest_version == True,
                func.lower(Document.normalized_name).contains(ref_name)
            )
        ).first()
        
        return document
    
    async def _detect_outdated_documents(
        self, 
        db: Session, 
        documents: List[Document]
    ) -> List[DocumentInconsistencyCreate]:
        """Detect documents that may be outdated based on timestamps"""
        outdated = []
        current_time = datetime.utcnow()
        
        for document in documents:
            # Determine document type and threshold
            doc_type = self._classify_document_type(document.normalized_name)
            threshold_days = self.outdated_thresholds.get(doc_type, 365)
            
            # Check if document is older than threshold
            if document.created_at:
                age_days = (current_time - document.created_at).days
                
                if age_days > threshold_days:
                    severity = self._determine_outdated_severity(age_days, threshold_days)
                    
                    outdated.append(DocumentInconsistencyCreate(
                        inconsistency_type=InconsistencyType.OUTDATED_DOCUMENT,
                        severity=severity,
                        title=f"Potentially outdated document: {document.normalized_name}",
                        description=f"Document is {age_days} days old, exceeding the {threshold_days}-day threshold for {doc_type} documents",
                        source_document_id=document.id,
                        context={
                            "document_type": doc_type,
                            "age_days": age_days,
                            "threshold_days": threshold_days,
                            "created_at": document.created_at.isoformat()
                        },
                        confidence_score=min(0.9, (age_days - threshold_days) / threshold_days),
                        user_id=document.user_id
                    ))
        
        return outdated
    
    def _classify_document_type(self, filename: str) -> str:
        """Classify document type based on filename"""
        filename_lower = filename.lower()
        
        for doc_type in self.outdated_thresholds.keys():
            if doc_type in filename_lower:
                return doc_type
        
        return "document"  # Default type
    
    def _determine_outdated_severity(self, age_days: int, threshold_days: int) -> InconsistencySeverity:
        """Determine severity based on how much the document exceeds the threshold"""
        excess_ratio = (age_days - threshold_days) / threshold_days
        
        if excess_ratio > 2.0:  # More than 3x the threshold
            return InconsistencySeverity.CRITICAL
        elif excess_ratio > 1.0:  # More than 2x the threshold
            return InconsistencySeverity.HIGH
        elif excess_ratio > 0.5:  # More than 1.5x the threshold
            return InconsistencySeverity.MEDIUM
        else:
            return InconsistencySeverity.LOW
    
    async def _detect_version_mismatches(
        self, 
        db: Session, 
        documents: List[Document]
    ) -> List[DocumentInconsistencyCreate]:
        """Detect version mismatches and inconsistencies"""
        mismatches = []
        
        # Group documents by normalized name
        doc_groups = defaultdict(list)
        for doc in documents:
            doc_groups[doc.normalized_name].append(doc)
        
        # Check for version inconsistencies within each group
        for normalized_name, group_docs in doc_groups.items():
            if len(group_docs) > 1:
                # Multiple documents with same normalized name - check version consistency
                versions = [doc.version for doc in group_docs]
                latest_versions = [doc for doc in group_docs if doc.is_latest_version]
                
                if len(latest_versions) != 1:
                    # Multiple or no documents marked as latest version
                    mismatches.append(DocumentInconsistencyCreate(
                        inconsistency_type=InconsistencyType.VERSION_MISMATCH,
                        severity=InconsistencySeverity.HIGH,
                        title=f"Version flag inconsistency for {normalized_name}",
                        description=f"Found {len(latest_versions)} documents marked as latest version for {normalized_name}",
                        source_document_id=group_docs[0].id,
                        context={
                            "document_count": len(group_docs),
                            "latest_count": len(latest_versions),
                            "versions": versions,
                            "document_ids": [doc.id for doc in group_docs]
                        },
                        confidence_score=0.9,
                        user_id=group_docs[0].user_id
                    ))
        
        return mismatches
    
    def _clear_existing_validations(self, db: Session, user_id: str, document_ids: List[str]):
        """Clear existing validation results for the specified documents"""
        # Delete existing inconsistencies
        db.query(DocumentInconsistency).filter(
            and_(
                DocumentInconsistency.user_id == user_id,
                or_(
                    DocumentInconsistency.source_document_id.in_(document_ids),
                    DocumentInconsistency.target_document_id.in_(document_ids)
                )
            )
        ).delete(synchronize_session=False)
        
        # Delete existing dependencies
        db.query(DocumentDependency).filter(
            and_(
                DocumentDependency.user_id == user_id,
                DocumentDependency.source_document_id.in_(document_ids)
            )
        ).delete(synchronize_session=False)
    
    def _create_validation_report(
        self,
        user_id: str,
        documents: List[Document],
        inconsistencies: List[DocumentInconsistency],
        dependencies: List[DocumentDependency],
        processing_time: float
    ) -> ValidationReportCreate:
        """Create a validation report"""
        severity_counts = Counter([inc.severity for inc in inconsistencies])
        broken_deps = len([dep for dep in dependencies if dep.referenced_document_id is None])
        
        return ValidationReportCreate(
            report_type="full_validation",
            total_documents_analyzed=len(documents),
            total_inconsistencies_found=len(inconsistencies),
            total_dependencies_checked=len(dependencies),
            total_broken_dependencies=broken_deps,
            critical_issues=severity_counts.get(InconsistencySeverity.CRITICAL, 0),
            high_issues=severity_counts.get(InconsistencySeverity.HIGH, 0),
            medium_issues=severity_counts.get(InconsistencySeverity.MEDIUM, 0),
            low_issues=severity_counts.get(InconsistencySeverity.LOW, 0),
            processing_time_seconds=processing_time,
            status="completed",
            summary=f"Analyzed {len(documents)} documents, found {len(inconsistencies)} inconsistencies and {broken_deps} broken dependencies",
            user_id=user_id
        )
    
    def _create_validation_summary(
        self,
        documents: List[Document],
        inconsistencies: List[DocumentInconsistency],
        dependencies: List[DocumentDependency]
    ) -> ValidationSummary:
        """Create a validation summary"""
        severity_breakdown = Counter([inc.severity for inc in inconsistencies])
        inconsistency_types = Counter([inc.inconsistency_type for inc in inconsistencies])
        broken_dependencies = len([dep for dep in dependencies if dep.referenced_document_id is None])
        
        # Find most problematic documents
        doc_issue_counts = defaultdict(int)
        for inc in inconsistencies:
            doc_issue_counts[inc.source_document_id] += 1
            if inc.target_document_id:
                doc_issue_counts[inc.target_document_id] += 1
        
        most_problematic = []
        for doc in documents:
            issue_count = doc_issue_counts.get(doc.id, 0)
            if issue_count > 0:
                most_problematic.append({
                    "document_id": doc.id,
                    "document_name": doc.normalized_name,
                    "issue_count": issue_count
                })
        
        most_problematic.sort(key=lambda x: x["issue_count"], reverse=True)
        
        return ValidationSummary(
            total_documents=len(documents),
            total_inconsistencies=len(inconsistencies),
            total_dependencies=len(dependencies),
            broken_dependencies=broken_dependencies,
            severity_breakdown={k.value: v for k, v in severity_breakdown.items()},
            inconsistency_types={k.value: v for k, v in inconsistency_types.items()},
            most_problematic_documents=most_problematic[:5],  # Top 5
            recommendations=self._generate_recommendations(inconsistencies, dependencies)
        )
    
    def _generate_recommendations(
        self,
        inconsistencies: List[DocumentInconsistency],
        dependencies: List[DocumentDependency]
    ) -> List[str]:
        """Generate recommendations based on validation results"""
        recommendations = []
        
        # Analyze inconsistencies
        critical_count = len([inc for inc in inconsistencies if inc.severity == InconsistencySeverity.CRITICAL])
        high_count = len([inc for inc in inconsistencies if inc.severity == InconsistencySeverity.HIGH])
        
        if critical_count > 0:
            recommendations.append(f"Address {critical_count} critical inconsistencies immediately")
        
        if high_count > 0:
            recommendations.append(f"Review and resolve {high_count} high-priority inconsistencies")
        
        # Analyze dependencies
        broken_deps = [dep for dep in dependencies if dep.referenced_document_id is None]
        if broken_deps:
            recommendations.append(f"Fix {len(broken_deps)} broken document references")
        
        # Type-specific recommendations
        policy_conflicts = [inc for inc in inconsistencies if inc.inconsistency_type == InconsistencyType.POLICY_CONFLICT]
        if policy_conflicts:
            recommendations.append("Review policy conflicts to ensure consistent organizational standards")
        
        outdated_docs = [inc for inc in inconsistencies if inc.inconsistency_type == InconsistencyType.OUTDATED_DOCUMENT]
        if outdated_docs:
            recommendations.append("Update outdated documents to maintain current compliance standards")
        
        if not recommendations:
            recommendations.append("No critical issues found. Continue regular validation monitoring.")
        
        return recommendations
    
    def _create_empty_response(self, user_id: str, processing_time: float) -> CrossDocumentValidationResponse:
        """Create an empty response when no documents are found"""
        return CrossDocumentValidationResponse(
            validation_id="",
            status="completed",
            summary=ValidationSummary(
                total_documents=0,
                total_inconsistencies=0,
                total_dependencies=0,
                broken_dependencies=0,
                severity_breakdown={},
                inconsistency_types={},
                most_problematic_documents=[],
                recommendations=["No documents found for validation"]
            ),
            inconsistencies=[],
            dependencies=[],
            processing_time=processing_time,
            recommendations=["Upload documents to begin cross-document validation"]
        )
    
    def _convert_to_schema(self, obj) -> Dict[str, Any]:
        """Convert SQLAlchemy object to schema dict"""
        if hasattr(obj, '__dict__'):
            result = {}
            for key, value in obj.__dict__.items():
                if not key.startswith('_'):
                    if isinstance(value, datetime):
                        result[key] = value.isoformat()
                    else:
                        result[key] = value
            return result
        return obj
    
    async def resolve_inconsistency(
        self,
        db: Session,
        inconsistency_id: str,
        resolution_notes: str,
        resolved_by: str
    ) -> bool:
        """Mark an inconsistency as resolved"""
        try:
            inconsistency = db.query(DocumentInconsistency).filter(
                DocumentInconsistency.id == inconsistency_id
            ).first()
            
            if not inconsistency:
                return False
            
            inconsistency.is_resolved = True
            inconsistency.resolution_notes = resolution_notes
            inconsistency.resolved_by = resolved_by
            inconsistency.resolved_at = datetime.utcnow()
            
            db.commit()
            return True
            
        except Exception as e:
            logger.error(f"Failed to resolve inconsistency {inconsistency_id}: {str(e)}")
            db.rollback()
            return False
    
    async def verify_dependency(
        self,
        db: Session,
        dependency_id: str,
        referenced_document_id: Optional[str] = None
    ) -> bool:
        """Verify a document dependency"""
        try:
            dependency = db.query(DocumentDependency).filter(
                DocumentDependency.id == dependency_id
            ).first()
            
            if not dependency:
                return False
            
            if referenced_document_id:
                dependency.referenced_document_id = referenced_document_id
                dependency.is_broken = False
            else:
                dependency.is_broken = True
            
            dependency.is_verified = True
            dependency.verified_at = datetime.utcnow()
            
            db.commit()
            return True
            
        except Exception as e:
            logger.error(f"Failed to verify dependency {dependency_id}: {str(e)}")
            db.rollback()
            return False


# Global service instance
cross_document_validation_service = CrossDocumentValidationService()