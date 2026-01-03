"""
LangGraph workflow for document processing.

This workflow orchestrates the entire document processing pipeline:
1. Classify document type
2. Extract structured data based on type
3. Validate extracted data
4. Route to completion or human review

The workflow uses LiteLLM for LLM calls, supporting multiple providers.
"""

import json
from typing import TypedDict, Literal

from dotenv import load_dotenv
from langgraph.graph import StateGraph, START, END
from litellm import completion
from pydantic import ValidationError

from app.config import settings
from app.workflows.extraction_schemas import (
    LoanDisclosureData,
    AppraisalData,
    IncomeVerificationData,
)

load_dotenv()


# -----------------------------------------------------------------------------
# Workflow State
# -----------------------------------------------------------------------------

class DocumentState(TypedDict):
    """
    State that flows through the workflow.

    Each node reads from and writes to this state.
    LangGraph automatically merges updates.
    """
    # Input
    document_id: int
    document_text: str

    # Processing results
    classification: str
    extracted_data: dict
    confidence_score: float

    # Validation
    is_valid: bool
    validation_errors: list[str]

    # Output
    needs_review: bool
    error: str


# -----------------------------------------------------------------------------
# Helper Functions
# -----------------------------------------------------------------------------

def get_llm_response(prompt: str, temperature: float = 0) -> str:
    """
    Get response from LLM using LiteLLM.

    Args:
        prompt: The prompt to send to the LLM
        temperature: Sampling temperature (0 = deterministic)

    Returns:
        LLM response text
    """
    response = completion(
        model=settings.default_llm_provider,
        messages=[{"role": "user", "content": prompt}],
        temperature=temperature,
    )
    return response.choices[0].message.content


def clean_json_response(response: str) -> str:
    """
    Clean LLM response to extract valid JSON.

    Removes markdown code blocks if present.

    Args:
        response: Raw LLM response

    Returns:
        Cleaned JSON string
    """
    cleaned = response.strip()
    if cleaned.startswith("```json"):
        cleaned = cleaned[7:]
    if cleaned.startswith("```"):
        cleaned = cleaned[3:]
    if cleaned.endswith("```"):
        cleaned = cleaned[:-3]
    return cleaned.strip()


# -----------------------------------------------------------------------------
# Workflow Nodes
# -----------------------------------------------------------------------------

def classify_document(state: DocumentState) -> dict:
    """
    Classify the document type using LLM.

    Analyzes the document text and determines if it's a
    loan disclosure, appraisal, income verification, or unknown.

    Args:
        state: Current workflow state

    Returns:
        Updated state with classification
    """
    prompt = f"""Classify this document into one of these categories:
- loan_disclosure
- appraisal
- income_verification
- unknown

Document text:
{state["document_text"][:3000]}

Respond with ONLY the category name, nothing else."""

    try:
        response = get_llm_response(prompt)
        classification = response.strip().lower()

        # Validate it's a known type
        valid_types = ["loan_disclosure", "appraisal", "income_verification", "unknown"]
        if classification not in valid_types:
            classification = "unknown"

        print(f"  [classify] Document {state['document_id']} → {classification}")

        return {"classification": classification}

    except Exception as e:
        print(f"  [classify] Error: {e}")
        return {"classification": "unknown", "error": str(e)}


def extract_loan_data(state: DocumentState) -> dict:
    """
    Extract structured data from loan disclosure document.

    Uses LLM to extract fields defined in LoanDisclosureData schema.

    Args:
        state: Current workflow state

    Returns:
        Updated state with extracted data
    """
    prompt = f"""You are a document data extractor. Extract loan information from the document below.

DOCUMENT:
{state["document_text"]}

INSTRUCTIONS:
1. Read the document carefully
2. Extract ONLY the following fields from the actual document content
3. Return a JSON object with the extracted values

REQUIRED FIELDS:
- borrower_name: The full name of the borrower (string)
- loan_amount: The loan amount in dollars (number, no commas or $)
- interest_rate: The annual interest rate as percentage (number, e.g., 6.25)
- loan_term_years: The loan term in years (integer)

OPTIONAL FIELDS:
- monthly_payment: Monthly payment amount (number or null)
- lender_name: Name of the lender (string or null)

EXAMPLE OUTPUT:
{{"borrower_name": "John Doe", "loan_amount": 350000, "interest_rate": 5.5, "loan_term_years": 30, "monthly_payment": 1987.26, "lender_name": "ABC Bank"}}

Return ONLY the JSON object with actual values from the document. No explanations."""

    try:
        response = get_llm_response(prompt)
        json_str = clean_json_response(response)
        data = json.loads(json_str)

        # Validate with Pydantic
        validated = LoanDisclosureData.model_validate(data)

        print(f"  [extract_loan] Document {state['document_id']} → extracted successfully")

        return {
            "extracted_data": validated.model_dump(),
            "confidence_score": 0.95,
        }

    except (json.JSONDecodeError, ValidationError) as e:
        print(f"  [extract_loan] Validation error: {e}")
        return {
            "extracted_data": {},
            "confidence_score": 0.0,
            "validation_errors": [str(e)],
        }
    except Exception as e:
        print(f"  [extract_loan] Error: {e}")
        return {"error": str(e)}


def extract_appraisal_data(state: DocumentState) -> dict:
    """
    Extract structured data from appraisal document.

    Uses LLM to extract fields defined in AppraisalData schema.

    Args:
        state: Current workflow state

    Returns:
        Updated state with extracted data
    """
    prompt = f"""You are a document data extractor. Extract appraisal information from the document below.

DOCUMENT:
{state["document_text"]}

INSTRUCTIONS:
1. Read the document carefully
2. Extract ONLY the following fields from the actual document content
3. Return a JSON object with the extracted values

REQUIRED FIELDS:
- property_address: The full address of the property (string)
- appraised_value: The appraised value in dollars (number, no commas or $)

OPTIONAL FIELDS:
- appraisal_date: Date of the appraisal (string or null)
- appraiser_name: Name of the appraiser (string or null)
- property_type: Type of property (string or null)

EXAMPLE OUTPUT:
{{"property_address": "123 Main St, City, ST 12345", "appraised_value": 450000, "appraisal_date": "December 15, 2024", "appraiser_name": "Jane Smith", "property_type": "Single Family"}}

Return ONLY the JSON object with actual values from the document. No explanations."""

    try:
        response = get_llm_response(prompt)
        json_str = clean_json_response(response)
        data = json.loads(json_str)

        # Validate with Pydantic
        validated = AppraisalData.model_validate(data)

        print(f"  [extract_appraisal] Document {state['document_id']} → extracted successfully")

        return {
            "extracted_data": validated.model_dump(),
            "confidence_score": 0.92,
        }

    except (json.JSONDecodeError, ValidationError) as e:
        print(f"  [extract_appraisal] Validation error: {e}")
        return {
            "extracted_data": {},
            "confidence_score": 0.0,
            "validation_errors": [str(e)],
        }
    except Exception as e:
        print(f"  [extract_appraisal] Error: {e}")
        return {"error": str(e)}


def extract_income_data(state: DocumentState) -> dict:
    """
    Extract structured data from income verification document.

    Uses LLM to extract fields defined in IncomeVerificationData schema.

    Args:
        state: Current workflow state

    Returns:
        Updated state with extracted data
    """
    prompt = f"""You are a document data extractor. Extract income verification information from the document below.

DOCUMENT:
{state["document_text"]}

INSTRUCTIONS:
1. Read the document carefully
2. Extract ONLY the following fields from the actual document content
3. Return a JSON object with the extracted values

REQUIRED FIELDS:
- employee_name: The full name of the employee (string)
- employer_name: The name of the employer/company (string)
- annual_income: The annual income in dollars (number, no commas or $)

OPTIONAL FIELDS:
- employment_status: Employment status like "Full-time", "Part-time" (string or null)
- verification_date: Date of the verification (string or null)

EXAMPLE OUTPUT:
{{"employee_name": "John Doe", "employer_name": "Acme Corp", "annual_income": 85000, "employment_status": "Full-time", "verification_date": "December 10, 2024"}}

Return ONLY the JSON object with actual values from the document. No explanations."""

    try:
        response = get_llm_response(prompt)
        json_str = clean_json_response(response)
        data = json.loads(json_str)

        # Validate with Pydantic
        validated = IncomeVerificationData.model_validate(data)

        print(f"  [extract_income] Document {state['document_id']} → extracted successfully")

        return {
            "extracted_data": validated.model_dump(),
            "confidence_score": 0.90,
        }

    except (json.JSONDecodeError, ValidationError) as e:
        print(f"  [extract_income] Validation error: {e}")
        return {
            "extracted_data": {},
            "confidence_score": 0.0,
            "validation_errors": [str(e)],
        }
    except Exception as e:
        print(f"  [extract_income] Error: {e}")
        return {"error": str(e)}


def handle_unknown(state: DocumentState) -> dict:
    """
    Handle documents that couldn't be classified.

    Marks the document as needing human review.

    Args:
        state: Current workflow state

    Returns:
        Updated state indicating review needed
    """
    print(f"  [handle_unknown] Document {state['document_id']} → needs human review")

    return {
        "needs_review": True,
        "validation_errors": ["Document type could not be determined"],
    }


def validate_extraction(state: DocumentState) -> dict:
    """
    Validate the extracted data.

    Checks for required fields and business rules.
    Low confidence scores trigger human review.

    Args:
        state: Current workflow state

    Returns:
        Updated state with validation results
    """
    errors = state.get("validation_errors", [])
    confidence = state.get("confidence_score", 0.0)
    extracted = state.get("extracted_data", {})

    # Check if extraction succeeded
    if not extracted:
        errors.append("No data was extracted")

    # Check confidence threshold
    if confidence < 0.8:
        errors.append(f"Low confidence score: {confidence}")

    is_valid = len(errors) == 0
    needs_review = not is_valid or confidence < 0.9

    print(f"  [validate] Document {state['document_id']} → valid={is_valid}, needs_review={needs_review}")

    return {
        "is_valid": is_valid,
        "validation_errors": errors,
        "needs_review": needs_review,
    }


# -----------------------------------------------------------------------------
# Routing Functions
# -----------------------------------------------------------------------------

def route_by_classification(state: DocumentState) -> Literal[
    "extract_loan",
    "extract_appraisal",
    "extract_income",
    "handle_unknown"
]:
    """
    Route to appropriate extractor based on document classification.

    Args:
        state: Current workflow state

    Returns:
        Name of the next node to execute
    """
    classification = state.get("classification", "unknown")

    routes = {
        "loan_disclosure": "extract_loan",
        "appraisal": "extract_appraisal",
        "income_verification": "extract_income",
    }

    return routes.get(classification, "handle_unknown")


# -----------------------------------------------------------------------------
# Build Workflow Graph
# -----------------------------------------------------------------------------

def create_document_workflow() -> StateGraph:
    """
    Create and compile the document processing workflow.

    The workflow follows this flow:
    1. START → classify
    2. classify → (conditional) → extract_* or handle_unknown
    3. extract_* → validate
    4. handle_unknown → END
    5. validate → END

    Returns:
        Compiled workflow graph
    """
    # Create graph
    workflow = StateGraph(DocumentState)

    # Add nodes
    workflow.add_node("classify", classify_document)
    workflow.add_node("extract_loan", extract_loan_data)
    workflow.add_node("extract_appraisal", extract_appraisal_data)
    workflow.add_node("extract_income", extract_income_data)
    workflow.add_node("handle_unknown", handle_unknown)
    workflow.add_node("validate", validate_extraction)

    # Add edges
    workflow.add_edge(START, "classify")

    # Conditional routing after classification
    workflow.add_conditional_edges(
        "classify",
        route_by_classification,
        {
            "extract_loan": "extract_loan",
            "extract_appraisal": "extract_appraisal",
            "extract_income": "extract_income",
            "handle_unknown": "handle_unknown",
        }
    )

    # All extractors go to validation
    workflow.add_edge("extract_loan", "validate")
    workflow.add_edge("extract_appraisal", "validate")
    workflow.add_edge("extract_income", "validate")

    # Terminal nodes
    workflow.add_edge("handle_unknown", END)
    workflow.add_edge("validate", END)

    return workflow.compile()


# Create singleton instance
document_workflow = create_document_workflow()
