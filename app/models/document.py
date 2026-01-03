"""
Document model for storing uploaded documents and their processing status.

This is the core entity of the system:
    It represents a document that flows through the agentic processing pipeline.
"""
from datetime import datetime
from enum import Enum
from typing import Optional

from sqlalchemy import String, Text, DateTime, JSON, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.database import Base


class DocumentStatus(str, Enum):
    """
    Processing status of a document in the pipeline.

    Flow: pending -> processing -> completed/failed
    If human review needed: processing -> needs_review -> completed/failed
    """
    pending = "pending"             # Just uploaded, not yet processed
    processing = "processing"       # Currently being analyzed by LangGraph
    needs_review = "needs_review"   # Requires human review
    completed = "completed"         # Successfully processed
    failed = "failed"               # Processing failed


class DocumentType(str, Enum):
    """
    Type of document as classified by the LLM.

    The agentic workflow routes to the different extractors based on type.
    """
    loan_disclosure = "loan_disclosure"
    appraisal = "appraisal"
    income_verification = "income_verification"
    unknown = "unknown"


class Document(Base):
    """
    Represents a document uploaded for processing.

    Attrs:
        id: Primary key
        filename: Original filename from upload
        content_type: MIME type (e.g application/pdf)
        file_path: Where the file is stored on disk/S3
        status: Current processing status
        doc_type: Classified document type (set by LLM)
        extracted_data: JSON with structured data extracted by LLM
        error_message: Error details if processing failed
        created_at: When the document was uploaded
        updated_at: Last modification time
        processed_at: When processing completed
    """

    __tablename__ = "documents"

    # Primary key
    id: Mapped[int] = mapped_column(primary_key=True)

    # File information
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    content_type: Mapped[str] = mapped_column(String(100), nullable=False)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)

    # Processing status
    status: Mapped[DocumentStatus] = mapped_column(
        SQLEnum(DocumentStatus),
        default=DocumentStatus.pending,
        nullable=False
    )

    # Classification and Extraction (populated by LangGraph workflow)
    doc_type: Mapped[Optional[DocumentType]] = mapped_column(
        SQLEnum(DocumentType),
        nullable=True   #  Null until classified
    )
    extracted_data: Mapped[Optional[dict]] = mapped_column(
        JSON,
        nullable=True   # Null until extracted
    )

    # Error tracking
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),  # Database sets this automatically
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),  # Database sets this automatically
        onupdate=func.now(),        # Database updates this on every change
        nullable=False
    )
    processed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True               # Null until processing completes
    )

    def __repr__(self):
        """String representation for debugging"""
        return f"<Document(id={self.id}, filename='{self.filename}', status={self.status.value})>"