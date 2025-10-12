from pydantic import BaseModel, Field
from datetime import datetime
from typing import List, Optional, Dict, Any
from enum import Enum


class AccessAction(str, Enum):
    VIEW = "view"
    DOWNLOAD = "download"
    QUERY = "query"
    UPLOAD = "upload"
    DELETE = "delete"


class DocumentSource(BaseModel):
    document_id: str
    document_name: str
    document_version: int
    relevant_sections: List[str] = Field(default_factory=list)
    page_numbers: List[int] = Field(default_factory=list)
    confidence: float = Field(ge=0.0, le=1.0)
    
    class Config:
        from_attributes = True


class AuditLogBase(BaseModel):
    user_id: str
    session_id: str
    query: str
    response: str
    overall_confidence: float = Field(ge=0.0, le=1.0)
    framework: Optional[str] = None
    response_time: float = Field(ge=0.0)


class AuditLogCreate(AuditLogBase):
    sources: List[DocumentSource] = Field(default_factory=list)
    query_metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)


class AuditLog(AuditLogBase):
    id: str
    timestamp: datetime
    sources: List[DocumentSource]
    query_metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)
    
    class Config:
        from_attributes = True


class EvidenceChain(BaseModel):
    """Model for complete evidence chain from query to sources"""
    query_id: str
    query: str
    timestamp: datetime
    user_id: str
    response: str
    confidence: float
    sources: List[DocumentSource]
    framework_used: Optional[str] = None
    
    class Config:
        from_attributes = True


class DocumentAccess(BaseModel):
    """Model for tracking document access"""
    id: str
    document_id: str
    user_id: str
    action: AccessAction
    timestamp: datetime
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    
    class Config:
        from_attributes = True


class DocumentAccessCreate(BaseModel):
    document_id: str
    user_id: str
    action: AccessAction
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None