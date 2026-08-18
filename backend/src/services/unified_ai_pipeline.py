"""
Unified AI Pipeline Service - Single LLM call for all AI processing.
Combines Entity Extraction + Priority Scoring + Summarization into ONE Gemini API call.
Reduces 3 API calls (~30s) to 1 API call (~10s) - 20 second time savings!
"""

import logging
import json
from typing import Dict, Any, Optional

from ..models.gemini_client import get_gemini_client
from ..schemas.responses import ExtractionResult, Entity, KeyInformation, PriorityResult, SummaryResult, ActionItem, UrgencyFactor

logger = logging.getLogger(__name__)


class UnifiedAIPipeline:
    """
    ⚡ OPTIMIZED: Single Gemini call for all AI processing tasks.
    
    Combines:
    - Entity Extraction (persons, orgs, locations, dates, amounts, document IDs)
    - Priority Scoring (1-10 based on urgency, importance, deadlines)
    - Summarization (executive summary, key points, action items)
    
    Into ONE structured JSON response from Gemini.
    """
    
    def __init__(self):
        self.gemini = get_gemini_client()
    
    def _build_unified_prompt(
        self,
        text: str,
        category: str,
        entity_types: Optional[list] = None
    ) -> str:
        """Build comprehensive prompt for all AI tasks in one call."""
        
        entity_types_str = ", ".join(entity_types) if entity_types else "PERSON, ORGANIZATION, LOCATION, DATE, AMOUNT, DOCUMENT_ID"
        
        prompt = f"""You are an intelligent document analysis AI. Analyze the following document and provide a comprehensive structured analysis.

DOCUMENT CATEGORY: {category}

DOCUMENT TEXT:
{text}

YOUR TASK:
Analyze the document and return valid JSON in exactly this format:

{{
  "entities": [
    {{
      "type": "PERSON",
      "value": "John Doe", 
      "confidence": 0.95
    }}
  ],
  "key_information": {{
    "primary_subject": "document main topic",
    "action_required": true,
    "deadline": null,
    "responsible_party": null
  }},
  "priority": {{
    "score": 5,
    "level": "MEDIUM",
    "reasoning": "explain why this priority"
  }},
  "summary": {{
    "executive_summary": "Brief 1-2 sentence summary",
    "key_points": ["key point 1", "key point 2"],
    "action_items": []
  }}
}}

EXTRACT:
- ENTITIES: Find {entity_types_str} (names, places, dates, amounts, IDs)
- PRIORITY: Score 1-10 (1=low, 5=medium, 8=high, 10=critical)  
- SUMMARY: Key points and executive summary

RULES:
- Return ONLY valid JSON
- Use double quotes for strings
- No markdown blocks or explanations
- Boolean values: true/false (lowercase)
- Numbers without quotes

JSON RESPONSE:
"""
        return prompt
    
    async def process_all(
        self,
        text: str,
        category: str = "GENERAL",
        entity_types: Optional[list] = None
    ) -> Dict[str, Any]:
        """
        ⚡ Single API call for all AI processing.
        
        Args:
            text: Document text to analyze
            category: Document category (OPERATIONAL, ADMINISTRATIVE, etc.)
            entity_types: Specific entity types to extract (None = all)
            
        Returns:
            Dict with extraction_result, priority_result, summary_result
        """
        
        # Truncate text to avoid token limits
        max_length = 4000
        truncated_text = text[:max_length] if len(text) > max_length else text
        
        logger.info(f"🚀 Starting unified AI pipeline for {category} document ({len(truncated_text)} chars)")
        
        # Build comprehensive prompt
        prompt = self._build_unified_prompt(truncated_text, category, entity_types)
        
        # Single Gemini API call for everything
        try:
            response = await self.gemini.generate_text(
                prompt=prompt,
                temperature=0.1,  # Lower temperature for better JSON consistency
                json_mode=True,
                timeout=30  # Slightly longer timeout for comprehensive analysis
            )
            
            logger.info(f"✅ Unified AI pipeline completed, parsing results...")
            logger.info(f"🔍 Response type: {type(response)}")
            if isinstance(response, dict):
                logger.info(f"🔍 Response keys: {list(response.keys())}")
                if "parse_error" in response:
                    logger.warning(f"⚠️ Raw Gemini response had parse error: {response.get('parse_error')}")
                    logger.info(f"📝 First 500 chars of raw response: {response.get('raw_text', '')[:500]}...")
            else:
                logger.info(f"📝 Response preview: {str(response)[:200]}...")
            
            # Parse and structure results with error handling
            return self._parse_unified_response_safe(response, truncated_text, category)
            
        except Exception as e:
            logger.error(f"❌ Unified AI pipeline failed: {e}")
            # Return fallback results instead of crashing
            return self._create_fallback_results(truncated_text, category)
    
    def _parse_unified_response_safe(self, response: Dict[str, Any], original_text: str, category: str) -> Dict[str, Any]:
        """Safe parsing with fallbacks for malformed JSON."""
        
        # Check if Gemini client returned a parse error response
        if isinstance(response, dict) and "parse_error" in response and "raw_text" in response:
            logger.warning(f"⚠️ Gemini client JSON parse error: {response['parse_error']}")
            logger.info("🔄 Attempting to fix raw JSON response...")
            
            # Extract the raw text and try to fix it
            raw_text = response["raw_text"]
            fixed_response = self._fix_json_response(raw_text)
            
            try:
                import json
                parsed = json.loads(fixed_response)
                logger.info("✅ Successfully fixed JSON response")
                return self._parse_unified_response(parsed)
            except Exception as fix_error:
                logger.warning(f"⚠️ JSON fix failed: {fix_error}")
                logger.info("🆘 Using fallback results due to unfixable JSON")
                return self._create_fallback_results(original_text, category)
        
        # Normal parsing attempt
        try:
            return self._parse_unified_response(response)
        except Exception as e:
            logger.warning(f"⚠️ JSON parsing failed: {e}")
            logger.info("🔄 Attempting to fix JSON response...")
            
            # Try to fix common JSON issues if response is a string
            if isinstance(response, str):
                fixed_response = self._fix_json_response(response)
                try:
                    import json
                    parsed = json.loads(fixed_response)
                    return self._parse_unified_response(parsed)
                except:
                    logger.warning("⚠️ JSON fix failed, using fallback results")
            
            return self._create_fallback_results(original_text, category)
    
    def _fix_json_response(self, response_str: str) -> str:
        """Attempt to fix common JSON formatting issues."""
        try:
            logger.info(f"🔧 Attempting to fix JSON response (length: {len(response_str)})")
            
            # Remove markdown code blocks if present
            cleaned = response_str.strip()
            if "```json" in cleaned:
                cleaned = cleaned.split("```json")[1].split("```")[0].strip()
            elif "```" in cleaned:
                # Find content between code blocks
                parts = cleaned.split("```")
                for i, part in enumerate(parts):
                    if part.strip().startswith("{"):
                        cleaned = part.strip()
                        break
            
            logger.info(f"🔧 After markdown removal: {cleaned[:200]}...")
            
            # Try to find the main JSON object
            start_idx = cleaned.find('{')
            if start_idx != -1:
                cleaned = cleaned[start_idx:]
                
            # Fix unterminated strings by finding the last complete JSON structure
            import json
            
            # Try the full response first
            try:
                json.loads(cleaned)
                logger.info("✅ JSON is already valid")
                return cleaned
            except json.JSONDecodeError as e:
                logger.info(f"🔧 JSON error at position {e.pos}: {e.msg}")
                
                # Try to truncate at the error position and add closing braces
                if e.pos < len(cleaned):
                    truncated = cleaned[:e.pos]
                    
                    # Count open braces and brackets to add proper closures
                    open_braces = truncated.count('{') - truncated.count('}')
                    open_brackets = truncated.count('[') - truncated.count(']')
                    
                    # Add missing closures
                    for _ in range(open_brackets):
                        truncated += ']'
                    for _ in range(open_braces):
                        truncated += '}'
                    
                    try:
                        json.loads(truncated)
                        logger.info("✅ Fixed JSON by truncating and adding closures")
                        return truncated
                    except:
                        pass
                
                # Try line-by-line truncation
                lines = cleaned.split('\n')
                for i in range(len(lines)-1, -1, -1):
                    try:
                        partial = '\n'.join(lines[:i+1]).strip()
                        if partial.endswith('}') or partial.endswith('}]'):
                            json.loads(partial)
                            logger.info(f"✅ Fixed JSON by truncating to line {i+1}")
                            return partial
                    except:
                        continue
            
            logger.warning("⚠️ Could not fix JSON, returning original")
            return response_str
            
        except Exception as e:
            logger.warning(f"⚠️ JSON fix attempt failed: {e}")
            return response_str
    
    def _create_fallback_results(self, text: str, category: str) -> Dict[str, Any]:
        """Create fallback results when JSON parsing fails."""
        logger.info("🆘 Creating fallback results due to parsing failure")
        
        # Basic entity extraction
        entities = []
        words = text.split()
        
        # Look for dates
        import re
        date_patterns = [
            r'\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b',
            r'\b\d{4}[/-]\d{1,2}[/-]\d{1,2}\b',
            r'\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\w*\s+\d{1,2},?\s*\d{2,4}\b'
        ]
        
        for pattern in date_patterns:
            dates = re.findall(pattern, text, re.IGNORECASE)
            for date in dates:
                entities.append(Entity(
                    type="DATE",
                    value=date,
                    confidence=0.8,
                    context=None,
                    normalized_value=None,
                    position=None
                ))
        
        # Look for amounts
        amount_pattern = r'(?:Rs\.?|₹)\s*[\d,]+(?:\.\d{2})?'
        amounts = re.findall(amount_pattern, text, re.IGNORECASE)
        for amount in amounts:
            entities.append(Entity(
                type="AMOUNT",
                value=amount,
                confidence=0.8,
                context=None,
                normalized_value=None,
                position=None
            ))
        
        # Basic key information
        key_info = KeyInformation(
            primary_subject=f"{category} document processing",
            action_required=True,
            deadline=None,
            responsible_party=None
        )
        
        # Basic priority assessment
        priority_score = 5  # Default medium
        if any(word in text.lower() for word in ['urgent', 'critical', 'immediate', 'emergency']):
            priority_score = 8
        elif any(word in text.lower() for word in ['important', 'priority', 'asap']):
            priority_score = 7
        
        priority_result = PriorityResult(
            priority_score=priority_score,
            priority_level="HIGH" if priority_score >= 7 else "MEDIUM" if priority_score >= 5 else "LOW",
            reasoning="Fallback priority assessment due to JSON parsing failure",
            urgency_factors=[],
            deadline_detected=None,
            action_required=True,
            recommended_routing=[],
            escalation_needed=False
        )
        
        # Basic summary
        summary_result = SummaryResult(
            executive_summary=f"Document processed successfully with fallback analysis. Category: {category}",
            key_points=[f"Document contains {len(words)} words", f"Category: {category}", "Processed with fallback method"],
            action_items=[],
            important_dates=[]
        )
        
        # Build extraction result
        extraction_result = ExtractionResult(
            entities=entities,
            summary=f"Fallback processing completed for {category} document",
            key_information=key_info
        )
        
        logger.info(f"🆘 Fallback results: {len(entities)} entities, priority {priority_score}/10")
        
        return {
            "extraction_result": extraction_result,
            "priority_result": priority_result,
            "summary_result": summary_result
        }

    def _parse_unified_response(self, response: Dict[str, Any]) -> Dict[str, Any]:
        """Parse the unified response into separate result objects."""
        
        logger.info(f"🔍 Parsing unified response with keys: {list(response.keys()) if isinstance(response, dict) else 'Not a dict'}")
        
        # Extract entities
        raw_entities = response.get("entities", [])
        logger.info(f"📊 Found {len(raw_entities)} raw entities")
        entities = []
        
        for raw_entity in raw_entities:
            if not isinstance(raw_entity, dict):
                continue
                
            entity_type = raw_entity.get("type", "").upper()
            value = raw_entity.get("value", "")
            
            if not value or not entity_type:
                continue
            
            entity = Entity(
                type=entity_type,
                value=value,
                confidence=float(raw_entity.get("confidence", 0.85)),
                context=raw_entity.get("context"),
                normalized_value=raw_entity.get("normalized_value"),
                position=raw_entity.get("position")
            )
            entities.append(entity)
        
        logger.info(f"   📊 Extracted {len(entities)} entities")
        
        # Extract key information
        key_info_raw = response.get("key_information", {})
        key_info = KeyInformation(
            primary_subject=key_info_raw.get("primary_subject"),
            action_required=bool(key_info_raw.get("action_required", False)),
            deadline=key_info_raw.get("deadline"),
            responsible_party=key_info_raw.get("responsible_party")
        )
        
        # Extract priority with robust error handling
        priority_raw = response.get("priority", {})
        
        try:
            # Parse urgency factors
            urgency_factors = []
            for uf_raw in priority_raw.get("urgency_factors", []):
                if isinstance(uf_raw, dict):
                    try:
                        urgency_factors.append(UrgencyFactor(
                            factor=uf_raw.get("factor", ""),
                            weight=float(uf_raw.get("weight", 0.5)),
                            evidence=uf_raw.get("evidence")
                        ))
                    except Exception as e:
                        logger.warning(f"   ⚠️ Skipping invalid urgency factor: {e}")
                elif isinstance(uf_raw, str):
                    # Handle legacy string format
                    urgency_factors.append(UrgencyFactor(
                        factor=uf_raw,
                        weight=0.5,
                        evidence=None
                    ))
            
            priority_result = PriorityResult(
                priority_score=int(priority_raw.get("score", 5)),
                priority_level=priority_raw.get("level", "MEDIUM"),
                reasoning=priority_raw.get("reasoning", ""),
                urgency_factors=urgency_factors,
                deadline_detected=priority_raw.get("deadline"),
                action_required=bool(priority_raw.get("action_required", False)),
                recommended_routing=priority_raw.get("recommended_routing", []),
                escalation_needed=bool(priority_raw.get("escalation_needed", False))
            )
        except Exception as e:
            logger.error(f"   ❌ Priority parsing failed: {e}")
            raise  # Re-raise to fail fast during testing
        
        logger.info(f"   ⚡ Priority: {priority_result.priority_score}/10 ({priority_result.priority_level})")
        
        # Extract summary with robust error handling
        summary_raw = response.get("summary", {})
        
        try:
            action_items = []
            for action_raw in summary_raw.get("action_items", []):
                if isinstance(action_raw, dict):
                    try:
                        action = ActionItem(
                            action=action_raw.get("action", ""),
                            priority=action_raw.get("priority", "MEDIUM"),
                            deadline=action_raw.get("deadline"),
                            assignee=action_raw.get("assignee")  # Fixed: was assigned_to
                        )
                        action_items.append(action)
                    except Exception as e:
                        logger.warning(f"   ⚠️ Skipping invalid action item: {e}")
            
            summary_result = SummaryResult(
                executive_summary=summary_raw.get("executive_summary", ""),
                key_points=summary_raw.get("key_points", []),
                action_items=action_items,
                important_dates=[]  # Fixed: SummaryResult expects this, not word_count
            )
        except Exception as e:
            logger.error(f"   ❌ Summary parsing failed: {e}")
            raise  # Re-raise to fail fast during testing
        
        logger.info(f"   📝 Summary: {len(summary_result.key_points)} key points, {len(action_items)} actions")
        
        # Build extraction result
        extraction_result = ExtractionResult(
            entities=entities,
            summary=summary_raw.get("executive_summary"),
            key_information=key_info
        )
        
        return {
            "extraction_result": extraction_result,
            "priority_result": priority_result,
            "summary_result": summary_result
        }


# Singleton instance
_unified_pipeline: Optional[UnifiedAIPipeline] = None

def get_unified_pipeline() -> UnifiedAIPipeline:
    """Get unified AI pipeline singleton."""
    global _unified_pipeline
    if not _unified_pipeline:
        _unified_pipeline = UnifiedAIPipeline()
    return _unified_pipeline
