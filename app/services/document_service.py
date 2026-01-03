"""
Document service layer.

Contains business logic for document operations:
- CRUD operations (delegated from routers)
- Document processing orchestration
- Integration with LangGraph workflow
"""

from datetime import datetime, UTC
from typing import Optional

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.document import Document, DocumentStatus, DocumentType


class DocumentService:
    """
    Service class for document operations.

    Encapsulates all business logic related to documents,
    keeping routers thin and focused on HTTP concerns.
    """

    def __init__(self, db: AsyncSession):
        """
        Initialize the service with a database session.

        Args:
            db: Async database session
        """
        self.db = db

    # -------------------------------------------------------------------------
    # CRUD Operations
    # -------------------------------------------------------------------------

    async def create(
        self,
        filename: str,
        content_type: str,
        file_path: str
    ) -> Document:
        """
        Create a new document record.

        Args:
            filename: Original filename of the uploaded file
            content_type: MIME type of the uploaded file (e.g. application/pdf)
            file_path: Storage path for the uploaded file

        Returns:
            Created document recors with generated ID and timestamps
        """
        document = Document(
            filename=filename,
            content_type=content_type,
            file_path=file_path,
            status=DocumentStatus.pending
        )

        self.db.add(document)
        await self.db.commit()
        await self.db.refresh(document)

        return document

    async def get_by_id(self, document_id: int) -> Optional[Document]:
        """
        Get a document by ID.

        Args:
            document_id: Document ID to look up

        Returns:
            Document record if found, None otherwise
        """

        query = select(Document).where(Document.id == document_id)
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def list_documents(
        self,
        page: int = 1,
        per_page: int = 10,
        status: Optional[DocumentStatus] = None
    ) -> tuple[list[Document], int]:
        """
        List documents with pagination and optional filtering.

        Args:
            page: Page number (1-indexed)
            per_page: Items per page (1-100)
            status: Optional document status filter

        Returns:
            Tuple of (documents list, total count)
        """
        offset = (page - 1) * per_page

        # Base query
        query = select(Document)
        count_query = select(func.count()).select_from(Document)

        # Apply status filter if provided
        if status:
            query = query.where(Document.status == status)
            count_query = count_query.where(Document.status == status)

        # Get total count
        total_result = await self.db.execute(count_query)
        total = total_result.scalar()

        # Get paginated documents
        query = query.offset(offset).limit(per_page).order_by(Document.created_at.desc())
        result = await self.db.execute(query)
        documents = result.scalars().all()

        return documents, total

    async def update(
        self,
        document: Document,
        **kwargs
    ) -> Document:
        """
        Update a document with provided fields.

        Args:
             document: Document to update
             **kwargs: Fields to update

        Returns:
            Updated document
        """
        for field, value in kwargs.items():
            if hasattr(document, field):
                setattr(document, field, value)

        await self.db.commit()
        await self.db.refresh(document)

        return document

    async def delete(self, document: Document) -> None:
        """
        Delete a document.

        Args:
             document: Document to delete
        """
        await self.db.delete(document)
        await self.db.commit()

    # -------------------------------------------------------------------------
    # Processing Operations
    # -------------------------------------------------------------------------

    async def mark_processing(self, document: Document):
        """
        Mark document as processed.

        Args:
            document: Document to mark.

        Returns:
             Updated document
        """
        return await self.update(
            document,
            status=DocumentStatus.processing
        )

    async def mark_completed(
        self,
        document: Document,
        doc_type: DocumentType,
        extracted_data: dict
    ) -> Document:
        """
        Mark document as succesfully processed.
        
        Args:
            document: Document to mark.
            doc_type: Classified document type.
            extracted_data: Data extracted by LLM.
        """

        return await self.update(
            document,
            status=DocumentStatus.completed,
            doc_type=doc_type,
            extracted_data=extracted_data,
            processed_at=datetime.now(UTC)
        )

    async def mark_failed(
        self,
        document: Document,
        error_message: str
    ) -> Document:
        """
        Mark document as failed processing.

        Args:
            document: Document to mark.
            error_message: Error details

        Returns:
            Updated document
        """

        return await self.update(
            document,
            status=DocumentStatus.failed,
            error_message=error_message,
            processed_at=datetime.now(UTC)
        )

    async def mark_needs_review(
        self,
        document: Document,
        doc_type: DocumentType,
        extracted_data: dict
    ) -> Document:
        """
        Mark document as needs human review.

        Args:
            document: Document to mark.
            doc_type: Classified document type.
            extracted_data: Data extracted so far by LLM.

        Returns:
             Uploaded document
        """

        return await self.update(
            document,
            status=DocumentStatus.needs_review,
            doc_type=doc_type,
            extracted_data=extracted_data,
        )
