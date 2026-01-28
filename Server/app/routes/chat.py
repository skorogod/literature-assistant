
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.chat import SendMessageRequest, ChatMessageResponse
from app.services.chat_service import ChatService
import logging

router = APIRouter()
logger = logging.getLogger(__name__)

@router.post("/message", response_model=ChatMessageResponse)
async def send_message(
    request: SendMessageRequest,
    db: Session = Depends(get_db)
):
    """Отправляет сообщение и получает ответ от ассистента"""
    try:
        chat_service = ChatService(db)
        response = await chat_service.send_message(
            message=request.message,
            document_ids=request.documentIds,
            session_id=request.sessionId
        )
        # Используем to_dict для преобразования
        return ChatMessageResponse.model_validate(response.to_dict())
    except Exception as e:
        logger.error(f"Error sending message: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/history", response_model=list[ChatMessageResponse])
async def get_chat_history(
    session_id: str = None,
    db: Session = Depends(get_db)
):
    """Получает историю чата"""
    try:
        chat_service = ChatService(db)
        messages = chat_service.get_chat_history(session_id)
        
        # Преобразуем каждое сообщение через to_dict
        result = []
        for msg in messages:
            msg_dict = msg.to_dict()
            result.append(ChatMessageResponse.model_validate(msg_dict))
        
        return result
    except Exception as e:
        logger.error(f"Error getting chat history: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/clear")
async def clear_chat(
    session_id: str = None,
    db: Session = Depends(get_db)
):
    """Очищает историю чата"""
    try:
        chat_service = ChatService(db)
        deleted_count = chat_service.clear_chat(session_id)
        return {"message": f"Deleted {deleted_count} messages"}
    except Exception as e:
        logger.error(f"Error clearing chat: {e}")
        raise HTTPException(status_code=500, detail=str(e))