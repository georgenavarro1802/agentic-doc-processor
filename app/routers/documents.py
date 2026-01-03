"""
Document API endpoints.

Provides CRUD operations for documents:
- POST /documents: Upload a new document
- GET /documents: List all documents (paginated)
- GET /documents/{id}: Get a specific document
- PATCH /documents/{id}: Update a document
- DELETE /documents/{id}: Delete a document
"""

from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.document import Document
from app.schemas.document import (
    DocumentCreate,
    DocumentUpdate,
    DocumentResponse,
    DocumentList
)

from app.services.processing_service import process_document_background

router = APIRouter(
    prefix="/documents",
    tags=["Documents"],
)

# -----------------------------------------------------------------------------
# CREATE
# -----------------------------------------------------------------------------

@router.post("/", response_model=DocumentResponse, status_code=201)
async def create_document(
    document: DocumentCreate,
    db: AsyncSession = Depends(get_db)
) -> Document:
    """
    Create a new document record.

    The document starts with status `pending` and will be processed
    by the agentic workflow asynchronously.

    **Request Body:**
    - `filename`: Original filename of the uploaded document
    - `content_type`: MIME type (e.g., `application/pdf`)
    - `file_path`: Storage path for the uploaded file

    **Returns:** The created document with generated `id` and timestamps.
    """

    # Create SQLAlchemy model from Pydantic schema
    db_document = Document(
        filename=document.filename,
        content_type=document.content_type,
        file_path=document.file_path
    )

    # Add to session and commit
    db.add(db_document)
    await db.commit()

    # Refresh to get generated values (id, timestamps, etc.)
    await db.refresh(db_document)

    return db_document


# -----------------------------------------------------------------------------
# CREATE WITH AUTO-PROCESSING
# -----------------------------------------------------------------------------

@router.post("/upload", response_model=DocumentResponse, status_code=202)
async def upload_and_process(
    document: DocumentCreate,
    document_text: str,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
) -> Document:
    """
    Upload a document and automatically process it in the background.

    This endpoint creates the document record and immediately returns
    with status `pending`. Processing happens asynchronously.

    Use `GET /documents/{id}` to check processing status and results.

    **Request Body:**
    - `filename`: Original filename of the uploaded document
    - `content_type`: MIME type (e.g., `application/pdf`)
    - `file_path`: Storage path for the uploaded file

    **Query Parameters:**
    - `document_text`: The text content of the document to process

    **Returns:** The created document with status `pending`.

    **Note:** Status code `202 Accepted` indicates the request was accepted
    for processing but not yet completed.
    """
    # Create document record
    db_document = Document(
        filename=document.filename,
        content_type=document.content_type,
        file_path=document.file_path,
    )

    db.add(db_document)
    await db.commit()
    await db.refresh(db_document)

    # Schedule background processing
    background_tasks.add_task(
        process_document_background,
        document_id=db_document.id,
        document_text=document_text,
    )

    return db_document


# -----------------------------------------------------------------------------
# READ (List)
# -----------------------------------------------------------------------------

@router.get("/", response_model=DocumentList)
async def list_documents(
    page: int = Query(default=1, ge=1, description="Page number"),
    per_page: int = Query(default=10, ge=1, le=100, description="Items per page"),
    db: AsyncSession = Depends(get_db)
) -> dict:
    """
    List all documents with pagination.

    **Query Parameters:**
    - `page`: Page number (1-indexed, default: 1)
    - `per_page`: Items per page (1-100, default: 10)

    **Returns:** Paginated list of documents with total count.
    """
    # Calculate offset based on page and per_page
    offset = (page - 1) * per_page

    # Get total count of documents
    count_query = select(func.count()).select_from(Document)
    total_result = await db.execute(count_query)
    total = total_result.scalar()

    # Get paginated documents
    query = select(Document).offset(offset).limit(per_page).order_by(Document.created_at.desc())
    result = await db.execute(query)
    documents = result.scalars().all()

    return {
        "documents": documents,
        "total": total,
        "page": page,
        "per_page": per_page
    }


# -----------------------------------------------------------------------------
# READ (Single)
# -----------------------------------------------------------------------------

@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: int,
    db: AsyncSession = Depends(get_db)
) -> Document:
    """
    Get a specific document by ID.

    **Path Parameters:**
    - `document_id`: The document's unique identifier

    **Returns:** The document if found.

    **Raises:** `404 Not Found` if document doesn't exist.
    """
    query = select(Document).where(Document.id == document_id)
    result = await db.execute(query)
    document = result.scalar_one_or_none()

    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")

    return document


# -----------------------------------------------------------------------------
# UPDATE
# -----------------------------------------------------------------------------

@router.patch("/{document_id}", response_model=DocumentResponse)
async def update_document(
    document_id: int,
    document_update: DocumentUpdate,
    db: AsyncSession = Depends(get_db)
) -> Document:
    """
    Partially update a document.

    Only fields provided in the request body will be updated.
    This is the PATCH pattern (partial update vs PUT full replace).

    **Path Parameters:**
    - `document_id`: The document's unique identifier

    **Returns:** The updated document.

    **Raises:** `404 Not Found` if document doesn't exist.
    """
    # Get existing document from database
    query = select(Document).where(Document.id == document_id)
    result = await db.execute(query)
    document = result.scalar_one_or_none()

    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")

    # Update only provided fields
    # exclude_unset=True ignores fields not sent in the request body
    update_data = document_update.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        setattr(document, field, value)

    await db.commit()
    await db.refresh(document)

    return document


# -----------------------------------------------------------------------------
# DELETE
# -----------------------------------------------------------------------------

@router.delete("/{document_id}", status_code=204)
async def delete_document(
    document_id: int,
    db: AsyncSession = Depends(get_db)
) -> None:
    """
    Delete a document.

    **Path Parameters:**
    - `document_id`: The document's unique identifier

    **Raises:** `404 Not Found` if document doesn't exist.
    """
    # Get existing document
    query = select(Document).where(Document.id == document_id)
    result = await db.execute(query)
    document = result.scalar_one_or_none()

    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")

    await db.delete(document)
    await db.commit()
