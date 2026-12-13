import hashlib
from io import BytesIO
from pathlib import Path

from docx import Document as DocxDocument
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

from .config import (
    CHUNK_OVERLAP,
    CHUNK_SIZE,
    OPENAI_API_KEY,
    OPENAI_EMBEDDING_MODEL,
    tenant_dir,
)
from .records import get_document, list_documents as list_document_records, upsert_document

SUPPORTED_SUFFIXES = {".pdf", ".docx", ".txt", ".md"}


def _read_document(filename: str, contents: bytes) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix == ".pdf":
        return "\n".join(page.extract_text() or "" for page in PdfReader(BytesIO(contents)).pages)
    if suffix == ".docx":
        doc = DocxDocument(BytesIO(contents))
        parts = [paragraph.text for paragraph in doc.paragraphs if paragraph.text]
        for table in doc.tables:
            parts.extend(" | ".join(cell.text for cell in row.cells) for row in table.rows)
        return "\n".join(parts)
    return contents.decode("utf-8", errors="replace")


def get_vector_store(tenant_id: str) -> Chroma:
    if not OPENAI_API_KEY:
        raise RuntimeError("Set OPENAI_API_KEY in .env to index and query documents.")
    store_path = tenant_dir(tenant_id) / "vector_store"
    embeddings = OpenAIEmbeddings(model=OPENAI_EMBEDDING_MODEL)
    return Chroma(
        collection_name=f"business_{tenant_id}",
        persist_directory=str(store_path),
        embedding_function=embeddings,
    )


def index_upload(tenant_id: str, filename: str, contents: bytes) -> dict[str, str | int]:
    suffix = Path(filename).suffix.lower()
    if suffix not in SUPPORTED_SUFFIXES:
        raise ValueError("Upload a PDF, DOCX, TXT or Markdown file.")
    if not contents or len(contents) > 12 * 1024 * 1024:
        raise ValueError("File must be non-empty and at most 12 MB.")
    document_id = hashlib.sha256(contents).hexdigest()[:16]
    tenant_dir(tenant_id)
    text = _read_document(filename, contents).strip()
    if not text:
        raise ValueError("No readable text found. Scanned PDFs need OCR before upload.")
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        add_start_index=True,
    )
    chunks = splitter.create_documents(
        [text], metadatas=[{"source": filename, "document_id": document_id}]
    )
    store = get_vector_store(tenant_id)
    # Re-uploading identical bytes replaces this document's old chunks.
    old_ids = store.get(where={"document_id": document_id}, include=[])['ids']
    if old_ids:
        store.delete(ids=old_ids)
    store.add_documents(chunks)
    return upsert_document(
        tenant_id, document_id, Path(filename).name, text, len(chunks)
    )


def read_source_text(tenant_id: str, document_id: str) -> tuple[str, str]:
    item = get_document(tenant_id, document_id)
    if not item:
        raise KeyError("Document not found for this business.")
    return item["filename"], item["extracted_text"]


def retrieve(tenant_id: str, question: str, limit: int = 4) -> list[tuple[Document, float]]:
    store = get_vector_store(tenant_id)
    if not store.get(include=[])['ids']:
        return []
    return store.similarity_search_with_relevance_scores(question, k=limit)


def list_documents(tenant_id: str) -> list[dict[str, str | int]]:
    return list_document_records(tenant_id)
