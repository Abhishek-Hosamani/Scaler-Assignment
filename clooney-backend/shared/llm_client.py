"""
Claude API client wrapper with retry logic and error handling
"""
import os
import time
from typing import Optional, Dict, Any, List
from anthropic import Anthropic
from dotenv import load_dotenv
from loguru import logger

load_dotenv()


class ClaudeClient:
    """Wrapper for Claude API with retry logic and structured prompts"""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        max_tokens: int = 8000,
        temperature: float = 0.3
    ):
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise ValueError("ANTHROPIC_API_KEY not found in environment variables")

        self.client = Anthropic(api_key=self.api_key)
        self.model = model or os.getenv("AGENT_MODEL", "claude-sonnet-4-5-20250929")
        self.max_tokens = max_tokens
        self.temperature = temperature

        logger.info(f"Initialized Claude client with model: {self.model}")

    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        max_retries: int = 3
    ) -> str:
        """
        Generate a response from Claude with retry logic

        Args:
            prompt: User prompt
            system_prompt: System prompt (optional)
            max_tokens: Override default max_tokens
            temperature: Override default temperature
            max_retries: Number of retry attempts

        Returns:
            Generated text response
        """
        tokens = max_tokens or self.max_tokens
        temp = temperature or self.temperature

        for attempt in range(max_retries):
            try:
                logger.debug(f"Attempt {attempt + 1}/{max_retries}")

                messages = [{"role": "user", "content": prompt}]

                kwargs = {
                    "model": self.model,
                    "max_tokens": tokens,
                    "temperature": temp,
                    "messages": messages
                }

                if system_prompt:
                    kwargs["system"] = system_prompt

                response = self.client.messages.create(**kwargs)

                # Extract text from response
                result = response.content[0].text

                logger.success(f"Generated {len(result)} characters")
                return result

            except Exception as e:
                logger.error(f"Error on attempt {attempt + 1}: {str(e)}")

                if attempt < max_retries - 1:
                    wait_time = 2 ** attempt  # Exponential backoff
                    logger.info(f"Retrying in {wait_time} seconds...")
                    time.sleep(wait_time)
                else:
                    logger.error("Max retries reached, giving up")
                    raise

        raise RuntimeError("Failed to generate response after retries")

    def generate_structured(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        output_format: str = "json",
        **kwargs
    ) -> str:
        """
        Generate structured output (JSON, YAML, etc.)

        Args:
            prompt: User prompt
            system_prompt: System prompt
            output_format: Expected format (json, yaml, python, etc.)
            **kwargs: Additional arguments passed to generate()

        Returns:
            Structured output as string
        """
        if output_format == "json":
            enhanced_prompt = f"{prompt}\n\nProvide your response as valid JSON only, with no additional text or markdown formatting."
        elif output_format == "yaml":
            enhanced_prompt = f"{prompt}\n\nProvide your response as valid YAML only, with no additional text or markdown formatting."
        elif output_format == "python":
            enhanced_prompt = f"{prompt}\n\nProvide your response as valid Python code only, with no additional text or markdown formatting."
        else:
            enhanced_prompt = prompt

        return self.generate(enhanced_prompt, system_prompt, **kwargs)


# Convenience function for quick usage
def ask_claude(prompt: str, system_prompt: Optional[str] = None, **kwargs) -> str:
    """Quick helper to ask Claude a question"""
    client = ClaudeClient()
    return client.generate(prompt, system_prompt, **kwargs)
