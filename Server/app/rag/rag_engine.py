from llama_index.core import VectorStoreIndex, Settings, load_index_from_storage, StorageContext
from llama_index.embeddings.ollama import OllamaEmbedding
from llama_index.llms.ollama import Ollama
from pathlib import Path
from config import LLM_MODEL_NAME
from config import PERSIST_DIR, LLM_BASE_URL


Settings.embed_model = OllamaEmbedding(
    model_name='nomic-embed-text:v1.5',
    base_url=LLM_BASE_URL
)
Settings.llm = Ollama(
    model=LLM_MODEL_NAME,
    request_timeout=360.0,
    context_window=80000
)

def get_index():
    """
    Создает или загружает векторный индекс.
    Pattern: Checkpointer (Персистенция)
    """
    if not PERSIST_DIR.joinpath("./docstore.json").exists():
        print(f"📂 Индекс не найден в {PERSIST_DIR}. Создаем новый...")

        # Создаем индекс
        index = VectorStoreIndex([])

        # Сохраняем на диск
        index.storage_context.persist(persist_dir=str(PERSIST_DIR))
        print("💾 Индекс сохранен!")
    else:
        print(f"🚀 Загружаем существующий индекс из {PERSIST_DIR}...")
        storage_context = StorageContext.from_defaults(persist_dir=str(PERSIST_DIR))
        index = load_index_from_storage(storage_context)

    return index



def get_rag_tool_function():
    """
    Возвращает функцию поиска, оптимизированную для скорости.
    """
    index = get_index()

    retriever = index.as_retriever(similarity_top_k=3)

    def search_knowledge_base(query: str) -> str:
        """Поиск информации в базе знаний технической поддержки."""
        # 1. Получаем список узлов (Nodes)
        nodes = retriever.retrieve(query)

        # 2. Собираем текст из узлов вручную
        context_str = "\n\n".join(
            [f"--- Источник {i + 1} ---\n{node.get_content()}" for i, node in enumerate(nodes)],
        )

        return context_str

    return search_knowledge_base
