# Clooney Backend Agent

The implementation I have done is based on knowledge of endpoints,routes and reponses from using asana and I have tried to extract info from har file 

## What It Does

Generates a complete Asana clone backend with:
- 40+ API endpoints (Tasks, Projects, Workspaces, Users, Sections, Tags, Stories, Attachments)
- MongoDB schemas and Beanie ODM models
- FastAPI routes with Pydantic validation
- Comprehensive pytest test suite

---

## Prerequisites

Before you start, ensure you have:

1. **Python 3.9 or higher**


2. **Anthropic API Key**
   - Antropic API key I have written the assignement based on this
   - You'll need this for the agents to run



---

## Step-by-Step Setup Guide

### Step 1: Navigate to Project Directory

```bash
cd "c:\Users\Abhishek\Desktop\PrevProjects\Scaler Assignment\clooney-backend"
```

### Step 2: Create Virtual Environment

```bash
python -m venv venv
```

### Step 3: Activate Virtual Environment

**Windows Command Prompt:**
```cmd
venv\Scripts\activate
```


**macOS/Linux:**
```bash
source venv/bin/activate
```

### Step 4: Install Dependencies

```bash
pip install -r requirements.txt
```

**What this installs:**
- `anthropic` - Claude API client
- `python-dotenv` - Environment variable management
- `requests`, `httpx` - HTTP clients
- `pydantic` - Data validation
- `fastapi`, `uvicorn` - Web framework (for generated backend)
- `motor`, `beanie` - MongoDB drivers (for generated backend)
- `pytest` - Testing framework
- `loguru`, `rich` - Logging and console output


### Step 5: Configure API Key

**Copy the template:**
```bash
cp .env.template .env
```

**Windows (if cp doesn't work):**
```cmd
copy .env.template .env
```

**Edit the .env file:**

Open `.env` in any text editor and replace `your_claude_api_key_here` with your actual Anthropic API key

**Save the file.**

---

## Running the Generator

### Method 1: Using the Orchestrator (Recommended)

This runs all 4 agents in sequence automatically.

```bash
python orchestrator.py --use-api-docs
```
replace if you have a detailed har file like I have added in dir ../app.asana.com.har replcae the contents with you har content
**What happens:**
1. **Agent 1 (HAR Analyzer):** Generates API catalog from Asana's public API documentation (~1 min)
2. **Agent 2 (Schema Inferrer):** Designs MongoDB schemas and creates Beanie models (~2 min)
3. **Agent 3 (API Generator):** Generates complete FastAPI application with routes (~3 min)
4. **Agent 4 (Test Generator):** Creates comprehensive pytest test suite (~2 min)
5. **Deployment:** Generates Docker setup and documentation (~30 sec)


**Output location:** `output/` directory

### Method 2: Run Individual Agents

If you want to run agents step-by-step:

**Agent 1: HAR Analyzer**
```bash
python agents/discovery/har_analyzer.py app.asana.com.har -o workspace/api_catalog
```

**Agent 2: Schema Inferrer**
```bash
python agents/discovery/schema_inferrer.py workspace/api_catalog/api_analysis.json -o workspace/schemas
```

**Agent 3: API Generator**
```bash
python agents/generation/api_generator.py workspace/api_catalog/api_analysis.json workspace/schemas/schema.json -o output
```

**Agent 4: Test Generator**
```bash
python agents/validation/test_generator.py workspace/api_catalog/api_analysis.json -o output/tests
```

---

## What Gets Generated

After running the orchestrator, you'll find in the `output/` directory:

```
output/
├── main.py                  # FastAPI application entry point
├── models.py                # Beanie ODM models (9 collections)
├── database.py              # MongoDB connection setup
├── config.py                # Application configuration
├── schemas.py               # Pydantic request/response schemas
├── dependencies.py          # Dependency injection
├── utils.py                 # Helper functions
├── routes/                  # API route modules (8 files)
│   ├── tasks.py
│   ├── projects.py
│   ├── workspaces.py
│   ├── users.py
│   ├── sections.py
│   ├── tags.py
│   ├── stories.py
│   └── attachments.py
├── tests/                   # Test suite (9+ files)
│   ├── conftest.py
│   ├── test_tasks.py
│   ├── test_projects.py
│   └── ...
├── docker-compose.yml       # Docker setup
├── .env.example             # Environment template
├── requirements.txt         # Backend dependencies
└── README.md                # Backend documentation
```


---


**Access the API:**
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

---

## Running Tests

```bash
cd output
pytest
```

**With coverage report:**
```bash
pytest --cov=. --cov-report=html
```

**View coverage:** Open `htmlcov/index.html` in your browser.

---

## Project Structure

```
clooney-backend/
├── agents/                  # Agent implementations (keep these!)
│   ├── discovery/
│   │   ├── har_analyzer.py
│   │   └── schema_inferrer.py
│   ├── generation/
│   │   └── api_generator.py
│   └── validation/
│       └── test_generator.py
├── shared/
│   └── llm_client.py        # Claude API wrapper
├── orchestrator.py          # Runs all agents
├── output/                  # Generated code (recreated each run)
├── workspace/               # Intermediate files
├── requirements.txt
├── .env                     # Your API key (add this)
└── README.md
```

---

## Troubleshooting

### "ANTHROPIC_API_KEY not found"
**Problem:** `.env` file missing or API key not set.

**Solution:**
1. Ensure `.env` file exists in `clooney-backend/` directory
2. Open `.env` and verify `ANTHROPIC_API_KEY=sk-ant-...` is present
3. No quotes around the key

### "python: command not found"
**Problem:** Python not installed or not in PATH.

**Solution:**
- Windows: Try `python3` instead of `python`
- Install Python from https://www.python.org/downloads/
- During installation, check "Add Python to PATH"

### "No module named 'anthropic'"
**Problem:** Dependencies not installed.

**Solution:**
1. Ensure virtual environment is activated (you should see `(venv)` in terminal)
2. Run: `pip install -r requirements.txt`

### "API rate limit exceeded"
**Problem:** Too many requests to Claude API.

**Solution:**
- Wait 60 seconds and retry
- Use a cheaper model: Edit `.env` and set `AGENT_MODEL=claude-3-5-haiku-20241022`

### "Generation fails partway through"
**Problem:** Network issues or API errors.

**Solution:**
- Check internet connection
- Verify API key has credits at https://console.anthropic.com/
- Run individual agents to see where it fails


---

## Configuration Options

Edit `.env` to customize:

```bash
# Required
ANTHROPIC_API_KEY=sk-ant-...

# Optional - Model selection
AGENT_MODEL=claude-sonnet-4-5-20250929    # Default (best quality)
# AGENT_MODEL=claude-3-5-haiku-20241022   # Faster, cheaper

# Optional - Token limits
MAX_TOKENS=8000                            # Default
TEMPERATURE=0.3                            # Lower = more deterministic

# Optional - Logging
LOG_LEVEL=INFO                             # INFO, DEBUG, WARNING, ERROR
```

---

## How the Agents Work

### Agent 1: HAR Analyzer
**Input:** HAR file or Asana API documentation
**Output:** `workspace/api_catalog/comprehensive_api_catalog.json`

Extracts  API endpoints with:
- Request/response schemas
- Query parameters
- Business logic rules
- Validation requirements

### Agent 2: Schema Inferrer
**Input:** API catalog
**Output:** `workspace/schemas/schema.json` + `output/models.py`

Designs MongoDB collections:
- Indexes for performance
- Relationships between resources
- Embedded vs referenced data
- Pydantic/Beanie models

### Agent 3: API Generator
**Input:** API catalog + schemas
**Output:** Complete FastAPI application

Generates:
- Route handlers (8 modules)
- Core app files (main.py, database.py, config.py)
- Request/response schemas
- Error handling
- Dependency injection

### Agent 4: Test Generator
**Input:** API catalog
**Output:** Pytest test suite

Creates tests for:
- Happy paths
- Edge cases (empty, null, long strings, special chars)
- Boundary values
- Invalid inputs
- Business logic
- Integration workflows

---

## Important Notes

### Don't Edit Generated Code Manually

The `output/` directory is **completely regenerated** each time you run the orchestrator.

**To make changes:**
1. Modify the agents in `agents/` directory

### Using Different AI Models

Currently supports **Anthropic Claude API only**.

To use OpenAI, Google Gemini, or other models, you need to modify `shared/llm_client.py` to support multiple providers.


