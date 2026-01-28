from sqlalchemy import Column, String, Text, DateTime, Integer, JSON
from sqlalchemy.sql import func
from app.database import Base
import uuid

class Document(Base):
    __tablename__ = "documents"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String, nullable=False)
    original_name = Column(String, nullable=False)
    file_path = Column(String, nullable=False)
    size = Column(Integer, nullable=False)
    type = Column(String, nullable=False)
    status = Column(String, default="uploading")
    # НЕ используем 'metadata' - это зарезервировано SQLAlchemy
    doc_metadata = Column(JSON, nullable=True)  # Используем doc_metadata вместо metadata
    chunks = Column(JSON, nullable=True)
    error_message = Column(Text, nullable=True)
    upload_date = Column(DateTime(timezone=True), server_default=func.now())
    processed_at = Column(DateTime(timezone=True), nullable=True)
    
    def to_dict(self):
        """Конвертирует модель в словарь с правильными именами для API"""
        return {
            "id": self.id,
            "name": self.name,
            "size": self.size,
            "type": self.type,
            "upload_date": self.upload_date.isoformat() if self.upload_date else None,
            "status": self.status,
            "original_name": self.original_name,
            "metadata": self.doc_metadata or {},  # Маппинг: doc_metadata → metadata
        }