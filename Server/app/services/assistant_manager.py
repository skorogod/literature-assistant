from typing import Dict,  Optional, List, Any
from .assistant_service import Assistant, AssistantConfig
import uuid

class AssistantManager:
    """Менеджер для управления несколькими ассистентами"""
    
    def __init__(self):
        self.assistants: Dict[str, Assistant] = {}
        self.default_assistant_id: Optional[str] = None
    
    def create_assistant(
        self,
        name: str,
        assistant_id: Optional[str] = None,
        config: Optional[AssistantConfig] = None
    ) -> str:
        """Создает нового ассистента"""
        if assistant_id is None:
            assistant_id = str(uuid.uuid4())
        
        if config is None:
            config = AssistantConfig(name=name)
        else:
            config.name = name
        
        assistant = Assistant(config)
        self.assistants[assistant_id] = assistant
        
        if self.default_assistant_id is None:
            self.default_assistant_id = assistant_id
        
        return assistant_id
    
    def get_assistant(self, assistant_id: Optional[str] = None) -> Optional[Assistant]:
        """Получает ассистента по ID"""
        if assistant_id is None:
            assistant_id = self.default_assistant_id
        
        return self.assistants.get(assistant_id)
    
    def list_assistants(self) -> List[Dict[str, Any]]:
        """Возвращает список всех ассистентов"""
        return [
            {
                "id": assistant_id,
                "name": assistant.config.name,
                "model": assistant.config.model_name,
                "conversations": len(assistant.conversations),
            }
            for assistant_id, assistant in self.assistants.items()
        ]
    
    def delete_assistant(self, assistant_id: str) -> bool:
        """Удаляет ассистента"""
        if assistant_id in self.assistants:
            del self.assistants[assistant_id]
            
            if assistant_id == self.default_assistant_id:
                self.default_assistant_id = next(iter(self.assistants.keys()), None)
            
            return True
        return False
    
    def set_default_assistant(self, assistant_id: str) -> bool:
        """Устанавливает ассистента по умолчанию"""
        if assistant_id in self.assistants:
            self.default_assistant_id = assistant_id
            return True
        return False