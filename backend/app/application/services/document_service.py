from __future__ import annotations

import logging
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional
from uuid import UUID

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import func, select, or_, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.domain.models.sqlalchemy_models import Document
from app.infrastructure.ai import ai_client
from app.infrastructure.storage import storage, FileStorage

logger = logging.getLogger(__name__)


class DocumentService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.storage: FileStorage = storage

    async def upload_document(
        self,
        file: UploadFile,
        user_id: UUID,
        org_id: Optional[UUID] = None,
        title: Optional[str] = None,
    ) -> dict[str, Any]:
        content = await file.read()
        file_size = len(content)

        if file_size > settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"File size exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB}MB",
            )

        ext = Path(file.filename or "unknown").suffix.lower().lstrip(".")
        if ext not in settings.ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File extension '{ext}' is not allowed. Allowed: {settings.ALLOWED_EXTENSIONS}",
            )

        file_path = self.storage.generate_path(
            directory=f"orgs/{org_id or 'none'}/documents",
            filename=file.filename or "document",
        )
        await self.storage.upload(file_path, content, file.content_type)

        doc_title = title or file.filename or "Untitled"
        doc = Document(
            organization_id=org_id,
            user_id=user_id,
            title=doc_title,
            file_name=file.filename or "document",
            file_path=file_path,
            file_size=file_size,
            mime_type=file.content_type or "application/octet-stream",
            content_type="file",
            metadata={},
        )
        self.db.add(doc)
        await self.db.flush()

        extracted_text = await self._extract_text(file_path, file.content_type or "")
        if extracted_text:
            doc.content_text = extracted_text

            summary = await ai_client.summarize(extracted_text[:100000])
            doc.summary = summary

            try:
                embedding = await ai_client.create_embeddings([extracted_text[:8000]])
                if embedding:
                    doc.embedding = embedding[0]
            except Exception:
                logger.warning("Embedding generation failed for document: %s", doc.id)

        await self.db.flush()

        logger.info(
            "Document uploaded: id=%s name=%s size=%d user=%s",
            doc.id, file.filename, file_size, user_id,
        )

        return {
            "id": str(doc.id),
            "title": doc.title,
            "file_name": doc.file_name,
            "file_size": doc.file_size,
            "mime_type": doc.mime_type,
            "content_type": doc.content_type,
            "has_summary": bool(doc.summary),
            "has_embedding": bool(doc.embedding),
            "url": self.storage.get_url(file_path),
            "created_at": doc.created_at.isoformat() if doc.created_at else None,
        }

    async def get_document(self, document_id: UUID) -> dict[str, Any]:
        result = await self.db.execute(
            select(Document).where(
                Document.id == document_id, Document.is_deleted == False
            )
        )
        doc = result.scalars().first()
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found",
            )
        return self._doc_to_dict(doc)

    async def list_documents(
        self,
        org_id: Optional[UUID] = None,
        user_id: Optional[UUID] = None,
        content_type: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
        search: Optional[str] = None,
    ) -> dict[str, Any]:
        query = select(Document).where(Document.is_deleted == False)

        if org_id:
            query = query.where(Document.organization_id == org_id)
        if user_id:
            query = query.where(Document.user_id == user_id)
        if content_type:
            query = query.where(Document.content_type == content_type)
        if search:
            pattern = f"%{search}%"
            query = query.where(
                or_(
                    Document.title.ilike(pattern),
                    Document.file_name.ilike(pattern),
                )
            )

        query = query.order_by(Document.created_at.desc())

        count_query = select(func.count()).select_from(query.subquery())
        total_result = await self.db.execute(count_query)
        total = total_result.scalar() or 0

        query = query.offset((page - 1) * page_size).limit(page_size)
        result = await self.db.execute(query)
        docs = result.scalars().all()

        return {
            "items": [self._doc_to_dict(d) for d in docs],
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": max(1, (total + page_size - 1) // page_size),
        }

    async def delete_document(self, document_id: UUID, user_id: UUID) -> None:
        result = await self.db.execute(
            select(Document).where(
                Document.id == document_id,
                Document.is_deleted == False,
            )
        )
        doc = result.scalars().first()
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found",
            )

        await self.storage.delete(doc.file_path)

        doc.is_deleted = True
        doc.deleted_at = datetime.now(timezone.utc)
        await self.db.flush()

        logger.info("Document deleted: id=%s path=%s user=%s", document_id, doc.file_path, user_id)

    async def search_documents(
        self,
        query_text: str,
        org_id: Optional[UUID] = None,
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        try:
            query_embedding = await ai_client.create_embeddings([query_text])
            if not query_embedding:
                return []
            embedding_vec = query_embedding[0]
        except Exception:
            logger.warning("Failed to generate embedding for search query")
            return []

        emb_str = "[" + ",".join(str(v) for v in embedding_vec) + "]"

        db_query = select(
            Document,
            text(f"1 - (embedding <=> '{emb_str}')").label("similarity"),
        ).where(
            Document.is_deleted == False,
            Document.embedding.isnot(None),
        )

        if org_id:
            db_query = db_query.where(Document.organization_id == org_id)

        db_query = db_query.order_by(text("similarity DESC")).limit(limit)
        result = await self.db.execute(db_query)
        rows = result.all()

        return [
            {
                **self._doc_to_dict(row.Document),
                "similarity": float(row.similarity) if hasattr(row, "similarity") else 0.0,
            }
            for row in rows
        ]

    async def generate_summary(self, document_id: UUID) -> str:
        result = await self.db.execute(
            select(Document).where(
                Document.id == document_id, Document.is_deleted == False
            )
        )
        doc = result.scalars().first()
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found",
            )
        if not doc.content_text:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Document has no extractable text content",
            )

        summary = await ai_client.summarize(doc.content_text[:100000])
        doc.summary = summary
        await self.db.flush()

        return summary

    async def reindex_embeddings(
        self, document_id: Optional[UUID] = None
    ) -> int:
        query = select(Document).where(
            Document.is_deleted == False,
            Document.content_text.isnot(None),
        )
        if document_id:
            query = query.where(Document.id == document_id)

        result = await self.db.execute(query)
        docs = result.scalars().all()
        count = 0

        for doc in docs:
            try:
                embedding = await ai_client.create_embeddings([doc.content_text[:8000]])
                if embedding:
                    doc.embedding = embedding[0]
                    count += 1
            except Exception:
                logger.warning("Failed to reindex document: %s", doc.id)

        await self.db.flush()
        logger.info("Reindexed %d/%d documents", count, len(docs))
        return count

    async def _extract_text(
        self, file_path: str, mime_type: str
    ) -> Optional[str]:
        try:
            data = await self.storage.download(file_path)
            if not data:
                return None

            if mime_type == "application/pdf":
                try:
                    import PyPDF2

                    pdf_file = io.BytesIO(data)
                    reader = PyPDF2.PdfReader(pdf_file)
                    text = "\n".join(
                        page.extract_text() for page in reader.pages
                    )
                    return text.strip()
                except ImportError:
                    return None

            elif mime_type == "text/plain":
                return data.decode("utf-8", errors="replace")

            elif mime_type in (
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            ):
                try:
                    import docx

                    docx_file = io.BytesIO(data)
                    doc = docx.Document(docx_file)
                    text = "\n".join(p.text for p in doc.paragraphs)
                    return text.strip()
                except ImportError:
                    return None

            elif mime_type in ("text/csv",):
                return data.decode("utf-8", errors="replace")[:100000]

            else:
                return None

        except Exception as e:
            logger.warning("Text extraction failed for %s: %s", file_path, e)
            return None

    def _doc_to_dict(self, doc: Document) -> dict[str, Any]:
        return {
            "id": str(doc.id),
            "organization_id": str(doc.organization_id) if doc.organization_id else None,
            "user_id": str(doc.user_id),
            "title": doc.title,
            "file_name": doc.file_name,
            "file_path": doc.file_path,
            "file_size": doc.file_size,
            "mime_type": doc.mime_type,
            "content_type": doc.content_type,
            "has_content": bool(doc.content_text),
            "summary": doc.summary,
            "has_embedding": bool(doc.embedding),
            "url": self.storage.get_url(doc.file_path),
            "metadata": doc.extra_metadata,
            "created_at": doc.created_at.isoformat() if doc.created_at else None,
            "updated_at": doc.updated_at.isoformat() if doc.updated_at else None,
        }


import io
