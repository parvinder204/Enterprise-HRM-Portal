from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.core.pagination import Page, PaginationParams, paginate
from app.core.redis import rate_limit
from app.core.security import now
from app.models.auth import User
from app.models.comms import Conversation
from app.models.document import Document
from app.models.hr import Employee
from app.models.work import Task
from app.schemas.hr import Out
from app.services.audit import audit
from app.services.files import MAX_FILE, inspect
from app.services.storage import storage
from app.services.work import can_manage, get_project

router = APIRouter(prefix="/documents", tags=["documents"])
Owner = Literal["employee", "project", "task", "conversation"]
Category = Literal["general", "identity", "contract", "qualification", "payroll"]


class DocumentOut(Out):
    filename: str
    category: str
    size: int
    uploaded_by: UUID
    created_at: datetime


async def authorize(db: AsyncSession, user: User, owner: str, owner_id: UUID) -> bool:
    """Raises unless the user may read and upload. Returns whether they may remove others' files."""
    if owner == "employee":
        employee = await db.get(Employee, owner_id)
        hr = "employees:write" in user.permission_names
        if employee and (hr or employee.user_id == user.id):
            return hr
    elif owner == "conversation":
        conversation = await db.get(Conversation, owner_id)
        if conversation and user.id in conversation.user_ids:
            return False
    else:
        task = await db.get(Task, owner_id) if owner == "task" else None
        if owner == "project" or task:
            project = await get_project(db, user, task.project_id if task else owner_id)
            return await can_manage(db, user, project)
    raise HTTPException(404, "Not found")


async def find(db: AsyncSession, user: User, document_id: UUID) -> tuple[Document, bool]:
    document = await db.get(Document, document_id)
    if not document or document.deleted_at:
        raise HTTPException(404, "Not found")
    return document, await authorize(db, user, document.owner_type, document.owner_id)


@router.get("", response_model=Page[DocumentOut])
async def listing(owner_type: Owner, owner_id: UUID, params: PaginationParams = Depends(),
                  user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await authorize(db, user, owner_type, owner_id)
    stmt = select(Document).where(Document.owner_type == owner_type, Document.owner_id == owner_id,
                                  Document.deleted_at.is_(None))
    return await paginate(db, stmt, params, {"created_at": Document.created_at})


@router.post("", response_model=DocumentOut, status_code=201,
             dependencies=[Depends(rate_limit("upload", 30, 60))])
async def upload(file: UploadFile, owner_type: Owner = Form(), owner_id: UUID = Form(),
                 category: Category = Form("general"), user: User = Depends(get_current_user),
                 db: AsyncSession = Depends(get_db)):
    await authorize(db, user, owner_type, owner_id)
    data = await file.read(MAX_FILE + 1)
    name, content_type = inspect(file.filename or "", data)
    document = Document(owner_type=owner_type, owner_id=owner_id, category=category, filename=name,
                        content_type=content_type, size=len(data), uploaded_by=user.id,
                        storage_key=await storage.save(data))
    db.add(document)
    await db.flush()
    audit(db, user.id, "document.uploaded", document.id, "document")
    await db.commit()
    return document


@router.get("/{document_id}/download")
async def download(document_id: UUID, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    document, _ = await find(db, user, document_id)
    path = storage.path(document.storage_key)
    if not path.is_file():
        raise HTTPException(404, "File is missing")
    audit(db, user.id, "document.downloaded", document.id, "document")
    await db.commit()
    return FileResponse(path, media_type=document.content_type, filename=document.filename)


@router.delete("/{document_id}", status_code=204)
async def remove(document_id: UUID, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    document, manager = await find(db, user, document_id)
    if not manager and document.uploaded_by != user.id:
        raise HTTPException(403, "Forbidden")
    document.deleted_at = now()
    audit(db, user.id, "document.deleted", document.id, "document")
    await db.commit()
