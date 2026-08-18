# src/services/translation_service.py
"""
Translation helper for Malayalam -> English translation in the pipeline.
Usage:
    from src.services.translation_service import translate_ocr_blocks

    translated_text, translate_meta = translate_ocr_blocks(ocr_blocks)
"""
import os
import time
import math
import hashlib
import logging
from typing import List, Tuple, Dict, Any

# pip install google-cloud-translate==3.11.0 langdetect requests
try:
    from google.cloud import translate as gcloud_translate  # v3 client
except Exception:
    gcloud_translate = None

from langdetect import detect
import requests

logger = logging.getLogger("translation_service")

# Simple in-memory cache (process-lifetime). Replace with redis if you need persistence.
_TRANSLATION_CACHE: Dict[str, Dict[str, Any]] = {}

# Config - prefer env vars in deployment
TRANSLATE_ENGINE = os.getenv("TRANSLATE_ENGINE", "google")  # "google" or "self_hosted"
# For Google Cloud Translation (v3): set GOOGLE_APPLICATION_CREDENTIALS env var to your service account json
GOOGLE_PROJECT_ID = os.getenv("GOOGLE_PROJECT_ID", "")
SELF_HOSTED_URL = os.getenv("SELF_HOSTED_TRANSLATE_URL", "http://localhost:5000/translate")
# max chars per chunk (tune for your provider)
MAX_CHUNK_CHARS = int(os.getenv("TRANSLATE_MAX_CHUNK_CHARS", "3000"))
# Whether to automatically fallback to alternate engine on failure
FALLBACK_ON_ERROR = os.getenv("TRANSLATE_FALLBACK_ON_ERROR", "true").lower() == "true"

# ----------------------------
# Utility functions
# ----------------------------
def _hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def _cache_set(key: str, value: Any):
    _TRANSLATION_CACHE[key] = {"value": value, "ts": time.time()}

def _cache_get(key: str):
    item = _TRANSLATION_CACHE.get(key)
    return item["value"] if item else None

def detect_language_of_text(text: str) -> str:
    """
    Lightweight language detection. Returns ISO 2-letter code (e.g. 'ml' or 'en').
    NOTE: langdetect requires reasonably sized text. For very short text, we fallback to 'unknown'.
    """
    try:
        # Skip detection for very short text (< 20 chars)
        if len(text.strip()) < 20:
            logger.warning("Text too short for reliable language detection")
            return "unknown"
        # langdetect returns 'ml' for Malayalam
        detected = detect(text)
        logger.info(f"Detected language: {detected}")
        return detected
    except Exception as e:
        logger.warning(f"Language detection failed: {e}")
        return "unknown"

def chunk_text(text: str, max_chars: int = MAX_CHUNK_CHARS) -> List[str]:
    """Split by paragraphs/sentences into chunks not exceeding max_chars."""
    paragraphs = [p.strip() for p in text.splitlines() if p.strip()]
    chunks = []
    cur = ""
    for p in paragraphs:
        if len(cur) + 1 + len(p) <= max_chars:
            cur = (cur + "\n" + p) if cur else p
        else:
            if cur:
                chunks.append(cur)
            if len(p) <= max_chars:
                cur = p
            else:
                # paragraph longer than max -> split by rough windows
                for i in range(0, len(p), max_chars):
                    chunks.append(p[i : i + max_chars])
                cur = ""
    if cur:
        chunks.append(cur)
    return chunks

# ----------------------------
# Translation calls
# ----------------------------
# RETRY REMOVED: Prevents cascading failures and quota exhaustion
def _google_translate_text(text: str, source_language: str = "auto", target_language: str = "en") -> str:
    """
    Uses Google Cloud Translation (v3). Requires GOOGLE_APPLICATION_CREDENTIALS env var.
    """
    if gcloud_translate is None:
        raise RuntimeError("google-cloud-translate package is not available")

    # Use text translation with the TranslationServiceClient
    client = gcloud_translate.TranslationServiceClient()
    parent = f"projects/{GOOGLE_PROJECT_ID}/locations/global" if GOOGLE_PROJECT_ID else "projects/unknown/locations/global"
    response = client.translate_text(
        request={
            "parent": parent,
            "contents": [text],
            "mime_type": "text/plain",
            "source_language_code": source_language if source_language != "auto" else "",
            "target_language_code": target_language,
        }
    )
    # translate_text returns a list of translations
    if not response.translations:
        raise RuntimeError("Google translation returned empty")
    return response.translations[0].translated_text

# RETRY REMOVED: Prevents connection timeout loops when self-hosted server is unavailable
def _self_hosted_translate_text(text: str, source_language: str = "ml", target_language: str = "en") -> str:
    """
    POSTs to a self hosted translation service with JSON: { "text": "...", "source": "ml", "target": "en" }
    Expect response JSON: { "translated_text": "..." }.
    Implement your local server to comply with this contract (or adapt this function).
    """
    payload = {"text": text, "source": source_language, "target": target_language}
    r = requests.post(SELF_HOSTED_URL, json=payload, timeout=20)
    r.raise_for_status()
    data = r.json()
    if "translated_text" not in data:
        raise RuntimeError("self-hosted translate returned unexpected payload")
    return data["translated_text"]

def translate_chunk_with_cache(chunk_text: str, engine: str = TRANSLATE_ENGINE) -> Tuple[str, Dict[str, Any]]:
    """
    Translate a chunk and return (translated_text, meta)
    meta contains: engine, time_ms, cache_hit (bool)
    """
    key = f"translate:{engine}:{_hash(chunk_text)}"
    cached = _cache_get(key)
    if cached:
        return cached["value"], {"engine": engine, "time_ms": 0, "cache_hit": True}

    start = time.time()
    translated = None
    used_engine = engine
    
    # NO FALLBACK - fail fast for debugging
    if engine == "google":
        translated = _google_translate_text(chunk_text)
    else:
        translated = _self_hosted_translate_text(chunk_text)

    elapsed_ms = int((time.time() - start) * 1000)
    # cache result
    _cache_set(key, {"value": translated, "ts": time.time()})
    return translated, {"engine": used_engine, "time_ms": elapsed_ms, "cache_hit": False}

# ----------------------------
# Public veneer for your pipeline
# ----------------------------
def translate_ocr_blocks(ocr_blocks: List[Dict[str, Any]]) -> Tuple[str, Dict[str, Any]]:
    """
    Accepts OCR output as a list of blocks with 'text' keys (and optional bbox/confidence).
    Decides whether to translate to English (if Malayalam detected), performs chunking + translation,
    and returns (final_translated_text, metadata)
    metadata contains timing and per-chunk engine/time info.
    """
    # ⚡ OPTIMIZATION: Skip join overhead for single-block case (most common)
    if len(ocr_blocks) == 1 and ocr_blocks[0].get("text"):
        raw_text = ocr_blocks[0]["text"].strip()
    else:
        # join OCR blocks intelligently (preserve newlines)
        raw_text = "\n".join(b.get("text", "").strip() for b in ocr_blocks if b.get("text"))
    
    metadata = {
        "detected_lang": None,
        "should_translate": False,
        "total_time_ms": 0,
        "chunks": [],
        "engine_preference": TRANSLATE_ENGINE,
    }

    if not raw_text.strip():
        return "", metadata

    # Check if translation is disabled
    if TRANSLATE_ENGINE == "disabled":
        logger.info("Translation is disabled in configuration - skipping")
        metadata["detected_lang"] = "disabled"
        metadata["should_translate"] = False
        return raw_text, metadata

    # quick language detection
    try:
        detected = detect_language_of_text(raw_text)
    except Exception:
        detected = "unknown"
    metadata["detected_lang"] = detected

    # decision: translate if Malayalam or non-English (you may tighten heuristics)
    # Only translate if specifically Malayalam - avoid translating unknown/other languages
    should_translate = detected == "ml"

    # Log the decision
    if detected == "ml":
        logger.info("Malayalam detected - will translate to English")
    elif detected == "en":
        logger.info("English detected - skipping translation")
    elif detected == "unknown":
        logger.warning("Unknown language - skipping translation (text may be too short)")
    else:
        logger.info(f"Language {detected} detected - skipping translation (only Malayalam is translated)")

    metadata["should_translate"] = should_translate

    if not should_translate:
        metadata["total_time_ms"] = 0
        return raw_text, metadata

    # ⚡ OPTIMIZATION: Skip chunking overhead if text is small enough
    t0 = time.time()
    if len(raw_text) <= MAX_CHUNK_CHARS:
        # Single API call - no chunking needed
        try:
            translated, info = translate_chunk_with_cache(raw_text, engine=TRANSLATE_ENGINE)
        except Exception as exc:
            logger.exception("Translation failed: %s", exc)
            raise
        metadata["chunks"].append({ "index": 0, "chars": len(raw_text), **info })
        metadata["total_time_ms"] = int((time.time() - t0) * 1000)
        return translated, metadata
    else:
        # Text too large - need to chunk
        chunks = chunk_text(raw_text, max_chars=MAX_CHUNK_CHARS)
        translated_chunks = []
        for idx, ch in enumerate(chunks):
            try:
                translated, info = translate_chunk_with_cache(ch, engine=TRANSLATE_ENGINE)
            except Exception as exc:
                logger.exception("Translation failed for chunk %d: %s", idx, exc)
                raise
            metadata["chunks"].append({ "index": idx, "chars": len(ch), **info })
            translated_chunks.append(translated)
        metadata["total_time_ms"] = int((time.time() - t0) * 1000)
        final_text = "\n\n".join(translated_chunks)
        return final_text, metadata

# ----------------------------
# Convenience: adapt input format from common OCR outputs
# ----------------------------
def translate_ocr_text_blocks_to_english(ocr_output) -> Tuple[str, Dict[str, Any]]:
    """
    Accepts common OCR outputs:
      - list of {"text": "...", "bbox": ..., "confidence": ...}
      - or dict with pages -> blocks
    Normalizes and calls translate_ocr_blocks.
    """
    blocks = []
    if isinstance(ocr_output, dict) and "pages" in ocr_output:
        for p in ocr_output["pages"]:
            for b in p.get("blocks", []):
                blocks.append({"text": b.get("text","")})
    elif isinstance(ocr_output, list):
        for b in ocr_output:
            if isinstance(b, dict):
                blocks.append({"text": b.get("text","")})
            else:
                blocks.append({"text": str(b)})
    else:
        blocks.append({"text": str(ocr_output)})
    return translate_ocr_blocks(blocks)
