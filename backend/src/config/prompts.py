"""
AI Prompts for document processing.
Optimized for Gemini 2.5 Flash with structured output.
"""

from typing import Dict

# Classification prompt with structured JSON output
CLASSIFICATION_PROMPT = """You are a document classifier for KMRL (Kochi Metro Rail Limited).
Analyze the following document and classify it accurately.

DOCUMENT TEXT:
{document_text}

CLASSIFICATION CATEGORIES:
- ENGINEERING: Technical documents, drawings, specifications, project reports
- MAINTENANCE: Maintenance schedules, repair logs, equipment manuals
- SAFETY: Safety reports, incident reports, compliance documents, audits
- FINANCIAL: Invoices, budgets, financial statements, purchase orders
- REGULATORY: Government correspondence, permits, licenses, legal notices
- HR: Employee documents, policies, announcements, training materials
- LEGAL: Contracts, agreements, legal correspondence
- OPERATIONAL: Operations manuals, procedures, schedules, daily reports

INSTRUCTIONS:
1. Analyze the document content carefully
2. Consider both English and Malayalam text
3. Identify the primary category and subcategory
4. Provide confidence score (0.0 to 1.0)
5. Extract key reasoning points

Return ONLY a valid JSON object with this exact structure:
{{
    "category": "CATEGORY_NAME",
    "subcategory": "specific document type",
    "confidence": 0.95,
    "reasoning": "Brief explanation of classification decision",
    "keywords_found": ["keyword1", "keyword2"],
    "language_detected": "en" or "ml" or "mixed"
}}"""


ENTITY_EXTRACTION_PROMPT = """You are a Named Entity Recognition (NER) system for KMRL (Kochi Metro Rail Limited) documents.
Your task is to extract ALL entities from the text below. Be thorough - extract every person name, date, amount, location, and organization you find.

DOCUMENT TEXT:
{document_text}

DOCUMENT CATEGORY: {category}

ENTITY TYPES (use these exact type names in uppercase):
- PERSON: Any human name (e.g., "R. SHAJI", "JITHIN K", "Anil Kumar")
- ORGANIZATION: Company names, departments, agencies (e.g., "KMRL", "Engineering Dept")
- DATE: Any date in any format (e.g., "14/09/2024", "18-09-2024", "September 2024")
- LOCATION: Places, metro stations, addresses (e.g., "ALUVA", "Kochi", "MG Road Station")
- AMOUNT: Money with or without currency (e.g., "Rs 450", "₹1,50,000", "450")
- DOCUMENT_ID: Reference/report numbers (e.g., "TECH", "RPT-2024-001")
- EQUIPMENT: Technical equipment, assets (e.g., "volt jump 214-248V", "transformer")
- PROJECT: Project names/codes

IMPORTANT RULES:
1. Extract EVERY entity you find, even if uncertain
2. Use UPPERCASE for the "type" field (PERSON, DATE, AMOUNT, etc.)
3. The "value" field must contain the exact text from the document
4. Set confidence between 0.7-1.0 based on certainty
5. If a word could be multiple types, include it multiple times with different types

EXAMPLE INPUT: "Report by R. SHAJI dated 14/09/2024 at ALUVA station. Cost Rs 450."
EXAMPLE OUTPUT:
```json
{{
  "entities": [
    {{"type": "PERSON", "value": "R. SHAJI", "confidence": 0.95, "context": "Report by R. SHAJI"}},
    {{"type": "DATE", "value": "14/09/2024", "confidence": 0.98, "context": "dated 14/09/2024"}},
    {{"type": "LOCATION", "value": "ALUVA", "confidence": 0.95, "context": "at ALUVA station"}},
    {{"type": "AMOUNT", "value": "Rs 450", "confidence": 0.98, "context": "Cost Rs 450"}}
  ],
  "summary": "Report by R. SHAJI about ALUVA station costing Rs 450.",
  "key_information": {{
    "primary_subject": "Station report",
    "action_required": false,
    "deadline": null,
    "responsible_party": "R. SHAJI"
  }}
}}
```

Now extract entities from the document above. Return ONLY valid JSON:"""


PRIORITY_SCORING_PROMPT = """You are a priority scoring system for KMRL documents.
Analyze the document and assign an appropriate priority score.

DOCUMENT TEXT:
{document_text}

CATEGORY: {category}
ENTITIES: {entities}

PRIORITY SCORING CRITERIA:
- CRITICAL (9-10): Emergency, safety incidents, legal deadlines, system failures
- HIGH (7-8): Urgent requests, compliance deadlines within 7 days, executive communications
- MEDIUM (4-6): Standard business requests, routine reports, general correspondence
- LOW (2-3): Informational documents, archives, non-time-sensitive items
- ROUTINE (1): General notices, newsletters, FYI documents

FACTORS TO CONSIDER:
1. Urgency keywords present
2. Deadline proximity (if mentioned)
3. Safety/compliance implications
4. Sender/recipient importance
5. Document category weight
6. Action required vs informational

Return ONLY a valid JSON object:
{{
    "priority_score": 7,
    "priority_level": "HIGH",
    "urgency_factors": [
        {{
            "factor": "factor description",
            "weight": 0.3,
            "evidence": "text excerpt"
        }}
    ],
    "deadline_detected": "2024-06-30 or null",
    "action_required": true,
    "recommended_routing": ["DEPARTMENT1", "DEPARTMENT2"],
    "escalation_needed": false,
    "reasoning": "Explanation of priority assignment"
}}"""


SUMMARIZATION_PROMPT = """You are a document summarization system for KMRL.
Create a concise, informative summary of the following document.

DOCUMENT TEXT:
{document_text}

CATEGORY: {category}
PRIORITY: {priority}

INSTRUCTIONS:
1. Create executive summary (2-3 sentences)
2. List key points (bullet format)
3. Identify action items if any
4. Note important dates/deadlines
5. Support both English and Malayalam content

Return ONLY a valid JSON object:
{{
    "executive_summary": "2-3 sentence overview",
    "key_points": [
        "Key point 1",
        "Key point 2",
        "Key point 3"
    ],
    "action_items": [
        {{
            "action": "description",
            "assignee": "person/department if mentioned",
            "deadline": "date if mentioned"
        }}
    ],
    "important_dates": [
        {{
            "date": "2024-06-30",
            "description": "what this date represents"
        }}
    ],
    "document_language": "en/ml/mixed"
}}"""


OCR_ENHANCEMENT_PROMPT = """You are an OCR post-processing system.
Clean and enhance the following OCR-extracted text.

RAW OCR TEXT:
{ocr_text}

CONFIDENCE SCORE: {confidence}

INSTRUCTIONS:
1. Fix obvious OCR errors
2. Correct Malayalam character recognition issues
3. Preserve formatting where meaningful
4. Identify and mark uncertain sections
5. Do NOT add information not present in original

Return ONLY a valid JSON object:
{{
    "cleaned_text": "corrected and cleaned text",
    "corrections_made": [
        {{
            "original": "incorrect text",
            "corrected": "fixed text",
            "confidence": 0.9
        }}
    ],
    "uncertain_sections": [
        {{
            "text": "unclear portion",
            "position": "approximate location",
            "suggestion": "possible interpretation"
        }}
    ],
    "language_segments": [
        {{
            "language": "en/ml",
            "start_position": 0,
            "end_position": 100
        }}
    ],
    "quality_assessment": {{
        "overall_quality": "high/medium/low",
        "issues_found": ["list of quality issues"]
    }}
}}"""


def get_prompt(prompt_type: str, **kwargs) -> str:
    """Get formatted prompt by type with variable substitution."""
    prompts: Dict[str, str] = {
        "classification": CLASSIFICATION_PROMPT,
        "extraction": ENTITY_EXTRACTION_PROMPT,
        "priority": PRIORITY_SCORING_PROMPT,
        "summarization": SUMMARIZATION_PROMPT,
        "ocr_enhancement": OCR_ENHANCEMENT_PROMPT
    }

    template = prompts.get(prompt_type)
    if not template:
        raise ValueError(f"Unknown prompt type: {prompt_type}")

    return template.format(**kwargs)
