"""
Thread-safe singleton registry for AI models.
Ensures single instance of expensive models across the application.
"""
import threading
from typing import Dict, Any, Optional
import structlog
import google.generativeai as genai
from google.cloud import vision_v1

from src.config.settings import settings

logger = structlog.get_logger()


class ModelRegistry:
    """
    Singleton registry for AI models with lazy loading.
    Thread-safe using double-checked locking pattern.
    """

    _instance: Optional['ModelRegistry'] = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        """Initialize registry (only once)."""
        if self._initialized:
            return

        with self._lock:
            if not self._initialized:
                self._models: Dict[str, Any] = {}
                self._clients: Dict[str, Any] = {}
                self._initialized = True

                # Configure Gemini
                genai.configure(api_key=settings.GOOGLE_API_KEY)
                logger.info("✅ ModelRegistry singleton initialized")

    def get_gemini_model(self, model_name: Optional[str] = None) -> genai.GenerativeModel:
        """
        Get or create Gemini model instance.

        Args:
            model_name: Model identifier (defaults to settings)

        Returns:
            Gemini GenerativeModel instance
        """
        model_name = model_name or settings.GEMINI_MODEL

        if model_name not in self._models:
            with self._lock:
                if model_name not in self._models:
                    generation_config = {
                        "temperature": settings.GEMINI_TEMPERATURE,
                        "top_p": settings.GEMINI_TOP_P,
                        "top_k": settings.GEMINI_TOP_K,
                        "max_output_tokens": settings.GEMINI_MAX_TOKENS,
                    }

                    self._models[model_name] = genai.GenerativeModel(
                        model_name=model_name,
                        generation_config=generation_config
                    )
                    logger.info(f"✅ Loaded Gemini model: {model_name}")

        return self._models[model_name]

    def get_vision_client(self) -> vision_v1.ImageAnnotatorAsyncClient:
        """
        Get or create Vision API async client.

        Returns:
            Vision ImageAnnotatorAsyncClient instance
        """
        if 'vision' not in self._clients:
            with self._lock:
                if 'vision' not in self._clients:
                    # Use regional endpoint for lower latency
                    client_options = {
                        'api_endpoint': f'{settings.VISION_REGION}-vision.googleapis.com'
                    }
                    self._clients['vision'] = vision_v1.ImageAnnotatorAsyncClient(
                        client_options=client_options
                    )
                    logger.info("✅ Vision API client initialized")

        return self._clients['vision']

    def clear_cache(self):
        """Clear all cached models and clients."""
        with self._lock:
            self._models.clear()
            self._clients.clear()
            logger.info("🧹 Model cache cleared")

    def get_stats(self) -> Dict[str, Any]:
        """Get registry statistics."""
        return {
            "loaded_models": len(self._models),
            "loaded_clients": len(self._clients),
            "model_names": list(self._models.keys())
        }


# Global instance (singleton)
registry = ModelRegistry()
