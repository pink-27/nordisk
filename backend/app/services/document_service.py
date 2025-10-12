import os
import hashlib
import re
import shutil
import logging
from pathlib import Path
from typing import List, Optional, Tuple, Dict, Any
from fastapi import UploadFile, HTTPException
from sqlalchemy.orm import Session
import PyPDF2
from docx import Document as DocxDocument
import openpyxl
import csv
try:
    import magic
    MAGIC_AVAILABLE = True
except ImportError:
    MAGIC_AVAILABLE = False
    import mimetypes
import tempfile

from app.models.document import Document, DocumentMetadata
from app.schemas.document import (
    DocumentCreate, DocumentMetadataCreate, DocumentUploadResponse,
    DocumentProcessingError, BulkUploadResponse, DocumentValidationResult,
    DocumentVersionInfo, ProcessingStatus, SupportedMimeType
)
from app.core.config import get_settings
from app.services.version_service import version_service
from app.services.embedding_service import embedding_service
from app.services.vector_service import vector_service

logger = logging.getLogger(__name__)


class DocumentProcessingService:
    """Service for handling document upload, validation, and text extraction"""
    
    def __init__(self, upload_dir: str = None):
        self.settings = get_settings()
        self.upload_dir = Path(upload_dir or self.settings.UPLOAD_DIR or "uploads")
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        
        # Maximum file size (50MB by default)
        self.max_file_size = getattr(self.settings, 'MAX_FILE_SIZE', 50 * 1024 * 1024)
        
        # Supported file extensions
        self.supported_extensions = {
            '.pdf': SupportedMimeType.PDF,
            '.docx': SupportedMimeType.DOCX,
            '.doc': SupportedMimeType.DOC,
            '.txt': SupportedMimeType.TXT,
            '.csv': SupportedMimeType.CSV,
            '.xlsx': SupportedMimeType.XLSX,
            '.xls': SupportedMimeType.XLS
        }
    
    async def validate_file(self, file: UploadFile) -> DocumentValidationResult:
        """Validate uploaded file for size, type, and basic integrity"""
        warnings = []
        
        # Check file size
        if hasattr(file.file, 'seek') and hasattr(file.file, 'tell'):
            file.file.seek(0, 2)  # Seek to end
            file_size = file.file.tell()
            file.file.seek(0)  # Reset to beginning
        else:
            # Fallback: read content to get size
            content = await file.read()
            file_size = len(content)
            # Reset file for further processing
            file.file = tempfile.SpooledTemporaryFile()
            file.file.write(content)
            file.file.seek(0)
        
        if file_size == 0:
            return DocumentValidationResult(
                is_valid=False,
                filename=file.filename,
                file_size=file_size,
                mime_type="",
                error_message="File is empty"
            )
        
        if file_size > self.max_file_size:
            return DocumentValidationResult(
                is_valid=False,
                filename=file.filename,
                file_size=file_size,
                mime_type="",
                error_message=f"File size ({file_size} bytes) exceeds maximum allowed size ({self.max_file_size} bytes)"
            )
        
        # Check file extension
        file_ext = Path(file.filename).suffix.lower()
        if file_ext not in self.supported_extensions:
            return DocumentValidationResult(
                is_valid=False,
                filename=file.filename,
                file_size=file_size,
                mime_type="",
                error_message=f"Unsupported file extension: {file_ext}. Supported: {list(self.supported_extensions.keys())}"
            )
        
        # Detect MIME type
        try:
            if MAGIC_AVAILABLE:
                # Read first chunk for MIME detection
                chunk = await file.read(1024)
                file.file.seek(0)  # Reset file position
                
                mime_type = magic.from_buffer(chunk, mime=True)
                
                # Validate MIME type matches extension
                expected_mime = self.supported_extensions[file_ext]
                if mime_type != expected_mime.value:
                    # Some flexibility for text files
                    if file_ext == '.txt' and mime_type.startswith('text/'):
                        mime_type = SupportedMimeType.TXT.value
                    elif file_ext == '.csv' and mime_type in ['text/plain', 'text/csv']:
                        mime_type = SupportedMimeType.CSV.value
                    else:
                        warnings.append(f"MIME type mismatch: detected {mime_type}, expected {expected_mime.value}")
                        mime_type = expected_mime.value  # Use expected type
            else:
                # Fallback to mimetypes module
                mime_type, _ = mimetypes.guess_type(file.filename)
                if not mime_type or mime_type not in [mime.value for mime in SupportedMimeType]:
                    mime_type = self.supported_extensions[file_ext].value
                    warnings.append("Using extension-based MIME type detection (libmagic not available)")
            
        except Exception as e:
            # Fallback to extension-based detection
            mime_type = self.supported_extensions[file_ext].value
            warnings.append(f"Could not detect MIME type, using extension-based detection: {str(e)}")
        
        return DocumentValidationResult(
            is_valid=True,
            filename=file.filename,
            file_size=file_size,
            mime_type=mime_type,
            warnings=warnings
        )
    
    def detect_document_version(self, filename: str) -> DocumentVersionInfo:
        """Detect document version from filename patterns using enhanced version service"""
        return version_service.detect_document_version(filename)
    
    def calculate_checksum(self, file_path: Path) -> str:
        """Calculate SHA-256 checksum of file"""
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                sha256_hash.update(chunk)
        return sha256_hash.hexdigest()
    
    async def save_uploaded_file(self, file: UploadFile, user_id: str) -> Path:
        """Save uploaded file to disk with unique filename"""
        # Create user-specific directory
        user_dir = self.upload_dir / user_id
        user_dir.mkdir(parents=True, exist_ok=True)
        
        # Generate unique filename to avoid conflicts
        file_ext = Path(file.filename).suffix
        unique_filename = f"{hashlib.md5(file.filename.encode()).hexdigest()}{file_ext}"
        file_path = user_dir / unique_filename
        
        # Save file
        with open(file_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)
        
        return file_path
    
    def extract_text_from_pdf(self, file_path: Path) -> Tuple[str, Optional[int]]:
        """Extract text from PDF file"""
        try:
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                
                # Check if PDF is encrypted
                if pdf_reader.is_encrypted:
                    raise ValueError("PDF is encrypted and cannot be processed")
                
                text_content = []
                page_count = len(pdf_reader.pages)
                
                for page in pdf_reader.pages:
                    text = page.extract_text()
                    if text.strip():  # Only add non-empty pages
                        text_content.append(text)
                
                return "\n\n".join(text_content), page_count
                
        except Exception as e:
            raise ValueError(f"Failed to extract text from PDF: {str(e)}")
    
    def extract_text_from_docx(self, file_path: Path) -> Tuple[str, Optional[int]]:
        """Extract text from DOCX file"""
        try:
            doc = DocxDocument(file_path)
            
            text_content = []
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    text_content.append(paragraph.text)
            
            # Extract text from tables
            for table in doc.tables:
                for row in table.rows:
                    row_text = []
                    for cell in row.cells:
                        if cell.text.strip():
                            row_text.append(cell.text.strip())
                    if row_text:
                        text_content.append(" | ".join(row_text))
            
            return "\n\n".join(text_content), None  # DOCX doesn't have clear page concept
            
        except Exception as e:
            raise ValueError(f"Failed to extract text from DOCX: {str(e)}")
    
    def extract_text_from_xlsx(self, file_path: Path) -> Tuple[str, Optional[int]]:
        """Extract text from XLSX file"""
        try:
            workbook = openpyxl.load_workbook(file_path, data_only=True)
            
            text_content = []
            sheet_count = 0
            
            for sheet_name in workbook.sheetnames:
                sheet = workbook[sheet_name]
                sheet_count += 1
                
                sheet_text = [f"Sheet: {sheet_name}"]
                
                for row in sheet.iter_rows(values_only=True):
                    row_text = []
                    for cell in row:
                        if cell is not None and str(cell).strip():
                            row_text.append(str(cell).strip())
                    if row_text:
                        sheet_text.append(" | ".join(row_text))
                
                if len(sheet_text) > 1:  # More than just the sheet name
                    text_content.append("\n".join(sheet_text))
            
            return "\n\n".join(text_content), sheet_count
            
        except Exception as e:
            raise ValueError(f"Failed to extract text from XLSX: {str(e)}")
    
    def extract_text_from_csv(self, file_path: Path) -> Tuple[str, Optional[int]]:
        """Extract text from CSV file"""
        try:
            text_content = []
            
            with open(file_path, 'r', encoding='utf-8', newline='') as csvfile:
                # Try to detect delimiter
                sample = csvfile.read(1024)
                csvfile.seek(0)
                sniffer = csv.Sniffer()
                delimiter = sniffer.sniff(sample).delimiter
                
                reader = csv.reader(csvfile, delimiter=delimiter)
                
                for row in reader:
                    row_text = []
                    for cell in row:
                        if cell and cell.strip():
                            row_text.append(cell.strip())
                    if row_text:
                        text_content.append(" | ".join(row_text))
            
            return "\n".join(text_content), None
            
        except Exception as e:
            raise ValueError(f"Failed to extract text from CSV: {str(e)}")
    
    def extract_text_from_txt(self, file_path: Path) -> Tuple[str, Optional[int]]:
        """Extract text from TXT file"""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                content = file.read()
                return content, None
                
        except UnicodeDecodeError:
            # Try with different encodings
            for encoding in ['latin-1', 'cp1252', 'iso-8859-1']:
                try:
                    with open(file_path, 'r', encoding=encoding) as file:
                        content = file.read()
                        return content, None
                except UnicodeDecodeError:
                    continue
            
            raise ValueError("Failed to decode text file with any supported encoding")
        except Exception as e:
            raise ValueError(f"Failed to extract text from TXT: {str(e)}")
    
    def extract_document_text(self, file_path: Path, mime_type: str) -> Tuple[str, Optional[int]]:
        """Extract text from document based on MIME type"""
        try:
            if mime_type == SupportedMimeType.PDF.value:
                return self.extract_text_from_pdf(file_path)
            elif mime_type == SupportedMimeType.DOCX.value:
                return self.extract_text_from_docx(file_path)
            elif mime_type == SupportedMimeType.XLSX.value:
                return self.extract_text_from_xlsx(file_path)
            elif mime_type == SupportedMimeType.CSV.value:
                return self.extract_text_from_csv(file_path)
            elif mime_type == SupportedMimeType.TXT.value:
                return self.extract_text_from_txt(file_path)
            else:
                raise ValueError(f"Unsupported MIME type for text extraction: {mime_type}")
                
        except Exception as e:
            raise ValueError(f"Text extraction failed: {str(e)}")
    
    async def process_single_document(
        self, 
        file: UploadFile, 
        user_id: str, 
        db: Session
    ) -> DocumentUploadResponse:
        """Process a single uploaded document"""
        
        # Validate file
        validation_result = await self.validate_file(file)
        if not validation_result.is_valid:
            raise HTTPException(status_code=400, detail=validation_result.error_message)
        
        try:
            # Save file to disk
            file_path = await self.save_uploaded_file(file, user_id)
            
            # Calculate checksum
            checksum = self.calculate_checksum(file_path)
            
            # Check for duplicate files
            existing_metadata = db.query(DocumentMetadata).filter(
                DocumentMetadata.checksum == checksum
            ).first()
            
            if existing_metadata:
                # File already exists, clean up uploaded file
                os.remove(file_path)
                raise HTTPException(
                    status_code=409, 
                    detail=f"File with identical content already exists (checksum: {checksum})"
                )
            
            # Detect version information
            version_info = self.detect_document_version(file.filename)
            
            # Handle version conflicts and determine final version number
            final_version = version_service.handle_version_conflicts(
                db, version_info.base_name, user_id, version_info.version
            )
            
            # Extract text content
            try:
                extracted_text, page_count = self.extract_document_text(
                    file_path, validation_result.mime_type
                )
            except Exception as e:
                # If text extraction fails, still save the document but mark as failed
                extracted_text = ""
                page_count = None
                processing_status = ProcessingStatus.FAILED
            else:
                processing_status = ProcessingStatus.COMPLETED
            
            # Create metadata record
            metadata_create = DocumentMetadataCreate(
                file_size=validation_result.file_size,
                mime_type=validation_result.mime_type,
                page_count=page_count,
                checksum=checksum
            )
            
            metadata = DocumentMetadata(**metadata_create.dict())
            db.add(metadata)
            db.flush()  # Get the ID
            
            # Create document record
            document_create = DocumentCreate(
                original_name=file.filename,
                normalized_name=version_info.base_name,
                version=final_version,
                file_path=str(file_path),
                extracted_text=extracted_text,
                processing_status=processing_status,
                user_id=user_id,
                document_metadata_id=metadata.id
            )
            
            document = Document(**document_create.dict())
            db.add(document)
            db.flush()  # Get the document ID
            
            # Update version flags using the version service
            version_service.update_version_flags(
                db, version_info.base_name, user_id, final_version
            )
            
            db.commit()
            
            # Process embeddings automatically after successful upload
            embedding_success = False
            if processing_status == ProcessingStatus.COMPLETED and extracted_text.strip():
                try:
                    embedding_result = await self.process_document_embeddings(
                        document_id=document.id,
                        db=db,
                        force_reprocess=True
                    )
                    embedding_success = embedding_result.get("success", False)
                except Exception as e:
                    # Log embedding error but don't fail the upload
                    logger.warning(f"Failed to process embeddings for document {document.id}: {str(e)}")
            
            # Determine final message
            if processing_status == ProcessingStatus.COMPLETED:
                if embedding_success:
                    message = "Document uploaded and processed successfully (including embeddings)"
                else:
                    message = "Document uploaded successfully, but embedding processing failed"
            else:
                message = "Document uploaded but text extraction failed"
            
            return DocumentUploadResponse(
                document_id=document.id,
                original_name=document.original_name,
                normalized_name=document.normalized_name,
                version=document.version,
                processing_status=document.processing_status,
                file_size=metadata.file_size,
                mime_type=metadata.mime_type,
                checksum=metadata.checksum,
                message=message
            )
            
        except HTTPException:
            raise
        except Exception as e:
            # Clean up file if processing failed
            if 'file_path' in locals() and file_path.exists():
                os.remove(file_path)
            raise HTTPException(status_code=500, detail=f"Document processing failed: {str(e)}")
    
    async def process_multiple_documents(
        self, 
        files: List[UploadFile], 
        user_id: str, 
        db: Session
    ) -> BulkUploadResponse:
        """Process multiple uploaded documents"""
        
        successful_uploads = []
        failed_uploads = []
        
        for file in files:
            try:
                result = await self.process_single_document(file, user_id, db)
                successful_uploads.append(result)
            except HTTPException as e:
                failed_uploads.append(DocumentProcessingError(
                    filename=file.filename,
                    error_type="HTTPException",
                    error_message=e.detail,
                    details={"status_code": e.status_code}
                ))
            except Exception as e:
                failed_uploads.append(DocumentProcessingError(
                    filename=file.filename,
                    error_type=type(e).__name__,
                    error_message=str(e)
                ))
        
        return BulkUploadResponse(
            successful_uploads=successful_uploads,
            failed_uploads=failed_uploads,
            total_files=len(files),
            successful_count=len(successful_uploads),
            failed_count=len(failed_uploads)
        )
    
    def get_latest_documents(self, db: Session, user_id: str) -> List[Document]:
        """Get all documents that are the latest versions for a user"""
        return version_service.get_all_latest_versions(db, user_id)
    
    def get_document_versions(
        self, 
        db: Session, 
        normalized_name: str, 
        user_id: str,
        latest_only: bool = False
    ) -> List[Document]:
        """Get all versions of a specific document"""
        return version_service.get_document_versions(
            db, normalized_name, user_id, latest_only
        )
    
    def get_version_history(
        self, 
        db: Session, 
        normalized_name: str, 
        user_id: str
    ) -> Dict[str, Any]:
        """Get comprehensive version history for a document"""
        return version_service.get_version_history(db, normalized_name, user_id)
    
    def validate_version_consistency(self, db: Session, user_id: str) -> List[Dict[str, Any]]:
        """Validate version consistency for all user documents"""
        return version_service.validate_version_consistency(db, user_id)
    
    def repair_version_flags(self, db: Session, user_id: str) -> Dict[str, Any]:
        """Repair version flags to ensure consistency"""
        return version_service.repair_version_flags(db, user_id)
    
    async def process_document_embeddings(
        self, 
        document_id: str, 
        db: Session,
        force_reprocess: bool = False
    ) -> Dict[str, Any]:
        """
        Process embeddings for a document and store in vector database
        
        Args:
            document_id: Document identifier
            db: Database session
            force_reprocess: Force reprocessing even if embeddings exist
            
        Returns:
            Dictionary with processing results
        """
        try:
            # Get document from database
            document = db.query(Document).filter(Document.id == document_id).first()
            if not document:
                return {
                    "success": False,
                    "message": f"Document {document_id} not found",
                    "document_id": document_id
                }
            
            # Check if embeddings already exist in vector database and force_reprocess is False
            if not force_reprocess:
                # Check if document has chunks in vector database
                existing_chunks = vector_service.get_document_chunks(document_id)
                if existing_chunks:
                    return {
                        "success": True,
                        "message": "Document embeddings already exist (use force_reprocess=True to regenerate)",
                        "document_id": document_id,
                        "embedding_info": {
                            "document_id": document_id,
                            "chunk_count": len(existing_chunks),
                            "embedding_dimension": embedding_service.embedding_dimension,
                            "total_characters": sum(len(chunk.get("chunk_text", "")) for chunk in existing_chunks),
                            "processing_time": None
                        }
                    }
            
            # Check if document has extracted text
            if not document.extracted_text or not document.extracted_text.strip():
                return {
                    "success": False,
                    "message": "Document has no extracted text to process",
                    "document_id": document_id
                }
            
            import time
            start_time = time.time()
            
            # Generate embeddings for the document
            embedding_result = embedding_service.generate_document_embeddings(document.extracted_text)
            
            if not embedding_result["chunks"]:
                return {
                    "success": False,
                    "message": "No valid chunks generated from document text",
                    "document_id": document_id
                }
            
            # Mark that embeddings have been processed (store None since embeddings are in vector DB)
            document.embeddings = None
            
            # Prepare metadata for vector database
            metadata = {
                "document_name": document.original_name,
                "normalized_name": document.normalized_name,
                "version": document.version,
                "user_id": document.user_id,
                "created_at": document.created_at.isoformat() if document.created_at else None,
                "mime_type": document.document_metadata.mime_type if document.document_metadata else None
            }
            
            # Add chunks to vector database
            vector_success = vector_service.add_document_chunks(
                document_id=document_id,
                chunks=embedding_result["chunks"],
                embeddings=embedding_result["embeddings"],
                metadata=metadata
            )
            
            if not vector_success:
                return {
                    "success": False,
                    "message": "Failed to store embeddings in vector database",
                    "document_id": document_id
                }
            
            # Update document processing status if it was failed before
            if document.processing_status == ProcessingStatus.FAILED:
                document.processing_status = ProcessingStatus.COMPLETED
            
            db.commit()
            
            processing_time = time.time() - start_time
            
            return {
                "success": True,
                "message": "Document embeddings processed successfully",
                "document_id": document_id,
                "embedding_info": {
                    "document_id": document_id,
                    "chunk_count": embedding_result["chunk_count"],
                    "embedding_dimension": embedding_result["embedding_dimension"],
                    "total_characters": sum(len(chunk) for chunk in embedding_result["chunks"]),
                    "processing_time": processing_time
                }
            }
            
        except Exception as e:
            return {
                "success": False,
                "message": f"Embedding processing failed: {str(e)}",
                "document_id": document_id
            }
    
    async def process_embeddings_for_latest_documents(
        self, 
        db: Session, 
        user_id: str,
        force_reprocess: bool = False
    ) -> Dict[str, Any]:
        """
        Process embeddings for all latest version documents for a user
        
        Args:
            db: Database session
            user_id: User identifier
            force_reprocess: Force reprocessing even if embeddings exist
            
        Returns:
            Dictionary with batch processing results
        """
        try:
            # Get all latest version documents for the user
            latest_documents = self.get_latest_documents(db, user_id)
            
            if not latest_documents:
                return {
                    "success": True,
                    "message": "No documents found for user",
                    "user_id": user_id,
                    "processed_count": 0,
                    "failed_count": 0,
                    "results": []
                }
            
            results = []
            processed_count = 0
            failed_count = 0
            
            for document in latest_documents:
                result = await self.process_document_embeddings(
                    document.id, db, force_reprocess
                )
                results.append(result)
                
                if result["success"]:
                    processed_count += 1
                else:
                    failed_count += 1
            
            return {
                "success": True,
                "message": f"Processed embeddings for {processed_count} documents, {failed_count} failed",
                "user_id": user_id,
                "processed_count": processed_count,
                "failed_count": failed_count,
                "results": results
            }
            
        except Exception as e:
            return {
                "success": False,
                "message": f"Batch embedding processing failed: {str(e)}",
                "user_id": user_id,
                "processed_count": 0,
                "failed_count": 0,
                "results": []
            }
    
    async def get_user_documents(
        self, 
        db: Session, 
        user_id: str, 
        latest_only: bool = True
    ) -> List[Document]:
        """
        Get documents for a specific user
        
        Args:
            db: Database session
            user_id: User identifier
            latest_only: If True, return only latest versions of documents
            
        Returns:
            List of Document objects
        """
        try:
            if latest_only:
                return self.get_latest_documents(db, user_id)
            else:
                # Get all documents for user
                return db.query(Document).filter(Document.user_id == user_id).all()
                
        except Exception as e:
            logger.error(f"Error getting user documents: {str(e)}")
            raise


# Global service instance
document_service = DocumentProcessingService()