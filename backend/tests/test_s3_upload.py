"""
AWS S3 Upload & Download Test Suite - Enhanced with signature diagnostics
Tests S3 client configuration, presigned URL generation, and file operations.
"""
import sys
import os
from pathlib import Path

# Add backend/src to path
backend_src = Path(__file__).parent.parent / "src"
sys.path.insert(0, str(backend_src))

import logging
from datetime import datetime, timezone
import time

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def check_clock_skew():
    """Check system clock skew against UTC. AWS rejects requests with >15 min skew."""
    try:
        import requests
        response = requests.get('http://worldtimeapi.org/api/timezone/Etc/UTC', timeout=5)
        if response.status_code == 200:
            data = response.json()
            server_time = datetime.fromisoformat(data['datetime'].replace('Z', '+00:00'))
            local_time = datetime.now(timezone.utc)
            skew_seconds = abs((server_time - local_time).total_seconds())

            if skew_seconds > 300:  # 5 minutes
                print(f"⚠️  WARNING: Clock skew: {skew_seconds:.0f} sec (AWS allows <15 min)")
                return False
            else:
                print(f"✅ Clock skew OK: {skew_seconds:.1f} seconds")
                return True
    except Exception as e:
        print(f"⚠️  Could not check clock skew: {e}")
        return None


def test_settings():
    """Test 1: Verify S3 settings."""
    print("\n" + "="*70)
    print("TEST 1: Settings Configuration & Clock Check")
    print("="*70)

    check_clock_skew()

    from config.settings import get_settings
    settings = get_settings()

    print(f"\n✅ Settings loaded")
    print(f"   S3_BUCKET: {settings.S3_BUCKET}")
    print(f"   S3_REGION: {settings.S3_REGION}")
    print(f"   S3_ENDPOINT_URL: {settings.S3_ENDPOINT_URL or 'None (AWS S3)'}")

    assert settings.S3_BUCKET, "S3_BUCKET must not be empty"
    assert settings.S3_REGION, "S3_REGION must not be empty"

    access_key = settings.get_aws_access_key()
    secret_key = settings.get_aws_secret_key()
    print(f"   AWS Access Key: {access_key[:8]}...{access_key[-4:]}")
    print(f"   ✅ Credentials configured")

    return settings


def test_s3_client(settings):
    """Test 2: Create S3 client with virtual addressing."""
    print("\n" + "="*70)
    print("TEST 2: S3 Client Creation")
    print("="*70)

    import boto3
    from botocore.client import Config

    config = Config(
        signature_version="s3v4",
        s3={'addressing_style': 'virtual'},
    )

    s3 = boto3.client(
        "s3",
        aws_access_key_id=settings.get_aws_access_key(),
        aws_secret_access_key=settings.get_aws_secret_key(),
        region_name=settings.S3_REGION,
        config=config
    )

    print(f"✅ S3 client created")
    print(f"   Region: {settings.S3_REGION}")
    print(f"   Signature: s3v4")
    print(f"   Addressing: virtual (enables regional URLs)")

    return s3


def test_upload(s3, settings):
    """Test 3: Upload test file to S3."""
    print("\n" + "="*70)
    print("TEST 3: Upload Test File")
    print("="*70)

    content = f"""DataTrack S3 Test
Generated: {datetime.utcnow().isoformat()}
This verifies S3 upload/download with presigned URLs.
""".encode('utf-8')

    key = f"test/s3test_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.txt"

    print(f"   Uploading: s3://{settings.S3_BUCKET}/{key}")
    print(f"   Size: {len(content)} bytes")

    s3.put_object(
        Bucket=settings.S3_BUCKET,
        Key=key,
        Body=content,
        ContentType='text/plain'
    )

    print(f"✅ Upload successful")
    return key


def test_presigned_url(s3, settings, key):
    """Test 4: Generate presigned URL and verify format."""
    print("\n" + "="*70)
    print("TEST 4: Generate Presigned URL")
    print("="*70)

    url = s3.generate_presigned_url(
        "get_object",
        Params={"Bucket": settings.S3_BUCKET, "Key": key},
        ExpiresIn=3600,
    )

    print(f"✅ Presigned URL generated")
    print(f"\n📥 URL:\n{url}\n")

    from urllib.parse import urlparse, parse_qs
    parsed = urlparse(url)

    expected_host = f"{settings.S3_BUCKET}.s3.{settings.S3_REGION}.amazonaws.com"
    print(f"Host Analysis:")
    print(f"  Got:      {parsed.netloc}")
    print(f"  Expected: {expected_host}")

    if parsed.netloc == expected_host:
        print(f"  ✅ Regional endpoint format correct")
    else:
        print(f"  ⚠️  Host mismatch - will cause SignatureDoesNotMatch!")

    query = parse_qs(parsed.query)
    if 'X-Amz-Credential' in query:
        cred = query['X-Amz-Credential'][0]
        parts = cred.split('/')
        if len(parts) >= 3:
            print(f"  Credential region: {parts[2]}")

    return url


def test_download(url):
    """Test 5: Download file using presigned URL."""
    print("\n" + "="*70)
    print("TEST 5: Download via Presigned URL")
    print("="*70)

    import requests

    print(f"Downloading...")
    response = requests.get(url, timeout=30)

    if response.status_code == 200:
        content = response.content.decode('utf-8')
        print(f"✅ Download successful")
        print(f"   Status: 200 OK")
        print(f"   Size: {len(response.content)} bytes")
        print(f"   Preview: {content[:100]}...")
        return True
    elif response.status_code == 403:
        print(f"❌ Download failed: 403 Forbidden")

        try:
            import xml.etree.ElementTree as ET
            root = ET.fromstring(response.text)

            error_code = root.find('.//Code')
            error_msg = root.find('.//Message')

            if error_code is not None:
                print(f"   Error: {error_code.text}")
            if error_msg is not None:
                print(f"   Message: {error_msg.text}")

            if error_code is not None and error_code.text == 'SignatureDoesNotMatch':
                print(f"\n🔍 Signature Mismatch Diagnostics:")
                print(f"   - System clock may be >15 min off")
                print(f"   - S3_REGION may not match bucket region")
                print(f"   - Proxy may be rewriting Host header")
                print(f"   - Check addressing_style is 'virtual'")

        except Exception:
            pass

        print(f"\nRaw response:\n{response.text[:800]}")
        return False
    else:
        print(f"❌ Unexpected status: {response.status_code}")
        print(f"   Response: {response.text[:500]}")
        return False


def test_cleanup(s3, settings, key):
    """Test 6: Clean up test file."""
    print("\n" + "="*70)
    print("TEST 6: Cleanup")
    print("="*70)

    try:
        s3.delete_object(Bucket=settings.S3_BUCKET, Key=key)
        print(f"✅ Test file deleted")
        return True
    except Exception as e:
        print(f"⚠️  Cleanup failed (non-critical): {e}")
        return False


def main():
    """Run all tests."""
    print("\n" + "="*70)
    print("🔍 AWS S3 PRESIGNED URL TEST SUITE")
    print("="*70)
    print("Testing: virtual addressing, regional endpoints, signature matching")
    print("="*70)

    results = {'total': 0, 'passed': 0, 'failed': 0}

    try:
        results['total'] += 1
        settings = test_settings()
        results['passed'] += 1
    except Exception as e:
        print(f"❌ Settings test failed: {e}")
        results['failed'] += 1
        return

    try:
        results['total'] += 1
        s3 = test_s3_client(settings)
        results['passed'] += 1
    except Exception as e:
        print(f"❌ Client creation failed: {e}")
        results['failed'] += 1
        return

    try:
        results['total'] += 1
        key = test_upload(s3, settings)
        results['passed'] += 1
    except Exception as e:
        print(f"❌ Upload failed: {e}")
        results['failed'] += 1
        return

    try:
        results['total'] += 1
        url = test_presigned_url(s3, settings, key)
        results['passed'] += 1
    except Exception as e:
        print(f"❌ Presigned URL failed: {e}")
        results['failed'] += 1
        return

    try:
        results['total'] += 1
        success = test_download(url)
        if success:
            results['passed'] += 1
        else:
            results['failed'] += 1
    except Exception as e:
        print(f"❌ Download failed: {e}")
        results['failed'] += 1

    try:
        results['total'] += 1
        if test_cleanup(s3, settings, key):
            results['passed'] += 1
        else:
            results['failed'] += 1
    except Exception as e:
        print(f"❌ Cleanup failed: {e}")
        results['failed'] += 1

    print("\n" + "="*70)
    print("📊 TEST SUMMARY")
    print("="*70)
    print(f"Total: {results['total']}")
    print(f"✅ Passed: {results['passed']}")
    print(f"❌ Failed: {results['failed']}")

    if results['failed'] == 0:
        print("\n🎉 ALL TESTS PASSED - S3 upload/download working correctly!")
    else:
        print(f"\n⚠️  {results['failed']} test(s) failed - review diagnostics above")

    print("="*70)


if __name__ == "__main__":
    main()
