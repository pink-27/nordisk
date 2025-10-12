"""
Document Version Management Service

This service handles intelligent document versioning including:
- Version detection from filename patterns
- Latest version identification and maintenance
- Version history management
- Edge case handling for non-sequential versions
"""

import re
from typing import List, Optional, Tuple, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import and_, desc, func
from pathlib import Path

from app.models.document import Document
from app.schemas.document import DocumentVersionInfo


class DocumentVersionService:
    """Service for managing document versions and version detection"""
    
    def __init__(self):
        # Enhanced version patterns with priority order (most specific first)
        self.version_patterns = [
            # Pattern: name_v1.2.3 (semantic versioning)
            {
                'pattern': r'(.+)_v(\d+)\.(\d+)\.(\d+)$',
                'type': 'semantic',
                'priority': 1,
                'extract_func': self._extract_semantic_version
            },
            # Pattern: name_v1.2 (major.minor)
            {
                'pattern': r'(.+)_v(\d+)\.(\d+)$',
                'type': 'major_minor',
                'priority': 2,
                'extract_func': self._extract_major_minor_version
            },
            # Pattern: name_v123 (simple numeric with v prefix)
            {
                'pattern': r'(.+)_v(\d+)$',
                'type': 'v_numeric',
                'priority': 3,
                'extract_func': self._extract_simple_version
            },
            # Pattern: name_123 (simple numeric)
            {
                'pattern': r'(.+)_(\d+)$',
                'type': 'numeric',
                'priority': 4,
                'extract_func': self._extract_simple_version
            },
            # Pattern: name v123 (space separated with v)
            {
                'pattern': r'(.+)\s+v(\d+)$',
                'type': 'space_v_numeric',
                'priority': 5,
                'extract_func': self._extract_simple_version
            },
            # Pattern: name 123 (space separated)
            {
                'pattern': r'(.+)\s+(\d+)$',
                'type': 'space_numeric',
                'priority': 6,
                'extract_func': self._extract_simple_version
            },
            # Pattern: name (123) (parentheses)
            {
                'pattern': r'(.+)\s*\((\d+)\)$',
                'type': 'parentheses',
                'priority': 7,
                'extract_func': self._extract_simple_version
            },
            # Pattern: name.v123 (dot separated with v)
            {
                'pattern': r'(.+)\.v(\d+)$',
                'type': 'dot_v_numeric',
                'priority': 8,
                'extract_func': self._extract_simple_version
            },
            # Pattern: name-v123 (dash separated with v)
            {
                'pattern': r'(.+)-v(\d+)$',
                'type': 'dash_v_numeric',
                'priority': 9,
                'extract_func': self._extract_simple_version
            },
            # Pattern: name-123 (dash separated)
            {
                'pattern': r'(.+)-(\d+)$',
                'type': 'dash_numeric',
                'priority': 10,
                'extract_func': self._extract_simple_version
            }
        ]
    
    def _extract_semantic_version(self, match: re.Match) -> Tuple[str, int, Dict[str, Any]]:
        """Extract semantic version (major.minor.patch)"""
        base_name = match.group(1).strip()
        major = int(match.group(2))
        minor = int(match.group(3))
        patch = int(match.group(4))
        
        # Convert to single version number for comparison (major * 10000 + minor * 100 + patch)
        version_number = major * 10000 + minor * 100 + patch
        
        return base_name, version_number, {
            'major': major,
            'minor': minor,
            'patch': patch,
            'semantic': True
        }
    
    def _extract_major_minor_version(self, match: re.Match) -> Tuple[str, int, Dict[str, Any]]:
        """Extract major.minor version"""
        base_name = match.group(1).strip()
        major = int(match.group(2))
        minor = int(match.group(3))
        
        # Convert to single version number for comparison (major * 100 + minor)
        version_number = major * 100 + minor
        
        return base_name, version_number, {
            'major': major,
            'minor': minor,
            'semantic': False
        }
    
    def _extract_simple_version(self, match: re.Match) -> Tuple[str, int, Dict[str, Any]]:
        """Extract simple numeric version"""
        base_name = match.group(1).strip()
        version_number = int(match.group(2))
        
        return base_name, version_number, {
            'simple': True
        }
    
    def detect_document_version(self, filename: str) -> DocumentVersionInfo:
        """
        Detect document version from filename patterns with enhanced pattern matching
        
        Args:
            filename: The original filename to analyze
            
        Returns:
            DocumentVersionInfo with detected version information
        """
        # Remove file extension for processing
        base_name = Path(filename).stem
        
        # Try each pattern in priority order
        for pattern_info in self.version_patterns:
            match = re.match(pattern_info['pattern'], base_name, re.IGNORECASE)
            if match:
                try:
                    name_part, version_number, version_details = pattern_info['extract_func'](match)
                    
                    return DocumentVersionInfo(
                        base_name=name_part,
                        version=version_number,
                        has_version_pattern=True,
                        version_pattern=pattern_info['type'],
                        version_details=version_details
                    )
                except (ValueError, IndexError):
                    # If extraction fails, continue to next pattern
                    continue
        
        # No version pattern found - treat as version 1
        return DocumentVersionInfo(
            base_name=base_name,
            version=1,
            has_version_pattern=False,
            version_details={'default': True}
        )
    
    def get_latest_version_number(self, db: Session, normalized_name: str, user_id: str) -> int:
        """
        Get the highest version number for a given document name
        
        Args:
            db: Database session
            normalized_name: The normalized document name (without version)
            user_id: User ID to scope the search
            
        Returns:
            The highest version number found, or 0 if no documents exist
        """
        result = db.query(func.max(Document.version)).filter(
            and_(
                Document.normalized_name == normalized_name,
                Document.user_id == user_id
            )
        ).scalar()
        
        return result if result is not None else 0
    
    def get_document_versions(
        self, 
        db: Session, 
        normalized_name: str, 
        user_id: str,
        include_latest_only: bool = False
    ) -> List[Document]:
        """
        Get all versions of a document, optionally filtered to latest only
        
        Args:
            db: Database session
            normalized_name: The normalized document name
            user_id: User ID to scope the search
            include_latest_only: If True, only return the latest version
            
        Returns:
            List of Document objects ordered by version (highest first)
        """
        query = db.query(Document).filter(
            and_(
                Document.normalized_name == normalized_name,
                Document.user_id == user_id
            )
        )
        
        if include_latest_only:
            query = query.filter(Document.is_latest_version == True)
        
        return query.order_by(desc(Document.version)).all()
    
    def get_all_latest_versions(self, db: Session, user_id: str) -> List[Document]:
        """
        Get all documents that are marked as the latest version for a user
        
        Args:
            db: Database session
            user_id: User ID to scope the search
            
        Returns:
            List of Document objects that are the latest versions
        """
        return db.query(Document).filter(
            and_(
                Document.user_id == user_id,
                Document.is_latest_version == True
            )
        ).order_by(Document.normalized_name, desc(Document.version)).all()
    
    def update_version_flags(
        self, 
        db: Session, 
        normalized_name: str, 
        user_id: str, 
        new_version: int
    ) -> None:
        """
        Update is_latest_version flags when a new version is added
        Also cleans up old embeddings from vector database
        
        Args:
            db: Database session
            normalized_name: The normalized document name
            user_id: User ID to scope the update
            new_version: The version number of the new document
        """
        # Get all existing versions before updating flags
        old_versions = db.query(Document).filter(
            and_(
                Document.normalized_name == normalized_name,
                Document.user_id == user_id,
                Document.is_latest_version == True
            )
        ).all()
        
        # Mark all existing versions as not latest
        db.query(Document).filter(
            and_(
                Document.normalized_name == normalized_name,
                Document.user_id == user_id
            )
        ).update({"is_latest_version": False})
        
        # Mark the highest version as latest
        # This handles edge cases where versions might not be sequential
        highest_version = self.get_latest_version_number(db, normalized_name, user_id)
        
        if highest_version > 0:
            db.query(Document).filter(
                and_(
                    Document.normalized_name == normalized_name,
                    Document.user_id == user_id,
                    Document.version == highest_version
                )
            ).update({"is_latest_version": True})
            
            # Clean up old embeddings from vector database
            # Import here to avoid circular imports
            try:
                from app.services.vector_service import vector_service
                
                for old_doc in old_versions:
                    if old_doc.version != highest_version:
                        # Remove embeddings for old versions
                        vector_service.remove_document_chunks(old_doc.id)
                        
            except ImportError:
                # Vector service not available, skip cleanup
                pass
            except Exception:
                # If vector cleanup fails, don't break the version update
                pass
    
    def handle_version_conflicts(
        self, 
        db: Session, 
        normalized_name: str, 
        user_id: str, 
        proposed_version: int
    ) -> int:
        """
        Handle version conflicts and determine the appropriate version number
        
        Args:
            db: Database session
            normalized_name: The normalized document name
            user_id: User ID to scope the search
            proposed_version: The version number detected from filename
            
        Returns:
            The final version number to use (may be adjusted to avoid conflicts)
        """
        existing_versions = db.query(Document.version).filter(
            and_(
                Document.normalized_name == normalized_name,
                Document.user_id == user_id
            )
        ).all()
        
        existing_version_numbers = {v[0] for v in existing_versions}
        
        # If proposed version doesn't conflict, use it
        if proposed_version not in existing_version_numbers:
            return proposed_version
        
        # If it conflicts, find the next available version number
        # Start from the proposed version and increment until we find a free slot
        candidate_version = proposed_version
        while candidate_version in existing_version_numbers:
            candidate_version += 1
        
        return candidate_version
    
    def get_version_history(
        self, 
        db: Session, 
        normalized_name: str, 
        user_id: str
    ) -> Dict[str, Any]:
        """
        Get comprehensive version history for a document
        
        Args:
            db: Database session
            normalized_name: The normalized document name
            user_id: User ID to scope the search
            
        Returns:
            Dictionary containing version history information
        """
        versions = self.get_document_versions(db, normalized_name, user_id)
        
        if not versions:
            return {
                'normalized_name': normalized_name,
                'total_versions': 0,
                'latest_version': None,
                'versions': [],
                'has_gaps': False,
                'missing_versions': []
            }
        
        version_numbers = [doc.version for doc in versions]
        version_numbers.sort()
        
        # Check for gaps in version sequence
        expected_versions = set(range(1, max(version_numbers) + 1))
        actual_versions = set(version_numbers)
        missing_versions = sorted(expected_versions - actual_versions)
        
        latest_version = max(versions, key=lambda x: x.version)
        
        return {
            'normalized_name': normalized_name,
            'total_versions': len(versions),
            'latest_version': latest_version.version,
            'versions': [
                {
                    'version': doc.version,
                    'original_name': doc.original_name,
                    'created_at': doc.created_at,
                    'is_latest': doc.is_latest_version,
                    'processing_status': doc.processing_status
                }
                for doc in sorted(versions, key=lambda x: x.version, reverse=True)
            ],
            'has_gaps': len(missing_versions) > 0,
            'missing_versions': missing_versions
        }
    
    def validate_version_consistency(self, db: Session, user_id: str) -> List[Dict[str, Any]]:
        """
        Validate version consistency across all documents for a user
        
        Args:
            db: Database session
            user_id: User ID to validate
            
        Returns:
            List of inconsistency reports
        """
        inconsistencies = []
        
        # Get all unique normalized names for the user
        normalized_names = db.query(Document.normalized_name).filter(
            Document.user_id == user_id
        ).distinct().all()
        
        for (normalized_name,) in normalized_names:
            # Check if multiple documents are marked as latest
            latest_count = db.query(Document).filter(
                and_(
                    Document.normalized_name == normalized_name,
                    Document.user_id == user_id,
                    Document.is_latest_version == True
                )
            ).count()
            
            if latest_count > 1:
                inconsistencies.append({
                    'type': 'multiple_latest',
                    'normalized_name': normalized_name,
                    'description': f'Multiple documents marked as latest version ({latest_count} found)',
                    'severity': 'high'
                })
            elif latest_count == 0:
                # Check if there are any documents at all
                total_count = db.query(Document).filter(
                    and_(
                        Document.normalized_name == normalized_name,
                        Document.user_id == user_id
                    )
                ).count()
                
                if total_count > 0:
                    inconsistencies.append({
                        'type': 'no_latest',
                        'normalized_name': normalized_name,
                        'description': f'No document marked as latest version ({total_count} versions exist)',
                        'severity': 'medium'
                    })
        
        return inconsistencies
    
    def repair_version_flags(self, db: Session, user_id: str) -> Dict[str, Any]:
        """
        Repair version flags by ensuring each document group has exactly one latest version
        
        Args:
            db: Database session
            user_id: User ID to repair
            
        Returns:
            Summary of repairs made
        """
        repairs_made = []
        
        # Get all unique normalized names
        normalized_names = db.query(Document.normalized_name).filter(
            Document.user_id == user_id
        ).distinct().all()
        
        for (normalized_name,) in normalized_names:
            # Get all versions for this document
            versions = db.query(Document).filter(
                and_(
                    Document.normalized_name == normalized_name,
                    Document.user_id == user_id
                )
            ).order_by(desc(Document.version)).all()
            
            if not versions:
                continue
            
            # Find the actual highest version
            highest_version = max(versions, key=lambda x: x.version)
            
            # Reset all flags
            for doc in versions:
                doc.is_latest_version = False
            
            # Set the highest version as latest
            highest_version.is_latest_version = True
            
            repairs_made.append({
                'normalized_name': normalized_name,
                'latest_version': highest_version.version,
                'total_versions': len(versions)
            })
        
        db.commit()
        
        return {
            'repairs_made': len(repairs_made),
            'documents_repaired': repairs_made
        }


# Global service instance
version_service = DocumentVersionService()