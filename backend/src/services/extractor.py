"""
Entity Extraction Service.
Extracts named entities and key information from documents.
"""

import logging
import json
import re
from typing import Optional, List, Dict, Any

from ..models.gemini_client import get_gemini_client
from ..config.prompts import get_prompt
from ..schemas.responses import ExtractionResult, Entity, KeyInformation

logger = logging.getLogger(__name__)


class ExtractorService:
    """
    Entity extraction service using Gemini AI.

    Extracts:
    - Named entities (persons, organizations, locations)
    - Dates and deadlines
    - Monetary amounts
    - Document references
    - Equipment/asset identifiers
    """

    # All supported entity types (case-insensitive matching)
    ENTITY_TYPES = [
        "PERSON", "ORGANIZATION", "DATE", "LOCATION",
        "AMOUNT", "DOCUMENT_ID", "EQUIPMENT", "PROJECT"
    ]

    # Fast regex patterns for instant entity detection (performance optimization)
    REGEX_PATTERNS = {
        "PERSON": [
            r'\bShri\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b',
            r'\b[A-Z][a-z]+\s+[A-Z][a-z]+\s*,\s*(?:Chief|Director|Manager|Secretary|Officer)\b',
            r'\b(?:Mr|Ms|Mrs|Dr)\.?\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b'
        ],
        "ORGANIZATION": [
            r'\b(?:Government of|Ministry of|Department of)\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b',
            r'\bKMRL\b|\bKochi Metro Rail Limited?\b',
            r'\b[A-Z][a-z]+\s+(?:Corporation|Company|Ltd|Limited|Inc)\b',
            r'\b(?:DMRC|Indian Railways|Metro Rail)\b'
        ],
        "AMOUNT": [
            r'\bRs\.?\s*[\d,]+(?:\.\d{2})?\s*(?:crore|lakh|thousand)?\b',
            r'\b₹\s*[\d,]+(?:\.\d{2})?\b',
            r'\b[\d,]+\s*(?:crore|lakh)\b',
            r'\b\d+\.\d{2}\s*(?:crore|lakh)\b'
        ],
        "DATE": [
            r'\b\d{1,2}[/-]\d{1,2}[/-]\d{4}\b',
            r'\b\d{4}[/-]\d{1,2}[/-]\d{1,2}\b',
            r'\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+\d{4}\b'
        ],
        "DOCUMENT_ID": [
            r'\bNo\.\s*[A-Z]-?\s*\d+[/-]\d+[/-]\d+[/-][A-Z]+\b',
            r'\b[A-Z]{2,4}[/-]\d+[/-]\d+\b',
            r'\bRef\.?\s*[A-Z0-9/-]+\b'
        ]
    }

    # Performance settings
    MAX_TEXT_LENGTH = 4000  # Reduced from 6000 to avoid timeouts
    REGEX_CONFIDENCE = 0.85  # Confidence for regex-matched entities
    USE_REGEX_FALLBACK = False  # ❌ DISABLED: Regex fallback to force AI-only extraction
    MAX_ENTITIES_PER_TYPE = 10  # Limit entities to prevent overloading

    # Aliases for common variations from LLM responses
    TYPE_ALIASES = {
        "NAME": "PERSON",
        "INDIVIDUAL": "PERSON",
        "HUMAN": "PERSON",
        "ORG": "ORGANIZATION",
        "COMPANY": "ORGANIZATION",
        "DEPT": "ORGANIZATION",
        "DEPARTMENT": "ORGANIZATION",
        "AGENCY": "ORGANIZATION",
        "MONEY": "AMOUNT",
        "CURRENCY": "AMOUNT",
        "PRICE": "AMOUNT",
        "COST": "AMOUNT",
        "MONETARY": "AMOUNT",
        "PLACE": "LOCATION",
        "STATION": "LOCATION",
        "ADDRESS": "LOCATION",
        "CITY": "LOCATION",
        "TIME": "DATE",
        "DATETIME": "DATE",
        "DEADLINE": "DATE",
        "DOC_ID": "DOCUMENT_ID",
        "REF": "DOCUMENT_ID",
        "REFERENCE": "DOCUMENT_ID",
        "REPORT_ID": "DOCUMENT_ID",
        "ASSET": "EQUIPMENT",
        "DEVICE": "EQUIPMENT",
        "MACHINE": "EQUIPMENT",
        "TECHNICAL": "EQUIPMENT",
    }

    def __init__(self):
        self.gemini = get_gemini_client()

    def _normalize_entity_type(self, raw_type: str) -> Optional[str]:
        """Normalize entity type to standard format."""
        if not raw_type:
            return None

        normalized = raw_type.strip().upper().replace(" ", "_")

        # Direct match
        if normalized in self.ENTITY_TYPES:
            return normalized

        # Check aliases
        if normalized in self.TYPE_ALIASES:
            return self.TYPE_ALIASES[normalized]

        # Partial match (e.g., "PERSON_NAME" -> "PERSON")
        for entity_type in self.ENTITY_TYPES:
            if entity_type in normalized or normalized in entity_type:
                return entity_type

        # Return as-is for logging, but it will be filtered if not in types_to_extract
        logger.debug(f"Entity type '{raw_type}' not in standard types")
        return normalized

    def _parse_entities_from_response(self, response: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract entities list from various response formats."""

        # Debug: log the response structure
        logger.debug(f"Response keys: {response.keys()}")

        # Direct entities list
        if "entities" in response and isinstance(response["entities"], list):
            logger.debug(f"Found 'entities' key with {len(response['entities'])} items")
            return response["entities"]

        # Check for nested structure
        if "data" in response and isinstance(response["data"], dict):
            if "entities" in response["data"]:
                return response["data"]["entities"]

        # Check for raw_text (JSON parsing failed in gemini_client)
        if "raw_text" in response:
            logger.warning(f"JSON parsing failed in client, attempting manual extraction")
            return self._extract_entities_from_raw_text(response["raw_text"])

        # Check for parse_error (indicates JSON parsing issue)
        if "parse_error" in response:
            logger.warning(f"Parse error detected: {response.get('parse_error')}")
            if "raw_text" in response:
                return self._extract_entities_from_raw_text(response["raw_text"])

        # Try to find any list that looks like entities
        for key, value in response.items():
            if key.startswith("_"):  # Skip metadata
                continue
            if isinstance(value, list) and len(value) > 0:
                if isinstance(value[0], dict) and ("type" in value[0] or "value" in value[0]):
                    logger.info(f"Found entities under alternative key: '{key}'")
                    return value

        logger.warning(f"No entities found in response. Response: {json.dumps(response, default=str)[:500]}")
        return []

    def _extract_entities_from_raw_text(self, raw_text: str) -> List[Dict[str, Any]]:
        """Attempt to extract entities from malformed JSON response."""
        entities = []

        # Try to find the entities array
        entities_match = re.search(r'"entities"\s*:\s*\[(.*?)\]', raw_text, re.DOTALL)
        if entities_match:
            try:
                # Reconstruct just the entities array
                entities_json = "[" + entities_match.group(1) + "]"
                entities = json.loads(entities_json)
                logger.info(f"Extracted {len(entities)} entities from raw text via regex")
                return entities
            except json.JSONDecodeError as e:
                logger.debug(f"Failed to parse entities array: {e}")

        # Try to find individual entity objects
        entity_pattern = r'\{[^{}]*"type"\s*:\s*"[^"]+"\s*,\s*"value"\s*:\s*"[^"]+[^{}]*\}'
        matches = re.findall(entity_pattern, raw_text, re.DOTALL)
        for match in matches:
            try:
                entity = json.loads(match)
                entities.append(entity)
            except json.JSONDecodeError:
                continue

        if entities:
            logger.info(f"Extracted {len(entities)} entities via pattern matching")

        return entities

    def _extract_entities_with_regex(self, text: str, entity_types: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """Fast regex-based entity extraction for performance optimization."""
        entities = []

        # Determine which types to extract
        types_to_extract = entity_types if entity_types else list(self.REGEX_PATTERNS.keys())

        for entity_type in types_to_extract:
            if entity_type not in self.REGEX_PATTERNS:
                continue

            patterns = self.REGEX_PATTERNS[entity_type]
            found_values = set()  # Avoid duplicates

            for pattern in patterns:
                matches = re.finditer(pattern, text, re.IGNORECASE)
                for match in matches:
                    value = match.group().strip()
                    if value and len(value) > 2 and value.lower() not in found_values:
                        found_values.add(value.lower())
                        entities.append({
                            "type": entity_type,
                            "value": value,
                            "confidence": self.REGEX_CONFIDENCE,
                            "method": "regex"
                        })

                        # Limit entities per type for performance
                        if len(found_values) >= self.MAX_ENTITIES_PER_TYPE:
                            break

            logger.debug(f"Regex found {len(found_values)} {entity_type} entities")

        logger.info(f"Regex extraction found {len(entities)} total entities")
        return entities

    async def extract(
        self,
        text: str,
        category: Optional[str] = None,
        entity_types: Optional[List[str]] = None,
        include_summary: bool = True
    ) -> ExtractionResult:
        """
        Extract entities from document text.

        Args:
            text: Document text to process
            category: Pre-classified document category
            entity_types: Specific entity types to extract (None = all)
            include_summary: Whether to include document summary

        Returns:
            ExtractionResult with entities and key information
        """
        # Truncate for context limits (reduced for performance)
        truncated_text = text[:self.MAX_TEXT_LENGTH] if len(text) > self.MAX_TEXT_LENGTH else text

        # Normalize requested entity types (case-insensitive)
        if entity_types:
            types_to_extract = set(self._normalize_entity_type(t) for t in entity_types if t)
            types_to_extract.discard(None)
        else:
            types_to_extract = None  # None means accept all types

        logger.info(f"Extracting entities from text ({len(truncated_text)} chars), category={category}, types={types_to_extract}")

        # Try fast regex extraction first for performance
        regex_entities = []
        if self.USE_REGEX_FALLBACK:
            try:
                regex_entities = self._extract_entities_with_regex(truncated_text, list(types_to_extract) if types_to_extract else None)
                logger.info(f"Regex pre-extraction found {len(regex_entities)} entities")
            except Exception as e:
                logger.warning(f"Regex extraction failed: {e}")

        # Build prompt
        prompt = get_prompt(
            "extraction",
            document_text=truncated_text,
            category=category or "GENERAL"
        )

        # Get AI extraction
        response = {}  # Initialize response to avoid UnboundLocalError
        try:
            response = await self.gemini.generate_text(
                prompt=prompt,
                temperature=0.2,
                json_mode=True,
                timeout=25
            )
            raw_entities = self._parse_entities_from_response(response)
            logger.info(f"Found {len(raw_entities)} raw entities in response")
        except Exception as e:
            logger.warning(f"AI extraction failed: {e}, using regex-only results")
            raw_entities = []
            response = {}  # Ensure response is empty dict on failure

        # If AI extraction failed or returned few results, use regex entities
        if len(raw_entities) < 3 and regex_entities:
            logger.info(f"AI extraction returned {len(raw_entities)} entities, using regex fallback with {len(regex_entities)} entities")
            raw_entities.extend(regex_entities)
        elif regex_entities:
            # Merge regex entities for entity types not found by AI
            ai_types = {entity.get('type', '').upper() for entity in raw_entities}
            for regex_entity in regex_entities:
                if regex_entity.get('type', '').upper() not in ai_types:
                    raw_entities.append(regex_entity)
            logger.info(f"Merged {len(raw_entities)} total entities (AI + regex)")

        # Process and filter entities
        entities = []
        for raw_entity in raw_entities:
            if not isinstance(raw_entity, dict):
                logger.warning(f"Skipping non-dict entity: {raw_entity}")
                continue

            # Get and normalize entity type
            raw_type = raw_entity.get("type", "") or raw_entity.get("entity_type", "")
            entity_type = self._normalize_entity_type(raw_type)

            if not entity_type:
                logger.debug(f"Entity missing type: {raw_entity}")
                continue

            # Get entity value (check multiple possible keys)
            value = (
                raw_entity.get("value") or
                raw_entity.get("text") or
                raw_entity.get("name") or
                raw_entity.get("entity") or
                ""
            )

            if not value or not str(value).strip():
                logger.debug(f"Entity missing value: {raw_entity}")
                continue

            # Filter by requested types (only if entity_types was specified)
            if types_to_extract is not None and entity_type not in types_to_extract:
                logger.debug(f"Filtering out entity type '{entity_type}', not in requested types")
                continue

            # Parse confidence
            try:
                confidence = float(raw_entity.get("confidence", 0.85))
                confidence = min(1.0, max(0.0, confidence))
            except (ValueError, TypeError):
                confidence = 0.85

            # Create entity
            entity = Entity(
                type=entity_type,
                value=str(value).strip(),
                confidence=confidence,
                context=raw_entity.get("context"),
                normalized_value=raw_entity.get("normalized_value"),
                position=raw_entity.get("position")
            )
            entities.append(entity)

        # Parse key information
        key_info_raw = response.get("key_information") or {}
        if not isinstance(key_info_raw, dict):
            key_info_raw = {}

        key_info = KeyInformation(
            primary_subject=key_info_raw.get("primary_subject"),
            action_required=bool(key_info_raw.get("action_required", False)),
            deadline=key_info_raw.get("deadline"),
            responsible_party=key_info_raw.get("responsible_party")
        )

        # Get summary
        summary = None
        if include_summary:
            summary = response.get("summary")
            if not summary and "raw_text" in response:
                # Try to extract summary from raw text
                summary_match = re.search(r'"summary"\s*:\s*"([^"]+)"', response.get("raw_text", ""))
                if summary_match:
                    summary = summary_match.group(1)

        result = ExtractionResult(
            entities=entities,
            summary=summary,
            key_information=key_info
        )

        logger.info(f"✅ Extracted {len(entities)} entities from document")
        # ⚡ OPTIMIZED: Log only first 5 entities to avoid excessive logging overhead
        for entity in entities[:5]:
            logger.info(f"   - {entity.type}: '{entity.value}' (confidence: {entity.confidence:.2f})")
        if len(entities) > 5:
            logger.info(f"   ... and {len(entities) - 5} more entities")

        return result

    async def extract_specific(
        self,
        text: str,
        entity_type: str
    ) -> List[Entity]:
        """
        Extract only specific entity type.

        Args:
            text: Document text
            entity_type: Single entity type to extract

        Returns:
            List of extracted entities
        """
        result = await self.extract(
            text=text,
            entity_types=[entity_type],
            include_summary=False
        )
        return result.entities

    def _normalize_date(self, date_str: str) -> Optional[str]:
        """Normalize date string to ISO format."""
        from datetime import datetime

        # Common date patterns
        patterns = [
            (r'\d{4}-\d{2}-\d{2}', '%Y-%m-%d'),
            (r'\d{2}/\d{2}/\d{4}', '%d/%m/%Y'),
            (r'\d{2}-\d{2}-\d{4}', '%d-%m-%Y'),
        ]

        for pattern, fmt in patterns:
            match = re.search(pattern, date_str)
            if match:
                try:
                    dt = datetime.strptime(match.group(), fmt)
                    return dt.strftime('%Y-%m-%d')
                except ValueError:
                    continue

        return None

    def _normalize_amount(self, amount_str: str) -> Optional[Dict[str, Any]]:
        """Normalize monetary amount."""
        # Extract number and currency
        number_match = re.search(r'[\d,]+\.?\d*', amount_str.replace(',', ''))
        if number_match:
            value = float(number_match.group().replace(',', ''))
            currency = "INR" if "₹" in amount_str or "Rs" in amount_str.lower() else "INR"
            return {"value": value, "currency": currency}

        return None
