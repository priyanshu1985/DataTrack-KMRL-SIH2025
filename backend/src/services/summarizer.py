"""Document Summarization Service.
Generates executive summaries, key points, and action items.
"""

import logging
import re
from typing import Optional, List, Tuple
from collections import Counter

from ..models.gemini_client import get_gemini_client
from ..config.prompts import get_prompt
from ..schemas.responses import SummaryResult, ActionItem, ImportantDate

logger = logging.getLogger(__name__)


class SummarizerService:
    """
    Document summarization service using Gemini AI.

    Generates:
    - Executive summary
    - Key points
    - Action items
    - Important dates
    """

    # Performance optimization settings
    USE_EXTRACTIVE_FOR_LOW_PRIORITY = False  # ❌ DISABLED: Force AI summarization always
    MAX_TEXT_LENGTH = 4000  # Reduced from 10000 for performance
    AI_TIMEOUT = 30  # Increased to match scorer timeout

    # Action item patterns for fast extraction
    ACTION_PATTERNS = [
        r'(?:must|should|need to|required to|shall)\s+([^.!?]+[.!?])',
        r'action\s*(?:item|required)?[:\s]*([^.!?]+[.!?])',
        r'(?:implement|execute|complete|finish|deliver)\s+([^.!?]+[.!?])',
        r'deadline[:\s]+([^.!?]+[.!?])',
        r'by\s+\d{1,2}[-/]\d{1,2}[-/]\d{2,4}[:\s]*([^.!?]+[.!?])'
    ]

    # Key information patterns
    KEY_PATTERNS = [
        r'important[:\s]*([^.!?]+[.!?])',
        r'note[:\s]*([^.!?]+[.!?])',
        r'attention[:\s]*([^.!?]+[.!?])',
        r'summary[:\s]*([^.!?]+[.!?])'
    ]

    def __init__(self):
        self.gemini = get_gemini_client()

    async def summarize(
        self,
        text: str,
        category: Optional[str] = None,
        priority: Optional[int] = None,
        max_length: int = 300,  # Reduced default for performance
        include_action_items: bool = True
    ) -> SummaryResult:
        """
        Generate document summary with performance optimizations.

        Args:
            text: Document text
            category: Document category
            priority: Priority score (1-10)
            max_length: Maximum summary length
            include_action_items: Whether to extract action items

        Returns:
            SummaryResult with summary, key points, and action items
        """
        # Performance optimization: Use extractive summarization for low-priority docs
        use_extractive = (
            self.USE_EXTRACTIVE_FOR_LOW_PRIORITY and
            priority is not None and
            priority < 5
        )

        if use_extractive:
            logger.info(f"Using fast extractive summarization for priority {priority}")
            return await self._extractive_summarize(
                text=text,
                category=category,
                max_length=max_length,
                include_action_items=include_action_items
            )

        # AI-based summarization for important documents
        logger.info(f"Using AI summarization for priority {priority}")

        # Truncate for context limits (reduced for performance)
        truncated_text = text[:self.MAX_TEXT_LENGTH] if len(text) > self.MAX_TEXT_LENGTH else text

        # Build prompt
        prompt = get_prompt(
            "summarization",
            document_text=truncated_text,
            category=category or "UNKNOWN",
            priority=priority or "Not scored"
        )

        # ❌ FALLBACK DISABLED: Fail hard if AI unavailable
        response = await self.gemini.generate_text(
            prompt=prompt,
            temperature=0.3,  # Slightly higher for creative summarization
            json_mode=True,
            timeout=self.AI_TIMEOUT  # Add timeout for performance
        )

        # Parse action items
        action_items = []
        if include_action_items:
            for item in response.get("action_items", []):
                action_items.append(ActionItem(
                    action=item.get("action", ""),
                    assignee=item.get("assignee"),
                    deadline=item.get("deadline"),
                    priority=item.get("priority")
                ))

        # Parse important dates
        important_dates = [
            ImportantDate(
                date=date.get("date", ""),
                description=date.get("description", "")
            )
            for date in response.get("important_dates", [])
        ]

        # Truncate summary if needed
        executive_summary = response.get("executive_summary", "")
        if len(executive_summary) > max_length:
            executive_summary = executive_summary[:max_length - 3] + "..."

        result = SummaryResult(
            executive_summary=executive_summary,
            key_points=response.get("key_points", [])[:5],  # Reduced to 5 for performance
            action_items=action_items,
            important_dates=important_dates,
            document_language=response.get("document_language", "en")
        )

        logger.info(f"Generated summary with {len(result.key_points)} key points, {len(action_items)} actions")

        return result

    async def _extractive_summarize(
        self,
        text: str,
        category: Optional[str] = None,
        max_length: int = 300,
        include_action_items: bool = True
    ) -> SummaryResult:
        """Fast extractive summarization using rule-based methods."""

        # Extract key sentences using importance scoring
        sentences = self._extract_sentences(text)
        scored_sentences = self._score_sentences(sentences, category)

        # Get top sentences for summary
        top_sentences = sorted(scored_sentences, key=lambda x: x[1], reverse=True)[:3]
        executive_summary = " ".join([sent[0] for sent in top_sentences])

        # Truncate if too long
        if len(executive_summary) > max_length:
            executive_summary = executive_summary[:max_length - 3] + "..."

        # Extract key points using pattern matching
        key_points = self._extract_key_points(text)[:5]

        # Extract action items if requested
        action_items = []
        if include_action_items:
            action_items = self._extract_action_items_fast(text)

        # Extract important dates
        important_dates = self._extract_dates(text)

        result = SummaryResult(
            executive_summary=executive_summary,
            key_points=key_points,
            action_items=action_items,
            important_dates=important_dates,
            document_language="en"
        )

        logger.info(f"Extractive summary: {len(key_points)} points, {len(action_items)} actions")
        return result

    def _extract_sentences(self, text: str) -> List[str]:
        """Extract sentences from text."""
        # Simple sentence splitting
        sentences = re.split(r'[.!?]+', text)
        return [s.strip() for s in sentences if len(s.strip()) > 10]

    def _score_sentences(self, sentences: List[str], category: Optional[str]) -> List[Tuple[str, float]]:
        """Score sentences by importance."""
        scored = []

        # Keywords that indicate importance
        important_words = {
            'important', 'critical', 'urgent', 'deadline', 'required', 'must',
            'shall', 'decision', 'approval', 'action', 'implement', 'complete'
        }

        # Category-specific keywords
        category_keywords = {
            'SAFETY': {'safety', 'risk', 'hazard', 'accident', 'emergency'},
            'FINANCIAL': {'budget', 'cost', 'amount', 'payment', 'fund'},
            'REGULATORY': {'compliance', 'regulation', 'law', 'policy'}
        }

        keywords = important_words.copy()
        if category and category.upper() in category_keywords:
            keywords.update(category_keywords[category.upper()])

        for sentence in sentences:
            score = 0.0
            words = sentence.lower().split()

            # Score based on keyword presence
            for word in words:
                if word in keywords:
                    score += 1.0

            # Boost for sentence length (not too short, not too long)
            if 50 <= len(sentence) <= 150:
                score += 0.5

            # Boost for numbers/dates (often important)
            if re.search(r'\d', sentence):
                score += 0.3

            scored.append((sentence, score))

        return scored

    def _extract_key_points(self, text: str) -> List[str]:
        """Extract key points using pattern matching."""
        key_points = []
        text_lower = text.lower()

        for pattern in self.KEY_PATTERNS:
            matches = re.findall(pattern, text_lower, re.IGNORECASE | re.DOTALL)
            for match in matches:
                cleaned = match.strip()
                if len(cleaned) > 10 and cleaned not in key_points:
                    key_points.append(cleaned)

        return key_points[:5]  # Limit to 5 key points

    def _extract_action_items_fast(self, text: str) -> List[ActionItem]:
        """Fast action item extraction using patterns."""
        action_items = []
        text_lower = text.lower()

        for pattern in self.ACTION_PATTERNS:
            matches = re.findall(pattern, text_lower, re.IGNORECASE | re.DOTALL)
            for match in matches:
                action = match.strip()
                if len(action) > 10:
                    # Try to extract deadline
                    deadline = None
                    deadline_match = re.search(r'\d{1,2}[-/]\d{1,2}[-/]\d{2,4}', action)
                    if deadline_match:
                        deadline = deadline_match.group()

                    action_items.append(ActionItem(
                        action=action,
                        assignee=None,  # Would need more sophisticated parsing
                        deadline=deadline,
                        priority=None
                    ))

        return action_items[:10]  # Limit to 10 action items

    def _extract_dates(self, text: str) -> List[ImportantDate]:
        """Extract important dates from text."""
        dates = []

        # Pattern for dates with context
        date_pattern = r'(?:deadline|due|by|before|on)\s+(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})'
        matches = re.finditer(date_pattern, text, re.IGNORECASE)

        for match in matches:
            date = match.group(1)
            # Get surrounding context
            start = max(0, match.start() - 50)
            end = min(len(text), match.end() + 50)
            context = text[start:end].strip()

            dates.append(ImportantDate(
                date=date,
                description=context
            ))

        return dates[:5]  # Limit to 5 dates

    async def extract_action_items_only(
        self,
        text: str
    ) -> List[ActionItem]:
        """
        Extract only action items from document.

        Args:
            text: Document text

        Returns:
            List of ActionItems
        """
        result = await self.summarize(
            text=text,
            include_action_items=True
        )
        return result.action_items
