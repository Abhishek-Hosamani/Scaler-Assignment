"""Setup script for Clooney Backend Agent"""
from setuptools import setup, find_packages

setup(
    name="clooney-backend",
    version="0.1.0",
    description="Agentic system for cloning web application backends",
    packages=find_packages(),
    python_requires=">=3.9",
    install_requires=[
        "anthropic>=0.40.0",
        "python-dotenv>=1.0.0",
        "requests>=2.31.0",
        "httpx>=0.27.0",
        "pydantic>=2.0.0",
        "pydantic-settings>=2.0.0",
        "fastapi>=0.109.0",
        "uvicorn[standard]>=0.27.0",
        "motor>=3.3.0",
        "beanie>=1.24.0",
        "pymongo>=4.6.0",
        "pytest>=8.0.0",
        "pytest-asyncio>=0.23.0",
        "pytest-cov>=4.1.0",
        "pyyaml>=6.0.1",
        "rich>=13.7.0",
        "loguru>=0.7.0",
    ],
)
