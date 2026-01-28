import pdfplumber
import docx
import logging
from typing import List, Dict, Any
import hashlib

logger = logging.getLogger(__name__)

def extract_text(file_path: str, file_type: str) -> str:
    """Извлекает текст из файла в зависимости от типа"""
    
    if file_type == "application/pdf":
        return extract_text_from_pdf(file_path)
    elif file_type in ["application/vnd.openxmlformats-officedocument.wordprocessingml.document", 
                       "application/msword"]:
        return extract_text_from_docx(file_path)
    elif file_type == "text/plain":
        return extract_text_from_txt(file_path)
    else:
        raise ValueError(f"Unsupported file type: {file_type}")

def extract_text_from_pdf(file_path: str) -> str:
    """Извлекает текст из PDF файла"""
    text = ""
    try:
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
    except Exception as e:
        logger.error(f"Error extracting text from PDF: {e}")
        raise
    return text

def extract_text_from_docx(file_path: str) -> str:
    """Извлекает текст из DOCX файла"""
    try:
        doc = docx.Document(file_path)
        text = "\n".join([paragraph.text for paragraph in doc.paragraphs])
        return text
    except Exception as e:
        logger.error(f"Error extracting text from DOCX: {e}")
        raise

def extract_text_from_txt(file_path: str) -> str:
    """Читает текст из TXT файла"""
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            return file.read()
    except Exception as e:
        logger.error(f"Error reading text file: {e}")
        raise

def chunk_text(text: str, chunk_size: int = 1000, overlap: int = 200) -> List[Dict[str, Any]]:
    """Разбивает текст на перекрывающиеся чанки"""
    chunks = []
    start = 0
    chunk_id = 0
    
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        
        chunks.append({
            "id": f"chunk_{chunk_id}",
            "text": chunk,
            "start": start,
            "end": end,
            "hash": hashlib.md5(chunk.encode()).hexdigest()
        })
        
        start = end - overlap
        chunk_id += 1
    
    return chunks

def validate_file_type(file_type: str) -> bool:
    """Проверяет поддерживается ли тип файла"""
    supported_types = [
        "application/pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/msword",
        "text/plain"
    ]
    return file_type in supported_types