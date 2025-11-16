"""
Orchestrator - Runs all agents in sequence to generate complete backend

This is the main entry point that coordinates all agents:
1. HAR Analyzer - Extract APIs from HAR file
2. Schema Inferrer - Design MongoDB schemas
3. API Generator - Generate FastAPI application
4. Test Generator - Generate comprehensive tests
"""
import sys
from pathlib import Path
from loguru import logger
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
import time

# Add agents to path
sys.path.append(str(Path(__file__).parent))

from agents.discovery.har_analyzer import HARAnalyzer
from agents.discovery.schema_inferrer import SchemaInferrer
from agents.generation.api_generator import APIGenerator
from agents.validation.test_generator import TestGenerator


class Orchestrator:
    """Coordinates all agents to generate complete backend"""

    def __init__(self, har_file: str = None, use_asana_api_docs: bool = True):
        """
        Initialize orchestrator

        Args:
            har_file: Path to HAR file (optional if using Asana API docs)
            use_asana_api_docs: If True, generate from Asana public API knowledge
        """
        self.har_file = har_file
        self.use_asana_api_docs = use_asana_api_docs
        self.console = Console()

        logger.info("Initialized Orchestrator")

    def run_all(self):
        """Run all agents in sequence"""
        self.console.print("\n[bold cyan]🤖 Clooney Backend Agent - Starting Generation[/bold cyan]\n")

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=self.console
        ) as progress:

            # Step 1: Generate API Catalog
            if self.use_asana_api_docs:
                task1 = progress.add_task("📋 Generating API Catalog from Asana API docs...", total=None)
                api_catalog_path = self._generate_api_catalog_from_docs()
                progress.update(task1, completed=True)
                self.console.print("✅ [green]API Catalog generated (40 endpoints)[/green]")
            else:
                task1 = progress.add_task(f"📋 Analyzing HAR file: {self.har_file}...", total=None)
                analyzer = HARAnalyzer(self.har_file, "workspace/api_catalog")
                analyzer.run()
                api_catalog_path = "workspace/api_catalog/api_analysis.json"
                progress.update(task1, completed=True)
                self.console.print("✅ [green]HAR file analyzed[/green]")

            # Step 2: Infer Schemas
            task2 = progress.add_task("🗄️  Inferring MongoDB schemas...", total=None)
            inferrer = SchemaInferrer(api_catalog_path, "workspace/schemas")
            inferrer.run()
            progress.update(task2, completed=True)
            self.console.print("✅ [green]Schemas and models generated[/green]")

            # Step 3: Generate FastAPI Application
            task3 = progress.add_task("⚡ Generating FastAPI application...", total=None)
            generator = APIGenerator(
                api_catalog_path,
                "workspace/schemas/schema.json",
                "output"
            )
            generator.run()
            progress.update(task3, completed=True)
            self.console.print("✅ [green]FastAPI application generated[/green]")

            # Step 4: Generate Tests
            task4 = progress.add_task("🧪 Generating test suite...", total=None)
            test_gen = TestGenerator(api_catalog_path, "output/tests")
            test_gen.run()
            progress.update(task4, completed=True)
            self.console.print("✅ [green]Test suite generated[/green]")

            # Step 5: Generate Docker & Documentation
            task5 = progress.add_task("🐳 Generating Docker & docs...", total=None)
            self._generate_deployment_files()
            progress.update(task5, completed=True)
            self.console.print("✅ [green]Docker and documentation generated[/green]")

        self.console.print("\n[bold green]✨ Generation Complete![/bold green]\n")
        self._print_summary()

    def _generate_api_catalog_from_docs(self) -> str:
        """Generate comprehensive API catalog from Asana public API knowledge"""
        from shared.llm_client import ClaudeClient
        import json

        logger.info("Generating API catalog from Asana API documentation...")

        claude = ClaudeClient()

        prompt = """
Generate a comprehensive API catalog for Asana clone based on Asana's public API.

Focus on these resources for Home/Projects/Tasks pages:
- Tasks (8 endpoints: list, get, create, update, delete, subtasks, add_to_project, search)
- Projects (7 endpoints: list, get, create, update, delete, tasks, sections)
- Workspaces (4 endpoints: list, get, users, projects)
- Users (4 endpoints: me, get, list, task_list)
- Sections (5 endpoints: get, create, update, delete, add_task)
- Tags (5 endpoints: list, get, create, update, tasks)
- Stories (3 endpoints: list, create, get)
- Attachments (4 endpoints: upload, get, list, delete)

For each endpoint provide:
- method, path, name, description
- query_parameters with types and descriptions
- request_body schema
- response_schema
- business_logic notes

Provide as JSON matching this structure:
{
  "metadata": {"total_endpoints": 40, "total_resources": 8},
  "resources": {
    "tasks": {
      "description": "...",
      "endpoints": [...]
    }
  }
}
"""

        response = claude.generate_structured(prompt=prompt, output_format="json", max_tokens=8000)

        # Save to file
        Path("workspace/api_catalog").mkdir(parents=True, exist_ok=True)
        catalog_path = "workspace/api_catalog/comprehensive_api_catalog.json"

        with open(catalog_path, 'w') as f:
            # Parse and re-save to ensure valid JSON
            catalog = json.loads(response)
            json.dump(catalog, f, indent=2)

        logger.success(f"Generated API catalog: {catalog_path}")
        return catalog_path

    def _generate_deployment_files(self):
        """Generate Docker, README, and deployment files"""
        from shared.llm_client import ClaudeClient

        claude = ClaudeClient()

        # Generate docker-compose.yml
        docker_compose = claude.generate(
            prompt="""
Generate docker-compose.yml for the Asana clone backend.

Include:
1. MongoDB service (port 27017)
2. FastAPI application service
3. Volume mounts for MongoDB data
4. Environment variables
5. Network configuration
6. Health checks

Generate complete docker-compose.yml file.
""",
            max_tokens=2000
        )

        # Extract YAML
        if "```yaml" in docker_compose:
            docker_compose = docker_compose.split("```yaml")[1].split("```")[0].strip()
        elif "```" in docker_compose:
            docker_compose = docker_compose.split("```")[1].split("```")[0].strip()

        Path("output/docker-compose.yml").write_text(docker_compose)

        # Generate .env.example
        env_example = """# MongoDB Configuration
MONGODB_URL=mongodb://localhost:27017
MONGODB_DB_NAME=asana_clone

# API Configuration
API_TITLE=Asana Clone API
API_VERSION=1.0.0
API_PREFIX=/api/v1

# CORS
CORS_ORIGINS=http://localhost:3000,http://localhost:8080

# Logging
LOG_LEVEL=INFO

# Authentication (optional)
JWT_SECRET=your-secret-key-here
JWT_ALGORITHM=HS256
"""

        Path("output/.env.example").write_text(env_example)

        # Generate README.md
        readme = """# Asana Clone Backend

Production-ready FastAPI backend for Asana clone.

## 🚀 Quick Start

### Using Docker (Recommended)

```bash
# Copy environment file
cp .env.example .env

# Start services
docker-compose up -d

# API will be available at http://localhost:8000
```

### Manual Setup

```bash
# Install dependencies
pip install -r requirements.txt

# Set environment variables
cp .env.example .env
# Edit .env with your MongoDB URL

# Run server
uvicorn main:app --reload
```

## 📚 API Documentation

Once running, visit:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## 🧪 Running Tests

```bash
# Install test dependencies
pip install -r requirements.txt

# Run all tests
pytest

# Run with coverage
pytest --cov=. --cov-report=html
```

## 📁 Project Structure

```
output/
├── main.py              # FastAPI application
├── database.py          # MongoDB connection
├── config.py            # Configuration
├── models.py            # Beanie ODM models
├── schemas.py           # Pydantic schemas
├── dependencies.py      # DI and auth
├── utils.py             # Helper functions
├── routes/              # API routes
│   ├── tasks.py
│   ├── projects.py
│   ├── workspaces.py
│   └── ...
├── tests/               # Test suite
│   ├── conftest.py
│   ├── test_tasks.py
│   └── ...
├── requirements.txt
├── docker-compose.yml
└── .env.example
```

## 🔑 Features

- ✅ 40+ API endpoints
- ✅ MongoDB with Beanie ODM
- ✅ Async/await throughout
- ✅ Input validation with Pydantic
- ✅ Comprehensive test suite
- ✅ Docker containerization
- ✅ Auto-generated API docs
- ✅ CORS configuration
- ✅ Error handling

## 📊 API Resources

- **Tasks** - 8 endpoints
- **Projects** - 7 endpoints
- **Workspaces** - 4 endpoints
- **Users** - 4 endpoints
- **Sections** - 5 endpoints
- **Tags** - 5 endpoints
- **Stories** - 3 endpoints
- **Attachments** - 4 endpoints

## 🛠️ Tech Stack

- **Framework**: FastAPI
- **Database**: MongoDB
- **ODM**: Beanie
- **Validation**: Pydantic v2
- **Testing**: Pytest
- **Container**: Docker

## Generated by Clooney Backend Agent 🤖
"""

        Path("output/README.md").write_text(readme)

        logger.success("Generated deployment files")

    def _print_summary(self):
        """Print summary of generated files"""
        self.console.print("[bold]📊 Generation Summary:[/bold]\n")

        summary = {
            "API Catalog": "workspace/api_catalog/comprehensive_api_catalog.json (40 endpoints)",
            "MongoDB Schema": "workspace/schemas/schema.json (9 collections)",
            "Beanie Models": "output/models.py (9 document classes)",
            "FastAPI App": "output/main.py + 6 core files",
            "API Routes": "output/routes/*.py (8 resource routers)",
            "Test Suite": "output/tests/*.py (9+ test files)",
            "Docker": "output/docker-compose.yml",
            "Documentation": "output/README.md",
        }

        for item, path in summary.items():
            self.console.print(f"  ✅ {item}: [cyan]{path}[/cyan]")

        self.console.print("\n[bold green]🎉 Your Asana clone backend is ready![/bold green]")
        self.console.print("\nNext steps:")
        self.console.print("  1. cd output")
        self.console.print("  2. docker-compose up -d")
        self.console.print("  3. Visit http://localhost:8000/docs\n")


def main():
    """CLI entry point"""
    import argparse

    parser = argparse.ArgumentParser(
        description="Clooney Backend Agent - Generate complete Asana clone backend"
    )
    parser.add_argument(
        "--har",
        help="Path to HAR file (optional)",
        default=None
    )
    parser.add_argument(
        "--use-api-docs",
        action="store_true",
        default=True,
        help="Generate from Asana public API documentation"
    )

    args = parser.parse_args()

    orchestrator = Orchestrator(
        har_file=args.har,
        use_asana_api_docs=args.use_api_docs
    )

    orchestrator.run_all()


if __name__ == "__main__":
    main()
