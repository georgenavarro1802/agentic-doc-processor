"""
Document processing endpoints.

Provides endpoints for triggering and monitoring document processing:
- POST /process/{document_id}: Process a document through the workflow
- GET /process/{document_id}/status: Get processing status
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.document import Document, DocumentType
from app.schemas.document import DocumentResponse
from app.services.document_service import DocumentService
from app.workflows import document_workflow

router = APIRouter(
    prefix="/process",
    tags=["Processing"],
)


@router.post("/{document_id}", response_model=DocumentResponse)
async def process_document(
        document_id: int,
        document_text: str,
        db: AsyncSession = Depends(get_db),
) -> Document:
    """
    Process a document through the agentic workflow.

    This endpoint triggers the LangGraph workflow which:
    1. Classifies the document type
    2. Extracts structured data using LLM
    3. Validates the extracted data
    4. Updates the document record with results

    **Path Parameters:**
    - `document_id`: The document's unique identifier

    **Query Parameters:**
    - `document_text`: The text content of the document to process

    **Returns:** The updated document with extracted data.

    **Raises:** `404 Not Found` if document doesn't exist.
    """
    # Get document from database
    service = DocumentService(db)
    document = await service.get_by_id(document_id)

    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")

    # Mark as processing
    document = await service.mark_processing(document)

    # Run the workflow
    try:
        initial_state = {
            "document_id": document_id,
            "document_text": document_text,
            "classification": "",
            "extracted_data": {},
            "confidence_score": 0.0,
            "is_valid": False,
            "validation_errors": [],
            "needs_review": False,
            "error": "",
        }

        result = document_workflow.invoke(initial_state)

        # Map classification string to DocumentType enum
        doc_type_map = {
            "loan_disclosure": DocumentType.loan_disclosure,
            "appraisal": DocumentType.appraisal,
            "income_verification": DocumentType.income_verification,
            "unknown": DocumentType.unknown,
        }
        doc_type = doc_type_map.get(result["classification"], DocumentType.unknown)

        # Update document based on workflow result
        if result.get("needs_review"):
            document = await service.mark_needs_review(
                document,
                doc_type=doc_type,
                extracted_data=result.get("extracted_data", {}),
            )
        elif result.get("is_valid"):
            document = await service.mark_completed(
                document,
                doc_type=doc_type,
                extracted_data=result.get("extracted_data", {}),
            )
        else:
            error_msg = "; ".join(result.get("validation_errors", ["Unknown error"]))
            document = await service.mark_failed(document, error_message=error_msg)

        return document

    except Exception as e:
        # Mark as failed if workflow crashes
        await service.mark_failed(document, error_message=str(e))
        raise HTTPException(status_code=500, detail=f"Processing failed: {str(e)}")
