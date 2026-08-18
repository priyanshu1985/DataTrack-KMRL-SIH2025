"""
Gemini AI Client with optimizations.
Based on: External API Call Optimization.md, Model Loading and Inference Optimization.md
"""

import asyncio
import json
import time
import os
from typing import Optional, Dict, Any, List
from functools import lru_cache
import google.generativeai as genai
from google.generativeai.types import GenerationConfig
import logging

from ..config.settings import get_settings, Settings

logger = logging.getLogger(__name__)


class RateLimiter:
    """Token bucket rate limiter for API calls."""

    def __init__(self, requests_per_minute: int, tokens_per_minute: int):
        self.rpm_limit = requests_per_minute
        self.tpm_limit = tokens_per_minute
        self.request_tokens = requests_per_minute
        self.token_bucket = tokens_per_minute
        self.last_refill = time.time()
        self._lock = asyncio.Lock()

    async def acquire(self, estimated_tokens: int = 1000) -> bool:
        """Acquire rate limit tokens."""
        async with self._lock:
            self._refill()

            if self.request_tokens >= 1 and self.token_bucket >= estimated_tokens:
                self.request_tokens -= 1
                self.token_bucket -= estimated_tokens
                return True
            return False

    def _refill(self):
        """Refill token buckets based on elapsed time."""
        now = time.time()
        elapsed = now - self.last_refill

        # Refill per second
        refill_rate = elapsed / 60.0
        self.request_tokens = min(self.rpm_limit, self.request_tokens + self.rpm_limit * refill_rate)
        self.token_bucket = min(self.tpm_limit, self.token_bucket + self.tpm_limit * refill_rate)
        self.last_refill = now

    async def wait_for_capacity(self, estimated_tokens: int = 1000, timeout: float = 30.0):
        """Wait until capacity is available."""
        start = time.time()
        while time.time() - start < timeout:
            if await self.acquire(estimated_tokens):
                return True
            await asyncio.sleep(0.1)
        raise TimeoutError("Rate limit wait timeout exceeded")


class GeminiClient:
    """
    Async Gemini AI client with connection pooling, retries, and rate limiting.

    Optimizations implemented:
    - Connection reuse via singleton pattern
    - Exponential backoff retries
    - Rate limiting (RPM/TPM)
    - Response caching hook
    - Structured JSON output
    """

    _instance: Optional['GeminiClient'] = None
    _lock = asyncio.Lock()

    def __new__(cls, settings: Optional[Settings] = None):
        """Singleton pattern for connection reuse."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self, settings: Optional[Settings] = None):
        if self._initialized:
            return

        self.settings = settings or get_settings()

        # Get API key with validation
        api_key = self.settings.GEMINI_API_KEY

        # Double-check API key is not empty
        if not api_key or api_key.strip() == "":
            # Try direct environment variable as fallback
            api_key = os.environ.get("GEMINI_API_KEY", "")
            if not api_key:
                raise ValueError(
                    "GEMINI_API_KEY is not configured! "
                    "Please set it in your .env file or environment variables."
                )

        # Log the API key being used (masked for security)
        masked_key = f"{api_key[:10]}...{api_key[-4:]}" if len(api_key) > 14 else "***"
        logger.info(f"Configuring Gemini with API key: {masked_key}")
        logger.info(f"Using model: {self.settings.GEMINI_MODEL}")

        # Configure Gemini with the validated API key
        genai.configure(api_key=api_key)

        # Initialize models - use gemini-2.5-flash or gemini-1.5-flash
        model_name = self.settings.GEMINI_MODEL
        logger.info(f"Initializing text model: {model_name}")

        self._text_model = genai.GenerativeModel(
            model_name,
            generation_config=GenerationConfig(
                temperature=0.1,  # Low temperature for consistent outputs
                top_p=0.95,
                top_k=40,
                max_output_tokens=4096,
            )
        )

        self._vision_model = genai.GenerativeModel(
            self.settings.GEMINI_VISION_MODEL,
            generation_config=GenerationConfig(
                temperature=0.1,
                max_output_tokens=4096,
            )
        )

        # Rate limiter
        self._rate_limiter = RateLimiter(
            self.settings.GEMINI_RPM_LIMIT,
            self.settings.GEMINI_TPM_LIMIT
        )

        # Metrics
        self._request_count = 0
        self._error_count = 0
        self._total_tokens = 0

        self._initialized = True
        logger.info(f"✅ GeminiClient initialized successfully with model: {model_name}")

    # RETRY LOGIC DISABLED: Prevents quota exhaustion on 429 errors
    # Let the application handle retries at a higher level with backoff
    async def generate_text(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        json_mode: bool = True,
        timeout: Optional[float] = None
    ) -> Dict[str, Any]:
        """
        Generate text response from Gemini with error handling.

        Args:
            prompt: Input prompt
            system_instruction: Optional system context
            temperature: Override default temperature
            max_tokens: Override max output tokens
            json_mode: If True, parse response as JSON
            timeout: Request timeout in seconds

        Returns:
            Parsed response dict or raw text
        """
        # Validate inputs to prevent TypeError
        if not prompt or not isinstance(prompt, str):
            raise ValueError("Prompt must be a non-empty string")

        if temperature is not None and not isinstance(temperature, (int, float)):
            raise ValueError("Temperature must be a number")

        if max_tokens is not None and not isinstance(max_tokens, int):
            raise ValueError("Max tokens must be an integer")

        # Set default timeout - increased as per performance.md
        timeout = timeout or 30.0

        # NO RATE LIMITING - raw dog debugging
        # NO RETRY LOOP - fail immediately on error
        start_time = time.time()

        try:
            # Build generation config if overrides provided
            config = None
            if temperature is not None or max_tokens is not None:
                # Ensure valid ranges to prevent API errors
                temp_value = max(0.0, min(2.0, temperature or 0.1))
                tokens_value = max(1, min(8192, max_tokens or 4096))

                config = GenerationConfig(
                    temperature=temp_value,
                    max_output_tokens=tokens_value,
                )

            # Generate response with timeout wrapper
            async def _generate_with_timeout():
                if system_instruction:
                    model = genai.GenerativeModel(
                        self.settings.GEMINI_MODEL,
                        system_instruction=system_instruction,
                        generation_config=config or self._text_model._generation_config
                    )
                    return await asyncio.to_thread(
                        model.generate_content, prompt
                    )
                else:
                    return await asyncio.to_thread(
                        self._text_model.generate_content,
                        prompt,
                        generation_config=config
                    )

            # Fixed timeout - no retry multiplier
            response = await asyncio.wait_for(_generate_with_timeout(), timeout=timeout)

            # Extract text - handle complex responses with parts
            response_text = ""
            try:
                # Try simple text accessor first
                response_text = response.text.strip()
            except ValueError as e:
                # Handle complex response with multiple parts
                logger.warning(f"Simple text accessor failed, using parts: {e}")
                if hasattr(response, 'candidates') and response.candidates:
                    for candidate in response.candidates:
                        if hasattr(candidate, 'content') and candidate.content:
                            if hasattr(candidate.content, 'parts'):
                                for part in candidate.content.parts:
                                    if hasattr(part, 'text') and part.text:
                                        response_text += part.text
                response_text = response_text.strip()
            except Exception as e:
                logger.error(f"Failed to extract text from response: {e}")
                # Try to get any text from parts as fallback
                if hasattr(response, 'parts'):
                    for part in response.parts:
                        if hasattr(part, 'text'):
                            response_text += part.text
                response_text = response_text.strip()

            # Update metrics
            duration = time.time() - start_time
            self._request_count += 1
            if hasattr(response, 'usage_metadata'):
                self._total_tokens += response.usage_metadata.total_token_count

            processing_time = duration * 1000

            # Parse JSON if requested
            if json_mode:
                parsed = self._parse_json_response(response_text)
                parsed['_metadata'] = {
                    'processing_time_ms': processing_time,
                    'model': self.settings.GEMINI_MODEL
                }
                return parsed

            return {
                'text': response_text,
                '_metadata': {
                    'processing_time_ms': processing_time,
                    'model': self.settings.GEMINI_MODEL
                }
            }

        except asyncio.TimeoutError:
            duration = time.time() - start_time
            logger.error(f"Gemini API timeout after {timeout}s")
            self._error_count += 1
            raise TimeoutError(f"Gemini API call timed out")

        except TypeError as e:
            self._error_count += 1
            logger.error(f"Gemini API parameter error: {str(e)}")
            raise ValueError(f"Invalid parameters for Gemini API: {str(e)}")

        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"Gemini API error: {str(e)}")
            self._error_count += 1
            raise

    async def generate_with_image(
        self,
        prompt: str,
        image_data: bytes,
        mime_type: str = "image/png"
    ) -> Dict[str, Any]:
        """
        Generate response from image input (for OCR).

        Args:
            prompt: Text prompt for image analysis
            image_data: Raw image bytes
            mime_type: Image MIME type

        Returns:
            Parsed response dict
        """
        # NO RATE LIMITING
        start_time = time.time()

        try:
            # Create image part
            image_part = {
                "mime_type": mime_type,
                "data": image_data
            }

            logger.info(f"Sending image to Gemini Vision (mime: {mime_type}, size: {len(image_data)} bytes)")

            response = await asyncio.to_thread(
                self._vision_model.generate_content,
                [prompt, image_part]
            )

            # Extract text from response - handle complex responses with parts
            response_text = ""
            try:
                # Try simple text accessor first
                response_text = response.text.strip()
            except ValueError as e:
                # Handle complex response with multiple parts
                logger.warning(f"Simple text accessor failed, using parts: {e}")
                if hasattr(response, 'candidates') and response.candidates:
                    for candidate in response.candidates:
                        if hasattr(candidate, 'content') and candidate.content:
                            if hasattr(candidate.content, 'parts'):
                                for part in candidate.content.parts:
                                    if hasattr(part, 'text') and part.text:
                                        response_text += part.text
                response_text = response_text.strip()
            except Exception as e:
                logger.error(f"Failed to extract text from response: {e}")
                # Try to get any text from parts
                if hasattr(response, 'parts'):
                    for part in response.parts:
                        if hasattr(part, 'text'):
                            response_text += part.text
                response_text = response_text.strip()

            processing_time = (time.time() - start_time) * 1000
            self._request_count += 1

            logger.info(f"Gemini Vision extracted {len(response_text)} chars in {processing_time:.0f}ms")

            return {
                'text': response_text,
                '_metadata': {
                    'processing_time_ms': processing_time,
                    'model': self.settings.GEMINI_VISION_MODEL
                }
            }

        except Exception as e:
            self._error_count += 1
            logger.error(f"Gemini Vision API error: {str(e)}")
            raise

    async def generate_embedding(
        self,
        text: str,
        task_type: str = "retrieval_document"
    ) -> List[float]:
        """
        Generate embedding for text.

        Args:
            text: Input text
            task_type: Embedding task type

        Returns:
            Embedding vector
        """
        await self._rate_limiter.wait_for_capacity(len(text) // 4)

        try:
            result = await asyncio.to_thread(
                genai.embed_content,
                model=f"models/{self.settings.GEMINI_EMBEDDING_MODEL}",
                content=text,
                task_type=task_type
            )

            self._request_count += 1
            return result['embedding']

        except Exception as e:
            self._error_count += 1
            logger.error(f"Embedding generation error: {str(e)}")
            raise

    async def batch_generate_embeddings(
        self,
        texts: List[str],
        task_type: str = "retrieval_document",
        batch_size: int = 10
    ) -> List[List[float]]:
        """
        Generate embeddings for multiple texts with batching.

        Args:
            texts: List of input texts
            task_type: Embedding task type
            batch_size: Batch size for processing

        Returns:
            List of embedding vectors
        """
        embeddings = []

        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            batch_embeddings = await asyncio.gather(
                *[self.generate_embedding(text, task_type) for text in batch]
            )
            embeddings.extend(batch_embeddings)

        return embeddings

    def _parse_json_response(self, text: str) -> Dict[str, Any]:
        """Parse JSON from Gemini response, handling markdown code blocks."""
        # Remove markdown code blocks if present
        cleaned = text.strip()
        if cleaned.startswith("```json"):
            cleaned = cleaned[7:]
        elif cleaned.startswith("```"):
            cleaned = cleaned[3:]
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]

        cleaned = cleaned.strip()

        try:
            return json.loads(cleaned)
        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse JSON response: {e}")
            # Return as raw text wrapped in dict
            return {"raw_text": text, "parse_error": str(e)}

    def get_metrics(self) -> Dict[str, Any]:
        """Get client metrics."""
        return {
            "total_requests": self._request_count,
            "error_count": self._error_count,
            "error_rate": self._error_count / max(1, self._request_count),
            "total_tokens": self._total_tokens,
            "rate_limiter_status": {
                "request_tokens": self._rate_limiter.request_tokens,
                "token_bucket": self._rate_limiter.token_bucket
            }
        }


@lru_cache()
def get_gemini_client() -> GeminiClient:
    """Get singleton Gemini client instance."""
    return GeminiClient()
