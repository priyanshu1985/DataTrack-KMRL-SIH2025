"""
Unit tests for translation service
Tests language detection, translation logic, and error handling
"""

import pytest
from unittest.mock import patch, MagicMock
from src.services.translation_service import (
    translate_ocr_blocks,
    detect_language_of_text,
    chunk_text,
    translate_chunk_with_cache,
    _TRANSLATION_CACHE
)


class TestLanguageDetection:
    """Test language detection functionality"""

    def test_detect_malayalam_text(self):
        """Test detection of Malayalam text"""
        malayalam_text = "ഇത് ഒരു മലയാളം വാചകമാണ്"
        result = detect_language_of_text(malayalam_text)
        assert result == "ml"

    def test_detect_english_text(self):
        """Test detection of English text"""
        english_text = "This is an English sentence with enough words for detection"
        result = detect_language_of_text(english_text)
        assert result == "en"

    def test_detect_short_text(self):
        """Test detection fails gracefully for very short text"""
        short_text = "Hi"
        result = detect_language_of_text(short_text)
        assert result == "unknown"

    def test_detect_empty_text(self):
        """Test detection handles empty text"""
        result = detect_language_of_text("")
        assert result == "unknown"


class TestTextChunking:
    """Test text chunking functionality"""

    def test_chunk_small_text(self):
        """Test that small text is not chunked"""
        text = "Small text that fits in one chunk"
        chunks = chunk_text(text, max_chars=1000)
        assert len(chunks) == 1
        assert chunks[0] == text

    def test_chunk_large_text(self):
        """Test that large text is properly chunked"""
        # Create text larger than chunk size
        paragraph = "This is a paragraph. " * 100  # ~2100 chars
        chunks = chunk_text(paragraph, max_chars=500)
        assert len(chunks) > 1
        for chunk in chunks:
            assert len(chunk) <= 500

    def test_chunk_preserves_paragraphs(self):
        """Test that chunking respects paragraph boundaries"""
        text = "Paragraph 1\n\nParagraph 2\n\nParagraph 3"
        chunks = chunk_text(text, max_chars=100)
        # Each paragraph should ideally be in separate chunks
        assert len(chunks) >= 1


class TestTranslationCaching:
    """Test translation caching mechanism"""

    def setUp(self):
        """Clear cache before each test"""
        _TRANSLATION_CACHE.clear()

    @patch('src.services.translation_service._google_translate_text')
    def test_cache_hit(self, mock_translate):
        """Test that repeated translations use cache"""
        mock_translate.return_value = "Translated text"

        # First call - should hit API
        result1, meta1 = translate_chunk_with_cache("Test text", engine="google")
        assert meta1["cache_hit"] is False
        assert mock_translate.called

        # Second call - should hit cache
        mock_translate.reset_mock()
        result2, meta2 = translate_chunk_with_cache("Test text", engine="google")
        assert meta2["cache_hit"] is True
        assert not mock_translate.called
        assert result1 == result2


class TestTranslateOCRBlocks:
    """Test main translation pipeline"""

    @patch('src.services.translation_service.detect_language_of_text')
    @patch('src.services.translation_service.translate_chunk_with_cache')
    def test_translate_malayalam_blocks(self, mock_translate_chunk, mock_detect):
        """Test translation of Malayalam OCR blocks"""
        mock_detect.return_value = "ml"
        mock_translate_chunk.return_value = (
            "Translated English text",
            {"engine": "google", "time_ms": 100, "cache_hit": False}
        )

        blocks = [{"text": "ഇത് മലയാളം ആണ്"}]
        result, meta = translate_ocr_blocks(blocks)

        assert meta["detected_lang"] == "ml"
        assert meta["should_translate"] is True
        assert result == "Translated English text"
        assert mock_translate_chunk.called

    @patch('src.services.translation_service.detect_language_of_text')
    @patch('src.services.translation_service.translate_chunk_with_cache')
    def test_skip_english_blocks(self, mock_translate_chunk, mock_detect):
        """Test that English text is not translated"""
        mock_detect.return_value = "en"

        blocks = [{"text": "This is English text"}]
        result, meta = translate_ocr_blocks(blocks)

        assert meta["detected_lang"] == "en"
        assert meta["should_translate"] is False
        assert result == "This is English text"
        assert not mock_translate_chunk.called

    @patch('src.services.translation_service.detect_language_of_text')
    @patch('src.services.translation_service.translate_chunk_with_cache')
    def test_skip_unknown_language(self, mock_translate_chunk, mock_detect):
        """Test that unknown language text is not translated"""
        mock_detect.return_value = "unknown"

        blocks = [{"text": "???"}]
        result, meta = translate_ocr_blocks(blocks)

        assert meta["detected_lang"] == "unknown"
        assert meta["should_translate"] is False
        assert not mock_translate_chunk.called

    def test_empty_blocks(self):
        """Test handling of empty OCR blocks"""
        blocks = []
        result, meta = translate_ocr_blocks(blocks)

        assert result == ""
        assert meta["should_translate"] is False

    def test_multiple_blocks(self):
        """Test translation of multiple OCR blocks"""
        blocks = [
            {"text": "First block"},
            {"text": "Second block"},
            {"text": "Third block"}
        ]
        result, meta = translate_ocr_blocks(blocks)

        # Should join blocks with newlines
        assert "First block" in result
        assert "Second block" in result
        assert "Third block" in result


class TestErrorHandling:
    """Test error handling in translation service"""

    @patch('src.services.translation_service._google_translate_text')
    @patch('src.services.translation_service._self_hosted_translate_text')
    def test_fallback_on_google_failure(self, mock_self_hosted, mock_google):
        """Test fallback to self-hosted when Google fails"""
        mock_google.side_effect = Exception("Google API error")
        mock_self_hosted.return_value = "Translated by self-hosted"

        with patch('src.services.translation_service.FALLBACK_ON_ERROR', True):
            with patch('src.services.translation_service.TRANSLATE_ENGINE', 'google'):
                result, meta = translate_chunk_with_cache("Test text")
                assert result == "Translated by self-hosted"
                assert meta["engine"] == "self_hosted"

    @patch('src.services.translation_service._google_translate_text')
    def test_raise_on_no_fallback(self, mock_google):
        """Test that error is raised when fallback is disabled"""
        mock_google.side_effect = Exception("Google API error")

        with patch('src.services.translation_service.FALLBACK_ON_ERROR', False):
            with pytest.raises(Exception):
                translate_chunk_with_cache("Test text", engine="google")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
