from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.documents import DocumentResponse
from app.services.document_service import DocumentService
import logging

router = APIRouter()
logger = logging.getLogger(__name__)

@router.post("/upload", response_model=DocumentResponse)
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """Загружает документ"""
    try:
        document_service = DocumentService(db)
        document = await document_service.upload_document(file, file.filename)
        
        # Запускаем обработку в фоне
        import asyncio
        asyncio.create_task(document_service.process_document(document.id))
        
        return DocumentResponse.model_validate(document)
    except Exception as e:
        logger.error(f"Error uploading document: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/", response_model=list[DocumentResponse])
async def get_documents(
    db: Session = Depends(get_db)
):
    """Получает все документы"""
    try:
        document_service = DocumentService(db)
        documents = document_service.get_all_documents()
        print(documents)
        return [DocumentResponse.model_validate(doc) for doc in documents]
    except Exception as e:
        logger.error(f"Error getting documents: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/{document_id}")
async def delete_document(
    document_id: str,
    db: Session = Depends(get_db)
):
    """Удаляет документ"""
    try:
        document_service = DocumentService(db)
        success = document_service.delete_document(document_id)
        
        if not success:
            raise HTTPException(status_code=404, detail="Document not found")
        
        return {"message": "Document deleted successfully"}
    except Exception as e:
        logger.error(f"Error deleting document: {e}")
        raise HTTPException(status_code=500, detail=str(e))