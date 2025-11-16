"""
HAR Analyzer Agent - Extracts and catalogs API endpoints from HAR files
"""
import json
import os
import sys
from pathlib import Path
from typing import List, Dict, Any, Optional
from collections import defaultdict
from urllib.parse import urlparse, parse_qs
from loguru import logger
from rich.console import Console
from rich.table import Table
from rich.progress import track

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent.parent))
from shared.llm_client import ClaudeClient


class HARAnalyzer:
    """Analyzes HAR files to extract and catalog API endpoints"""

    def __init__(self, har_file_path: str, output_dir: str = None):
        self.har_file_path = har_file_path
        self.output_dir = output_dir or "workspace/api_catalog"
        self.console = Console()
        self.claude = ClaudeClient()

        # Ensure output directory exists
        Path(self.output_dir).mkdir(parents=True, exist_ok=True)

        logger.info(f"Initialized HAR Analyzer for: {har_file_path}")

    def load_har_file(self) -> Dict[str, Any]:
        """Load and parse HAR file"""
        logger.info(f"Loading HAR file: {self.har_file_path}")

        with open(self.har_file_path, 'r', encoding='utf-8') as f:
            har_data = json.load(f)

        entries_count = len(har_data.get('log', {}).get('entries', []))
        logger.success(f"Loaded HAR file with {entries_count} entries")

        return har_data

    def extract_api_calls(self, har_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract API calls from HAR entries, filtering out static assets"""
        entries = har_data.get('log', {}).get('entries', [])
        api_calls = []

        logger.info("Extracting API calls from HAR entries...")

        for entry in track(entries, description="Processing entries..."):
            request = entry.get('request', {})
            response = entry.get('response', {})
            url = request.get('url', '')

            # Parse URL
            parsed_url = urlparse(url)

            # Filter criteria: only include likely API calls
            if self._is_api_endpoint(parsed_url, request, response):
                api_call = {
                    'url': url,
                    'method': request.get('method', 'GET'),
                    'path': parsed_url.path,
                    'query_params': parse_qs(parsed_url.query),
                    'request_headers': {h['name']: h['value'] for h in request.get('headers', [])},
                    'request_body': self._extract_request_body(request),
                    'response_status': response.get('status', 0),
                    'response_headers': {h['name']: h['value'] for h in response.get('headers', [])},
                    'response_body': self._extract_response_body(response),
                    'response_content_type': response.get('content', {}).get('mimeType', ''),
                }
                api_calls.append(api_call)

        logger.success(f"Extracted {len(api_calls)} API calls")
        return api_calls

    def _is_api_endpoint(self, parsed_url, request, response) -> bool:
        """Determine if a URL is an API endpoint vs static asset"""
        url = parsed_url.geturl()
        path = parsed_url.path.lower()

        # Exclude static assets
        static_extensions = ['.js', '.css', '.png', '.jpg', '.jpeg', '.gif', '.svg', '.woff', '.woff2', '.ttf', '.ico']
        if any(path.endswith(ext) for ext in static_extensions):
            return False

        # Exclude CDN and static asset domains
        excluded_domains = ['cloudfront.net', 'googleapis.com', 'gstatic.com']
        if any(domain in url for domain in excluded_domains):
            return False

        # Include if it's from app.asana.com and has API-like characteristics
        if 'app.asana.com' in url:
            # Common API patterns
            api_indicators = [
                '/api/',
                '/app/asana/-/',  # Asana's internal API pattern
                'application/json' in str(response.get('content', {}).get('mimeType', '')),
                request.get('method') in ['POST', 'PUT', 'DELETE', 'PATCH'],
            ]

            return any(api_indicators)

        return False

    def _extract_request_body(self, request: Dict) -> Optional[Any]:
        """Extract and parse request body"""
        post_data = request.get('postData', {})
        text = post_data.get('text', '')

        if not text:
            return None

        mime_type = post_data.get('mimeType', '')

        # Try to parse JSON
        if 'json' in mime_type:
            try:
                return json.loads(text)
            except:
                return text

        # Return as-is for form data
        return text

    def _extract_response_body(self, response: Dict) -> Optional[Any]:
        """Extract and parse response body"""
        content = response.get('content', {})
        text = content.get('text', '')

        if not text:
            return None

        mime_type = content.get('mimeType', '')

        # Try to parse JSON
        if 'json' in mime_type:
            try:
                return json.loads(text)
            except:
                return text

        return text

    def categorize_endpoints(self, api_calls: List[Dict]) -> Dict[str, List[Dict]]:
        """Group API calls by resource type"""
        categorized = defaultdict(list)

        for call in api_calls:
            # Extract resource from path
            path = call['path']
            resource = self._extract_resource_name(path)
            categorized[resource].append(call)

        logger.info(f"Categorized into {len(categorized)} resource types")
        return dict(categorized)

    def _extract_resource_name(self, path: str) -> str:
        """Extract resource name from API path"""
        # Remove query parameters
        path = path.split('?')[0]

        # Common patterns for Asana
        if '/tasks' in path:
            return 'tasks'
        elif '/projects' in path:
            return 'projects'
        elif '/workspaces' in path:
            return 'workspaces'
        elif '/users' in path:
            return 'users'
        elif '/teams' in path:
            return 'teams'
        elif '/sections' in path:
            return 'sections'
        elif '/tags' in path:
            return 'tags'
        elif '/portfolios' in path:
            return 'portfolios'
        elif '/stories' in path or '/comments' in path:
            return 'stories_comments'
        elif '/attachments' in path:
            return 'attachments'
        elif '/custom_fields' in path:
            return 'custom_fields'
        else:
            # Extract from path segments
            segments = [s for s in path.split('/') if s and not s.isdigit()]
            if segments:
                return segments[-1]
            return 'other'

    def deduplicate_endpoints(self, api_calls: List[Dict]) -> List[Dict]:
        """Remove duplicate endpoints (same method + path pattern)"""
        seen = set()
        unique_calls = []

        for call in api_calls:
            # Create signature: method + path pattern (replace IDs with placeholder)
            path_pattern = self._generalize_path(call['path'])
            signature = f"{call['method']}:{path_pattern}"

            if signature not in seen:
                seen.add(signature)
                call['path_pattern'] = path_pattern
                unique_calls.append(call)

        logger.info(f"Deduplicated to {len(unique_calls)} unique endpoints")
        return unique_calls

    def _generalize_path(self, path: str) -> str:
        """Replace IDs in path with placeholders"""
        import re
        # Replace numeric IDs
        path = re.sub(r'/\d+', '/{id}', path)
        # Replace long alphanumeric strings (likely IDs)
        path = re.sub(r'/[a-f0-9]{20,}', '/{id}', path)
        return path

    def analyze_with_claude(self, categorized_endpoints: Dict[str, List[Dict]]) -> Dict[str, Any]:
        """Use Claude to analyze and enhance endpoint documentation"""
        logger.info("Using Claude to analyze API endpoints...")

        analysis = {}

        for resource, endpoints in track(categorized_endpoints.items(), description="Analyzing resources..."):
            # Prepare summary for Claude
            summary = self._prepare_endpoint_summary(resource, endpoints)

            prompt = f"""
Analyze these API endpoints for the resource: {resource}

Endpoints captured:
{json.dumps(summary, indent=2)}

Provide analysis in JSON format with the following structure:
{{
  "resource_name": "{resource}",
  "description": "Brief description of this resource",
  "endpoints": [
    {{
      "method": "GET/POST/etc",
      "path_pattern": "/path/{{id}}",
      "description": "What this endpoint does",
      "request_schema": {{"field": "type"}},
      "response_schema": {{"field": "type"}},
      "query_parameters": ["param1", "param2"],
      "business_logic_notes": "Any special behaviors or validations observed"
    }}
  ],
  "relationships": ["Related resources this connects to"],
  "data_model_hints": {{"field": "inferred type and constraints"}}
}}

Focus on identifying:
1. CRUD operations (Create, Read, Update, Delete)
2. Request/response schemas
3. Query parameters and their purposes
4. Relationships between resources
5. Data validation patterns
6. Business logic nuances
"""

            try:
                response = self.claude.generate_structured(
                    prompt=prompt,
                    output_format="json",
                    max_tokens=4000
                )

                # Parse Claude's response
                analysis[resource] = json.loads(response)

            except Exception as e:
                logger.error(f"Error analyzing {resource}: {str(e)}")
                analysis[resource] = {
                    "resource_name": resource,
                    "error": str(e),
                    "endpoints": summary
                }

        logger.success(f"Completed analysis for {len(analysis)} resources")
        return analysis

    def _prepare_endpoint_summary(self, resource: str, endpoints: List[Dict]) -> List[Dict]:
        """Prepare condensed endpoint summary for Claude"""
        summary = []

        for ep in endpoints[:10]:  # Limit to first 10 to avoid token limits
            summary.append({
                "method": ep['method'],
                "path": ep.get('path_pattern', ep['path']),
                "status": ep['response_status'],
                "request_sample": self._truncate_data(ep.get('request_body')),
                "response_sample": self._truncate_data(ep.get('response_body'))
            })

        return summary

    def _truncate_data(self, data: Any, max_length: int = 500) -> Any:
        """Truncate data for token efficiency"""
        if data is None:
            return None

        data_str = json.dumps(data) if not isinstance(data, str) else data

        if len(data_str) > max_length:
            return data_str[:max_length] + "... [truncated]"

        return data

    def save_catalog(self, analysis: Dict, api_calls: List[Dict]):
        """Save API catalog to files"""
        logger.info("Saving API catalog...")

        # Save full analysis
        analysis_file = Path(self.output_dir) / "api_analysis.json"
        with open(analysis_file, 'w') as f:
            json.dump(analysis, f, indent=2)
        logger.success(f"Saved analysis to: {analysis_file}")

        # Save raw API calls
        raw_file = Path(self.output_dir) / "raw_api_calls.json"
        with open(raw_file, 'w') as f:
            json.dump(api_calls, f, indent=2)
        logger.success(f"Saved raw calls to: {raw_file}")

        # Create human-readable summary
        self._create_summary_report(analysis)

    def _create_summary_report(self, analysis: Dict):
        """Create a human-readable summary report"""
        report_file = Path(self.output_dir) / "API_CATALOG.md"

        with open(report_file, 'w') as f:
            f.write("# Asana API Catalog\n\n")
            f.write(f"Total Resources: {len(analysis)}\n\n")

            for resource, data in analysis.items():
                f.write(f"## {resource.upper()}\n\n")

                if 'description' in data:
                    f.write(f"{data['description']}\n\n")

                if 'endpoints' in data:
                    f.write("### Endpoints\n\n")
                    for ep in data['endpoints']:
                        f.write(f"#### {ep.get('method', 'N/A')} {ep.get('path_pattern', 'N/A')}\n")
                        if 'description' in ep:
                            f.write(f"{ep['description']}\n\n")
                        if 'business_logic_notes' in ep:
                            f.write(f"**Notes:** {ep['business_logic_notes']}\n\n")

                f.write("\n---\n\n")

        logger.success(f"Saved summary report to: {report_file}")

    def display_summary(self, categorized: Dict):
        """Display summary in console"""
        table = Table(title="API Endpoints Summary")
        table.add_column("Resource", style="cyan")
        table.add_column("Endpoints", style="magenta")
        table.add_column("Methods", style="green")

        for resource, endpoints in categorized.items():
            methods = set(ep['method'] for ep in endpoints)
            table.add_row(
                resource,
                str(len(endpoints)),
                ", ".join(sorted(methods))
            )

        self.console.print(table)

    def run(self):
        """Main execution flow"""
        logger.info("Starting HAR analysis...")

        # Load HAR file
        har_data = self.load_har_file()

        # Extract API calls
        api_calls = self.extract_api_calls(har_data)

        if not api_calls:
            logger.warning("No API calls found in HAR file!")
            return

        # Deduplicate
        unique_calls = self.deduplicate_endpoints(api_calls)

        # Categorize
        categorized = self.categorize_endpoints(unique_calls)

        # Display summary
        self.display_summary(categorized)

        # Analyze with Claude
        analysis = self.analyze_with_claude(categorized)

        # Save results
        self.save_catalog(analysis, unique_calls)

        logger.success("HAR analysis complete!")
        logger.info(f"Results saved to: {self.output_dir}")


def main():
    """CLI entry point"""
    import argparse

    parser = argparse.ArgumentParser(description="Analyze HAR files to extract API endpoints")
    parser.add_argument("har_file", help="Path to HAR file")
    parser.add_argument("-o", "--output", default="workspace/api_catalog", help="Output directory")

    args = parser.parse_args()

    analyzer = HARAnalyzer(args.har_file, args.output)
    analyzer.run()


if __name__ == "__main__":
    main()
