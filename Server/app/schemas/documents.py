from pydantic import BaseModel, ConfigDict, Field
from typing import Optional, Dict, Any
from datetime import datetime

class DocumentBase(BaseModel):
    name: str
    size: int
    type: str
    original_name: str

class DocumentCreate(DocumentBase):
    file_path: str

class DocumentResponse(DocumentBase):
    id: str
    upload_date: datetime
    status: str
    metadata: Optional[Dict[str, Any]] = Field(default=None, alias="doc_metadata")
    
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True  # Важно для работы с alias
    )