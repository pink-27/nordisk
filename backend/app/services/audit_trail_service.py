"""
Audit Trail Service

Provides comprehensive audit trail logging with structured logging for all queries and responses,
evidence chain tracking, immutable records with tamper detection, and audit report generation.
"""

import hashlib
import json
import logging
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc, func
import csv
import io
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors

from app.models.audit_log import AuditLog, DocumentSource, DocumentAccess
from app.models.document import Document
from app.models.user import User
from app.schemas.audit_log import (
    AuditLogCreate, 
    EvidenceChain, 
    DocumentAccessCreate, 
    AccessAction,
    DocumentSource as DocumentSourceSchema
)
from app.db.database import get_db


logger = logging.getLogger(__name__)


class AuditTrailService:
    """Service for managing comprehensive audit trails and evidence chains"""
    
    def __init__(self, db: Session):
        self.db = db
    
    async def log_query(
        self, 
        user_id: str, 
        session_id: str,
        question: str, 
        response: str, 
        sources: List[DocumentSourceSchema], 
        confidence: float,
        response_time: float,
        framework: Optional[str] = None,
        query_metadata: Optional[Dict[str, Any]] = None
    ) -> AuditLog:
        """
        Log a query with complete audit trail information.
        Creates immutable audit record with tamper detection.
        """
        try:
            # Create audit log entry
            audit_log_data = AuditLogCreate(
                user_id=user_id,
                session_id=session_id,
                query=question,
                response=response,
                overall_confidence=confidence,
                framework=framework,
                response_time=response_time,
                sources=sources,
                query_metadata=query_metadata or {}
            )
            
            # Create database record
            db_audit_log = AuditLog(
                user_id=audit_log_data.user_id,
                session_id=audit_log_data.session_id,
                query=audit_log_data.query,
                response=audit_log_data.response,
                overall_confidence=audit_log_data.overall_confidence,
                framework=audit_log_data.framework,
                response_time=audit_log_data.response_time,
                query_metadata=audit_log_data.query_metadata
            )
            
            self.db.add(db_audit_log)
            self.db.flush()  # Get the ID without committing
            
            # Add document sources
            for source in sources:
                db_source = DocumentSource(
                    audit_log_id=db_audit_log.id,
                    document_id=source.document_id,
                    document_name=source.document_name,
                    document_version=str(source.document_version),
                    relevant_sections=source.relevant_sections,
                    page_numbers=source.page_numbers,
                    confidence=source.confidence
                )
                self.db.add(db_source)
            
            # Generate integrity hash for tamper detection
            integrity_hash = self._generate_integrity_hash(db_audit_log, sources)
            db_audit_log.query_metadata = {
                **(query_metadata or {}),
                "integrity_hash": integrity_hash,
                "created_timestamp": datetime.utcnow().isoformat()
            }
            
            self.db.commit()
            self.db.refresh(db_audit_log)
            
            logger.info(f"Audit log created: {db_audit_log.id} for user {user_id}")
            return db_audit_log
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to create audit log: {str(e)}")
            raise
    
    async def track_document_access(
        self, 
        document_id: str, 
        user_id: str, 
        action: AccessAction,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> DocumentAccess:
        """Track document access for audit purposes"""
        try:
            access_data = DocumentAccessCreate(
                document_id=document_id,
                user_id=user_id,
                action=action,
                ip_address=ip_address,
                user_agent=user_agent
            )
            
            db_access = DocumentAccess(
                document_id=access_data.document_id,
                user_id=access_data.user_id,
                action=access_data.action.value,
                ip_address=access_data.ip_address,
                user_agent=access_data.user_agent
            )
            
            self.db.add(db_access)
            self.db.commit()
            self.db.refresh(db_access)
            
            logger.info(f"Document access tracked: {document_id} by user {user_id} - {action}")
            return db_access
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to track document access: {str(e)}")
            raise
    
    async def generate_evidence_chain(self, query_id: str) -> Optional[EvidenceChain]:
        """Generate complete evidence chain for a specific query"""
        try:
            # Get audit log with all related data
            audit_log = self.db.query(AuditLog).filter(
                AuditLog.id == query_id
            ).first()
            
            if not audit_log:
                return None
            
            # Get document sources with full document information
            sources = []
            for source in audit_log.sources:
                document = self.db.query(Document).filter(
                    Document.id == source.document_id
                ).first()
                
                if document:
                    source_schema = DocumentSourceSchema(
                        document_id=source.document_id,
                        document_name=source.document_name,
                        document_version=int(source.document_version),
                        relevant_sections=source.relevant_sections,
                        page_numbers=source.page_numbers,
                        confidence=source.confidence
                    )
                    sources.append(source_schema)
            
            # Verify integrity
            is_tampered = await self._verify_integrity(audit_log, sources)
            if is_tampered:
                logger.warning(f"Potential tampering detected in audit log {query_id}")
            
            evidence_chain = EvidenceChain(
                query_id=audit_log.id,
                query=audit_log.query,
                timestamp=audit_log.timestamp,
                user_id=audit_log.user_id,
                response=audit_log.response,
                confidence=audit_log.overall_confidence,
                sources=sources,
                framework_used=audit_log.framework
            )
            
            return evidence_chain
            
        except Exception as e:
            logger.error(f"Failed to generate evidence chain: {str(e)}")
            raise
    
    async def export_audit_report(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        user_id: Optional[str] = None,
        framework: Optional[str] = None,
        format_type: str = "pdf"
    ) -> bytes:
        """Generate and export comprehensive audit report"""
        try:
            # Build query filters
            filters = []
            if start_date:
                filters.append(AuditLog.timestamp >= start_date)
            if end_date:
                filters.append(AuditLog.timestamp <= end_date)
            if user_id:
                filters.append(AuditLog.user_id == user_id)
            if framework:
                filters.append(AuditLog.framework == framework)
            
            # Get audit logs with related data
            query = self.db.query(AuditLog).filter(and_(*filters)) if filters else self.db.query(AuditLog)
            audit_logs = query.order_by(desc(AuditLog.timestamp)).all()
            
            if format_type.lower() == "csv":
                return await self._generate_csv_report(audit_logs)
            elif format_type.lower() == "pdf":
                return await self._generate_pdf_report(audit_logs, start_date, end_date)
            else:
                raise ValueError(f"Unsupported format: {format_type}")
                
        except Exception as e:
            logger.error(f"Failed to export audit report: {str(e)}")
            raise
    
    async def get_audit_logs(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        user_id: Optional[str] = None,
        session_id: Optional[str] = None,
        framework: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> Tuple[List[AuditLog], int]:
        """Get audit logs with filtering and pagination"""
        try:
            # Build query filters
            filters = []
            if start_date:
                filters.append(AuditLog.timestamp >= start_date)
            if end_date:
                filters.append(AuditLog.timestamp <= end_date)
            if user_id:
                filters.append(AuditLog.user_id == user_id)
            if session_id:
                filters.append(AuditLog.session_id == session_id)
            if framework:
                filters.append(AuditLog.framework == framework)
            
            # Get total count
            total_query = self.db.query(func.count(AuditLog.id))
            if filters:
                total_query = total_query.filter(and_(*filters))
            total_count = total_query.scalar()
            
            # Get paginated results
            query = self.db.query(AuditLog)
            if filters:
                query = query.filter(and_(*filters))
            
            audit_logs = query.order_by(desc(AuditLog.timestamp)).offset(offset).limit(limit).all()
            
            return audit_logs, total_count
            
        except Exception as e:
            logger.error(f"Failed to get audit logs: {str(e)}")
            raise
    
    async def verify_audit_integrity(self, query_id: str) -> Dict[str, Any]:
        """Verify the integrity of a specific audit log entry"""
        try:
            audit_log = self.db.query(AuditLog).filter(AuditLog.id == query_id).first()
            if not audit_log:
                return {"valid": False, "error": "Audit log not found"}
            
            # Get sources
            sources = []
            for source in audit_log.sources:
                source_schema = DocumentSourceSchema(
                    document_id=source.document_id,
                    document_name=source.document_name,
                    document_version=int(source.document_version),
                    relevant_sections=source.relevant_sections,
                    page_numbers=source.page_numbers,
                    confidence=source.confidence
                )
                sources.append(source_schema)
            
            # Verify integrity
            is_tampered = await self._verify_integrity(audit_log, sources)
            
            return {
                "valid": not is_tampered,
                "query_id": query_id,
                "timestamp": audit_log.timestamp,
                "integrity_verified": not is_tampered,
                "tamper_detected": is_tampered
            }
            
        except Exception as e:
            logger.error(f"Failed to verify audit integrity: {str(e)}")
            return {"valid": False, "error": str(e)}
    
    def _generate_integrity_hash(self, audit_log: AuditLog, sources: List[DocumentSourceSchema]) -> str:
        """Generate integrity hash for tamper detection"""
        # Create deterministic string representation
        data_to_hash = {
            "user_id": audit_log.user_id,
            "session_id": audit_log.session_id,
            "query": audit_log.query,
            "response": audit_log.response,
            "confidence": audit_log.overall_confidence,
            "framework": audit_log.framework,
            "response_time": audit_log.response_time,
            "sources": [
                {
                    "document_id": source.document_id,
                    "document_name": source.document_name,
                    "document_version": source.document_version,
                    "relevant_sections": sorted(source.relevant_sections),
                    "page_numbers": sorted(source.page_numbers),
                    "confidence": source.confidence
                }
                for source in sorted(sources, key=lambda x: x.document_id)
            ]
        }
        
        # Generate hash
        data_string = json.dumps(data_to_hash, sort_keys=True, separators=(',', ':'))
        return hashlib.sha256(data_string.encode()).hexdigest()
    
    async def _verify_integrity(self, audit_log: AuditLog, sources: List[DocumentSourceSchema]) -> bool:
        """Verify if audit log has been tampered with"""
        try:
            # Get stored hash
            stored_hash = audit_log.query_metadata.get("integrity_hash") if audit_log.query_metadata else None
            if not stored_hash:
                return True  # No hash to verify against, assume tampered
            
            # Generate current hash
            current_hash = self._generate_integrity_hash(audit_log, sources)
            
            # Compare hashes
            return stored_hash != current_hash
            
        except Exception as e:
            logger.error(f"Failed to verify integrity: {str(e)}")
            return True  # Assume tampered on error
    
    async def _generate_csv_report(self, audit_logs: List[AuditLog]) -> bytes:
        """Generate CSV format audit report"""
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Write header
        writer.writerow([
            'Timestamp', 'User ID', 'Session ID', 'Query', 'Response', 
            'Confidence', 'Framework', 'Response Time', 'Sources Count',
            'Document Names', 'Integrity Status'
        ])
        
        # Write data
        for log in audit_logs:
            # Get document names
            doc_names = [source.document_name for source in log.sources]
            
            # Check integrity
            sources = []
            for source in log.sources:
                source_schema = DocumentSourceSchema(
                    document_id=source.document_id,
                    document_name=source.document_name,
                    document_version=int(source.document_version),
                    relevant_sections=source.relevant_sections,
                    page_numbers=source.page_numbers,
                    confidence=source.confidence
                )
                sources.append(source_schema)
            
            is_tampered = await self._verify_integrity(log, sources)
            integrity_status = "TAMPERED" if is_tampered else "VERIFIED"
            
            writer.writerow([
                log.timestamp.isoformat(),
                log.user_id,
                log.session_id,
                log.query[:100] + "..." if len(log.query) > 100 else log.query,
                log.response[:100] + "..." if len(log.response) > 100 else log.response,
                log.overall_confidence,
                log.framework or "N/A",
                log.response_time,
                len(log.sources),
                "; ".join(doc_names),
                integrity_status
            ])
        
        # Convert to bytes
        output.seek(0)
        return output.getvalue().encode('utf-8')
    
    async def _generate_pdf_report(
        self, 
        audit_logs: List[AuditLog], 
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> bytes:
        """Generate PDF format audit report"""
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter)
        styles = getSampleStyleSheet()
        story = []
        
        # Title
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=16,
            spaceAfter=30,
            alignment=1  # Center alignment
        )
        story.append(Paragraph("Audit Trail Report", title_style))
        story.append(Spacer(1, 12))
        
        # Report metadata
        report_info = [
            ["Report Generated:", datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")],
            ["Total Entries:", str(len(audit_logs))],
        ]
        
        if start_date:
            report_info.append(["Start Date:", start_date.strftime("%Y-%m-%d")])
        if end_date:
            report_info.append(["End Date:", end_date.strftime("%Y-%m-%d")])
        
        info_table = Table(report_info, colWidths=[2*inch, 3*inch])
        info_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.lightgrey),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
        ]))
        story.append(info_table)
        story.append(Spacer(1, 20))
        
        # Audit log entries
        if audit_logs:
            story.append(Paragraph("Audit Log Entries", styles['Heading2']))
            story.append(Spacer(1, 12))
            
            for i, log in enumerate(audit_logs[:50]):  # Limit to first 50 for PDF size
                # Entry header
                entry_data = [
                    ["Entry ID:", log.id],
                    ["Timestamp:", log.timestamp.strftime("%Y-%m-%d %H:%M:%S")],
                    ["User ID:", log.user_id],
                    ["Session ID:", log.session_id],
                    ["Framework:", log.framework or "N/A"],
                    ["Confidence:", f"{log.overall_confidence:.2f}"],
                    ["Response Time:", f"{log.response_time:.3f}s"],
                ]
                
                entry_table = Table(entry_data, colWidths=[1.5*inch, 4*inch])
                entry_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, -1), colors.lightblue),
                    ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
                    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                    ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
                    ('FONTSIZE', (0, 0), (-1, -1), 9),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
                ]))
                story.append(entry_table)
                story.append(Spacer(1, 6))
                
                # Query and response
                story.append(Paragraph(f"<b>Query:</b> {log.query}", styles['Normal']))
                story.append(Spacer(1, 6))
                story.append(Paragraph(f"<b>Response:</b> {log.response[:200]}{'...' if len(log.response) > 200 else ''}", styles['Normal']))
                story.append(Spacer(1, 12))
                
                if i < len(audit_logs) - 1:
                    story.append(Spacer(1, 12))
        
        # Build PDF
        doc.build(story)
        buffer.seek(0)
        return buffer.getvalue()