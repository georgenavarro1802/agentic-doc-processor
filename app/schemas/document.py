"""
Pydantic schemas for Document API requests and responses.

These schemas define:
- What data clients TO the API (Create/Update)
- What data the API sends BACK to clients (Response)
- Validation rules for incoming data
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, ConfigDict

from app.models.document import DocumentStatus, DocumentType

# ----------------------------------------------------------------------------------
# Base Schema
# ----------------------------------------------------------------------------------
# Common fields shared between Create and Response schemas

class DocumentBase(BaseModel):
    """
    Base schema with commont document fields.

    Inherited by other schemas to avoid repetition (DRY principle).
    """
    filename: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Original filename of the uploaded document",
        examples=["loan_disclosure.pdf"]
    )
    content_type: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="MIME type of the uploaded document (e.g. application/pdf)",
        examples=["application/pdf"]
    )

# -----------------------------------------------------------------------------
# Request Schemas (Client → API)
# -----------------------------------------------------------------------------

class DocumentCreate(DocumentBase):
    """
    Schema for creating a new document.

    Only includes fields the client should provide.
    Fields like id, status, timestamps are set by the server.
    """
    file_path: str = Field(
        ...,
        min_length=1,
        max_length=500,
        description="Storage path for the upload file",
        examples=["/uploads/2025/12/loan_disclosure.pdf"]
    )

class DocumentUpdate(BaseModel):
    """
    Schema for updating an existing document.

    All fields are optional - client only sends what they want to change.
    This is the "PATCH" pattern.
    """
    status: Optional[DocumentStatus] = Field(
        default=None,
        description="Update processing status"
    )
    doc_type: Optional[DocumentType] = Field(
        default=None,
        description="Update document classification"
    )
    extracted_data: Optional[dict] = Field(
        default=None,
        description="Update extracted data extracted from LLM"
    )
    error_message: Optional[str] = Field(
        default=None,
        description="Update error message if processing failed"
    )

# -----------------------------------------------------------------------------
# Response Schemas (API → Client)
# -----------------------------------------------------------------------------

class DocumentResponse(DocumentBase):
    """
    Schema for document response.

    Include all fields that clients should see.
    Uses model_config to enable ORM mode (read from SQLAlchemy objects)
    """

    id: int = Field(..., description="Unique identifier for the document")
    file_path: str = Field(..., description="Storage path for the upload file")
    status: DocumentStatus = Field(..., description="Current processing status")
    doc_type: Optional[DocumentType] = Field(
        default=None,
        description="Classified document type (null if not yet classified)"\
    )
    extracted_data: Optional[dict] = Field(
        default=None,
        description="Structured data extracted by LLM (null if not yet processed)"
    )
    error_message: Optional[str] = Field(
        default=None,
        description="Error details if processing failed"
    )
    created_at: datetime = Field(..., description="When the document was uploaded")
    updated_at: datetime = Field(..., description="Last modification time")
    processed_at: Optional[datetime] = Field(
        default=None,
        description="When processing completed (null if not yet processed)"
    )

    # Enable reading from SQLAlchemy ORM objects
    model_config = ConfigDict(from_attributes=True)


class DocumentList(BaseModel):
    """
    Schema for paginated document list responses.

    Wrap a list of documents with metadata for pagination.
    """
    documents: list[DocumentResponse] = Field(..., description="List of documents")
    total: int = Field(..., description="Total number of documents")
    page: int = Field(..., description="Current page number")
    per_page: int = Field(..., description="Documents per page")

