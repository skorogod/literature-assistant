import os
import uuid
import shutil
from typing import List, Optional
from sqlalchemy.orm import Session
from app.models.documents import Document
from app.utils.file_utils import extract_text, chunk_text
import logging
from app.rag.rag_engine import get_index
from config import PERSIST_DIR

from llama_index.core import Document as LlamaDocument

logger = logging.getLogger(__name__)

class DocumentService:
    def __init__(self, db: Session):
        self.db = db
        self.upload_dir = os.getenv("UPLOAD_DIR", "./uploads")
        os.makedirs(self.upload_dir, exist_ok=True)
    
    async def upload_document(self, file, original_filename: str) -> Document:
        """Загружает документ и создает запись в БД"""
        
        # Генерируем уникальное имя файла
        file_extension = os.path.splitext(original_filename)[1]
        unique_filename = f"{uuid.uuid4()}{file_extension}"
        file_path = os.path.join(self.upload_dir, original_filename)
        
        # Сохраняем файл
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Создаем запись в БД
        document = Document(
            name=original_filename,
            original_name=original_filename,
            file_path=file_path,
            size=os.path.getsize(file_path),
            type=file.content_type,
            status="uploading"
        )
        
        self.db.add(document)
        self.db.commit()
        self.db.refresh(document)
        
        logger.info(f"Document uploaded: {document.id}")
        return document
    
    async def process_document(self, document_id: str) -> Document:
        """Обрабатывает документ: извлекает текст и создает чанки"""
        
        document = self.db.query(Document).filter(Document.id == document_id).first()
        if not document:
            raise ValueError(f"Document {document_id} not found")
        
        try:
            # Обновляем статус
            document.status = "processing"
            self.db.commit()
            
            # Извлекаем текст из документа
            text = extract_text(document.file_path, document.type)
            
            print("TEXT", text)
            
            if not text:
                raise ValueError("No text extracted from document")
            
            # Разбиваем на чанки
            chunks = chunk_text(text)

            index = get_index()

            

            for chunk in chunks:
                doc = LlamaDocument(text=chunk['text'])
                index.insert(doc)
            
            index.storage_context.persist(persist_dir=str(PERSIST_DIR))
            
            # Сохраняем в метаданные (используем document_metadata вместо metadata)
            document.document_metadata = {
                "text_length": len(text),
                "chunks_count": len(chunks)
            }
            document.status = "processed"
            
            self.db.commit()


            logger.info(f"Document processed successfully: {document.id}")
            
        except Exception as e:
            document.status = "error"
            document.error_message = str(e)
            self.db.commit()
            logger.error(f"Error processing document {document_id}: {e}")
            raise
        
        return document
    
    def get_document(self, document_id: str) -> Optional[Document]:
        """Получает документ по ID"""
        return self.db.query(Document).filter(Document.id == document_id).first()
    
    def get_all_documents(self) -> List[Document]:
        """Получает все документы"""
        return self.db.query(Document).order_by(Document.upload_date.desc()).all()
    
    def delete_document(self, document_id: str) -> bool:
        """Удаляет документ"""
        document = self.db.query(Document).filter(Document.id == document_id).first()
        if not document:
            return False
        
        try:
            # Удаляем файл
            if os.path.exists(document.file_path):
                os.remove(document.file_path)
            
            # Удаляем запись из БД
            self.db.delete(document)
            self.db.commit()
            
            logger.info(f"Document deleted: {document_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error deleting document {document_id}: {e}")
            self.db.rollback()
            return False