"""
API Generator Agent - Generates complete FastAPI application

This agent reads the API catalog and MongoDB schemas to generate a complete
FastAPI application with routes, models, and configuration.
"""
import json
import os
import sys
from pathlib import Path
from typing import Dict, Any, List
from loguru import logger
from rich.console import Console

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent.parent))
from shared.llm_client import ClaudeClient


class APIGenerator:
    """Generates FastAPI application from API catalog and schemas"""

    def __init__(
        self,
        api_catalog_path: str,
        schema_path: str,
        output_dir: str = "output"
    ):
        self.api_catalog_path = api_catalog_path
        self.schema_path = schema_path
        self.output_dir = output_dir
        self.console = Console()
        self.claude = ClaudeClient()

        # Ensure output directories exist
        Path(self.output_dir).mkdir(parents=True, exist_ok=True)
        Path(f"{self.output_dir}/routes").mkdir(parents=True, exist_ok=True)

        logger.info("Initialized API Generator")

    def load_inputs(self) -> tuple:
        """Load API catalog and schema"""
        logger.info("Loading inputs...")

        with open(self.api_catalog_path, 'r') as f:
            api_catalog = json.load(f)

        with open(self.schema_path, 'r') as f:
            schema = json.load(f)

        logger.success("Loaded API catalog and schema")
        return api_catalog, schema

    def generate_main_app(self, api_catalog: Dict, schema: Dict) -> str:
        """Generate main.py FastAPI application file"""
        logger.info("Generating main.py...")

        prompt = f"""
Generate a complete main.py file for FastAPI application.

API Catalog:
{json.dumps(api_catalog.get('metadata', {}), indent=2)}

Resources: {', '.join(api_catalog.get('resources', {}).keys())}

Requirements:
1. Import FastAPI and create app instance
2. Configure CORS middleware
3. Add error handlers for common HTTP errors
4. Register all routers for resources (tasks, projects, workspaces, users, sections, tags, stories, attachments)
5. Add startup event to initialize Beanie with MongoDB
6. Add health check endpoint
7. Include proper logging setup
8. Add API versioning (/api/v1 prefix)

Generate complete, production-ready code.
"""

        return self._generate_code(prompt, "main.py")

    def generate_database_config(self, schema: Dict) -> str:
        """Generate database.py for MongoDB connection"""
        logger.info("Generating database.py...")

        prompt = f"""
Generate database.py file for MongoDB connection with Beanie.

Database: {schema.get('database_name', 'asana_clone')}
Collections: {len(schema.get('collections', {}))}

Requirements:
1. Use Motor async MongoDB client
2. Initialize Beanie with all document models
3. Include connection URL from environment variables
4. Add connection pooling configuration
5. Include graceful shutdown
6. Add database initialization function
7. Export database instance

Generate complete code.
"""

        return self._generate_code(prompt, "database.py")

    def generate_config(self) -> str:
        """Generate config.py for application configuration"""
        logger.info("Generating config.py...")

        prompt = """
Generate config.py using Pydantic Settings.

Requirements:
1. Use pydantic_settings BaseSettings
2. Include MongoDB URL, database name
3. Add API settings (version, title, description)
4. Include CORS origins
5. Add logging level configuration
6. Support .env file loading
7. Include validation

Generate complete code.
"""

        return self._generate_code(prompt, "config.py")

    def generate_route_file(
        self,
        resource_name: str,
        resource_data: Dict,
        schema: Dict
    ) -> str:
        """Generate route file for a specific resource"""
        logger.info(f"Generating routes/{resource_name}.py...")

        endpoints = resource_data.get('endpoints', [])

        prompt = f"""
Generate FastAPI router file for {resource_name} resource.

Resource: {resource_name}
Description: {resource_data.get('description', '')}
Endpoints: {len(endpoints)}

Endpoints to implement:
{json.dumps(endpoints, indent=2)[:4000]}

Requirements:
1. Create APIRouter with prefix and tags
2. Implement all {len(endpoints)} endpoints
3. Use proper HTTP methods (GET, POST, PUT, DELETE)
4. Add path parameters with type hints
5. Add query parameters for filtering, pagination
6. Use Pydantic models for request/response validation
7. Include error handling (404, 400, 422,,500)
8. Add docstrings for each endpoint
9. Import models from models.py
10. Use async/await for all operations
11. Add pagination support where applicable
12. Include business logic from API catalog

Generate complete routes/{resource_name}.py file.
"""

        return self._generate_code(prompt, f"routes/{resource_name}.py")

    def generate_schemas_file(self, api_catalog: Dict) -> str:
        """Generate Pydantic schemas for requests/responses"""
        logger.info("Generating schemas.py...")

        prompt = f"""
Generate schemas.py with Pydantic models for API requests and responses.

API Resources: {', '.join(api_catalog.get('resources', {}).keys())}

For each resource, create:
1. CreateSchema (for POST requests)
2. UpdateSchema (for PUT/PATCH requests)
3. ResponseSchema (for responses)
4. ListResponseSchema (for paginated lists)

Requirements:
- Use Pydantic BaseModel
- Add Field() with validation
- Include Optional fields
- Add examples in schema_extra
- Separate request and response schemas

Generate complete schemas.py file.
"""

        return self._generate_code(prompt, "schemas.py")

    def generate_dependencies(self) -> str:
        """Generate dependencies.py for dependency injection"""
        logger.info("Generating dependencies.py...")

        prompt = """
Generate dependencies.py for FastAPI dependency injection.

Include:
1. get_current_user dependency (for authentication)
2. Pagination dependency (limit, offset)
3. Database dependency (if needed)
4. Common query parameter dependencies

Use FastAPI Depends() pattern.
"""

        return self._generate_code(prompt, "dependencies.py")

    def generate_utils(self) -> str:
        """Generate utils.py helper functions"""
        logger.info("Generating utils.py...")

        prompt = """
Generate utils.py with helper functions.

Include:
1. generate_gid() - Generate unique GIDs
2. parse_date() - Date parsing utilities
3. paginate() - Pagination helper
4. format_error() - Error response formatter
5. validate_gid() - GID validation

Generate complete utility functions.
"""

        return self._generate_code(prompt, "utils.py")

    def _generate_code(self, prompt: str, filename: str) -> str:
        """Helper to generate code with Claude"""
        try:
            response = self.claude.generate(
                prompt=prompt,
                max_tokens=4000
            )

            # Extract code from markdown
            if "```python" in response:
                code = response.split("```python")[1].split("```")[0].strip()
            elif "```" in response:
                code = response.split("```")[1].split("```")[0].strip()
            else:
                code = response.strip()

            logger.success(f"Generated {filename}: {len(code)} chars")
            return code

        except Exception as e:
            logger.error(f"Error generating {filename}: {str(e)}")
            raise

    def save_file(self, filepath: str, content: str):
        """Save generated file"""
        full_path = Path(self.output_dir) / filepath

        # Create parent directory if needed
        full_path.parent.mkdir(parents=True, exist_ok=True)

        with open(full_path, 'w') as f:
            f.write(content)

        logger.success(f"Saved: {full_path}")

    def generate_requirements(self):
        """Generate requirements.txt"""
        logger.info("Generating requirements.txt...")

        requirements = """# FastAPI and server
fastapi>=0.109.0
uvicorn[standard]>=0.27.0

# MongoDB and ODM
motor>=3.3.0
beanie>=1.24.0
pymongo>=4.6.0

# Pydantic
pydantic>=2.0.0
pydantic-settings>=2.0.0

# Utilities
python-dotenv>=1.0.0
python-multipart>=0.0.6  # For file uploads

# Development
pytest>=8.0.0
pytest-asyncio>=0.23.0
httpx>=0.27.0  # For testing

# Logging
loguru>=0.7.0
"""

        self.save_file("requirements.txt", requirements)

    def run(self):
        """Main execution flow"""
        logger.info("Starting API generation...")

        # Load inputs
        api_catalog, schema = self.load_inputs()

        # Generate core files
        main_code = self.generate_main_app(api_catalog, schema)
        self.save_file("main.py", main_code)

        database_code = self.generate_database_config(schema)
        self.save_file("database.py", database_code)

        config_code = self.generate_config()
        self.save_file("config.py", config_code)

        schemas_code = self.generate_schemas_file(api_catalog)
        self.save_file("schemas.py", schemas_code)

        dependencies_code = self.generate_dependencies()
        self.save_file("dependencies.py", dependencies_code)

        utils_code = self.generate_utils()
        self.save_file("utils.py", utils_code)

        # Generate route files for each resource
        resources = api_catalog.get('resources', {})
        for resource_name, resource_data in resources.items():
            route_code = self.generate_route_file(resource_name, resource_data, schema)
            self.save_file(f"routes/{resource_name}.py", route_code)

        # Generate routes __init__.py
        router_imports = '\n'.join([
            f"from .{name} import router as {name}_router"
            for name in resources.keys()
        ])
        router_list = ', '.join([f"{name}_router" for name in resources.keys()])
        routes_init = f"""\"\"\"Route modules\"\"\"\n{router_imports}\n\nrouters = [{router_list}]\n"""
        self.save_file("routes/__init__.py", routes_init)

        # Generate requirements
        self.generate_requirements()

        logger.success("API generation complete!")
        logger.info(f"Generated files in: {self.output_dir}/")


def main():
    """CLI entry point"""
    import argparse

    parser = argparse.ArgumentParser(description="Generate FastAPI application")
    parser.add_argument(
        "api_catalog",
        help="Path to API catalog JSON"
    )
    parser.add_argument(
        "schema",
        help="Path to schema JSON"
    )
    parser.add_argument(
        "-o", "--output",
        default="output",
        help="Output directory"
    )

    args = parser.parse_args()

    generator = APIGenerator(args.api_catalog, args.schema, args.output)
    generator.run()


if __name__ == "__main__":
    main()
