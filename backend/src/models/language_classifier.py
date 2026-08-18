"""
Google Cloud Natural Language API client for document classification.
"""

import logging
from typing import Dict, List, Optional, Tuple, Any
import json
import os

try:
    from google.cloud import language_v1
    from google.oauth2 import service_account
    GOOGLE_CLOUD_AVAILABLE = True
except ImportError:
    GOOGLE_CLOUD_AVAILABLE = False
    language_v1 = None
    service_account = None

logger = logging.getLogger(__name__)


class LanguageClassifierClient:
    """
    Google Cloud Natural Language API client for document classification.

    Features:
    - Content classification
    - Sentiment analysis
    - Entity extraction
    - Syntax analysis
    - Custom KMRL category mapping
    - Graceful fallback when credentials unavailable
    """

    def __init__(self):
        self.client = self._initialize_client()
        self.kmrl_category_mapping = self._load_category_mapping()
        self.is_available = self.client is not None

    def _initialize_client(self) -> Optional[object]:
        """Initialize Google Cloud Language client with graceful error handling."""
        if not GOOGLE_CLOUD_AVAILABLE:
            logger.warning("Google Cloud Language API not available - classification features will be limited")
            return None
        
        try:
            # Try to use service account credentials if available
            credentials_path = os.getenv('GOOGLE_APPLICATION_CREDENTIALS')
            if credentials_path and os.path.exists(credentials_path):
                credentials = service_account.Credentials.from_service_account_file(
                    credentials_path
                )
                client = language_v1.LanguageServiceClient(credentials=credentials)
                logger.info("✅ Google Cloud Language client initialized with service account")
                return client
            else:
                # Use default credentials (from environment)
                client = language_v1.LanguageServiceClient()
                logger.info("✅ Google Cloud Language client initialized with default credentials")
                return client

        except Exception as e:
            logger.warning(f"⚠️  Google Cloud Language client unavailable: {e}")
            logger.info("📝 Service will use fallback classification methods")
            return None

    def _load_category_mapping(self) -> Dict[str, str]:
        """
        Load mapping from Google's categories to KMRL categories.
        """
        return {
            # Engineering & Technical
            "/Computers & Electronics/Software": "ENGINEERING",
            "/Science/Engineering": "ENGINEERING",
            "/Business & Industrial/Construction & Maintenance": "ENGINEERING",
            "/Reference/General Reference/Technical References": "ENGINEERING",

            # Maintenance & Operations
            "/Autos & Vehicles/Motor Vehicles (By Type)/Trains": "MAINTENANCE",
            "/Business & Industrial/Operations": "OPERATIONAL",
            "/Reference/General Reference/Maintenance & Repairs": "MAINTENANCE",

            # Safety & Security
            "/Law & Government/Public Safety": "SAFETY",
            "/Health/Safety": "SAFETY",
            "/Business & Industrial/Workplace Safety": "SAFETY",

            # Financial
            "/Finance": "FINANCIAL",
            "/Business & Industrial/Business Finance": "FINANCIAL",
            "/Shopping/Accounting & Auditing": "FINANCIAL",

            # Regulatory & Legal
            "/Law & Government": "REGULATORY",
            "/Law & Government/Legal": "LEGAL",
            "/Business & Industrial/Business Operations/Legal Services": "LEGAL",

            # Human Resources
            "/Jobs & Education/Jobs": "HR",
            "/People & Society/Social Issues/Labor & Employment Issues": "HR",
            "/Business & Industrial/Human Resources": "HR",

            # Default fallback
            "/Business & Industrial": "OPERATIONAL"
        }

    async def classify_content(
        self,
        text: str,
        confidence_threshold: float = 0.6
    ) -> Dict:
        """
        Classify document content using Google Cloud Natural Language API.

        Args:
            text: Document text to classify
            confidence_threshold: Minimum confidence for classification

        Returns:
            Classification result with KMRL category mapping
        """
        # Check if Google Cloud client is available
        if not self.is_available or self.client is None:
            logger.warning("🔄 Google Cloud client unavailable, using fallback classification")
            return await self._fallback_classification(text)

        # Check minimum token requirement (Google needs ~20+ words)
        word_count = len(text.split())
        if word_count < 20:
            logger.warning(f"⚠️  Text too short ({word_count} words) for Google Cloud API, using fallback")
            return await self._fallback_classification(text)

        try:
            # Prepare document for analysis
            document = language_v1.Document(
                content=text,
                type_=language_v1.Document.Type.PLAIN_TEXT,
                language="en"  # Can auto-detect or specify
            )

            logger.info(f"🔍 Attempting Google Cloud Natural Language API classification...")

            # Get content classification
            classification_response = self.client.classify_text(
                request={"document": document}
            )

            logger.info(f"📊 Google Cloud API classification successful")

            # Get sentiment for additional context
            sentiment_response = self.client.analyze_sentiment(
                request={"document": document}
            )

            # Process classification results
            categories = []
            best_kmrl_category = "OPERATIONAL"  # Default
            highest_confidence = 0.0

            for category in classification_response.categories:
                # Map Google category to KMRL category
                kmrl_category = self._map_to_kmrl_category(category.name)

                categories.append({
                    "google_category": category.name,
                    "kmrl_category": kmrl_category,
                    "confidence": category.confidence
                })

                # Track best match
                if category.confidence > highest_confidence:
                    highest_confidence = category.confidence
                    best_kmrl_category = kmrl_category

            # Extract additional insights
            result = {
                "category": best_kmrl_category,
                "confidence": highest_confidence,
                "subcategory": self._determine_subcategory(categories, text),
                "all_categories": categories,
                "sentiment": {
                    "score": sentiment_response.document_sentiment.score,
                    "magnitude": sentiment_response.document_sentiment.magnitude
                },
                "language_detected": "en",  # Can enhance with language detection
                "reasoning": self._generate_reasoning(categories, best_kmrl_category),
                "keywords_found": self._extract_keywords_from_categories(categories),
                "api_provider": "google_cloud_language"
            }

            logger.info(f"✅ Classified as {best_kmrl_category} ({highest_confidence:.2%})")
            return result

        except Exception as e:
            error_msg = str(e)
            logger.error(f"❌ Google Cloud Classification failed: {error_msg}")
            logger.error(f"❌ Error type: {type(e).__name__}")
            if hasattr(e, 'code'):
                logger.error(f"❌ Error code: {e.code}")
            if hasattr(e, 'details'):
                logger.error(f"❌ Error details: {e.details}")

            # Handle specific error cases
            if "too few tokens" in error_msg:
                logger.warning("⚠️  Text too short for Google Cloud API (minimum ~20 words required)")
            elif "PERMISSION_DENIED" in error_msg:
                logger.error("❌ Permission denied - check Natural Language API is enabled")
            elif "QUOTA_EXCEEDED" in error_msg:
                logger.error("❌ Quota exceeded - check billing and API limits")

            # Fallback to keyword-based classification
            return await self._fallback_classification(text)

    def _map_to_kmrl_category(self, google_category: str) -> str:
        """Map Google's category to KMRL category."""
        # Direct mapping
        if google_category in self.kmrl_category_mapping:
            return self.kmrl_category_mapping[google_category]

        # Partial matching for nested categories
        for google_cat, kmrl_cat in self.kmrl_category_mapping.items():
            if google_category.startswith(google_cat):
                return kmrl_cat

        # Keyword-based mapping as fallback
        category_lower = google_category.lower()

        if any(word in category_lower for word in ['safety', 'security', 'emergency']):
            return "SAFETY"
        elif any(word in category_lower for word in ['finance', 'accounting', 'budget']):
            return "FINANCIAL"
        elif any(word in category_lower for word in ['engineer', 'technical', 'construction']):
            return "ENGINEERING"
        elif any(word in category_lower for word in ['maintenance', 'repair', 'service']):
            return "MAINTENANCE"
        elif any(word in category_lower for word in ['legal', 'law', 'regulation']):
            return "LEGAL" if 'legal' in category_lower else "REGULATORY"
        elif any(word in category_lower for word in ['human', 'employee', 'personnel']):
            return "HR"

        return "OPERATIONAL"

    def _determine_subcategory(self, categories: List[Dict], text: str) -> Optional[str]:
        """Determine subcategory based on categories and text analysis."""
        text_lower = text.lower()

        # Check for specific KMRL document types
        if any(word in text_lower for word in ['incident', 'accident', 'emergency']):
            return "Incident Report"
        elif any(word in text_lower for word in ['invoice', 'bill', 'payment']):
            return "Financial Document"
        elif any(word in text_lower for word in ['maintenance', 'repair', 'schedule']):
            return "Maintenance Record"
        elif any(word in text_lower for word in ['drawing', 'blueprint', 'specification']):
            return "Engineering Document"
        elif any(word in text_lower for word in ['policy', 'procedure', 'guideline']):
            return "Policy Document"

        return None

    def _generate_reasoning(self, categories: List[Dict], final_category: str) -> str:
        """Generate reasoning for the classification decision."""
        if not categories:
            return f"Classified as {final_category} based on keyword analysis."

        top_category = categories[0] if categories else None
        if top_category:
            return (f"Classified as {final_category} based on Google Cloud analysis. "
                   f"Top detected category: {top_category['google_category']} "
                   f"(confidence: {top_category['confidence']:.1%})")

        return f"Classified as {final_category} using content analysis."

    def _extract_keywords_from_categories(self, categories: List[Dict]) -> List[str]:
        """Extract relevant keywords from category classifications."""
        keywords = []
        for cat in categories[:3]:  # Top 3 categories
            # Extract meaningful keywords from category path
            parts = cat['google_category'].split('/')
            for part in parts:
                if part and len(part) > 3:  # Filter out short words
                    keywords.append(part.replace('&', 'and'))

        return list(set(keywords))  # Remove duplicates

    async def _fallback_classification(self, text: str) -> Dict:
        """Fallback keyword-based classification if API fails."""
        logger.warning("Using fallback keyword-based classification")

        text_lower = text.lower()

        # KMRL-specific keyword mapping
        keyword_mapping = {
            "SAFETY": ["safety", "emergency", "incident", "accident", "evacuation", "hazard"],
            "ENGINEERING": ["engineering", "design", "construction", "specification", "drawing"],
            "MAINTENANCE": ["maintenance", "repair", "service", "inspection", "overhaul"],
            "FINANCIAL": ["invoice", "payment", "budget", "cost", "financial", "accounting"],
            "REGULATORY": ["regulation", "compliance", "audit", "standard", "guideline"],
            "HR": ["employee", "staff", "personnel", "recruitment", "training"],
            "LEGAL": ["contract", "agreement", "legal", "lawsuit", "litigation"],
            "OPERATIONAL": ["operation", "schedule", "timetable", "service", "performance"]
        }

        scores = {}
        for category, keywords in keyword_mapping.items():
            score = sum(1 for keyword in keywords if keyword in text_lower)
            if score > 0:
                scores[category] = score / len(keywords)  # Normalize

        best_category = max(scores, key=scores.get) if scores else "OPERATIONAL"
        confidence = scores.get(best_category, 0.5)

        return {
            "category": best_category,
            "confidence": min(confidence, 0.8),  # Cap fallback confidence
            "subcategory": None,
            "reasoning": f"Keyword-based classification (fallback mode)",
            "keywords_found": [k for k in keyword_mapping[best_category] if k in text_lower],
            "language_detected": "en",
            "api_provider": "keyword_fallback"
        }

    async def analyze_entities(self, text: str) -> List[Dict]:
        """Extract entities from text using Natural Language API."""
        # Check if Google Cloud client is available
        if not self.is_available or self.client is None:
            logger.warning("⚠️  Entity analysis unavailable - Google Cloud client not initialized")
            return []

        try:
            document = language_v1.Document(
                content=text,
                type_=language_v1.Document.Type.PLAIN_TEXT
            )

            entities = self.client.analyze_entities(
                request={"document": document}
            ).entities

            return [
                {
                    "name": entity.name,
                    "type": entity.type_.name,
                    "salience": entity.salience,
                    "mentions": [
                        {
                            "text": mention.text.content,
                            "type": mention.type_.name
                        } for mention in entity.mentions
                    ]
                } for entity in entities
            ]

        except Exception as e:
            logger.error(f"Entity extraction failed: {e}")
            return []


    def get_service_status(self) -> Dict[str, Any]:
        """Get the current status of Google Cloud Language service."""
        return {
            "service_available": self.is_available,
            "client_initialized": self.client is not None,
            "credentials_path": os.getenv('GOOGLE_APPLICATION_CREDENTIALS'),
            "fallback_mode": not self.is_available
        }


# Singleton instance
_language_client = None

def get_language_classifier() -> LanguageClassifierClient:
    """Get singleton Language classifier client."""
    global _language_client
    if _language_client is None:
        try:
            _language_client = LanguageClassifierClient()
            logger.info("📊 Language classifier initialized")
        except Exception as e:
            logger.error(f"❌ Failed to initialize language classifier: {e}")
            # Create a fallback-only instance
            _language_client = LanguageClassifierClient()
    return _language_client
