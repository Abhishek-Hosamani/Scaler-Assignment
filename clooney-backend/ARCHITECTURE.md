# Clooney Backend Agent - Architecture

## System Overview

Clooney is an agentic system that automates the replication of web application backends by:
1. Analyzing network traffic (HAR files)
2. Inferring data schemas
3. Generating FastAPI applications
4. Creating comprehensive test suites

## Agent Architecture

### Design Principles

1. **Modular Agents** - Each agent has a single, well-defined responsibility
2. **Composability** - Agents can be run independently or chained together
3. **Self-Correction** - Agents validate their output and retry on failure
4. **Observable** - Rich logging and progress tracking
5. **LLM-Powered** - Uses Claude AI for intelligent analysis and code generation

### Agent Pipeline

```
┌─────────────────────────────────────────────────────────────┐
│                    DISCOVERY PHASE                          │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  HAR File  ──>  HAR Analyzer  ──>  API Catalog             │
│                     │                    │                   │
│                     │                    ├─> api_analysis.json
│                     │                    ├─> raw_api_calls.json
│                     │                    └─> API_CATALOG.md  │
│                                                              │
└─────────────────────────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                    GENERATION PHASE                         │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  API Catalog  ──>  Schema Inference  ──>  MongoDB Models    │
│                         │                        │           │
│                         │                        ├─> schema.json
│                         │                        └─> models.py
│                         ▼                                    │
│                  API Generator  ──>  FastAPI App            │
│                         │                        │           │
│                         │                        ├─> routes/
│                         │                        ├─> main.py │
│                         │                        └─> api.yml │
│                                                              │
└─────────────────────────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                   VALIDATION PHASE                          │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  API Spec  ──>  Test Generator  ──>  Test Suite            │
│                         │                    │               │
│                         │                    ├─> tests/      │
│                         │                    └─> test_*.py   │
│                         ▼                                    │
│                  Parity Tester  ──>  Comparison Report      │
│                                              │               │
│                                              └─> parity.json │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

## Agent Details

### 1. HAR Analyzer Agent (✅ IMPLEMENTED)

**Location:** `agents/discovery/har_analyzer.py`

**Purpose:** Extract and catalog API endpoints from HAR files

**Process:**
1. Load HAR file (JSON format)
2. Filter API calls from static assets
3. Deduplicate endpoints (same method + path pattern)
4. Categorize by resource type (tasks, projects, users, etc.)
5. Use Claude to analyze each resource
6. Generate comprehensive API catalog

**Input:** HAR file path
**Output:**
- `api_analysis.json` - Claude's analysis of each endpoint
- `raw_api_calls.json` - All API calls with full details
- `API_CATALOG.md` - Human-readable summary

**Key Features:**
- Smart filtering (excludes .js, .css, CDN assets)
- Path generalization (replaces IDs with placeholders)
- Token-efficient prompting (truncates large payloads)
- Progress tracking with rich console output

---

### 2. Schema Inference Agent (🚧 NEXT)

**Location:** `agents/discovery/schema_inferrer.py` (to be created)

**Purpose:** Analyze API responses to design MongoDB schemas

**Process:**
1. Read API catalog from HAR Analyzer
2. Extract all unique response structures
3. Identify entities and their relationships
4. Infer field types, constraints, and indexes
5. Use Claude to design optimal MongoDB collections
6. Generate Beanie/Pydantic models

**Input:** `api_analysis.json`
**Output:**
- `schema.json` - MongoDB collection schemas
- `models.py` - Beanie/Pydantic model classes
- `relationships.md` - Entity relationship diagram

**Inference Rules:**
- Fields ending in `_id` → References
- Arrays of objects → Embedded documents or references
- Timestamp fields → DateTime with indexes
- Email fields → Unique indexes
- Common patterns → Constraints and validations

---

### 3. API Route Generator (🚧 TODO)

**Location:** `agents/generation/api_generator.py`

**Purpose:** Generate FastAPI routes and business logic

**Process:**
1. Read API catalog and schema models
2. For each endpoint, generate:
   - Route handler function
   - Request/response models
   - Database operations (CRUD)
   - Error handling
   - Authentication/authorization
3. Use Claude to implement business logic
4. Generate OpenAPI specification

**Input:** `api_analysis.json`, `models.py`
**Output:**
- `output/app/` - Complete FastAPI application
  - `main.py` - FastAPI app initialization
  - `routes/` - Router modules by resource
  - `models.py` - Pydantic models
  - `database.py` - MongoDB connection
  - `api.yml` - OpenAPI specification

---

### 4. Test Case Generator (🚧 TODO)

**Location:** `agents/validation/test_generator.py`

**Purpose:** Create exhaustive pytest test suites

**Process:**
1. Read API specification
2. For each endpoint, generate test cases:
   - Happy path (valid inputs)
   - Edge cases (empty, null, very long)
   - Boundary values (min/max)
   - Invalid inputs (wrong types, SQL injection)
   - State transitions
3. Use Claude to identify domain-specific test scenarios
4. Generate pytest fixtures and mocks

**Input:** `api.yml`, `api_analysis.json`
**Output:**
- `output/tests/` - Test suite
  - `conftest.py` - Fixtures
  - `test_tasks.py` - Task endpoint tests
  - `test_projects.py` - Project endpoint tests
  - etc.

---

### 5. Parity Tester (🚧 TODO)

**Location:** `agents/validation/parity_tester.py`

**Purpose:** Compare replica API with original Asana API

**Process:**
1. Send same requests to both APIs
2. Compare responses (status, headers, body structure)
3. Calculate similarity scores
4. Generate discrepancy report

**Input:** Test requests
**Output:**
- `parity_report.json` - Comparison results
- `discrepancies.md` - Known differences

---

## Shared Infrastructure

### Claude API Client

**Location:** `shared/llm_client.py`

**Features:**
- Retry logic with exponential backoff
- Structured output generation (JSON, YAML, Python)
- Token usage optimization
- Error handling and logging

**Usage:**
```python
from shared import ClaudeClient

client = ClaudeClient()
response = client.generate_structured(
    prompt="Analyze this API endpoint...",
    output_format="json"
)
```

---

## Data Flow

### File Structure

```
workspace/
├── api_catalog/
│   ├── api_analysis.json      # Claude's endpoint analysis
│   ├── raw_api_calls.json     # Raw HAR data
│   └── API_CATALOG.md         # Human-readable summary
│
├── schemas/
│   ├── schema.json            # MongoDB schemas
│   ├── models.py              # Beanie models
│   └── relationships.md       # ER diagram
│
└── validation/
    ├── test_results.json
    └── parity_report.json

output/
└── asana_clone/               # Generated FastAPI app
    ├── app/
    │   ├── main.py
    │   ├── database.py
    │   ├── models.py
    │   └── routes/
    │       ├── tasks.py
    │       ├── projects.py
    │       └── ...
    ├── tests/
    │   ├── conftest.py
    │   └── test_*.py
    ├── requirements.txt
    ├── docker-compose.yml
    ├── Dockerfile
    └── api.yml
```

---

## Technology Stack

### Agents (This System)
- **Language:** Python 3.9+
- **LLM:** Claude Sonnet 4.5 (Anthropic)
- **Parsing:** Standard library (json, urllib)
- **Logging:** Loguru
- **Console:** Rich

### Generated Backend
- **Framework:** FastAPI
- **Database:** MongoDB
- **ODM:** Beanie (Motor + Pydantic)
- **Validation:** Pydantic v2
- **Testing:** Pytest + pytest-asyncio
- **Containerization:** Docker + Docker Compose

---

## Scalability Considerations

### Cost Optimization
- Use Haiku for simple tasks (parsing, extraction)
- Use Sonnet for complex reasoning (schema design, business logic)
- Cache API calls to avoid redundant LLM requests
- Batch similar operations

### Performance
- Parallel agent execution where possible
- Incremental processing (don't regenerate everything)
- Token-efficient prompting (truncate large payloads)

### Quality
- Self-validation loops (agents check their output)
- Human-in-the-loop for critical decisions
- Iterative refinement based on test results

---

## Extension Points

### Adding New Agents
1. Create file in appropriate directory (discovery/generation/validation)
2. Extend base patterns from existing agents
3. Use shared `ClaudeClient` for LLM calls
4. Save artifacts to `workspace/`
5. Update orchestrator to include new agent

### Supporting New Backends
- Create framework-specific generators (Django, Express, etc.)
- Reuse schema inference and test generation
- Adapt output templates

### Supporting New Databases
- Create database-specific schema generators
- Adapt model generation (SQLAlchemy, Prisma, etc.)
- Modify migration scripts

---

## Current Status

✅ **Phase 1: Discovery** (COMPLETE)
- HAR Analyzer Agent
- API Catalog Generation

🚧 **Phase 2: Generation** (NEXT)
- Schema Inference Agent
- API Route Generator
- OpenAPI Spec Generator

📋 **Phase 3: Validation** (PLANNED)
- Test Case Generator
- Parity Tester

📋 **Phase 4: Deployment** (PLANNED)
- Docker Setup
- Documentation Generator
