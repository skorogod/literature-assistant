from sqlalchemy import Column, String, Text, DateTime, JSON
from sqlalchemy.sql import func
from app.database import Base
import uuid

class ChatMessage(Base):
    __tablename__ = "chat_messages"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = Column(String, index=True, nullable=False)
    content = Column(Text, nullable=False)
    sender = Column(String, nullable=False)  # 'user' or 'assistant'
    document_ids = Column(JSON, nullable=True)  # List of document IDs
    # Переименовываем metadata в message_metadata, так как metadata зарезервировано
    message_metadata = Column(JSON, nullable=True, default=dict)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    def to_dict(self):
        """Конвертирует модель в словарь для Pydantic"""
        return {
            "id": self.id,
            "session_id": self.session_id,
            "content": self.content,
            "sender": self.sender,
            "documents": self.document_ids or [],
            "metadata": self.message_metadata or {},  # Маппинг на старое имя
            "timestamp": self.created_at,
        }