from pydantic import BaseModel, Field, validator
from datetime import datetime
from typing import List, Optional, Dict, Any
from enum import Enum
import mimetypes


class ProcessingStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class SupportedMimeType(str, Enum):
    PDF = "application/pdf"
    DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    DOC = "application/msword"
    TXT = "text/plain"
    CSV = "text/csv"
    XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    XLS = "application/vnd.ms-excel"


class DocumentMetadataBase(BaseModel):
    file_size: int = Field(gt=0, description="File size in bytes")
    mime_type: str = Field(description="MIME type of the file")
    page_count: Optional[int] = Field(None, ge=0, description="Number of pages (for paginated documents)")
    checksum: str = Field(description="SHA-256 checksum of the file")
    
    @validator('mime_type')
    def validate_mime_type(cls, v):
        supported_types = [mime.value for mime in SupportedMimeType]
        if v not in supported_types:
            raise ValueError(f"Unsupported MIME type: {v}. Supported types: {supported_types}")
        return v


class DocumentMetadataCreate(DocumentMetadataBase):
    pass


class DocumentMetadata(DocumentMetadataBase):
    id: str
    upload_date: datetime
    
    class Config:
        from_attributes = True


class DocumentBase(BaseModel):
    original_name: str = Field(max_length=255, description="Original filename")
    normalized_name: str = Field(max_length=255, description="Normalized filename without version")
    version: int = Field(ge=1, description="Document version number")
    
    @validator('original_name', 'normalized_name')
    def validate_filename(cls, v):
        if not v or v.strip() == "":
            raise ValueError("Filename cannot be empty")
        # Basic filename validation - no path traversal
        if ".." in v or "/" in v or "\\" in v:
            raise ValueError("Invalid filename - path traversal not allowed")
        return v.strip()


class DocumentCreate(DocumentBase):
    file_path: str = Field(description="Path to stored file")
    extracted_text: str = Field(default="", description="Extracted text content")
    processing_status: ProcessingStatus = Field(default=ProcessingStatus.PENDING)
    user_id: str = Field(description="ID of user who uploaded the document")
    document_metadata_id: str = Field(description="ID of associated metadata")


class DocumentUpdate(BaseModel):
    extracted_text: Optional[str] = None
    processing_status: Optional[ProcessingStatus] = None
    embeddings: Optional[List[float]] = None
    is_latest_version: Optional[bool] = None


class Document(DocumentBase):
    id: str
    file_path: str
    extracted_text: str
    processing_status: ProcessingStatus
    embeddings: Optional[List[float]] = None
    is_latest_version: bool
    created_at: datetime
    updated_at: datetime
    user_id: str
    document_metadata: DocumentMetadata
    
    class Config:
        from_attributes = True


class DocumentUploadResponse(BaseModel):
    """Response model for document upload"""
    document_id: str
    original_name: str
    normalized_name: str
    version: int
    processing_status: ProcessingStatus
    file_size: int
    mime_type: str
    checksum: str
    message: str


class DocumentProcessingError(BaseModel):
    """Model for document processing errors"""
    filename: str
    error_type: str
    error_message: str
    details: Optional[Dict[str, Any]] = None


class BulkUploadResponse(BaseModel):
    """Response model for bulk document upload"""
    successful_uploads: List[DocumentUploadResponse]
    failed_uploads: List[DocumentProcessingError]
    total_files: int
    successful_count: int
    failed_count: int


class DocumentValidationResult(BaseModel):
    """Result of document validation"""
    is_valid: bool
    filename: str
    file_size: int
    mime_type: str
    error_message: Optional[str] = None
    warnings: List[str] = Field(default_factory=list)


class DocumentVersionInfo(BaseModel):
    """Information about document version detection"""
    base_name: str
    version: int
    has_version_pattern: bool
    version_pattern: Optional[str] = None
    version_details: Optional[Dict[str, Any]] = None