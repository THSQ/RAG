"""Configuração central lida do .env (ver .env.example)."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


def _get(name: str, default: str) -> str:
    value = os.getenv(name)
    return value if value not in (None, "") else default


DOCS_DIR = ROOT / _get("DOCS_DIR", "docs")
CHUNK_SIZE = int(_get("CHUNK_SIZE", "350"))
CHUNK_OVERLAP = int(_get("CHUNK_OVERLAP", "40"))
EMBEDDING_MODEL = _get("EMBEDDING_MODEL", "text-embedding-3-small")
CHROMA_COLLECTION = _get("CHROMA_COLLECTION", "xperiun_docs")
TOP_K = int(_get("TOP_K", "3"))
CLAUDE_MODEL = _get("CLAUDE_MODEL", "claude-opus-5-5")
CLAUDE_MAX_TOKENS = int(_get("CLAUDE_MAX_TOKENS", "16000"))
CLAUDE_EFFORT = _get("CLAUDE_EFFORT", "medium")
MAX_QUESTION_CHARS = int(_get("MAX_QUESTION_CHARS", "1000"))


def has_openai_key() -> bool:
    return bool(os.getenv("OPENAI_API_KEY"))


def has_anthropic_key() -> bool:
    return bool(os.getenv("ANTHROPIC_API_KEY"))
