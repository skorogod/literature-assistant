import os
import logging
from typing import Dict, Any, Optional, List
from app.assistant.assistant import Assistant, AssistantConfig

logger = logging.getLogger(__name__)

class AssistantService:
    """Сервис для управления AI ассистентом"""
    
    _instance: Optional[Assistant] = None
    _initialized: bool = False
    
    @classmethod
    def initialize(cls):
        """Инициализирует ассистента"""
        if cls._initialized:
            return
        
        try:
            # Конфигурация ассистента из переменных окружения
            config = AssistantConfig(
                name=os.getenv("ASSISTANT_NAME", "Knowledge Base Assistant"),
                model=os.getenv("ASSISTANT_MODEL", "ollama"),  # ollama или openai
                model_name=os.getenv("ASSISTANT_MODEL_NAME", "llama3.2:3b-instruct-q4_K_M"),
                temperature=float(os.getenv("ASSISTANT_TEMPERATURE", "0")),
                use_rag=os.getenv("ASSISTANT_USE_RAG", "true").lower() == "true",
                use_langfuse=os.getenv("ASSISTANT_USE_LANGFUSE", "false").lower() == "true",
                ollama_base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
                openai_api_key=os.getenv("OPENAI_API_KEY"),
                max_iterations=int(os.getenv("ASSISTANT_MAX_ITERATIONS", "10"))
            )
            
            cls._instance = Assistant()
            cls._initialized = True
            logger.info(f"Assistant '{config.name}' initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize assistant: {e}")
            raise
    
    @classmethod
    def get_assistant(cls) -> Assistant:
        """Получает экземпляр ассистента"""
        if not cls._initialized:
            cls.initialize()
        return cls._instance
    
    @classmethod
    def is_initialized(cls) -> bool:
        """Проверяет, инициализирован ли ассистент"""
        return cls._initialized
    
    @classmethod
    def shutdown(cls):
        """Завершает работу ассистента"""
        cls._instance = None
        cls._initialized = False
        logger.info("Assistant service shutdown")
    
    @classmethod
    def get_assistant_info(cls) -> Dict[str, Any]:
        """Получает информацию об ассистенте"""
        if not cls._initialized:
            return {"status": "not_initialized"}
        
        assistant = cls.get_assistant()
        stats = assistant.get_stats()
        
        return {
            "status": "initialized",
            "name": assistant.config.name,
            "model": assistant.config.model_name,
            "temperature": assistant.config.temperature,
            "use_rag": assistant.config.use_rag,
            "conversations_count": stats["total_conversations"],
            "total_messages": stats["total_messages"],
        }
    
    @classmethod
    async def process_message(
        cls,
        message: str,
        session_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Обрабатывает сообщение с использованием ассистента"""
        if not cls._initialized:
            cls.initialize()
        
        assistant = cls.get_assistant()
        
        # Обрабатываем сообщение через ассистента
        result = await assistant.process_message_async(
            message,  # Только оригинальное сообщение
            conversation_id=session_id
        )
    
        
        return result
    
    @classmethod
    def get_conversation_history(
        cls,
        session_id: str,
        limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """Получает историю беседы"""
        if not cls._initialized:
            return []
        
        assistant = cls.get_assistant()
        return assistant.get_conversation_history(session_id, limit)
    
    @classmethod
    def clear_conversation(cls, session_id: str) -> bool:
        """Очищает беседу"""
        if not cls._initialized:
            return False
        
        assistant = cls.get_assistant()
        return assistant.clear_conversation(session_id)
    
    @classmethod
    def create_conversation(cls, session_id: Optional[str] = None) -> str:
        """Создает новую беседу"""
        if not cls._initialized:
            cls.initialize()
        
        assistant = cls.get_assistant()
        return assistant.create_conversation(session_id)
    
    @classmethod
    def get_conversation_stats(cls) -> Dict[str, Any]:
        """Получает статистику бесед"""
        if not cls._initialized:
            return {"status": "not_initialized"}
        
        assistant = cls.get_assistant()
        return assistant.get_stats()