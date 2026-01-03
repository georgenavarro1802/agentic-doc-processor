"""
Background processing service.

Handles asynchronous document processing using FastAPI BackgroundTasks.
This allows the API to respond immediately while processing happens in the background.
"""

from app.database import async_session_maker
from app.models.document import DocumentType
from app.services.document_service import DocumentService
from app.workflows import document_workflow


async def process_document_background(document_id: int, document_text: str) -> None:
    """
    Process a document in the background.

    This function is called by FastAPI's BackgroundTasks after the
    response is sent to the client. It runs the LangGraph workflow
    and updates the document record with results.

    Args:
        document_id: The document's unique identifier
        document_text: The text content to process
    """
    print(f"[background] Starting processing for document {document_id}")

    # Create a new database session for the background task
    # We can't use the request's session because it's already closed
    async with async_session_maker() as db:
        service = DocumentService(db)

        # Get the document
        document = await service.get_by_id(document_id)
        if document is None:
            print(f"[background] Document {document_id} not found")
            return

        # Mark as processing
        document = await service.mark_processing(document)

        try:
            # Run the workflow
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

            # Map classification to DocumentType enum
            doc_type_map = {
                "loan_disclosure": DocumentType.loan_disclosure,
                "appraisal": DocumentType.appraisal,
                "income_verification": DocumentType.income_verification,
                "unknown": DocumentType.unknown,
            }
            doc_type = doc_type_map.get(result["classification"], DocumentType.unknown)

            # Update document based on result
            if result.get("needs_review"):
                await service.mark_needs_review(
                    document,
                    doc_type=doc_type,
                    extracted_data=result.get("extracted_data", {}),
                )
                print(f"[background] Document {document_id} needs review")

            elif result.get("is_valid"):
                await service.mark_completed(
                    document,
                    doc_type=doc_type,
                    extracted_data=result.get("extracted_data", {}),
                )
                print(f"[background] Document {document_id} completed successfully")

            else:
                error_msg = "; ".join(result.get("validation_errors", ["Unknown error"]))
                await service.mark_failed(document, error_message=error_msg)
                print(f"[background] Document {document_id} failed: {error_msg}")

        except Exception as e:
            await service.mark_failed(document, error_message=str(e))
            print(f"[background] Document {document_id} error: {e}")
