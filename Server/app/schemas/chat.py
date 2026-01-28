from pydantic import BaseModel, ConfigDict, Field
from typing import Optional, List, Dict, Any
from datetime import datetime

class ChatMessageBase(BaseModel):
    content: str
    sender: str

class ChatMessageCreate(ChatMessageBase):
    session_id: str
    document_ids: Optional[List[str]] = None

class ChatMessageResponse(BaseModel):
    id: str
    session_id: str
    content: str
    sender: str
    documents: Optional[List[str]] = None
    metadata: Optional[Dict[str, Any]] = Field(default=None, alias="message_metadata")
    timestamp: datetime
    
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True  # Позволяет использовать alias
    )

class SendMessageRequest(BaseModel):
    message: str
    documentIds: Optional[List[str]] = None
    sessionId: Optional[str] = None