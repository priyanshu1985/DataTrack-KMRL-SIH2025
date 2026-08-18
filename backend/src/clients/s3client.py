# backend/src/clients/s3client.py
import boto3
from botocore.client import Config
from ..config.settings import get_settings

def make_s3_client():
    """
    Create S3 client with SigV4 and virtual addressing for presigned URL compatibility.

    Virtual addressing ensures presigned URLs use regional endpoints (e.g., s3.ap-south-1.amazonaws.com)
    which is required for signature matching. Path-style addressing would cause SignatureDoesNotMatch
    errors when the presigned URL host differs from the signing region.

    For MinIO or custom S3 endpoints: Set S3_ENDPOINT_URL in .env and ensure it matches your region.
    """
    settings = get_settings()

    # ✅ SigV4 required for AWS regions; virtual addressing ensures region-aware URLs
    config = Config(
        signature_version="s3v4",
        s3={'addressing_style': 'virtual'},  # Critical: ensures bucket.s3.<region>.amazonaws.com format
    )

    # ✅ Use helper methods for proper credential fallback (S3_ACCESS_KEY or AWS_ACCESS_KEY_ID)
    client_params = {
        "service_name": "s3",
        "aws_access_key_id": settings.get_aws_access_key(),
        "aws_secret_access_key": settings.get_aws_secret_key(),
        "region_name": settings.S3_REGION,  # Critical: must match bucket's actual region
        "config": config
    }

    # ✅ Only set endpoint for MinIO/custom S3 (not AWS S3)
    if settings.S3_ENDPOINT_URL:
        client_params["endpoint_url"] = settings.S3_ENDPOINT_URL

    return boto3.client(**client_params)

def generate_presign_put(bucket: str, key: str, content_type: str, expires_in: int = 900):
    """
    Generate presigned URL for uploading a file to S3/MinIO.

    Args:
        bucket: S3 bucket name
        key: Object key (file path in bucket)
        content_type: MIME type of the file
        expires_in: URL expiration time in seconds (default 15 min)

    Returns:
        Presigned URL string

    Raises:
        Exception: If S3 client fails or times out
    """
    try:
        s3 = make_s3_client()

        # Generate presigned URL directly (skip head_bucket validation)
        # Note: Some IAM policies allow presigned URL generation but deny bucket operations
        return s3.generate_presigned_url(
            "put_object",
            Params={"Bucket": bucket, "Key": key, "ContentType": content_type},
            ExpiresIn=expires_in,
        )
    except Exception as e:
        raise Exception(f"Failed to generate presigned URL: {str(e)}")

def generate_presign_get(bucket: str, key: str, expires_in: int = 3600):
    """
    Generate presigned URL for downloading a file from S3.

    Args:
        bucket: S3 bucket name
        key: Object key (file path in bucket)
        expires_in: URL expiration time in seconds (default 1 hour)

    Returns:
        Presigned URL string with regional endpoint (e.g., https://bucket.s3.ap-south-1.amazonaws.com/...)

    Raises:
        Exception: If S3 client fails or URL generation fails

    Note: Generated URLs use virtual addressing with regional endpoints to ensure
    signature compatibility. If you get SignatureDoesNotMatch errors:
    - Check system clock (must be within 5 minutes of AWS time)
    - Verify S3_REGION matches bucket's actual region
    - Ensure no proxy is rewriting the Host header
    - Confirm S3_ENDPOINT_URL is not set for AWS S3 (should be None/empty)
    """
    try:
        s3 = make_s3_client()
        url = s3.generate_presigned_url(
            "get_object",
            Params={"Bucket": bucket, "Key": key},
            ExpiresIn=expires_in,
        )
        return url
    except Exception as e:
        raise Exception(
            f"Failed to generate presigned GET URL: {str(e)}\n"
            f"Bucket: {bucket}, Key: {key}, Region: {get_settings().S3_REGION}"
        )
