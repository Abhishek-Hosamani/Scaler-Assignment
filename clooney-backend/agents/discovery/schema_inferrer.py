"""
Schema Inference Agent - Analyzes API catalog and generates MongoDB schemas

This agent reads the API catalog and infers optimal MongoDB schemas and Beanie models.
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


class SchemaInferrer:
    """Infers MongoDB schemas from API catalog"""

    def __init__(self, api_catalog_path: str, output_dir: str = None):
        self.api_catalog_path = api_catalog_path
        self.output_dir = output_dir or "workspace/schemas"
        self.models_output = "output"
        self.console = Console()
        self.claude = ClaudeClient()

        # Ensure output directories exist
        Path(self.output_dir).mkdir(parents=True, exist_ok=True)
        Path(self.models_output).mkdir(parents=True, exist_ok=True)

        logger.info(f"Initialized Schema Inferrer")

    def load_api_catalog(self) -> Dict[str, Any]:
        """Load the API catalog"""
        logger.info(f"Loading API catalog from: {self.api_catalog_path}")

        with open(self.api_catalog_path, 'r') as f:
            catalog = json.load(f)

        logger.success(f"Loaded catalog with {len(catalog.get('resources', {}))} resources")
        return catalog

    def infer_schemas(self, api_catalog: Dict[str, Any]) -> Dict[str, Any]:
        """Use Claude to infer MongoDB schemas from API catalog"""
        logger.info("Analyzing API catalog to infer schemas...")

        resources = api_catalog.get('resources', {})

        prompt = f"""
Analyze this Asana API catalog and design optimal MongoDB schemas for all resources.

API Catalog Summary:
- Total Resources: {len(resources)}
- Resources: {', '.join(resources.keys())}

Full API Catalog:
{json.dumps(api_catalog, indent=2)[:8000]}  # Truncated for token efficiency

Design MongoDB schemas with:
1. Collection name and description
2. All fields with types and constraints
3. Indexes for common queries
4. Relationships between collections
5. Embedded vs referenced data decisions
6. Design notes and rationale

Provide response as JSON with this structure:
{{
  "database_name": "asana_clone",
  "collections": {{
    "collection_name": {{
      "description": "...",
      "indexes": [...],
      "schema": {{...}},
      "relationships": {{...}}
    }}
  }},
  "design_notes": {{...}}
}}

Focus on:
- Performance (proper indexing)
- Scalability (efficient queries)
- Data integrity (relationships)
- Flexibility (custom fields support)
"""

        try:
            response = self.claude.generate_structured(
                prompt=prompt,
                output_format="json",
                max_tokens=8000
            )

            schema_design = json.loads(response)
            logger.success(f"Generated schemas for {len(schema_design.get('collections', {}))} collections")
            return schema_design

        except Exception as e:
            logger.error(f"Error inferring schemas: {str(e)}")
            raise

    def generate_beanie_models(self, schema_design: Dict[str, Any]) -> str:
        """Generate Beanie/Pydantic model code"""
        logger.info("Generating Beanie models...")

        prompt = f"""
Generate complete Beanie ODM models for these MongoDB schemas.

Schema Design:
{json.dumps(schema_design, indent=2)}

Requirements:
1. Use Beanie Document class for each collection
2. Use Pydantic BaseModel for embedded documents
3. Add proper type hints and validation
4. Include indexes using Indexed[] syntax
5. Add enums for constrained values
6. Include timestamps (created_at, updated_at)
7. Add docstrings
8. Include a helper function to generate GIDs
9. Export DOCUMENT_MODELS list for Beanie initialization

Generate complete Python code for models.py file.
Include all necessary imports.
Make it production-ready with proper validation.
"""

        try:
            response = self.claude.generate(
                prompt=prompt,
                max_tokens=8000
            )

            # Extract code from markdown if present
            if "```python" in response:
                code = response.split("```python")[1].split("```")[0].strip()
            elif "```" in response:
                code = response.split("```")[1].split("```")[0].strip()
            else:
                code = response.strip()

            logger.success(f"Generated {len(code)} characters of model code")
            return code

        except Exception as e:
            logger.error(f"Error generating models: {str(e)}")
            raise

    def save_schemas(self, schema_design: Dict[str, Any]):
        """Save schema design to JSON file"""
        output_file = Path(self.output_dir) / "schema.json"

        with open(output_file, 'w') as f:
            json.dump(schema_design, f, indent=2)

        logger.success(f"Saved schema design to: {output_file}")

    def save_models(self, model_code: str):
        """Save Beanie models to Python file"""
        output_file = Path(self.models_output) / "models.py"

        with open(output_file, 'w') as f:
            f.write(model_code)

        logger.success(f"Saved Beanie models to: {output_file}")

    def run(self):
        """Main execution flow"""
        logger.info("Starting schema inference...")

        # Load API catalog
        api_catalog = self.load_api_catalog()

        # Infer schemas
        schema_design = self.infer_schemas(api_catalog)

        # Generate Beanie models
        model_code = self.generate_beanie_models(schema_design)

        # Save results
        self.save_schemas(schema_design)
        self.save_models(model_code)

        logger.success("Schema inference complete!")
        logger.info(f"Schema JSON: {self.output_dir}/schema.json")
        logger.info(f"Models: {self.models_output}/models.py")


def main():
    """CLI entry point"""
    import argparse

    parser = argparse.ArgumentParser(description="Infer MongoDB schemas from API catalog")
    parser.add_argument(
        "api_catalog",
        help="Path to API catalog JSON file"
    )
    parser.add_argument(
        "-o", "--output",
        default="workspace/schemas",
        help="Output directory for schemas"
    )

    args = parser.parse_args()

    inferrer = SchemaInferrer(args.api_catalog, args.output)
    inferrer.run()


if __name__ == "__main__":
    main()
