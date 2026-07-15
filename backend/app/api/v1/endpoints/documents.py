from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, Form, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps.auth_deps import get_current_active_user
from app.domain.models.sqlalchemy_models import Document, User
from app.infrastructure.database.session import get_db
from app.infrastructure.storage.file_storage import storage
from app.core.config import settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/documents", tags=["documents"])


class DocumentResponse:
    pass


@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    title: Optional[str] = Form(None),
    content_type: str = Form("file"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    ext = file.filename.split(".")[-1].lower() if file.filename else ""
    if ext not in settings.ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File extension '{ext}' is not allowed",
        )

    contents = await file.read()
    file_size = len(contents)

    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if file_size > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum size of {settings.MAX_UPLOAD_SIZE_MB}MB",
        )

    org_path = str(current_user.organization_id) if current_user.organization_id else "personal"
    file_path = storage.generate_path(f"documents/{org_path}", file.filename or "untitled")
    await storage.upload(file_path, contents, file.content_type)

    doc_title = title or (file.filename or "untitled")
    mime_type = file.content_type or "application/octet-stream"

    text_content = None
    if mime_type == "text/plain":
        text_content = contents.decode("utf-8", errors="replace")

    doc = Document(
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        title=doc_title,
        file_name=file.filename or "untitled",
        file_path=file_path,
        file_size=file_size,
        mime_type=mime_type,
        content_type=content_type,
        content_text=text_content,
    )
    db.add(doc)
    await db.commit()
    await db.refresh(doc)

    return {
        "id": str(doc.id),
        "title": doc.title,
        "file_name": doc.file_name,
        "file_size": doc.file_size,
        "mime_type": doc.mime_type,
        "content_type": doc.content_type,
        "url": storage.get_url(file_path),
        "created_at": doc.created_at.isoformat(),
    }


@router.get("")
async def list_documents(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    content_type: str = Query(None),
    search: str = Query(None),
    sort_by: str = Query("created_at"),
    sort_order: str = Query("desc", pattern=r"^(asc|desc)$"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    query = select(Document).where(
        Document.user_id == current_user.id,
        Document.is_deleted == False,
    )
    count_query = select(func.count(Document.id)).where(
        Document.user_id == current_user.id,
        Document.is_deleted == False,
    )

    if content_type:
        query = query.where(Document.content_type == content_type)
        count_query = count_query.where(Document.content_type == content_type)

    if search:
        pattern = f"%{search}%"
        query = query.where(Document.title.ilike(pattern))
        count_query = count_query.where(Document.title.ilike(pattern))

    sort_col = getattr(Document, sort_by, Document.created_at)
    if sort_order == "desc":
        sort_col = sort_col.desc()
    else:
        sort_col = sort_col.asc()
    query = query.order_by(sort_col)

    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size)
    result = await db.execute(query)
    documents = result.scalars().all()

    items = []
    for doc in documents:
        items.append({
            "id": str(doc.id),
            "title": doc.title,
            "file_name": doc.file_name,
            "file_size": doc.file_size,
            "mime_type": doc.mime_type,
            "content_type": doc.content_type,
            "has_summary": doc.summary is not None,
            "url": storage.get_url(doc.file_path),
            "created_at": doc.created_at.isoformat(),
            "updated_at": doc.updated_at.isoformat(),
        })

    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size if total > 0 else 1,
    }


@router.get("/{document_id}")
async def get_document(
    document_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    result = await db.execute(
        select(Document).where(
            Document.id == UUID(document_id),
            Document.is_deleted == False,
        )
    )
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    return {
        "id": str(doc.id),
        "title": doc.title,
        "file_name": doc.file_name,
        "file_size": doc.file_size,
        "mime_type": doc.mime_type,
        "content_type": doc.content_type,
        "content_text": doc.content_text,
        "summary": doc.summary,
        "url": storage.get_url(doc.file_path),
        "created_at": doc.created_at.isoformat(),
        "updated_at": doc.updated_at.isoformat(),
    }


@router.delete("/{document_id}")
async def delete_document(
    document_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    result = await db.execute(
        select(Document).where(
            Document.id == UUID(document_id),
            Document.is_deleted == False,
        )
    )
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    await storage.delete(doc.file_path)

    doc.is_deleted = True
    doc.deleted_at = datetime.now(timezone.utc)
    await db.commit()
    return {"message": "Document deleted successfully"}


@router.post("/{document_id}/summary")
async def generate_summary(
    document_id: str,
    max_length: int = Query(500, ge=50, le=10000),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    from app.infrastructure.ai.openai_client import ai_client

    result = await db.execute(
        select(Document).where(
            Document.id == UUID(document_id),
            Document.is_deleted == False,
        )
    )
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    text = doc.content_text
    if not text:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Document has no extractable text")

    summary = await ai_client.summarize(text=text, max_length=max_length)
    doc.summary = summary
    await db.commit()

    return {"summary": summary, "document_id": document_id}
