"""Onda 4: embeddings (OpenAI) + Chroma em memória + busca semântica."""
import chromadb
from chromadb.config import Settings
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings

from rag import config


def build_vectorstore(chunks: list[Document]) -> Chroma:
    """Cria um Chroma efêmero (só vive enquanto o processo estiver rodando)."""
    embeddings = OpenAIEmbeddings(model=config.EMBEDDING_MODEL)
    store = Chroma(
        # In-process, sem servidor HTTP exposto; telemetria anônima desligada.
        client=chromadb.EphemeralClient(settings=Settings(anonymized_telemetry=False)),
        collection_name=config.CHROMA_COLLECTION,
        embedding_function=embeddings,
        collection_metadata={"hnsw:space": "cosine"},
    )
    store.add_documents(chunks, ids=[c.metadata["chunk_id"] for c in chunks])
    return store


def search(store: Chroma, query: str, k: int = config.TOP_K) -> list[tuple[Document, float]]:
    """Retorna os K chunks mais similares com a similaridade de cosseno (1 - distância)."""
    results = store.similarity_search_with_score(query, k=k)
    return [(doc, 1.0 - distance) for doc, distance in results]


def get_embedding(store: Chroma, chunk_id: str) -> list[float] | None:
    data = store.get(ids=[chunk_id], include=["embeddings"])
    embeddings = data.get("embeddings")
    if embeddings is None or len(embeddings) == 0:
        return None
    return list(embeddings[0])
