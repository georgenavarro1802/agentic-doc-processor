"""
Test script for the document processing workflow.

Run with: python test_workflow.py
"""

from app.workflows import document_workflow

# -----------------------------------------------------------------------------
# Test Documents
# -----------------------------------------------------------------------------

LOAN_DOCUMENT = """
LOAN DISCLOSURE STATEMENT

Lender: First National Bank
Date: December 20, 2024

Borrower Information:
Name: Maria Garcia
SSN: XXX-XX-1234

Loan Terms:
- Principal Amount: $425,000.00
- Annual Interest Rate: 6.250%
- Loan Term: 30 years
- Monthly Payment: $2,618.14

This disclosure is provided in accordance with federal lending regulations.
"""

APPRAISAL_DOCUMENT = """
PROPERTY APPRAISAL REPORT

Report Date: December 18, 2024
Appraiser: John Smith, MAI

Property Information:
Address: 742 Evergreen Terrace, Springfield, IL 62701
Property Type: Single Family Residence

Valuation:
Appraised Value: $475,000

This appraisal was conducted in accordance with USPAP standards.
"""

INCOME_DOCUMENT = """
EMPLOYMENT VERIFICATION

Date: December 15, 2024

To Whom It May Concern:

This letter confirms that Maria Garcia is employed at TechCorp Inc.
as a Senior Software Engineer.

Employment Details:
- Status: Full-time
- Annual Salary: $145,000
- Start Date: March 2019

This information is provided for loan verification purposes.

HR Department
TechCorp Inc.
"""

UNKNOWN_DOCUMENT = """
RESTAURANT MENU

Appetizers:
- Spring Rolls: $8.99
- Soup of the Day: $5.99

Main Courses:
- Grilled Salmon: $24.99
- Pasta Primavera: $18.99
"""


# -----------------------------------------------------------------------------
# Run Tests
# -----------------------------------------------------------------------------

def test_document(name: str, text: str, doc_id: int):
    """Run workflow on a single document."""
    print(f"\n{'=' * 60}")
    print(f"TEST: {name}")
    print(f"{'=' * 60}")

    initial_state = {
        "document_id": doc_id,
        "document_text": text,
        "classification": "",
        "extracted_data": {},
        "confidence_score": 0.0,
        "is_valid": False,
        "validation_errors": [],
        "needs_review": False,
        "error": "",
    }

    result = document_workflow.invoke(initial_state)

    print(f"\nResults:")
    print(f"  Classification: {result['classification']}")
    print(f"  Confidence: {result['confidence_score']}")
    print(f"  Valid: {result['is_valid']}")
    print(f"  Needs Review: {result['needs_review']}")

    if result['extracted_data']:
        print(f"  Extracted Data:")
        for key, value in result['extracted_data'].items():
            print(f"    - {key}: {value}")

    if result['validation_errors']:
        print(f"  Errors: {result['validation_errors']}")

    return result


if __name__ == "__main__":
    print("\n🚀 Testing Document Processing Workflow\n")

    # Test all document types
    test_document("Loan Disclosure", LOAN_DOCUMENT, 1)
    test_document("Appraisal", APPRAISAL_DOCUMENT, 2)
    test_document("Income Verification", INCOME_DOCUMENT, 3)
    test_document("Unknown Document", UNKNOWN_DOCUMENT, 4)

    print(f"\n{'=' * 60}")
    print("✅ All tests completed!")
    print(f"{'=' * 60}\n")