"""
api/routes/documents.py
========================
FastAPI router for document management and RAG operations.

Endpoints:
- POST /documents/upload     - Upload and index a PDF
- GET  /documents/           - List all documents
- DELETE /documents/{id}     - Delete a document
- POST /documents/search     - Direct RAG search
- GET  /documents/stats      - Vector store statistics
"""

import os
import shutil
import logging
import aiofiles
from pathlib import Path
from typing import Optional
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from core.config import settings
from core.database import get_db, UploadedDocument
from models.schemas import DocumentUploadResponse, RAGQueryRequest, RAGResult, SuccessResponse
from services.rag.rag_service import RAGService, get_rag_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/documents", tags=["Documents & RAG"])

# Allowed file types
ALLOWED_EXTENSIONS = {".pdf", ".txt", ".doc", ".docx"}
MAX_FILE_SIZE = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024  # Convert to bytes


@router.post("/upload", response_model=DocumentUploadResponse, summary="Upload and index a document")
async def upload_document(
    file: UploadFile = File(..., description="PDF or text document to upload"),
    doc_type: str = Form("general", description="Document category: research|therapy|guide|assessment"),
    description: Optional[str] = Form(None, description="Optional document description"),
    db: AsyncSession = Depends(get_db),
    rag_service: RAGService = Depends(get_rag_service),
):
    """
    Upload a PDF document and index it for RAG retrieval.
    
    The document will be:
    1. Saved to disk
    2. Split into semantic chunks (500 tokens each)
    3. Embedded using OpenAI/HuggingFace embeddings
    4. Stored in ChromaDB for similarity search
    
    After indexing, the content becomes available for context-aware answers.
    
    Supported formats: PDF, TXT, DOCX
    Max size: 50MB
    """
    try:
        # ── Validate file type ────────────────────────────────────────
        original_name = file.filename or "unknown"
        extension = Path(original_name).suffix.lower()
        
        if extension not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=f"File type '{extension}' not supported. Use: {ALLOWED_EXTENSIONS}"
            )

        # ── Read file content ─────────────────────────────────────────
        content = await file.read()
        file_size = len(content)
        
        if file_size > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=413,
                detail=f"File too large: {file_size/1024/1024:.1f}MB. Max: {settings.MAX_UPLOAD_SIZE_MB}MB"
            )
        
        if file_size == 0:
            raise HTTPException(status_code=400, detail="Empty file uploaded")

        # ── Save to disk ──────────────────────────────────────────────
        upload_dir = settings.upload_dir_path
        
        # Generate unique filename to avoid conflicts
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        safe_name = "".join(c for c in original_name if c.isalnum() or c in "._-")
        saved_filename = f"{timestamp}_{safe_name}"
        file_path = upload_dir / saved_filename
        
        # Write file asynchronously
        async with aiofiles.open(str(file_path), "wb") as f:
            await f.write(content)
        
        logger.info(f"📁 Saved file: {file_path} ({file_size/1024:.1f}KB)")

        # ── Index in vector store ─────────────────────────────────────
        if extension == ".pdf":
            ingest_result = await rag_service.ingest_pdf(
                file_path=str(file_path),
                doc_type=doc_type,
                original_filename=original_name,
            )
        elif extension == ".txt":
            ingest_result = await _ingest_text_file(
                rag_service, str(file_path), doc_type, original_name
            )
        else:
            # For DOCX, convert to text first (simplified)
            ingest_result = {"chunks_created": 0, "indexed": False}
            logger.warning(f"DOCX indexing not fully implemented, file saved only")

        # ── Save metadata to database ─────────────────────────────────
        doc_record = UploadedDocument(
            filename=saved_filename,
            original_name=original_name,
            file_size=file_size,
            doc_type=doc_type,
            chunks_count=ingest_result.get("chunks_created", 0),
            indexed=ingest_result.get("indexed", False),
        )
        db.add(doc_record)
        await db.flush()

        logger.info(f"✅ Document indexed: {original_name} → {ingest_result['chunks_created']} chunks")
        
        return DocumentUploadResponse(
            document_id=doc_record.id,
            filename=original_name,
            chunks_created=ingest_result.get("chunks_created", 0),
            indexed=ingest_result.get("indexed", False),
            message=f"Successfully indexed {ingest_result.get('chunks_created', 0)} text chunks from '{original_name}'",
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Upload error: {e}", exc_info=True)
        # Clean up file if indexing failed
        if 'file_path' in locals() and Path(file_path).exists():
            os.remove(file_path)
        raise HTTPException(status_code=500, detail=f"Document processing failed: {str(e)}")


async def _ingest_text_file(
    rag_service: RAGService,
    file_path: str,
    doc_type: str,
    original_name: str,
) -> dict:
    """Index a plain text file."""
    from langchain.schema import Document
    
    async with aiofiles.open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        text = await f.read()
    
    # Create a Document object (same as what PyPDFLoader creates)
    docs = [Document(
        page_content=text,
        metadata={"source": original_name, "doc_type": doc_type, "page_number": 1}
    )]
    
    chunks = rag_service.text_splitter.split_documents(docs)
    rag_service.vector_store.add_documents(chunks)
    
    return {"chunks_created": len(chunks), "indexed": True}


@router.get("/", summary="List all uploaded documents")
async def list_documents(
    doc_type: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    """List all uploaded and indexed documents."""
    query = select(UploadedDocument).order_by(UploadedDocument.uploaded_at.desc())
    
    if doc_type:
        query = query.where(UploadedDocument.doc_type == doc_type)
    
    result = await db.execute(query)
    docs = result.scalars().all()
    
    return {
        "documents": [
            {
                "id": doc.id,
                "filename": doc.original_name,
                "doc_type": doc.doc_type,
                "chunks": doc.chunks_count,
                "indexed": doc.indexed,
                "size_kb": round(doc.file_size / 1024, 1),
                "uploaded_at": doc.uploaded_at.isoformat(),
            }
            for doc in docs
        ],
        "total": len(docs),
    }


@router.post("/search", summary="Search knowledge base with a query")
async def search_documents(
    request: RAGQueryRequest,
    rag_service: RAGService = Depends(get_rag_service),
):
    """
    Directly search the knowledge base without going through the chatbot.
    Useful for therapists/researchers who want to find specific information.
    """
    try:
        results = rag_service.retrieve(
            query=request.query,
            k=request.top_k,
            doc_type=request.doc_type,
        )
        
        return {
            "query": request.query,
            "results": [
                {
                    "content": doc.page_content,
                    "source": doc.metadata.get("source", "Unknown"),
                    "page": doc.metadata.get("page_number"),
                    "relevance_score": doc.metadata.get("relevance_score", 0),
                    "doc_type": doc.metadata.get("doc_type", "general"),
                }
                for doc in results
            ],
            "total_results": len(results),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats", summary="Get knowledge base statistics")
async def get_stats(
    db: AsyncSession = Depends(get_db),
    rag_service: RAGService = Depends(get_rag_service),
):
    """Get statistics about the knowledge base."""
    try:
        total_chunks = await rag_service.get_document_count()
        
        result = await db.execute(select(UploadedDocument))
        docs = result.scalars().all()
        
        return {
            "total_documents": len(docs),
            "total_chunks_indexed": total_chunks,
            "doc_types": list(set(d.doc_type for d in docs)),
            "total_size_mb": round(sum(d.file_size for d in docs) / 1024 / 1024, 2),
            "rag_ready": total_chunks > 0,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{document_id}", response_model=SuccessResponse, summary="Delete a document")
async def delete_document(
    document_id: int,
    db: AsyncSession = Depends(get_db),
    rag_service: RAGService = Depends(get_rag_service),
):
    """Delete a document and remove it from the vector store."""
    try:
        result = await db.execute(
            select(UploadedDocument).where(UploadedDocument.id == document_id)
        )
        doc = result.scalar_one_or_none()
        
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")
        
        # Remove from vector store
        await rag_service.delete_document(doc.original_name)
        
        # Remove file from disk
        upload_dir = settings.upload_dir_path
        file_path = upload_dir / doc.filename
        if file_path.exists():
            os.remove(file_path)
        
        # Remove from database
        await db.delete(doc)
        
        return SuccessResponse(message=f"Document '{doc.original_name}' deleted successfully")
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
