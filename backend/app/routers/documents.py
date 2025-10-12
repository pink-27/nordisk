from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from typing import List, Optional
import logging

from app.db.database import get_db
from app.services.document_service import document_service
from app.schemas.document import (
    DocumentUploadResponse, BulkUploadResponse, Document,
    DocumentValidationResult, ProcessingStatus, DocumentVersionInfo
)
from app.models.document import Document as DocumentModel

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post("/upload", response_model=DocumentUploadResponse)
async def upload_single_document(
    file: UploadFile = File(...),
    user_id: str = Form(...),
    db: Session = Depends(get_db)
):
    """
    Upload a single document for processing.
    
    - **file**: The document file to upload (PDF, DOCX, TXT, CSV, XLSX)
    - **user_id**: ID of the user uploading the document
    
    Returns document information and processing status.
    """
    logger.info(f"Processing single document upload: {file.filename} for user {user_id}")
    
    try:
        result = await document_service.process_single_document(file, user_id, db)
        logger.info(f"Successfully processed document {file.filename} with ID {result.document_id}")
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error processing document {file.filename}: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error during document processing")


@router.post("/upload/bulk", response_model=BulkUploadResponse)
async def upload_multiple_documents(
    files: List[UploadFile] = File(...),
    user_id: str = Form(...),
    db: Session = Depends(get_db)
):
    """
    Upload multiple documents for processing.
    
    - **files**: List of document files to upload
    - **user_id**: ID of the user uploading the documents
    
    Returns summary of successful and failed uploads.
    """
    logger.info(f"Processing bulk document upload: {len(files)} files for user {user_id}")
    
    if not files:
        raise HTTPException(status_code=400, detail="No files provided")
    
    if len(files) > 20:  # Reasonable limit for bulk upload
        raise HTTPException(status_code=400, detail="Too many files. Maximum 20 files per bulk upload.")
    
    try:
        result = await document_service.process_multiple_documents(files, user_id, db)
        logger.info(f"Bulk upload completed: {result.successful_count} successful, {result.failed_count} failed")
        return result
    except Exception as e:
        logger.error(f"Unexpected error during bulk upload: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error during bulk upload")


@router.post("/validate", response_model=DocumentValidationResult)
async def validate_document(
    file: UploadFile = File(...)
):
    """
    Validate a document without uploading it.
    
    - **file**: The document file to validate
    
    Returns validation result with file information and any issues.
    """
    logger.info(f"Validating document: {file.filename}")
    
    try:
        result = await document_service.validate_file(file)
        logger.info(f"Document validation completed for {file.filename}: {'valid' if result.is_valid else 'invalid'}")
        return result
    except Exception as e:
        logger.error(f"Error validating document {file.filename}: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error during validation")


@router.get("/user/{user_id}", response_model=List[Document])
async def get_user_documents(
    user_id: str,
    latest_only: bool = True,
    processing_status: Optional[ProcessingStatus] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """
    Get documents for a specific user.
    
    - **user_id**: ID of the user
    - **latest_only**: If True, only return latest versions of documents
    - **processing_status**: Filter by processing status
    - **skip**: Number of documents to skip (for pagination)
    - **limit**: Maximum number of documents to return
    """
    logger.info(f"Retrieving documents for user {user_id}")
    
    try:
        query = db.query(DocumentModel).filter(DocumentModel.user_id == user_id)
        
        if latest_only:
            query = query.filter(DocumentModel.is_latest_version == True)
        
        if processing_status:
            query = query.filter(DocumentModel.processing_status == processing_status.value)
        
        documents = query.offset(skip).limit(limit).all()
        
        # logger.info(f"Retrieved {len(documents)} documents for user {user_id}")
        return documents
        
    except Exception as e:
        logger.error(f"Error retrieving documents for user {user_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error retrieving documents")


@router.get("/{document_id}", response_model=Document)
async def get_document(
    document_id: str,
    db: Session = Depends(get_db)
):
    """
    Get a specific document by ID.
    
    - **document_id**: ID of the document to retrieve
    """
    logger.info(f"Retrieving document {document_id}")
    
    try:
        document = db.query(DocumentModel).filter(DocumentModel.id == document_id).first()
        
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        
        logger.info(f"Retrieved document {document_id}")
        return document
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving document {document_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error retrieving document")


@router.delete("/{document_id}")
async def delete_document(
    document_id: str,
    user_id: str = Form(...),
    db: Session = Depends(get_db)
):
    """
    Delete a document and its associated file.
    
    - **document_id**: ID of the document to delete
    - **user_id**: ID of the user (for authorization)
    """
    logger.info(f"Deleting document {document_id} for user {user_id}")
    
    try:
        document = db.query(DocumentModel).filter(
            DocumentModel.id == document_id,
            DocumentModel.user_id == user_id
        ).first()
        
        if not document:
            raise HTTPException(status_code=404, detail="Document not found or access denied")
        
        # Delete physical file
        import os
        if os.path.exists(document.file_path):
            os.remove(document.file_path)
        
        # Delete database records
        db.delete(document.document_metadata)
        db.delete(document)
        db.commit()
        
        logger.info(f"Successfully deleted document {document_id}")
        return {"message": "Document deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting document {document_id}: {str(e)}")
        db.rollback()
        raise HTTPException(status_code=500, detail="Internal server error deleting document")


@router.get("/stats/processing")
async def get_processing_stats(
    user_id: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    Get document processing statistics.
    
    - **user_id**: Optional user ID to filter stats
    """
    logger.info(f"Retrieving processing stats for user {user_id or 'all users'}")
    
    try:
        query = db.query(DocumentModel)
        
        if user_id:
            query = query.filter(DocumentModel.user_id == user_id)
        
        total_documents = query.count()
        
        stats = {
            "total_documents": total_documents,
            "by_status": {},
            "by_mime_type": {},
            "latest_versions_only": query.filter(DocumentModel.is_latest_version == True).count()
        }
        
        # Count by processing status
        for status in ProcessingStatus:
            count = query.filter(DocumentModel.processing_status == status.value).count()
            stats["by_status"][status.value] = count
        
        # Count by MIME type (join with metadata)
        from app.models.document import DocumentMetadata
        from sqlalchemy import func
        mime_counts = db.query(
            DocumentMetadata.mime_type,
            func.count(DocumentModel.id)
        ).join(DocumentModel).group_by(DocumentMetadata.mime_type).all()
        
        for mime_type, count in mime_counts:
            stats["by_mime_type"][mime_type] = count
        
        logger.info(f"Retrieved processing stats: {total_documents} total documents")
        return stats
        
    except Exception as e:
        logger.error(f"Error retrieving processing stats: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error retrieving stats")


@router.post("/user/{user_id}/reprocess-embeddings")
async def reprocess_user_embeddings(
    user_id: str,
    force_reprocess: bool = False,
    db: Session = Depends(get_db)
):
    """
    Reprocess embeddings for all documents belonging to a user.
    
    - **user_id**: ID of the user
    - **force_reprocess**: Force reprocessing even if embeddings exist
    """
    try:
        result = await document_service.process_embeddings_for_latest_documents(
            db=db,
            user_id=user_id,
            force_reprocess=force_reprocess
        )
        
        if result["success"]:
            return result
        else:
            raise HTTPException(status_code=500, detail=result["message"])
            
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error reprocessing embeddings")


# Version Management Endpoints

@router.get("/versions/latest/{user_id}", response_model=List[Document])
async def get_latest_versions(
    user_id: str,
    db: Session = Depends(get_db)
):
    """
    Get all documents that are the latest versions for a user.
    
    - **user_id**: ID of the user
    """
    logger.info(f"Retrieving latest document versions for user {user_id}")
    
    try:
        documents = document_service.get_latest_documents(db, user_id)
        logger.info(f"Retrieved {len(documents)} latest document versions for user {user_id}")
        return documents
        
    except Exception as e:
        logger.error(f"Error retrieving latest versions for user {user_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error retrieving latest versions")


@router.get("/versions/{normalized_name}/{user_id}", response_model=List[Document])
async def get_document_versions(
    normalized_name: str,
    user_id: str,
    latest_only: bool = False,
    db: Session = Depends(get_db)
):
    """
    Get all versions of a specific document.
    
    - **normalized_name**: The normalized document name (without version)
    - **user_id**: ID of the user
    - **latest_only**: If True, only return the latest version
    """
    logger.info(f"Retrieving versions for document '{normalized_name}' for user {user_id}")
    
    try:
        documents = document_service.get_document_versions(
            db, normalized_name, user_id, latest_only
        )
        
        if not documents:
            raise HTTPException(status_code=404, detail="No documents found with that name")
        
        logger.info(f"Retrieved {len(documents)} versions for document '{normalized_name}'")
        return documents
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving versions for '{normalized_name}': {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error retrieving document versions")


@router.get("/versions/history/{normalized_name}/{user_id}")
async def get_version_history(
    normalized_name: str,
    user_id: str,
    db: Session = Depends(get_db)
):
    """
    Get comprehensive version history for a document.
    
    - **normalized_name**: The normalized document name (without version)
    - **user_id**: ID of the user
    """
    logger.info(f"Retrieving version history for document '{normalized_name}' for user {user_id}")
    
    try:
        history = document_service.get_version_history(db, normalized_name, user_id)
        
        if history['total_versions'] == 0:
            raise HTTPException(status_code=404, detail="No documents found with that name")
        
        logger.info(f"Retrieved version history for '{normalized_name}': {history['total_versions']} versions")
        return history
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving version history for '{normalized_name}': {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error retrieving version history")


@router.post("/versions/detect", response_model=DocumentVersionInfo)
async def detect_version_from_filename(
    filename: str = Form(...)
):
    """
    Detect version information from a filename without uploading.
    
    - **filename**: The filename to analyze for version patterns
    """
    logger.info(f"Detecting version information for filename: {filename}")
    
    try:
        version_info = document_service.detect_document_version(filename)
        logger.info(f"Version detection completed for '{filename}': base='{version_info.base_name}', version={version_info.version}")
        return version_info
        
    except Exception as e:
        logger.error(f"Error detecting version for filename '{filename}': {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error during version detection")


@router.get("/versions/validate/{user_id}")
async def validate_version_consistency(
    user_id: str,
    db: Session = Depends(get_db)
):
    """
    Validate version consistency for all user documents.
    
    - **user_id**: ID of the user
    """
    logger.info(f"Validating version consistency for user {user_id}")
    
    try:
        inconsistencies = document_service.validate_version_consistency(db, user_id)
        
        logger.info(f"Version validation completed for user {user_id}: {len(inconsistencies)} issues found")
        return {
            "user_id": user_id,
            "inconsistencies_found": len(inconsistencies),
            "inconsistencies": inconsistencies,
            "is_consistent": len(inconsistencies) == 0
        }
        
    except Exception as e:
        logger.error(f"Error validating version consistency for user {user_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error during validation")


@router.post("/versions/repair/{user_id}")
async def repair_version_flags(
    user_id: str,
    db: Session = Depends(get_db)
):
    """
    Repair version flags to ensure each document group has exactly one latest version.
    
    - **user_id**: ID of the user
    """
    logger.info(f"Repairing version flags for user {user_id}")
    
    try:
        repair_result = document_service.repair_version_flags(db, user_id)
        
        logger.info(f"Version repair completed for user {user_id}: {repair_result['repairs_made']} documents repaired")
        return {
            "user_id": user_id,
            "repair_summary": repair_result,
            "message": f"Successfully repaired version flags for {repair_result['repairs_made']} document groups"
        }
        
    except Exception as e:
        logger.error(f"Error repairing version flags for user {user_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error during repair")