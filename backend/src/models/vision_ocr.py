"""
Vision OCR Service.
Extracts text from images and PDFs using Google Vision API and Gemini.
"""

import base64
import logging
from typing import Optional, List, Dict, Any, Tuple
import io
import asyncio

from ..models.gemini_client import get_gemini_client
from ..config.prompts import get_prompt
from ..config.settings import get_settings
from ..schemas.responses import OCRResult

logger = logging.getLogger(__name__)


class VisionOCRService:
    """
    OCR service combining Google Cloud Vision and Gemini Vision.

    Features:
    - PDF to text extraction
    - Image OCR with multi-language support
    - AI-enhanced text correction
    - Quality assessment
    """

    # Performance optimization settings
    ENABLE_PARALLEL_PAGES = True  # Process PDF pages in parallel
    MAX_CONCURRENT_PAGES = 4  # Maximum concurrent page processing
    FAST_MODE_DPI = 150  # Reduced DPI for faster processing
    NORMAL_MODE_DPI = 200  # Normal DPI
    MAX_PAGES_LIMIT = 15  # Limit pages for very large PDFs
    SKIP_ENHANCEMENT_FOR_HIGH_CONFIDENCE = 0.95  # Skip AI enhancement if confidence > 95%
    CACHE_OCR_RESULTS = True  # Enable result caching

    def __init__(self):
        self.settings = get_settings()
        self.gemini = get_gemini_client()
        self._vision_client = None
        self._ocr_cache = {}  # Simple in-memory cache
        self._vision_init_attempted = False

    @property
    def vision_client(self):
        """Lazy-load Google Cloud Vision client with fast initialization."""
        if not self._vision_init_attempted and self.settings.VISION_API_ENABLED:
            self._vision_init_attempted = True
            import time
            init_start = time.time()
            
            try:
                from google.cloud import vision
                logger.info("🔍 Initializing Google Vision client...")
                
                # Client auto-detects credentials from GOOGLE_APPLICATION_CREDENTIALS env var
                self._vision_client = vision.ImageAnnotatorClient()
                
                init_time = time.time() - init_start
                logger.info(f"✅ Google Vision client initialized successfully in {init_time:.2f}s")
            except Exception as e:
                init_time = time.time() - init_start
                logger.warning(f"❌ Vision API initialization failed after {init_time:.2f}s: {e}")
                self._vision_client = None
                
        return self._vision_client

    async def process(
        self,
        image_base64: Optional[str] = None,
        image_url: Optional[str] = None,
        file_type: str = "pdf",
        enhance_text: bool = False,  # ❌ DISABLED: Gemini enhancement to save API calls
        language_hints: List[str] = None,
        fast_mode: bool = False  # New parameter for performance optimization
    ) -> OCRResult:
        """
        Process image/PDF and extract text with performance optimizations.

        Args:
            image_base64: Base64 encoded image data
            image_url: URL to image file
            file_type: File type (pdf, png, jpg, etc.)
            enhance_text: Apply AI enhancement to OCR output
            language_hints: Expected languages
            fast_mode: Use faster processing with reduced quality

        Returns:
            OCRResult with extracted text and metadata
        """
        language_hints = language_hints or ["en", "ml"]

        # Check cache if enabled
        cache_key = None
        if self.CACHE_OCR_RESULTS and image_base64:
            import hashlib
            # Hash first 1000 chars for speed (unique enough for cache)
            cache_key = hashlib.md5(image_base64[:1000].encode()).hexdigest()
            if cache_key in self._ocr_cache:
                logger.info("📦 OCR cache hit")
                return self._ocr_cache[cache_key]

        # Get image data
        image_data = await self._get_image_data(image_base64, image_url)

        if not image_data:
            raise ValueError("No image data provided")

        logger.info(f"📄 Processing {file_type.upper()} file ({len(image_data)} bytes)")
        if fast_mode:
            logger.info("⚡ Fast mode enabled - optimizing for speed")

        # Determine MIME type
        mime_type = self._get_mime_type(file_type)

        extracted_text = ""
        confidence = 0.0
        quality_issues = []
        page_count = 1

        # Handle PDF files specially - extract native text first, fallback to rasterized OCR
        if file_type.lower() == "pdf":
            # ⚡ Step 1: Fast direct text extraction if PDF has embedded digital text
            try:
                import fitz  # pymupdf
                pdf_doc = fitz.open(stream=image_data, filetype="pdf")
                page_count = len(pdf_doc)
                pdf_text_parts = []
                for p_idx in range(page_count):
                    p_text = pdf_doc[p_idx].get_text()
                    if p_text and p_text.strip():
                        pdf_text_parts.append(f"--- Page {p_idx + 1} ---\n{p_text.strip()}")
                
                if pdf_text_parts and len("\n".join(pdf_text_parts).strip()) > 30:
                    extracted_text = "\n\n".join(pdf_text_parts)
                    confidence = 0.98
                    logger.info(f"⚡ Fast PDF text extracted from {page_count} pages ({len(extracted_text)} chars)")
            except Exception as pdf_extract_err:
                logger.debug(f"Direct PDF text extraction failed: {pdf_extract_err}")

            # ⚡ Step 2: Fallback to page rasterization & Vision OCR if no digital text found
            if not extracted_text:
                logger.info("📑 Scanned/Image PDF detected - converting to images for OCR")
                try:
                    images, page_count = await self._convert_pdf_to_images(image_data, fast_mode=fast_mode)
                    logger.info(f"   Converted PDF to {len(images)} page image(s)")

                    # Process pages in parallel for better performance
                    if self.ENABLE_PARALLEL_PAGES and len(images) > 1:
                        all_text, confidence = await self._process_pages_parallel(
                            images, language_hints, quality_issues, fast_mode
                        )
                    else:
                        # Sequential processing for single page or if parallel is disabled
                        all_text = []
                        for idx, (page_image, page_mime) in enumerate(images):
                            logger.info(f"   Processing page {idx + 1}/{len(images)}...")
                            try:
                                page_text, page_conf = await self._process_single_image(
                                    page_image, page_mime, language_hints, quality_issues, fast_mode
                                )
                                if page_text:
                                    all_text.append(f"--- Page {idx + 1} ---\n{page_text}")
                                    confidence = max(confidence, page_conf) if confidence else page_conf
                            except Exception as e:
                                logger.warning(f"   Page {idx + 1} OCR failed: {e}")
                                quality_issues.append(f"Page {idx + 1} OCR failed: {str(e)}")

                    extracted_text = "\n\n".join(all_text) if isinstance(all_text, list) else all_text
                    if not extracted_text:
                        # Fallback: try processing PDF directly with Gemini
                        logger.info("   Page-by-page failed, trying direct PDF processing...")
                        extracted_text, confidence = await self._gemini_vision_ocr(
                            image_data=image_data,
                            mime_type="application/pdf",
                            language_hints=language_hints
                        )
                except Exception as e:
                    logger.warning(f"PDF conversion failed: {e}, trying direct processing")
                    quality_issues.append(f"PDF conversion failed: {str(e)}")
                    # Try direct PDF processing with Gemini
                    extracted_text, confidence = await self._gemini_vision_ocr(
                        image_data=image_data,
                        mime_type="application/pdf",
                        language_hints=language_hints
                    )
        else:
            # Regular image processing
            extracted_text, confidence = await self._process_single_image(
                image_data, mime_type, language_hints, quality_issues, fast_mode
            )

        # Log OCR result structure
        logger.info(f"📊 OCR Result Structure:")
        logger.info(f"   - Text length: {len(extracted_text)} chars")
        logger.info(f"   - Text preview: {extracted_text[:200]}..." if extracted_text else "   - Text: EMPTY")
        logger.info(f"   - Confidence: {confidence:.2%}")
        logger.info(f"   - Page count: {page_count}")

        # ❌ OCR ENHANCEMENT REMOVED - Adds 15-18 seconds, not needed
        corrections_made = None

        # Calculate word count
        word_count = len(extracted_text.split()) if extracted_text else 0

        # Detect language
        language = self._detect_primary_language(extracted_text, language_hints)

        # Quality assessment
        if confidence < 0.7:
            quality_issues.append("Low confidence OCR result")
        if word_count < 10 and extracted_text:
            quality_issues.append("Very short text extracted")

        result = OCRResult(
            extracted_text=extracted_text,
            confidence=confidence,
            language_detected=language,
            page_count=page_count,
            word_count=word_count,
            quality_issues=quality_issues if quality_issues else [],
            enhanced=enhance_text and corrections_made is not None,
            corrections_made=corrections_made
        )

        # Cache the result
        if self.CACHE_OCR_RESULTS and cache_key:
            self._ocr_cache[cache_key] = result
            logger.info("📦 OCR result cached")

        logger.info(f"✅ OCR completed: {word_count} words, {confidence:.1%} confidence, {page_count} page(s)")

        return result

    async def _process_single_image(
        self,
        image_data: bytes,
        mime_type: str,
        language_hints: List[str],
        quality_issues: List[str],
        fast_mode: bool = False
    ) -> Tuple[str, float]:
        """Process a single image with Google Vision or Gemini fallback."""
        import time
        
        stage_start = time.time()
        extracted_text = ""
        confidence = 0.0

        # Try Google Vision API first (if available and it's an image, not PDF)
        if self.vision_client and not mime_type.startswith("application/"):
            try:
                vision_start = time.time()
                logger.info(f"   📸 Starting Google Vision OCR (image: {len(image_data)} bytes, mime: {mime_type})")
                
                extracted_text, confidence = await self._google_vision_ocr(
                    image_data=image_data,
                    language_hints=language_hints
                )
                
                vision_time = time.time() - vision_start
                logger.info(f"   ✅ Google Vision OCR completed in {vision_time:.2f}s: {len(extracted_text)} chars, {confidence:.2%}")
            except Exception as e:
                vision_time = time.time() - vision_start
                logger.warning(f"   ❌ Google Vision OCR failed after {vision_time:.2f}s: {e}")
                quality_issues.append(f"Primary OCR failed: {str(e)}")

        # Fallback to Gemini Vision
        if not extracted_text:
            try:
                gemini_start = time.time()
                logger.info(f"   🤖 Falling back to Gemini Vision OCR")
                
                extracted_text, confidence = await self._gemini_vision_ocr(
                    image_data=image_data,
                    mime_type=mime_type,
                    language_hints=language_hints
                )
                
                gemini_time = time.time() - gemini_start
                logger.info(f"   ✅ Gemini Vision OCR completed in {gemini_time:.2f}s: {len(extracted_text)} chars, {confidence:.2%}")
            except Exception as e:
                gemini_time = time.time() - gemini_start
                logger.error(f"   ❌ Gemini Vision OCR failed after {gemini_time:.2f}s: {e}")
                raise

        total_time = time.time() - stage_start
        logger.info(f"   ⏱️ Total OCR stage time: {total_time:.2f}s")
        
        return extracted_text, confidence

    async def _process_pages_parallel(
        self,
        images: List[Tuple[bytes, str]],
        language_hints: List[str],
        quality_issues: List[str],
        fast_mode: bool = False
    ) -> Tuple[str, float]:
        """Process multiple PDF pages in parallel for better performance."""
        logger.info(f"   ⚡ Processing {len(images)} pages in parallel (max {self.MAX_CONCURRENT_PAGES} concurrent)")

        # Process pages in batches to avoid overwhelming the system
        all_text = []
        confidence = 0.0

        # Semaphore to limit concurrent processing
        semaphore = asyncio.Semaphore(self.MAX_CONCURRENT_PAGES)

        async def process_page(idx: int, page_image: bytes, page_mime: str):
            async with semaphore:
                try:
                    page_text, page_conf = await self._process_single_image(
                        page_image, page_mime, language_hints, quality_issues, fast_mode
                    )
                    return idx, page_text, page_conf
                except Exception as e:
                    logger.warning(f"   Page {idx + 1} OCR failed: {e}")
                    quality_issues.append(f"Page {idx + 1} OCR failed: {str(e)}")
                    return idx, "", 0.0

        # Create tasks for all pages
        tasks = [
            process_page(idx, page_image, page_mime)
            for idx, (page_image, page_mime) in enumerate(images)
        ]

        # Wait for all pages to complete
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Collect results in order
        for result in results:
            if isinstance(result, Exception):
                logger.warning(f"Page processing failed: {result}")
                continue

            idx, page_text, page_conf = result
            if page_text:
                all_text.append((idx, f"--- Page {idx + 1} ---\n{page_text}"))
                confidence = max(confidence, page_conf) if confidence else page_conf

        # Sort by page index and join
        all_text.sort(key=lambda x: x[0])
        final_text = "\n\n".join([text for _, text in all_text])

        logger.info(f"   ✅ Parallel processing complete: {len(all_text)} pages processed")
        return final_text, confidence

    async def _convert_pdf_to_images(self, pdf_data: bytes, fast_mode: bool = False) -> Tuple[List[Tuple[bytes, str]], int]:
        """
        Convert PDF to list of images for OCR processing with performance optimizations.

        Returns:
            Tuple of (list of (image_bytes, mime_type), page_count)
        """
        images = []

        # Choose DPI based on mode
        dpi = self.FAST_MODE_DPI if fast_mode else self.NORMAL_MODE_DPI
        logger.info(f"   Using DPI: {dpi} ({'fast' if fast_mode else 'normal'} mode)")

        try:
            # Try using pdf2image (requires poppler)
            from pdf2image import convert_from_bytes

            logger.info("   Using pdf2image for PDF conversion")
            pil_images = await asyncio.to_thread(
                convert_from_bytes,
                pdf_data,
                dpi=dpi,  # Use optimized DPI
                fmt='JPEG' if fast_mode else 'PNG',  # JPEG is faster but slightly lower quality
                first_page=1,
                last_page=self.MAX_PAGES_LIMIT  # Limit pages for performance
            )

            # Process images in parallel if fast mode
            if fast_mode and len(pil_images) > 1:
                async def convert_image(pil_image):
                    img_buffer = io.BytesIO()
                    format_type = 'JPEG' if fast_mode else 'PNG'
                    quality = 85 if fast_mode else 95
                    pil_image.save(img_buffer, format=format_type, quality=quality)
                    return img_buffer.getvalue(), f'image/{format_type.lower()}'

                # Convert images in parallel
                conversion_tasks = [convert_image(img) for img in pil_images]
                images = await asyncio.gather(*conversion_tasks)
            else:
                # Sequential conversion
                for pil_image in pil_images:
                    img_buffer = io.BytesIO()
                    format_type = 'JPEG' if fast_mode else 'PNG'
                    quality = 85 if fast_mode else 95
                    pil_image.save(img_buffer, format=format_type, quality=quality)
                    images.append((img_buffer.getvalue(), f'image/{format_type.lower()}'))

            return images, len(pil_images)

        except ImportError:
            logger.warning("   pdf2image not installed, trying PyMuPDF")
        except Exception as e:
            logger.warning(f"   pdf2image failed: {e}, trying PyMuPDF")

        try:
            # Fallback to PyMuPDF (fitz) with optimizations
            import fitz  # PyMuPDF

            logger.info("   Using PyMuPDF for PDF conversion")
            # Run fitz.open in thread pool to avoid blocking
            pdf_document = await asyncio.to_thread(fitz.open, stream=pdf_data, filetype="pdf")
            page_count = len(pdf_document)

            # Limit pages for large documents
            max_pages = min(page_count, self.MAX_PAGES_LIMIT)
            if page_count > max_pages:
                logger.warning(f"   PDF has {page_count} pages, processing first {max_pages}")

            # Determine matrix scale based on mode
            scale = 1.5 if fast_mode else 2.0  # Reduced scale for fast mode
            mat = fitz.Matrix(scale, scale)

            # Process pages in parallel if fast mode and multiple pages
            if fast_mode and max_pages > 1:
                async def render_page(page_num):
                    page = pdf_document.load_page(page_num)
                    pix = page.get_pixmap(matrix=mat)
                    img_data = pix.tobytes("jpeg" if fast_mode else "png")
                    return (img_data, f'image/{"jpeg" if fast_mode else "png"}')

                # Render pages in parallel
                page_tasks = [render_page(i) for i in range(max_pages)]
                images = await asyncio.gather(*page_tasks)
            else:
                # Sequential rendering
                for page_num in range(max_pages):
                    page = pdf_document.load_page(page_num)
                    pix = page.get_pixmap(matrix=mat)
                    img_data = pix.tobytes("jpeg" if fast_mode else "png")
                    images.append((img_data, f'image/{"jpeg" if fast_mode else "png"}'))

            pdf_document.close()
            return images, page_count

        except ImportError:
            logger.warning("   PyMuPDF not installed")
        except Exception as e:
            logger.warning(f"   PyMuPDF failed: {e}")

        # Last resort: return empty and let caller handle direct PDF processing
        logger.warning("   No PDF converter available, will try direct Gemini processing")
        return [], 1

    async def _get_image_data(
        self,
        image_base64: Optional[str],
        image_url: Optional[str]
    ) -> Optional[bytes]:
        """Get image data from base64 or URL."""
        if image_base64 and image_base64.strip():
            # Remove data URI prefix if present
            if "," in image_base64:
                image_base64 = image_base64.split(",")[1]
            try:
                return base64.b64decode(image_base64)
            except Exception as e:
                logger.error(f"Failed to decode base64 image: {e}")
                raise ValueError(f"Invalid base64 image data: {e}")

        if image_url and image_url.strip():
            image_url = image_url.strip()
            # Validate URL has proper protocol
            if not image_url.startswith(('http://', 'https://')):
                raise ValueError(f"Invalid image URL: must start with 'http://' or 'https://', got: {image_url[:50]}")

            import httpx
            import time
            try:
                fetch_start = time.time()
                logger.info(f"🌐 Fetching image from URL: {image_url[:100]}...")
                
                async with httpx.AsyncClient(timeout=10.0) as client:
                    response = await client.get(image_url)
                    response.raise_for_status()
                    
                    fetch_time = time.time() - fetch_start
                    logger.info(f"✅ Fetched {len(response.content)} bytes in {fetch_time:.2f}s")
                    return response.content
            except httpx.HTTPError as e:
                fetch_time = time.time() - fetch_start
                logger.error(f"❌ Failed to fetch image after {fetch_time:.2f}s: {e}")
                raise ValueError(f"Failed to fetch image from URL: {e}")

        return None

    def _get_mime_type(self, file_type: str) -> str:
        """Get MIME type from file extension."""
        mime_types = {
            "pdf": "application/pdf",
            "png": "image/png",
            "jpg": "image/jpeg",
            "jpeg": "image/jpeg",
            "tiff": "image/tiff",
            "gif": "image/gif",
            "webp": "image/webp"
        }
        return mime_types.get(file_type.lower(), "image/png")

    async def _google_vision_ocr(
        self,
        image_data: bytes,
        language_hints: List[str]
    ) -> Tuple[str, float]:
        """Extract text using Google Cloud Vision - OPTIMIZED."""
        from google.cloud import vision
        import asyncio
        import time

        image = vision.Image(content=image_data)

        # Configure language hints
        image_context = vision.ImageContext(
            language_hints=language_hints
        )

        # Run OCR with timing
        api_start = time.time()
        logger.info(f"   🔍 Calling Google Vision API (image size: {len(image_data)} bytes)...")
        
        response = await asyncio.to_thread(
            self.vision_client.document_text_detection,
            image=image,
            image_context=image_context
        )
        
        api_time = time.time() - api_start
        logger.info(f"   ✅ Vision API responded in {api_time:.2f}s")

        if response.error.message:
            raise Exception(response.error.message)

        # ⚡ OPTIMIZED: Direct text extraction (10-100x faster than word iteration)
        parse_start = time.time()
        
        # Get text directly from full_text_annotation
        full_text = response.full_text_annotation.text if response.full_text_annotation else ""
        
        # Calculate average confidence from page-level data (fast)
        total_confidence = 0.0
        page_count = 0
        
        if response.full_text_annotation and response.full_text_annotation.pages:
            for page in response.full_text_annotation.pages:
                if hasattr(page, 'confidence') and page.confidence > 0:
                    total_confidence += page.confidence
                    page_count += 1
        
        # Use default confidence if not available
        avg_confidence = (total_confidence / page_count) if page_count > 0 else 0.91
        
        parse_time = time.time() - parse_start
        logger.info(f"   ⚡ Text parsed in {parse_time:.3f}s (extracted {len(full_text)} chars)")

        return full_text.strip(), avg_confidence

    async def _gemini_vision_ocr(
        self,
        image_data: bytes,
        mime_type: str,
        language_hints: List[str]
    ) -> Tuple[str, float]:
        """Extract text using Gemini Vision."""
        languages = " and ".join(language_hints)

        prompt = f"""You are an OCR system. Extract ALL text from this document image accurately.

IMPORTANT INSTRUCTIONS:
1. Extract every word, number, and symbol visible in the document
2. The document may contain text in {languages}
3. Preserve the original formatting and structure as much as possible
4. Include headers, footers, dates, reference numbers, and all visible text
5. If this is a multi-page document, extract text from all visible pages
6. Do NOT add any explanations or commentary - ONLY return the extracted text

Return ONLY the extracted text, nothing else."""

        logger.info(f"   Calling Gemini Vision OCR (mime: {mime_type})")

        try:
            response = await self.gemini.generate_with_image(
                prompt=prompt,
                image_data=image_data,
                mime_type=mime_type
            )

            extracted_text = response.get("text", "")

            # Log response structure for debugging
            logger.info(f"   Gemini response keys: {list(response.keys())}")
            logger.info(f"   Extracted text length: {len(extracted_text)} chars")

            if not extracted_text:
                logger.warning("   Gemini returned empty text")
                # Check if there's any other data in response
                for key, value in response.items():
                    if key != "_metadata" and value:
                        logger.info(f"   Response[{key}]: {str(value)[:200]}")

            # Estimate confidence based on text quality
            if len(extracted_text) > 500:
                confidence = 0.90
            elif len(extracted_text) > 100:
                confidence = 0.85
            elif len(extracted_text) > 50:
                confidence = 0.75
            else:
                confidence = 0.65

            return extracted_text, confidence

        except Exception as e:
            logger.error(f"   Gemini Vision OCR error: {type(e).__name__}: {e}")
            raise

    async def _enhance_ocr_text(
        self,
        text: str,
        confidence: float
    ) -> tuple[str, Optional[List[Dict[str, str]]]]:
        """Enhance OCR text using AI correction."""
        if confidence > 0.95 or len(text) < 20:
            return text, None

        prompt = get_prompt(
            "ocr_enhancement",
            ocr_text=text[:5000],  # Limit for prompt
            confidence=confidence
        )

        try:
            response = await self.gemini.generate_text(
                prompt=prompt,
                temperature=0.1,
                json_mode=True
            )

            cleaned_text = response.get("cleaned_text", text)
            corrections = response.get("corrections_made", [])

            # Only return corrections if significant
            if corrections and len(corrections) > 0:
                return cleaned_text, [
                    {"original": c.get("original", ""), "corrected": c.get("corrected", "")}
                    for c in corrections[:10]
                ]

            return cleaned_text, None

        except Exception as e:
            logger.warning(f"OCR enhancement failed: {e}")
            return text, None

    def _detect_primary_language(
        self,
        text: str,
        hints: List[str]
    ) -> str:
        """Detect primary language of text."""
        if not text:
            return "en"

        # Simple Malayalam detection (Unicode range)
        malayalam_chars = sum(1 for c in text if '\u0D00' <= c <= '\u0D7F')
        total_alpha = sum(1 for c in text if c.isalpha())

        if total_alpha == 0:
            return "en"

        malayalam_ratio = malayalam_chars / total_alpha

        if malayalam_ratio > 0.5:
            return "ml"
        elif malayalam_ratio > 0.1:
            return "mixed"
        else:
            return "en"
