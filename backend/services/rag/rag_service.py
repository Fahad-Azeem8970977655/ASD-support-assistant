"""
services/rag/rag_service.py
============================
RAG Service - uses FREE HuggingFace embeddings (no API key needed)
"""

import os
import uuid
import logging
from pathlib import Path
from typing import List, Optional, Dict, Any

from langchain_community.document_loaders import PyPDFLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma
from langchain.schema import Document

from core.config import settings

logger = logging.getLogger(__name__)


class RAGService:
    def __init__(self):
        self.embeddings = self._load_embeddings()
        self.vector_store = self._load_vector_store()
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP,
            separators=["\n\n", "\n", ". ", " ", ""],
            length_function=len,
        )
        logger.info("✅ RAG Service initialized with FREE HuggingFace embeddings")

    def _load_embeddings(self):
        """
        Use FREE HuggingFace embeddings - no API key needed.
        Downloads model once (~90MB), then runs locally forever.
        """
        logger.info("🤗 Loading FREE HuggingFace embeddings (sentence-transformers)...")
        try:
            from langchain_huggingface import HuggingFaceEmbeddings
            return HuggingFaceEmbeddings(
                model_name="sentence-transformers/all-MiniLM-L6-v2",
                model_kwargs={"device": "cpu"},
                encode_kwargs={"normalize_embeddings": True},
            )
        except ImportError:
            from langchain_community.embeddings import HuggingFaceEmbeddings
            return HuggingFaceEmbeddings(
                model_name="sentence-transformers/all-MiniLM-L6-v2",
                model_kwargs={"device": "cpu"},
                encode_kwargs={"normalize_embeddings": True},
            )

    def _load_vector_store(self) -> Chroma:
        persist_dir = settings.CHROMA_PERSIST_DIR
        Path(persist_dir).mkdir(parents=True, exist_ok=True)
        return Chroma(
            collection_name=settings.CHROMA_COLLECTION_NAME,
            embedding_function=self.embeddings,
            persist_directory=persist_dir,
        )

    async def ingest_pdf(self, file_path: str, doc_type: str = "general", original_filename: str = "") -> Dict[str, Any]:
        try:
            loader = PyPDFLoader(file_path)
            pages = loader.load()
            if not pages:
                raise ValueError("PDF appears to be empty")
            for i, page in enumerate(pages):
                page.metadata.update({
                    "source": original_filename or Path(file_path).name,
                    "doc_type": doc_type,
                    "doc_id": str(uuid.uuid4()),
                    "page_number": i + 1,
                    "total_pages": len(pages),
                })
            chunks = self.text_splitter.split_documents(pages)
            if not chunks:
                raise ValueError("No text extracted from PDF")
            self.vector_store.add_documents(chunks)
            logger.info(f"✅ Indexed {len(chunks)} chunks from {original_filename}")
            return {"chunks_created": len(chunks), "pages_processed": len(pages), "indexed": True}
        except Exception as e:
            logger.error(f"❌ PDF ingestion error: {e}")
            raise

    def retrieve(self, query: str, k: int = None, doc_type: Optional[str] = None) -> List[Document]:
        k = k or settings.RETRIEVAL_K
        try:
            filter_dict = {"doc_type": doc_type} if doc_type else {}
            if filter_dict:
                results_with_scores = self.vector_store.similarity_search_with_score(query, k=k, filter=filter_dict)
            else:
                results_with_scores = self.vector_store.similarity_search_with_score(query, k=k)
            relevant_docs = []
            for doc, score in results_with_scores:
                doc.metadata["relevance_score"] = round(1 - score, 3)
                if score < 0.8:
                    relevant_docs.append(doc)
            return relevant_docs
        except Exception as e:
            logger.error(f"❌ Retrieval error: {e}")
            return []

    def format_context(self, documents: List[Document]) -> str:
        if not documents:
            return "No reference documents found."
        parts = []
        for i, doc in enumerate(documents, 1):
            source = doc.metadata.get("source", "Unknown")
            page = doc.metadata.get("page_number", "?")
            score = doc.metadata.get("relevance_score", 0)
            parts.append(f"[Ref {i} | {source} | Page {page} | {score:.2f}]\n{doc.page_content.strip()}")
        return "\n---\n".join(parts)

    def get_retriever(self, k: int = None):
        k = k or settings.RETRIEVAL_K
        return self.vector_store.as_retriever(search_type="similarity", search_kwargs={"k": k})

    async def get_document_count(self) -> int:
        try:
            return self.vector_store._collection.count()
        except Exception:
            return 0

    async def delete_document(self, source_name: str) -> bool:
        try:
            self.vector_store._collection.delete(where={"source": source_name})
            return True
        except Exception as e:
            logger.error(f"Delete error: {e}")
            return False


_rag_service: Optional[RAGService] = None

def get_rag_service() -> RAGService:
    global _rag_service
    if _rag_service is None:
        _rag_service = RAGService()
    return _rag_service
