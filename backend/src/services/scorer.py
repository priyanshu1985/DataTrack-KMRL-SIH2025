"""
Priority Scoring Service.
Calculates document priority based on content, urgency, and context.
"""

import logging
import re
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta

from ..models.gemini_client import get_gemini_client
from ..config.prompts import get_prompt
from ..config.settings import KMRLConstants
from ..schemas.responses import PriorityResult, UrgencyFactor

logger = logging.getLogger(__name__)


class ScorerService:
    """
    Priority scoring service using AI and rule-based analysis.

    Scoring factors:
    - Urgency keywords
    - Deadline proximity
    - Document category weight
    - Safety/compliance implications
    - Sender importance
    """

    # Category base weights (1-10)
    CATEGORY_WEIGHTS = {
        "SAFETY": 8,
        "REGULATORY": 7,
        "LEGAL": 7,
        "FINANCIAL": 6,
        "ENGINEERING": 5,
        "OPERATIONAL": 5,
        "MAINTENANCE": 4,
        "HR": 4,
    }

    # Performance optimizations
    USE_FAST_SCORING = False  # ❌ DISABLED: Force AI scoring always to expose rate limits
    AI_SCORING_THRESHOLD = 0  # ❌ DISABLED: Use AI for all scores (was 30)
    MAX_TEXT_LENGTH = 4000  # Reduced for faster AI processing
    AI_TIMEOUT = 30  # Timeout for AI requests

    # Enhanced keyword patterns for faster detection
    URGENCY_PATTERNS = [
        r'\b(urgent|critical|immediate|emergency|asap|rush)\b',
        r'\b(deadline|due date|expires?)\s*(on|by|before)?\s*\d',
        r'\b(priority|important)\s*(high|critical|urgent)\b'
    ]

    SAFETY_PATTERNS = [
        r'\b(safety|accident|incident|hazard|risk)\b',
        r'\b(fire|emergency|evacuation|injury)\b',
        r'\b(compliance|violation|non-compliance)\b'
    ]

    def __init__(self):
        self.gemini = get_gemini_client()
        self.high_urgency_keywords = set(KMRLConstants.HIGH_URGENCY_KEYWORDS)
        self.safety_keywords = set(KMRLConstants.SAFETY_KEYWORDS)

    async def score(
        self,
        text: str,
        category: Optional[str] = None,
        entities: Optional[Dict[str, Any]] = None,
        deadline_context: Optional[str] = None
    ) -> PriorityResult:
        """
        Calculate priority score for document.

        Args:
            text: Document text
            category: Document category
            entities: Pre-extracted entities
            deadline_context: Additional deadline information

        Returns:
            PriorityResult with score, level, and factors
        """
        # Step 1: Fast rule-based pre-scoring
        rule_score, rule_factors = self._enhanced_rule_based_scoring(
            text=text,
            category=category
        )

        # Performance optimization: Use AI only for complex cases
        use_ai_scoring = (
            not self.USE_FAST_SCORING or
            rule_score >= self.AI_SCORING_THRESHOLD or
            len(text) > 10000 or  # Complex documents
            any(keyword in text.lower() for keyword in ['legal', 'court', 'lawsuit'])  # Legal complexity
        )

        if use_ai_scoring:
            logger.info(f"Using AI scoring for complex document (rule_score: {rule_score})")
            # Step 2: AI-based analysis for complex cases
            ai_result = await self._ai_scoring(
                text=text,
                category=category,
                entities=entities
            )

            # Step 3: Combine scores (60% AI, 40% rules)
            ai_score = ai_result.get("priority_score", 5)
            final_score = int(round(ai_score * 0.6 + rule_score * 0.4))
            ai_factors = [
                UrgencyFactor(
                    factor=f.get("factor", ""),
                    weight=f.get("weight", 0.0),
                    evidence=f.get("evidence")
                )
                for f in ai_result.get("urgency_factors", [])
            ]
            all_factors = rule_factors + ai_factors
            reasoning = ai_result.get("reasoning")
            action_required = ai_result.get("action_required", False)
            deadline_detected = ai_result.get("deadline_detected")
        else:
            logger.info(f"Using fast rule-based scoring (score: {rule_score})")
            # Fast path: Use only rule-based scoring
            final_score = rule_score
            all_factors = rule_factors
            reasoning = "Rule-based priority assessment"
            action_required = rule_score >= 7
            deadline_detected = self._detect_deadline_fast(text)

        final_score = max(1, min(10, final_score))  # Clamp to 1-10

        # Determine priority level
        priority_level = self._score_to_level(final_score)

        # Determine routing
        routing = self._determine_routing(
            category=category,
            priority_level=priority_level,
            entities=entities
        )

        result = PriorityResult(
            priority_score=final_score,
            priority_level=priority_level,
            urgency_factors=all_factors,
            deadline_detected=deadline_detected,
            action_required=action_required,
            recommended_routing=routing,
            escalation_needed=final_score >= 9,
            reasoning=reasoning
        )

        logger.info(f"Priority score: {final_score}/10 ({priority_level})")

        return result

    def _enhanced_rule_based_scoring(
        self,
        text: str,
        category: Optional[str]
    ) -> tuple[int, List[UrgencyFactor]]:
        """
        Enhanced rule-based priority scoring with regex patterns for better performance.

        Returns:
            Tuple of (score, factors)
        """
        score = 5  # Base score
        factors = []
        text_lower = text.lower()

        # Factor 1: Category weight
        if category:
            category_weight = self.CATEGORY_WEIGHTS.get(category.upper(), 5)
            score = category_weight
            factors.append(UrgencyFactor(
                factor=f"Category: {category}",
                weight=0.4,
                evidence=f"Base weight: {category_weight}"
            ))

        # Factor 2: Enhanced urgency keyword detection with regex
        urgency_matches = 0
        for pattern in self.URGENCY_PATTERNS:
            matches = re.findall(pattern, text_lower, re.IGNORECASE)
            urgency_matches += len(matches)

        if urgency_matches > 0:
            urgency_boost = min(3, urgency_matches)
            score += urgency_boost
            factors.append(UrgencyFactor(
                factor="Urgency keywords detected",
                weight=0.3,
                evidence=f"Found {urgency_matches} urgency indicators"
            ))

        # Factor 3: Enhanced safety keyword detection
        safety_matches = 0
        for pattern in self.SAFETY_PATTERNS:
            matches = re.findall(pattern, text_lower, re.IGNORECASE)
            safety_matches += len(matches)

        if safety_matches > 0:
            safety_boost = min(2, safety_matches)
            score += safety_boost
            factors.append(UrgencyFactor(
                factor="Safety-related content",
                weight=0.2,
                evidence=f"Found {safety_matches} safety indicators"
            ))

        # Factor 4: Authority/sender importance
        authority_patterns = [
            r'\b(chief|director|secretary|minister|commissioner)\b',
            r'\b(government of|ministry of)\b',
            r'\b(order|directive|notice|circular)\b'
        ]

        authority_matches = 0
        for pattern in authority_patterns:
            if re.search(pattern, text_lower):
                authority_matches += 1

        if authority_matches > 0:
            score += min(2, authority_matches)
            factors.append(UrgencyFactor(
                factor="Authority document",
                weight=0.15,
                evidence=f"Government/official source indicators: {authority_matches}"
            ))

        # Factor 5: Fast deadline detection
        deadline_detected = self._detect_deadline_fast(text)
        if deadline_detected:
            score += 1
            factors.append(UrgencyFactor(
                factor="Deadline mentioned",
                weight=0.1,
                evidence="Date/deadline pattern detected"
            ))

        # Clamp score
        score = max(1, min(10, score))
        return score, factors

    def _detect_deadline_fast(self, text: str) -> Optional[str]:
        """Fast deadline detection using regex patterns."""
        deadline_patterns = [
            r'deadline[:\s]+(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})',
            r'due[:\s]+(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})',
            r'by\s+(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})',
            r'before\s+(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})',
            r'(\d{1,2}[-/]\d{1,2}[-/]\d{2,4}).*deadline',
            r'response.*required.*within\s+(\d+)\s+minutes?',
            r'urgent.*(\d+)\s+minutes?',
            r'immediate.*action.*required'
        ]

        text_lower = text.lower()
        for pattern in deadline_patterns:
            match = re.search(pattern, text_lower)
            if match:
                if match.groups():
                    return match.group(1)
                else:
                    return "immediate"
        return None

    async def _ai_scoring(
        self,
        text: str,
        category: Optional[str],
        entities: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Get AI-based priority analysis with performance optimizations."""
        # Truncate text more aggressively for performance
        truncated_text = text[:self.MAX_TEXT_LENGTH] if len(text) > self.MAX_TEXT_LENGTH else text

        # Build prompt
        prompt = get_prompt(
            "priority",
            document_text=truncated_text,
            category=category or "UNKNOWN",
            entities=str(entities) if entities else "Not extracted"
        )

        try:
            response = await self.gemini.generate_text(
                prompt=prompt,
                temperature=0.1,
                json_mode=True,
                timeout=self.AI_TIMEOUT
            )
            return response
        except TimeoutError as e:
            logger.warning(f"AI scoring timeout: {e}, using rule-based fallback")
            # Return safe fallback
            return {
                "priority_score": 6,  # Medium priority as safe default
                "urgency_factors": [],
                "action_required": False,
                "reasoning": "AI scoring timed out, used rule-based fallback"
            }
        except Exception as e:
            logger.warning(f"AI scoring failed, using fallback: {e}")
            return {
                "priority_score": 5,
                "urgency_factors": [],
                "action_required": False,
                "reasoning": f"AI scoring error: {str(e)}"
            }

    def _score_to_level(self, score: int) -> str:
        """Convert numeric score to priority level."""
        if score >= 9:
            return "CRITICAL"
        elif score >= 7:
            return "HIGH"
        elif score >= 4:
            return "MEDIUM"
        elif score >= 2:
            return "LOW"
        else:
            return "ROUTINE"

    def _determine_routing(
        self,
        category: Optional[str],
        priority_level: str,
        entities: Optional[Dict[str, Any]]
    ) -> List[str]:
        """Determine recommended routing based on document characteristics."""
        routing = []

        # Category-based routing
        category_routing = {
            "SAFETY": ["SAFETY_OFFICER", "OPERATIONS_MANAGER"],
            "REGULATORY": ["COMPLIANCE_OFFICER", "LEGAL"],
            "FINANCIAL": ["FINANCE_OFFICER"],
            "ENGINEERING": ["ENGINEERING_MANAGER"],
            "MAINTENANCE": ["MAINTENANCE_SUPERVISOR"],
            "HR": ["HR_MANAGER"],
            "LEGAL": ["LEGAL_OFFICER", "COMPLIANCE_OFFICER"],
            "OPERATIONAL": ["OPERATIONS_MANAGER"],
        }

        if category:
            routing.extend(category_routing.get(category.upper(), ["GENERAL_ADMIN"]))

        # Priority-based escalation
        if priority_level in ["CRITICAL", "HIGH"]:
            if "EXECUTIVE_DIRECTOR" not in routing:
                routing.append("EXECUTIVE_DIRECTOR")

        return routing[:3]  # Max 3 routing targets

    async def batch_score(
        self,
        documents: List[Dict[str, str]]
    ) -> List[PriorityResult]:
        """
        Score multiple documents.

        Args:
            documents: List of dicts with 'text' and optional 'category'

        Returns:
            List of PriorityResults
        """
        import asyncio

        tasks = [
            self.score(
                text=doc.get("text", ""),
                category=doc.get("category")
            )
            for doc in documents
        ]

        return await asyncio.gather(*tasks, return_exceptions=True)
