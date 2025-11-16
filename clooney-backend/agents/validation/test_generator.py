"""
Test Generator Agent - Generates comprehensive pytest test suites

This agent reads the API catalog and generates exhaustive test cases for all endpoints.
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


class TestGenerator:
    """Generates comprehensive test suites for FastAPI application"""

    def __init__(
        self,
        api_catalog_path: str,
        output_dir: str = "output/tests"
    ):
        self.api_catalog_path = api_catalog_path
        self.output_dir = output_dir
        self.console = Console()
        self.claude = ClaudeClient()

        # Ensure output directory exists
        Path(self.output_dir).mkdir(parents=True, exist_ok=True)

        logger.info("Initialized Test Generator")

    def load_api_catalog(self) -> Dict[str, Any]:
        """Load the API catalog"""
        logger.info(f"Loading API catalog from: {self.api_catalog_path}")

        with open(self.api_catalog_path, 'r') as f:
            catalog = json.load(f)

        logger.success(f"Loaded catalog")
        return catalog

    def generate_conftest(self, api_catalog: Dict) -> str:
        """Generate pytest conftest.py with fixtures"""
        logger.info("Generating conftest.py...")

        prompt = f"""
Generate conftest.py file for pytest with all necessary fixtures.

API Catalog: {api_catalog.get('metadata', {}).get('total_endpoints', 0)} endpoints

Requirements:
1. Create async test client fixture using httpx.AsyncClient
2. Create MongoDB test database fixture
3. Create fixtures for test data (users, workspaces, projects, tasks)
4. Add setup/teardown for database
5. Include mock authentication fixtures
6. Add pytest-asyncio configuration
7. Include useful helper fixtures (create_test_user, create_test_task, etc.)

Generate complete conftest.py with all fixtures.
"""

        return self._generate_code(prompt, "conftest.py")

    def generate_resource_tests(
        self,
        resource_name: str,
        resource_data: Dict
    ) -> str:
        """Generate test file for a specific resource"""
        logger.info(f"Generating test_{resource_name}.py...")

        endpoints = resource_data.get('endpoints', [])

        prompt = f"""
Generate comprehensive pytest test file for {resource_name} resource.

Resource: {resource_name}
Description: {resource_data.get('description', '')}
Endpoints: {len(endpoints)}

Endpoints to test:
{json.dumps(endpoints, indent=2)[:6000]}

For EACH endpoint, generate tests for:
1. **Happy Path** - Valid input, successful response
2. **Edge Cases**:
   - Empty strings
   - Null values
   - Very long strings (10000+ chars)
   - Special characters
   - Unicode characters
   - SQL injection attempts
   - XSS attempts
3. **Boundary Values**:
   - Min/max for numeric fields
   - Date boundaries
4. **Invalid Inputs**:
   - Wrong data types
   - Missing required fields
   - Extra unexpected fields
   - Invalid IDs
5. **Business Logic**:
   - Permissions (if applicable)
   - State transitions
   - Relationships
6. **Error Responses**:
   - 400 Bad Request
   - 404 Not Found
   - 422 Unprocessable Entity

Test Structure:
- Use pytest-asyncio for async tests
- Use descriptive test names (test_<method>_<endpoint>_<scenario>)
- Include docstrings explaining what is tested
- Use fixtures from conftest
- Add assertions for status codes and response structure
- Test response schema validation

Generate complete test_{resource_name}.py file with 15-30 test cases.
"""

        return self._generate_code(prompt, f"test_{resource_name}.py")

    def generate_integration_tests(self, api_catalog: Dict) -> str:
        """Generate integration tests for workflows"""
        logger.info("Generating test_integration.py...")

        prompt = f"""
Generate integration tests for common workflows.

Test these complete user workflows:
1. **User Registration → Create Workspace → Create Project → Create Task**
2. **Create Task → Assign User → Add to Project → Add Comment → Mark Complete**
3. **Create Project → Add Sections → Add Tasks to Sections → Move Tasks**
4. **Create Task → Add Subtasks → Complete Subtasks → Complete Parent**
5. **Search Tasks** with various filters
6. **Bulk Operations** - Create multiple tasks, update multiple

Each test should:
- Test complete workflow end-to-end
- Verify data consistency
- Check relationships
- Test error recovery

Generate complete test_integration.py file.
"""

        return self._generate_code(prompt, "test_integration.py")

    def _generate_code(self, prompt: str, filename: str) -> str:
        """Helper to generate code with Claude"""
        try:
            response = self.claude.generate(
                prompt=prompt,
                max_tokens=8000  # More tokens for comprehensive tests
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

    def save_file(self, filename: str, content: str):
        """Save generated test file"""
        full_path = Path(self.output_dir) / filename

        with open(full_path, 'w') as f:
            f.write(content)

        logger.success(f"Saved: {full_path}")

    def run(self):
        """Main execution flow"""
        logger.info("Starting test generation...")

        # Load API catalog
        api_catalog = self.load_api_catalog()

        # Generate conftest
        conftest_code = self.generate_conftest(api_catalog)
        self.save_file("conftest.py", conftest_code)

        # Generate test files for each resource
        resources = api_catalog.get('resources', {})
        for resource_name, resource_data in resources.items():
            test_code = self.generate_resource_tests(resource_name, resource_data)
            self.save_file(f"test_{resource_name}.py", test_code)

        # Generate integration tests
        integration_code = self.generate_integration_tests(api_catalog)
        self.save_file("test_integration.py", integration_code)

        # Generate __init__.py
        self.save_file("__init__.py", '"""Test suite for Asana Clone API"""')

        logger.success("Test generation complete!")
        logger.info(f"Generated test files in: {self.output_dir}/")
        logger.info(f"Total test files: {len(resources) + 2}")  # +2 for conftest and integration


def main():
    """CLI entry point"""
    import argparse

    parser = argparse.ArgumentParser(description="Generate pytest test suite")
    parser.add_argument(
        "api_catalog",
        help="Path to API catalog JSON"
    )
    parser.add_argument(
        "-o", "--output",
        default="output/tests",
        help="Output directory for tests"
    )

    args = parser.parse_args()

    generator = TestGenerator(args.api_catalog, args.output)
    generator.run()


if __name__ == "__main__":
    main()
