"""Document loading and text splitting using LangChain loaders.

All uploads are processed inside temporary directories so no resume or job
description is permanently stored on disk by default.
"""

from __future__ import annotations

import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

SUPPORTED_RESUME_EXTENSIONS = {".pdf", ".docx"}
SUPPORTED_JD_EXTENSIONS = {".pdf", ".docx", ".txt"}

# Threshold below which a PDF is likely scanned/image-only rather than text-based
MIN_TEXT_CHARS = 40


@dataclass
class ProcessedDocument:
    """Result of loading, validating, and chunking an uploaded document."""

    filename: str
    file_type: str
    full_text: str
    chunks: list[Document]
    page_count: int
    char_count: int
    word_count: int


def _validate_extension(filename: str, allowed: set[str]) -> str:
    ext = Path(filename).suffix.lower()
    if ext not in allowed:
        allowed_str = ", ".join(sorted(e.lstrip(".").upper() for e in allowed))
        raise ValueError(f"Unsupported file format '{ext or 'unknown'}'. Please upload: {allowed_str}.")
    return ext


def _load_with_langchain(file_path: Path, ext: str) -> list[Document]:
    """Load documents using appropriate LangChain document loader."""
    if ext == ".pdf":
        from langchain_community.document_loaders import PyPDFLoader

        return PyPDFLoader(str(file_path)).load()
    if ext == ".docx":
        from langchain_community.document_loaders import Docx2txtLoader

        return Docx2txtLoader(str(file_path)).load()
    if ext == ".txt":
        raw_bytes = file_path.read_bytes()
        try:
            text = raw_bytes.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = raw_bytes.decode("latin-1", errors="replace")
        return [Document(page_content=text, metadata={"source": file_path.name, "page": 0})]
    raise ValueError(f"Unsupported document extension: {ext}")


def split_documents(
    documents: list[Document],
    chunk_size: int = 8000,
    chunk_overlap: int = 400,
) -> list[Document]:
    """Split LangChain Documents cleanly for lengthy resumes or descriptions."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    chunks = splitter.split_documents(documents)
    # Filter empty/whitespace-only chunks
    return [c for c in chunks if c.page_content and c.page_content.strip()]


def process_document_bytes(
    data: bytes,
    filename: str,
    allowed_extensions: Optional[set[str]] = None,
    chunk_size: int = 8000,
    chunk_overlap: int = 400,
) -> ProcessedDocument:
    """Validate, load, and chunk document bytes inside an ephemeral temp directory.

    Args:
        data: Raw file bytes.
        filename: Original filename (used for extension detection).
        allowed_extensions: Permitted lowercase extensions with leading dot.
        chunk_size: Max characters per text chunk.
        chunk_overlap: Character overlap between adjacent chunks.

    Returns:
        ProcessedDocument containing full text, chunked Documents, and stats.
    """
    allowed = allowed_extensions or SUPPORTED_RESUME_EXTENSIONS
    ext = _validate_extension(filename, allowed)

    if not data:
        raise ValueError("The uploaded file is empty.")

    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir) / f"upload{ext}"
        tmp_path.write_bytes(data)
        raw_docs = _load_with_langchain(tmp_path, ext)

    full_text = "\n\n".join(doc.page_content.strip() for doc in raw_docs if doc.page_content.strip()).strip()

    if len(full_text) < MIN_TEXT_CHARS:
        if ext == ".pdf":
            raise ValueError(
                "Very little selectable text was found in this PDF. "
                "Scanned or image-only PDFs (OCR) are outside the current scope. "
                "Please upload a text-based PDF or DOCX file."
            )
        raise ValueError("The uploaded document does not contain enough readable text.")

    # For typical 1-page resumes, keep as a single chunk; split lengthy ones cleanly.
    if len(full_text) <= chunk_size:
        chunks = [Document(page_content=full_text, metadata={"source": filename, "chunk_index": 0})]
    else:
        chunks = split_documents(raw_docs, chunk_size=chunk_size, chunk_overlap=chunk_overlap)
        for idx, chunk in enumerate(chunks):
            chunk.metadata["source"] = filename
            chunk.metadata["chunk_index"] = idx

    return ProcessedDocument(
        filename=filename,
        file_type=ext.lstrip(".").upper(),
        full_text=full_text,
        chunks=chunks,
        page_count=max(1, len(raw_docs)),
        char_count=len(full_text),
        word_count=len(full_text.split()),
    )


def process_uploaded_file(
    uploaded_file,
    allowed_extensions: Optional[set[str]] = None,
    chunk_size: int = 8000,
    chunk_overlap: int = 400,
) -> ProcessedDocument:
    """Convenience wrapper for Streamlit UploadedFile objects."""
    return process_document_bytes(
        data=uploaded_file.getvalue(),
        filename=uploaded_file.name,
        allowed_extensions=allowed_extensions,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
