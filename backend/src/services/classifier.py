"""
Document Classification Service - Updated to use Google Cloud Natural Language API.
"""

import logging
from typing import Optional, List, Dict, Any

from ..models.language_classifier import get_language_classifier
from ..models.gemini_client import get_gemini_client  # Keep as fallback
from ..config.settings import KMRLConstants
from ..schemas.responses import ClassificationResult

logger = logging.getLogger(__name__)


class ClassifierService:
    """
    Document classifier using Google Cloud Natural Language API.

    Features:
    - Google Cloud Natural Language API (primary)
    - Gemini AI fallback
    - KMRL-specific category mapping
    - Confidence scoring
    - Language detection (English/Malayalam)
    """

    def __init__(self, use_gemini_fallback: bool = True):
        self.language_classifier = get_language_classifier()
        self.gemini_fallback = get_gemini_client() if use_gemini_fallback else None
        self.valid_categories = set(KMRLConstants.DOCUMENT_CATEGORIES)

    async def classify(
        self,
        text: str,
        language_hint: Optional[str] = None,
        include_reasoning: bool = True,
        use_primary_api: bool = True
    ) -> ClassificationResult:
        """
        Classify document text into KMRL categories.

        Args:
            text: Document text to classify
            language_hint: Optional language hint (en/ml/mixed)
            include_reasoning: Whether to include classification reasoning
            use_primary_api: Whether to use Natural Language API (True) or Gemini (False)

        Returns:
            ClassificationResult with category, confidence, and metadata
        """
        logger.info(f"Classifying document ({len(text)} chars) with {'Google Cloud' if use_primary_api else 'Gemini'}")

        if use_primary_api:
            return await self._classify_with_natural_language(
                text, language_hint, include_reasoning
            )
        else:
            return await self._classify_with_gemini(
                text, language_hint, include_reasoning
            )

    async def _classify_with_natural_language(
        self,
        text: str,
        language_hint: Optional[str],
        include_reasoning: bool
    ) -> ClassificationResult:
        """Classify using Google Cloud Natural Language API."""
        try:
            # Truncate text if too long (API limits)
            max_length = 20000  # Natural Language API limit is higher than Gemini
            truncated_text = text[:max_length] if len(text) > max_length else text

            # Call Natural Language API
            response = await self.language_classifier.classify_content(
                text=truncated_text,
                confidence_threshold=0.6
            )

            # Validate category
            category = response.get("category", "OPERATIONAL").upper()
            if category not in self.valid_categories:
                logger.warning(f"Invalid category '{category}', defaulting to OPERATIONAL")
                category = "OPERATIONAL"

            # Build result
            result = ClassificationResult(
                category=category,
                subcategory=response.get("subcategory"),
                confidence=min(1.0, max(0.0, response.get("confidence", 0.8))),
                reasoning=response.get("reasoning") if include_reasoning else None,
                keywords_found=response.get("keywords_found", []),
                language_detected=response.get("language_detected", language_hint or "en"),
                alternative_categories=self._extract_alternatives(response),
                api_provider=response.get("api_provider", "google_cloud_language"),
                sentiment_score=response.get("sentiment", {}).get("score"),
                processing_metadata={
                    "text_length": len(text),
                    "truncated": len(text) > max_length,
                    "google_categories": response.get("all_categories", [])
                }
            )

            logger.info(f"✅ Natural Language API: {category} ({result.confidence:.2%})")
            return result

        except Exception as e:
            logger.error(f"❌ Natural Language API failed: {e}")

            # Fallback to Gemini if available
            if self.gemini_fallback:
                logger.info("🔄 Falling back to Gemini API")
                return await self._classify_with_gemini(text, language_hint, include_reasoning)
            else:
                # Final fallback to keyword-based
                return await self._keyword_fallback_classification(text, language_hint)

    async def _classify_with_gemini(
        self,
        text: str,
        language_hint: Optional[str],
        include_reasoning: bool
    ) -> ClassificationResult:
        """Fallback classification using Gemini AI."""
        try:
            # Use original Gemini logic (keep existing implementation)
            max_length = 8000
            truncated_text = text[:max_length] if len(text) > max_length else text

            context = ""
            if language_hint:
                context = f"\nNote: Document appears to be in {language_hint} language."

            from ..config.prompts import get_prompt
            prompt = get_prompt(
                "classification",
                document_text=truncated_text + context
            )

            response = await self.gemini_fallback.generate_text(
                prompt=prompt,
                temperature=0.1,
                json_mode=True
            )

            category = response.get("category", "OPERATIONAL").upper()
            if category not in self.valid_categories:
                category = "OPERATIONAL"

            result = ClassificationResult(
                category=category,
                subcategory=response.get("subcategory"),
                confidence=min(1.0, max(0.0, response.get("confidence", 0.8))),
                reasoning=response.get("reasoning") if include_reasoning else None,
                keywords_found=response.get("keywords_found", []),
                language_detected=response.get("language_detected", language_hint or "en"),
                api_provider="gemini_fallback"
            )

            logger.info(f"✅ Gemini fallback: {category} ({result.confidence:.2%})")
            return result

        except Exception as e:
            logger.error(f"❌ Gemini fallback failed: {e}")
            return await self._keyword_fallback_classification(text, language_hint)

    async def _keyword_fallback_classification(
        self,
        text: str,
        language_hint: Optional[str]
    ) -> ClassificationResult:
        """Final fallback using keyword matching."""
        logger.warning("Using keyword-based fallback classification")

        # Use the Natural Language client's fallback method
        fallback_result = await self.language_classifier._fallback_classification(text)

        return ClassificationResult(
            category=fallback_result["category"],
            subcategory=fallback_result.get("subcategory"),
            confidence=fallback_result["confidence"],
            reasoning=fallback_result.get("reasoning"),
            keywords_found=fallback_result.get("keywords_found", []),
            language_detected=language_hint or "en",
            api_provider="keyword_fallback"
        )

    def _extract_alternatives(self, response: Dict[str, Any]) -> Optional[List[Dict[str, Any]]]:
        """Extract alternative categories from Natural Language API response."""
        all_categories = response.get("all_categories", [])
        if len(all_categories) > 1:
            return [
                {
                    "category": cat.get("kmrl_category"),
                    "confidence": cat.get("confidence")
                }
                for cat in all_categories[1:4]  # Top 3 alternatives (skip the primary)
            ]
        return None

    async def batch_classify(
        self,
        texts: List[str],
        parallel: bool = True,
        use_primary_api: bool = True
    ) -> List[ClassificationResult]:
        """
        Classify multiple documents.

        Args:
            texts: List of document texts
            parallel: Whether to process in parallel
            use_primary_api: Whether to use Natural Language API

        Returns:
            List of ClassificationResults
        """
        import asyncio

        if parallel and len(texts) <= 10:  # Limit parallel processing
            tasks = [
                self.classify(text, use_primary_api=use_primary_api)
                for text in texts
            ]
            return await asyncio.gather(*tasks, return_exceptions=True)
        else:
            results = []
            for text in texts:
                result = await self.classify(text, use_primary_api=use_primary_api)
                results.append(result)
            return results

    async def compare_apis(self, text: str) -> Dict[str, ClassificationResult]:
        """
        Compare results from both Natural Language API and Gemini.
        Useful for testing and validation.
        """
        results = {}

        # Get Natural Language API result
        try:
            results["natural_language"] = await self._classify_with_natural_language(
                text, None, True
            )
        except Exception as e:
            logger.error(f"Natural Language API comparison failed: {e}")

        # Get Gemini result
        if self.gemini_fallback:
            try:
                results["gemini"] = await self._classify_with_gemini(
                    text, None, True
                )
            except Exception as e:
                logger.error(f"Gemini comparison failed: {e}")

        return results
