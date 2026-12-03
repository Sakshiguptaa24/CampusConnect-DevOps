import os
import re
import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from fastapi.responses import FileResponse
from sqlalchemy import select, and_, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user, get_tenant_context
from app.models.resource import AcademicResource
from app.schemas.modules import ResourceCreate, ResourceResponse

router = APIRouter(prefix="/api/resources", tags=["resources"])

MAX_FILE_SIZE = 15 * 1024 * 1024  # 15 MB
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".pptx", ".txt", ".zip", ".png", ".jpg", ".jpeg"}
ALLOWED_MIMES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "text/plain",
    "application/zip",
    "application/x-zip-compressed",
    "application/octet-stream",
    "image/png",
    "image/jpeg",
}

UPLOAD_BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../../uploads"))


@router.get("", response_model=List[ResourceResponse])
async def list_resources(
    department: Optional[str] = None,
    semester: Optional[str] = None,
    subject: Optional[str] = None,
    resource_type: Optional[str] = None,
    search: Optional[str] = None,
    current_user=Depends(get_current_user),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """Search and browse academic notes, PYQs, and syllabi within the institution."""
    query = select(AcademicResource).where(
        and_(AcademicResource.institution_id == tenant_id, AcademicResource.is_verified == True)
    )

    if department:
        query = query.where(AcademicResource.department == department)
    if semester:
        query = query.where(AcademicResource.semester == semester)
    if subject:
        query = query.where(AcademicResource.subject.ilike(f"%{subject}%"))
    if resource_type:
        query = query.where(AcademicResource.resource_type == resource_type)
    if search:
        query = query.where(
            (AcademicResource.title.ilike(f"%{search}%"))
            | (AcademicResource.subject.ilike(f"%{search}%"))
            | (AcademicResource.description.ilike(f"%{search}%"))
        )

    query = query.order_by(desc(AcademicResource.download_count), desc(AcademicResource.created_at))
    result = await db.execute(query)
    return result.scalars().all()


@router.post("/upload-file")
async def upload_resource_file(
    file: UploadFile = File(...),
    current_user=Depends(get_current_user),
    tenant_id: int = Depends(get_tenant_context),
):
    """
    Secure file upload pipeline for academic notes, PYQs, and syllabi.
    Enforces 15MB file size limit, extension & MIME whitelist, path traversal defense.
    """
    # 1. Extension validation
    orig_name = file.filename or "resource.pdf"
    clean_name = re.sub(r"[^a-zA-Z0-9_.-]", "_", os.path.basename(orig_name))
    ext = os.path.splitext(clean_name)[1].lower()

    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file format '{ext}'. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
        )

    # 2. MIME type check if present
    if file.content_type and file.content_type.lower() not in ALLOWED_MIMES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid MIME type '{file.content_type}'.",
        )

    # 3. Size check with chunked read
    content = await file.read()
    file_size = len(content)
    if file_size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum allowed size of 15MB (got {round(file_size / (1024 * 1024), 2)}MB).",
        )

    # 4. Path traversal defense & tenant-isolated storage
    tenant_dir = os.path.abspath(os.path.join(UPLOAD_BASE_DIR, f"tenant_{tenant_id}"))
    os.makedirs(tenant_dir, exist_ok=True)

    unique_filename = f"{uuid.uuid4().hex[:12]}_{clean_name}"
    target_path = os.path.abspath(os.path.join(tenant_dir, unique_filename))

    # Path traversal assertion
    if not target_path.startswith(tenant_dir):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Illegal filename path traversal detected.",
        )

    with open(target_path, "wb") as f:
        f.write(content)

    return {
        "file_url": f"/api/resources/files/{unique_filename}",
        "file_name": clean_name,
        "file_size_kb": max(1, int(file_size / 1024)),
        "stored_file": unique_filename,
    }


@router.get("/{resource_id}/file")
async def download_resource_file(
    resource_id: int,
    current_user=Depends(get_current_user),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """
    Secure authenticated file download endpoint.
    Verifies tenant ownership and streams file securely without exposing private filesystem paths.
    """
    result = await db.execute(
        select(AcademicResource).where(
            and_(AcademicResource.id == resource_id, AcademicResource.institution_id == tenant_id)
        )
    )
    resource = result.scalar_one_or_none()
    if not resource:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resource not found in your institution.")

    resource.download_count += 1
    await db.commit()

    # Locate on disk
    tenant_dir = os.path.abspath(os.path.join(UPLOAD_BASE_DIR, f"tenant_{tenant_id}"))
    filename_part = os.path.basename(resource.file_url) if resource.file_url else ""
    local_path = os.path.join(tenant_dir, filename_part)

    if os.path.isfile(local_path):
        return FileResponse(
            path=local_path,
            filename=resource.file_name,
            media_type="application/octet-stream",
            headers={"Content-Disposition": f'attachment; filename="{resource.file_name}"'},
        )

    # If demo/external file, return download metadata
    return {
        "status": "success",
        "resource_id": resource.id,
        "file_url": resource.file_url,
        "file_name": resource.file_name,
        "download_count": resource.download_count,
    }


@router.post("", response_model=ResourceResponse, status_code=status.HTTP_201_CREATED)
async def upload_resource(
    data: ResourceCreate,
    current_user=Depends(get_current_user),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """Upload or share an academic note or question paper."""
    resource = AcademicResource(
        institution_id=tenant_id,
        uploader_id=current_user.id,
        title=data.title,
        description=data.description,
        department=data.department,
        semester=data.semester,
        subject=data.subject,
        resource_type=data.resource_type,
        file_url=data.file_url,
        file_name=data.file_name,
        file_size_kb=data.file_size_kb,
        is_verified=True,
    )
    db.add(resource)
    await db.commit()
    await db.refresh(resource)
    return resource


@router.post("/{resource_id}/download")
async def track_download(
    resource_id: int,
    current_user=Depends(get_current_user),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """Track resource download and return download stream metadata."""
    result = await db.execute(
        select(AcademicResource).where(
            and_(AcademicResource.id == resource_id, AcademicResource.institution_id == tenant_id)
        )
    )
    resource = result.scalar_one_or_none()
    if not resource:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resource not found")

    resource.download_count += 1
    await db.commit()
    return {
        "status": "success",
        "resource_id": resource.id,
        "download_count": resource.download_count,
        "file_url": resource.file_url,
        "file_name": resource.file_name,
    }


@router.delete("/{resource_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_resource(
    resource_id: int,
    current_user=Depends(get_current_user),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """Remove a resource (uploader or administrator)."""
    result = await db.execute(
        select(AcademicResource).where(
            and_(AcademicResource.id == resource_id, AcademicResource.institution_id == tenant_id)
        )
    )
    resource = result.scalar_one_or_none()
    if not resource:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resource not found")

    if current_user.role not in ["super_admin", "institution_admin"] and resource.uploader_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cannot delete other users' resources")

    await db.delete(resource)
    await db.commit()
    return None
