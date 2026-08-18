"""
Quick test script to verify Gemini API key is working.
Run: python test_gemini_key.py
"""

import os
import sys
from pathlib import Path

# Add backend/src to path
BACKEND_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BACKEND_DIR / "src"))

from dotenv import load_dotenv

# Load .env
load_dotenv(BACKEND_DIR / ".env")

def test_gemini_api():
    """Test Gemini API key with a simple request."""

    api_key = os.getenv("GEMINI_API_KEY")

    print("="*60)
    print("🔑 GEMINI API KEY TEST")
    print("="*60)

    # Check if key exists
    if not api_key:
        print("❌ ERROR: GEMINI_API_KEY not found in .env")
        print("   Add: GEMINI_API_KEY=your_key_here")
        return False

    print(f"✓ API Key found: {api_key[:20]}...{api_key[-4:]}")
    print()

    # Test API call
    try:
        import google.generativeai as genai

        print("🔄 Configuring Gemini...")
        genai.configure(api_key=api_key)

        print("🔄 Creating model instance...")
        model = genai.GenerativeModel('gemini-2.0-flash-exp')

        print("🔄 Sending test request...")
        response = model.generate_content(
            "Say 'Hello from DataTrack!' if you can read this.",
            generation_config={
                "temperature": 0.1,
                "max_output_tokens": 50
            }
        )

        print()
        print("="*60)
        print("✅ SUCCESS! Gemini API is working!")
        print("="*60)
        print(f"Response: {response.text}")
        print()

        # Check usage metadata
        if hasattr(response, 'usage_metadata'):
            usage = response.usage_metadata
            print(f"📊 Tokens used: {usage.total_token_count}")
            print(f"   - Prompt: {usage.prompt_token_count}")
            print(f"   - Response: {usage.candidates_token_count}")

        return True

    except Exception as e:
        error_str = str(e)
        print()
        print("="*60)
        print("❌ GEMINI API ERROR")
        print("="*60)

        if "429" in error_str or "quota" in error_str.lower():
            print("⚠️  QUOTA EXCEEDED")
            print("   You've hit the free tier limit (20 requests/day)")
            print()
            print("Solutions:")
            print("   1. Wait 24 hours for quota reset")
            print("   2. Get new API key from different Google account")
            print("   3. Enable billing on your project")
            print()
            print("Get new key: https://aistudio.google.com/app/apikey")

        elif "401" in error_str or "403" in error_str or "invalid" in error_str.lower():
            print("⚠️  INVALID API KEY")
            print("   Your API key may be incorrect or revoked")
            print()
            print("Get new key: https://aistudio.google.com/app/apikey")

        else:
            print(f"⚠️  Error: {error_str}")

        print()
        return False


def test_quota_info():
    """Check current quota usage (if possible)."""
    print()
    print("="*60)
    print("📊 QUOTA INFORMATION")
    print("="*60)
    print("Free tier limits:")
    print("   • 20 requests per day")
    print("   • 1,500 requests per day (rate limit)")
    print("   • 1 million tokens per day")
    print()
    print("Check usage: https://ai.google.dev/gemini-api/docs/quota")
    print()


if __name__ == "__main__":
    try:
        success = test_gemini_api()

        if success:
            test_quota_info()
            print("="*60)
            print("✅ All tests passed! Your Gemini API key is working.")
            print("="*60)
            sys.exit(0)
        else:
            print("="*60)
            print("❌ Tests failed. Please check the error above.")
            print("="*60)
            sys.exit(1)

    except KeyboardInterrupt:
        print("\n\n⚠️  Test interrupted by user")
        sys.exit(1)
    except ImportError as e:
        print()
        print("="*60)
        print("❌ IMPORT ERROR")
        print("="*60)
        print(f"Missing dependency: {e}")
        print()
        print("Install required package:")
        print("   pip install google-generativeai")
        print("="*60)
        sys.exit(1)
