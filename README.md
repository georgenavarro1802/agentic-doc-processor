# Agentic Document Processor

A production-ready document processing pipeline powered by AI. Built with FastAPI, LangGraph, LiteLLM, and PostgreSQL.

## What It Does

This application automatically processes documents through an agentic workflow:

1. **Upload** a document via REST API
2. **Classify** the document type using LLM (loan disclosure, appraisal, income verification)
3. **Extract** structured data based on document type
4. **Validate** extracted data and flag for human review if needed
5. **Store** results in PostgreSQL

## Tech Stack

| Technology | Purpose |
|------------|---------|
| **FastAPI** | Async REST API framework |
| **LangGraph** | Agentic workflow orchestration |
| **LiteLLM** | Multi-provider LLM abstraction (OpenAI, Anthropic, Ollama) |
| **Pydantic v2** | Data validation and schemas |
| **SQLAlchemy 2.0** | Async ORM |
| **PostgreSQL** | Database |
| **Docker** | Containerization |

## Architecture
```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   FastAPI   │────▶│  LangGraph  │────▶│   LiteLLM   │
│   (REST)    │     │  (Workflow) │     │   (LLM)     │
└─────────────┘     └─────────────┘     └─────────────┘
       │                   │
       ▼                   ▼
┌─────────────┐     ┌─────────────┐
│  PostgreSQL │     │   Pydantic  │
│    (DB)     │     │ (Validation)│
└─────────────┘     └─────────────┘
```

### Workflow Graph
```
START → classify → [conditional routing]
                        │
        ┌───────────────┼───────────────┐
        ▼               ▼               ▼
   extract_loan   extract_appraisal  handle_unknown
        │               │               │
        └───────┬───────┘               │
                ▼                       │
            validate                    │
                │                       │
                └───────────┬───────────┘
                            ▼
                           END
```

## Quick Start

### Prerequisites

- Python 3.11+
- Docker and Docker Compose
- OpenAI API key (or Anthropic/Ollama)

### Setup
```bash
# Clone the repository
git clone https://github.com/georgenavarro1802/agentic-doc-processor.git
cd agentic-doc-processor

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
# Or with uv:
uv sync

# Configure environment
cp .env.example .env
# Edit .env with your API keys

# Start PostgreSQL
docker-compose up -d

# Run database migrations
alembic upgrade head

# Start the application
uvicorn main:app --reload
```

### Access the API

- **Swagger UI**: http://127.0.0.1:8000/docs
- **Health Check**: http://127.0.0.1:8000/health

## API Endpoints

### Documents

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/documents` | Create a new document |
| `GET` | `/documents` | List all documents (paginated) |
| `GET` | `/documents/{id}` | Get a specific document |
| `PATCH` | `/documents/{id}` | Update a document |
| `DELETE` | `/documents/{id}` | Delete a document |

### Processing

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/process/{id}` | Process a document through the workflow |

## Usage Example

### 1. Create a document
```bash
curl -X POST http://127.0.0.1:8000/documents \
  -H "Content-Type: application/json" \
  -d '{
    "filename": "loan_disclosure.pdf",
    "content_type": "application/pdf",
    "file_path": "/uploads/loan_disclosure.pdf"
  }'
```

### 2. Process the document
```bash
curl -X POST "http://127.0.0.1:8000/process/1?document_text=LOAN%20DISCLOSURE..." 
```

### 3. Check the results
```bash
curl http://127.0.0.1:8000/documents/1
```

Response:
```json
{
  "id": 1,
  "filename": "loan_disclosure.pdf",
  "status": "completed",
  "doc_type": "loan_disclosure",
  "extracted_data": {
    "borrower_name": "Maria Garcia",
    "loan_amount": 425000.0,
    "interest_rate": 6.25,
    "loan_term_years": 30,
    "monthly_payment": 2618.14,
    "lender_name": "First National Bank"
  }
}
```

## Supported Document Types

| Type | Extracted Fields |
|------|------------------|
| **Loan Disclosure** | borrower_name, loan_amount, interest_rate, loan_term_years, monthly_payment, lender_name |
| **Appraisal** | property_address, appraised_value, appraisal_date, appraiser_name, property_type |
| **Income Verification** | employee_name, employer_name, annual_income, employment_status, verification_date |

## Project Structure
```
agentic-doc-processor/
├── app/
│   ├── main.py              # FastAPI application
│   ├── config.py            # Configuration management
│   ├── database.py          # SQLAlchemy async setup
│   ├── models/              # SQLAlchemy models
│   │   └── document.py
│   ├── schemas/             # Pydantic schemas
│   │   └── document.py
│   ├── routers/             # API endpoints
│   │   ├── documents.py
│   │   └── processing.py
│   ├── services/            # Business logic
│   │   └── document_service.py
│   └── workflows/           # LangGraph workflows
│       ├── document_workflow.py
│       └── extraction_schemas.py
├── alembic/                 # Database migrations
├── docker-compose.yml       # PostgreSQL container
├── pyproject.toml           # Dependencies
└── README.md
```

## Configuration

Environment variables (`.env`):
```bash
# Application
APP_NAME="Agentic Document Processor"
DEBUG=true

# Database
DB_HOST=localhost
DB_PORT=5433
DB_USER=agentic
DB_PASSWORD=agentic123
DB_NAME=agentic_docs

# LLM
OPENAI_API_KEY=sk-your-key
ANTHROPIC_API_KEY=sk-ant-your-key
DEFAULT_LLM_PROVIDER=gpt-4o-mini
```

## Switching LLM Providers

Thanks to LiteLLM, you can easily switch providers by changing `DEFAULT_LLM_PROVIDER`:
```bash
# OpenAI
DEFAULT_LLM_PROVIDER=gpt-4o-mini

# Anthropic
DEFAULT_LLM_PROVIDER=claude-3-5-haiku-20241022

# Local (Ollama)
DEFAULT_LLM_PROVIDER=ollama/mistral
```

## Development

### Run tests
```bash
python test_workflow.py
```

### Database migrations
```bash
# Create a new migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback
alembic downgrade -1
```

## Related Repositories

This project integrates concepts from:

- [fastapi-learning](https://github.com/YOUR_USERNAME/fastapi-learning) - FastAPI fundamentals
- [litellm-learning](https://github.com/YOUR_USERNAME/litellm-learning) - Multi-provider LLM abstraction
- [langgraph-learning](https://github.com/YOUR_USERNAME/langgraph-learning) - Agentic workflows

## License

MIT - Feel free to use, modify, and learn from this code.