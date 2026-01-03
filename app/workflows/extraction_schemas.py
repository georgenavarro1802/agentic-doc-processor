"""
Pydantic schemas for LLM extraction.

These schemas define the structured data we want to extract
from different document types. The LLM will output JSON
matching these schemas.
"""

from pydantic import BaseModel, Field


class LoanDisclosureData(BaseModel):
    """
    Structured data extracted from loan disclosure documents.

    Contains key financial terms that must be validated
    for regulatory compliance.
    """
    borrower_name: str = Field(
        description="Full legal name of the borrower"
    )
    loan_amount: float = Field(
        description="Total loan amount in dollars"
    )
    interest_rate: float = Field(
        description="Annual interest rate as a percentage"
    )
    loan_term_years: int = Field(
        description="Loan term in years"
    )
    monthly_payment: float | None = Field(
        default=None,
        description="Monthly payment amount if specified"
    )
    lender_name: str | None = Field(
        default=None,
        description="Name of the lending institution"
    )


class AppraisalData(BaseModel):
    """
    Structured data extracted from property appraisal documents.

    Contains property valuation information for loan processing.
    """
    property_address: str = Field(
        description="Full address of the appraised property"
    )
    appraised_value: float = Field(
        description="Appraised value in dollars"
    )
    appraisal_date: str | None = Field(
        default=None,
        description="Date of appraisal"
    )
    appraiser_name: str | None = Field(
        default=None,
        description="Name of the appraiser"
    )
    property_type: str | None = Field(
        default=None,
        description="Type of property (e.g., single-family, condo)"
    )


class IncomeVerificationData(BaseModel):
    """
    Structured data extracted from income verification documents.

    Contains employment and income information for loan qualification.
    """
    employee_name: str = Field(
        description="Full name of the employee"
    )
    employer_name: str = Field(
        description="Name of the employer"
    )
    annual_income: float = Field(
        description="Annual income in dollars"
    )
    employment_status: str | None = Field(
        default=None,
        description="Employment status (e.g., full-time, part-time)"
    )
    verification_date: str | None = Field(
        default=None,
        description="Date of verification"
    )