from pathlib import Path
import os

DATA_DIR = Path("data")

PERSIST_DIR = Path("index_store")

LLM_MODEL_NAME=os.getenv("LLM_MODEL_NAME", "llama3.2:3b-instruct-q4_K_M")

LLM_BASE_URL=os.getenv("LLM_BASE_URL", "http://localhost:11434")

LANGFUSE_BASE_URL=os.getenv("LANGFUSE_BASE_URL", "http://localhost:3000")