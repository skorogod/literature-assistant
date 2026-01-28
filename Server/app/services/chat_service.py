from typing import List, Optional
from sqlalchemy.orm import Session
from app.models.chat import ChatMessage
import uuid
import logging
from app.services.assistant_service import AssistantService

logger = logging.getLogger(__name__)

class ChatService:
    def __init__(self, db: Session):
        self.db = db
    
    async def send_message(
        self, 
        message: str, 
        document_ids: Optional[List[str]] = None,
        session_id: Optional[str] = None
    ) -> ChatMessage:
        """Обрабатывает сообщение пользователя и возвращает ответ ассистента"""
        
        if not session_id:
            session_id = str(uuid.uuid4())
        
        # Сохраняем сообщение пользователя
        user_message = ChatMessage(
            session_id=session_id,
            content=message,
            sender="user",
            document_ids=document_ids or []
        )
        
        self.db.add(user_message)
        self.db.commit()
        self.db.refresh(user_message)
        
        try:
            # Получаем ответ от ассистента
            assistant_response = await AssistantService.process_message(
                message=message,
                session_id=session_id
            )
            
            # Сохраняем ответ ассистента
            assistant_message = ChatMessage(
                session_id=session_id,
                content=assistant_response["response"],
                sender="assistant",
                document_ids=document_ids or [],
                message_metadata={  # Используем новое имя поля
                    "tool_calls": assistant_response.get("tool_calls", []),
                    "conversation_id": assistant_response.get("conversation_id"),
                }
            )
            
            self.db.add(assistant_message)
            self.db.commit()
            self.db.refresh(assistant_message)
            
            return assistant_message
            
        except Exception as e:
            logger.error(f"Error: {e}")
            
            error_message = ChatMessage(
                session_id=session_id,
                content="Извините, произошла ошибка.",
                sender="assistant",
                document_ids=document_ids or [],
                message_metadata={"error": True}  # Используем новое имя поля
            )
            
            self.db.add(error_message)
            self.db.commit()
            self.db.refresh(error_message)
            
            return error_message
    
    def get_chat_history(self, session_id: Optional[str] = None) -> List[ChatMessage]:
        """Получает историю чата"""
        query = self.db.query(ChatMessage)
        
        if session_id:
            query = query.filter(ChatMessage.session_id == session_id)
        
        res =  query.order_by(ChatMessage.created_at).all()
        print("RES", res)
        return res
    
    def clear_chat(self, session_id: Optional[str] = None) -> int:
        """Очищает историю чата"""
        query = self.db.query(ChatMessage)
        
        if session_id:
            query = query.filter(ChatMessage.session_id == session_id)
        
        deleted_count = query.delete()
        self.db.commit()
        
        return deleted_count  