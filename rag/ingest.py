"""Ondas 2/3: carregamento dos documentos de docs/ e geração dos chunks."""
from pathlib import Path

from langchain_community.document_loaders import PyPDFLoader
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from rag import config


def list_doc_files(docs_dir: Path = config.DOCS_DIR) -> list[Path]:
    return sorted(p for p in docs_dir.glob("*.pdf") if p.is_file())


def load_documents(docs_dir: Path = config.DOCS_DIR) -> list[Document]:
    """Uma Document por página de cada PDF, com metadados de origem."""
    pages: list[Document] = []
    for path in list_doc_files(docs_dir):
        for doc in PyPDFLoader(str(path)).load():
            doc.metadata = {
                "source": path.name,
                # PyPDFLoader usa página 0-indexada; exibimos 1-indexada
                "page": int(doc.metadata.get("page", 0)) + 1,
            }
            pages.append(doc)
    return pages


def split_documents(
    pages: list[Document],
    chunk_size: int = config.CHUNK_SIZE,
    chunk_overlap: int = config.CHUNK_OVERLAP,
) -> list[Document]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        add_start_index=True,
    )
    chunks = splitter.split_documents(pages)
    for i, chunk in enumerate(chunks):
        chunk.metadata["chunk_id"] = f"chunk-{i:04d}"
        chunk.metadata["chars"] = len(chunk.page_content)
    return chunks
