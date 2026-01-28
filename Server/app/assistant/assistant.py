from typing import List, Dict, Any, Optional, Union
from dataclasses import dataclass, field
from datetime import datetime
import asyncio
import uuid

from dotenv import load_dotenv

from langchain_core.messages import HumanMessage, SystemMessage, BaseMessage
from langchain_core.tools import tool
from langchain_ollama import ChatOllama
from langfuse.langchain import CallbackHandler

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition


from langfuse.langchain import CallbackHandler

from app.rag.rag_engine import get_rag_tool_function

from config import LLM_MODEL_NAME, LLM_BASE_URL, LANGFUSE_BASE_URL



@dataclass
class AssistantConfig:
    """Конфигурация ассистента"""
    name: str = "AI Assistant"
    model: str = "ollama"
    model_name: str = LLM_MODEL_NAME
    temperature: float = 0.1
    system_prompt: str = "Ты — литературный критик. Ищи ответы в базе знаний через lookup_policy. Отвечай на русском."
    use_rag: bool = True
    use_langfuse: bool = True
    ollama_base_url: str = LLM_BASE_URL
    openai_api_key: Optional[str] = None
    max_iterations: int = 10


@dataclass
class Conversation:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    messages: List[Dict[str, Any]] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    
    def add_message(self, role: str, content: str, metadata: Optional[Dict] = None):
        message = {
            "id": str(uuid.uuid4()),
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat(),
            "metadata": metadata or {}
        }
        self.messages.append(message)
        self.updated_at = datetime.now()


class Assistant:
    def __init__(self, config: Optional[AssistantConfig] = None):
        load_dotenv()
        
        self.config = config or AssistantConfig()
        self.conversations: Dict[str, Conversation] = {}
        self.current_conversation_id: Optional[str] = None
        
        # Инициализация компонентов
        self._init_tools()
        self._init_llm()
        self._init_memory()
        self._build_graph()
        
        # Мониторинг
        self._init_monitoring()
        
        print(f"🤖 Ассистент '{self.config.name}' инициализирован")
        print(f"📊 Конфигурация: модель={self.config.model_name}, RAG={'включен' if self.config.use_rag else 'выключен'}")
    
    def _init_tools(self):
        """Инициализация инструментов"""
        self.tools = []
        print("init tools")
        
        if self.config.use_rag:
            print("useRag")
            try:
                rag_search_func = get_rag_tool_function()
                
                @tool
                def lookup_policy(query: Union[str, Dict]) -> str:
                    """
                    Используй этот инструмент, чтобы найти информацию о литературных произведениях, писателях и авторах. 
                    Вход: конкретный поисковый запрос.
                    """

                    if isinstance(query, dict):
                        print("DICT_QUERY", query)
                        query = query.get("query") or query.get("input") or str(query)
                    print("QUERY", query)

                    print("QUERY", query)
                    return rag_search_func(query)
                
                self.tools.append(lookup_policy)
                print("✅ Инструмент поиска по базе знаний добавлен")
                
            except Exception as e:
                print(f"⚠️ Ошибка при инициализации RAG инструмента: {e}")
                self.config.use_rag = False
    
    def _init_llm(self):
        """Инициализация языковой модели"""
        if self.config.model == "ollama":
            self.llm = ChatOllama(
                model=self.config.model_name,
                base_url=self.config.ollama_base_url,
                temperature=self.config.temperature,
            )
        else:
            raise ValueError(f"Unsupported model type: {self.config.model}")
        
        self.llm_with_tools = self.llm.bind_tools(self.tools) if self.tools else self.llm
    
    def _init_memory(self):
        """Инициализация памяти"""
        self.memory = MemorySaver()
    
    def _init_monitoring(self):
        """Инициализация мониторинга"""
        self.langfuse_handler = None
        if self.config.use_langfuse:
            try:
                self.langfuse_handler = CallbackHandler()
                print("✅ Langfuse мониторинг подключен")
            except Exception as e:
                print(f"⚠️ Ошибка подключения Langfuse: {e}")
    
    def _build_graph(self):
        """Построение графа выполнения"""
        workflow = StateGraph(MessagesState)
        
        # Узел агента
        workflow.add_node("agent", self._call_model)
        
        # Узел инструментов, если они есть
        if self.tools:
            workflow.add_node("tools", ToolNode(self.tools))
            
        workflow.add_edge(START, "agent")

        if self.tools:
            workflow.add_conditional_edges("agent", tools_condition)
            workflow.add_edge("tools", "agent")
        
        self.app = workflow.compile(checkpointer=self.memory)
    
    def _call_model(self, state: MessagesState) -> Dict[str, List[BaseMessage]]:
        messages = state["messages"]
        response = self.llm_with_tools.invoke(messages)
        return {"messages": [response]}
    
    
    def create_conversation(self, conversation_id: Optional[str] = None) -> str:
        if conversation_id is None:
            conversation_id = str(uuid.uuid4())
        
        self.conversations[conversation_id] = Conversation(id=conversation_id)
        self.current_conversation_id = conversation_id
        
        system_msg = SystemMessage(content=self.config.system_prompt)
        conversation = self.conversations[conversation_id]
        conversation.add_message("system", self.config.system_prompt)
        
        return conversation_id
    
    def get_conversation(self, conversation_id: Optional[str] = None) -> Optional[Conversation]:
        if conversation_id is None:
            conversation_id = self.current_conversation_id
        
        return self.conversations.get(conversation_id)
    
    def list_conversations(self) -> List[Dict[str, Any]]:
        return [
            {
                "id": conv.id,
                "message_count": len(conv.messages),
                "created_at": conv.created_at.isoformat(),
                "updated_at": conv.updated_at.isoformat(),
            }
            for conv in self.conversations.values()
        ]
    
    async def process_message_async(
        self,
        message: str,
        conversation_id: Optional[str] = None,
        config: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        if conversation_id is None:
            conversation_id = self.current_conversation_id or self.create_conversation()
        
        conversation = self.get_conversation(conversation_id)

        if not conversation:
            conversation_id = self.create_conversation(conversation_id)
            conversation = self.get_conversation(conversation_id)
        
        # Добавляем сообщение пользователя
        conversation.add_message("user", message)
        
        # Подготавливаем конфигурацию
        run_config = config or {}
        run_config.setdefault("configurable", {"thread_id": 1})
        
        if self.langfuse_handler:
            run_config.setdefault("callbacks", [self.langfuse_handler])
        
        # Подготавливаем входные данные
        system_msg = SystemMessage(content=self.config.system_prompt)
        human_msg = HumanMessage(content=message)
        
        inputs: MessagesState = {
            "messages": [system_msg, human_msg],
        }
        
        # Обработка сообщения
        tool_calls = []
        response_content = ""
        
        try:
            # Стриминг ответа
            async for event in self.app.astream(inputs, config=run_config):
                if "agent" in event:
                    agent_msg = event["agent"]
                    if hasattr(agent_msg, "tool_calls") and agent_msg.tool_calls:
                        tool_calls.extend(agent_msg.tool_calls)
                
                if "tools" in event:
                    # Обработка вызова инструментов
                    print(" [Поиск в базе] ", end="", flush=True)
            
            # Получаем финальный ответ
            snapshot = self.app.get_state(config=run_config)
            if snapshot and snapshot.values["messages"]:
                last_message = snapshot.values["messages"][-1]
                if hasattr(last_message, "content"):
                    response_content = last_message.content
                    
                    # Добавляем ответ в беседу
                    conversation.add_message(
                        "assistant",
                        response_content,
                        metadata={
                            "tool_calls": [
                                {
                                    "name": tc.get("name"),
                                    "args": tc.get("args"),
                                }
                                for tc in tool_calls
                            ] if tool_calls else None
                        }
                    )
        
        except Exception as e:
            error_msg = f"Произошла ошибка при обработке запроса: {str(e)}"
            conversation.add_message("assistant", error_msg, metadata={"error": True})
            response_content = error_msg
        
        return {
            "conversation_id": conversation_id,
            "response": response_content,
            "tool_calls": tool_calls,
            "timestamp": datetime.now().isoformat(),
        }
    
    def process_message(
        self,
        message: str,
        conversation_id: Optional[str] = None,
        config: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Синхронная обработка сообщения"""
        return asyncio.run(self.process_message_async(message, conversation_id, config))
    
    def get_conversation_history(
        self,
        conversation_id: Optional[str] = None,
        limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """Получает историю беседы"""
        conversation = self.get_conversation(conversation_id)
        if not conversation:
            return []
        
        messages = conversation.messages
        if limit:
            messages = messages[-limit:]
        
        return messages
    
    def clear_conversation(self, conversation_id: Optional[str] = None) -> bool:
        """Очищает беседу"""
        if conversation_id is None:
            conversation_id = self.current_conversation_id
        
        if conversation_id in self.conversations:
            # Сохраняем только системное сообщение
            conversation = self.conversations[conversation_id]
            system_messages = [msg for msg in conversation.messages if msg["role"] == "system"]
            conversation.messages = system_messages
            conversation.updated_at = datetime.now()
            return True
        
        return False
    
    def delete_conversation(self, conversation_id: str) -> bool:
        """Удаляет беседу"""
        if conversation_id in self.conversations:
            del self.conversations[conversation_id]
            
            if conversation_id == self.current_conversation_id:
                self.current_conversation_id = None
            
            return True
        return False
    
    def get_stats(self) -> Dict[str, Any]:
        """Возвращает статистику ассистента"""
        total_messages = sum(len(conv.messages) for conv in self.conversations.values())
        user_messages = sum(
            sum(1 for msg in conv.messages if msg["role"] == "user")
            for conv in self.conversations.values()
        )
        assistant_messages = sum(
            sum(1 for msg in conv.messages if msg["role"] == "assistant")
            for conv in self.conversations.values()
        )
        
        return {
            "total_conversations": len(self.conversations),
            "total_messages": total_messages,
            "user_messages": user_messages,
            "assistant_messages": assistant_messages,
            "active_conversation": self.current_conversation_id,
            "config": {
                "name": self.config.name,
                "model": self.config.model_name,
                "use_rag": self.config.use_rag,
                "use_langfuse": self.config.use_langfuse,
            }
        }
    