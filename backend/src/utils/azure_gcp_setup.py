"""
Azure-compatible Google Cloud credentials setup utility.
Handles loading service account credentials from base64 environment variable.
"""

import os
import base64
import json
import tempfile
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


def setup_google_credentials_azure() -> str | None:
    """
    Setup Google Cloud credentials for Azure App Service.
    
    Azure deployment strategy:
    1. Convert service-account.json to base64 string
    2. Store as environment variable: GOOGLE_APPLICATION_CREDENTIALS_BASE64 or GOOGLE_APPLICATION_CREDENTIALS_JSON
    3. This function decodes and writes to temp file
    4. Sets GOOGLE_APPLICATION_CREDENTIALS env var
    
    Returns:
        str: Path to the credentials file, or None if not available
    """
    
    # Priority 1: Try direct JSON credentials (fastest)
    creds_json_raw = os.getenv("GOOGLE_APPLICATION_CREDENTIALS_JSON")
    if creds_json_raw:
        try:
            # Validate it's valid JSON
            json.loads(creds_json_raw)  # Will raise if invalid
            
            # Create temp file
            temp_file = tempfile.NamedTemporaryFile(
                mode='w', 
                delete=False, 
                suffix='.json',
                prefix='gcp_creds_'
            )
            temp_file.write(creds_json_raw)
            temp_file.close()
            
            # Set environment variable
            os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = temp_file.name
            logger.info(f"✅ Google credentials loaded from GOOGLE_APPLICATION_CREDENTIALS_JSON")
            
            return temp_file.name
            
        except Exception as e:
            logger.error(f"❌ Failed to parse Google credentials JSON: {e}")
    
    # Priority 2: Try to load from base64 environment variable (Azure deployment)
    creds_base64 = os.getenv("GOOGLE_APPLICATION_CREDENTIALS_BASE64")
    
    if creds_base64:
        try:
            # Decode base64 string
            creds_json = base64.b64decode(creds_base64).decode('utf-8')
            
            # Validate it's valid JSON
            json.loads(creds_json)  # Will raise if invalid
            
            # Create temp file
            temp_file = tempfile.NamedTemporaryFile(
                mode='w', 
                delete=False, 
                suffix='.json',
                prefix='gcp_creds_'
            )
            temp_file.write(creds_json)
            temp_file.close()
            
            # Set environment variable
            os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = temp_file.name
            logger.info(f"✅ Google credentials loaded from GOOGLE_APPLICATION_CREDENTIALS_BASE64")
            logger.info(f"[OK] Set GOOGLE_APPLICATION_CREDENTIALS: {temp_file.name}")
            
            return temp_file.name
            
        except Exception as e:
            logger.error(f"❌ Failed to decode Google credentials: {e}")
            return None
    
    # Fallback: Try local file path (for development)
    local_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
    
    if local_path and Path(local_path).exists():
        logger.info(f"[OK] Using local Google credentials: {local_path}")
        return local_path
    
    # Check common local paths
    common_paths = [
        Path(__file__).parent.parent.parent / "service-account.json",
        Path.cwd() / "service-account.json",
        Path.home() / ".config" / "gcloud" / "application_default_credentials.json",
    ]
    
    for path in common_paths:
        if path.exists():
            os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = str(path)
            logger.info(f"[OK] Found Google credentials at: {path}")
            return str(path)
    
    logger.warning("⚠️ GOOGLE_APPLICATION_CREDENTIALS not configured")
    logger.warning("   Set GOOGLE_APPLICATION_CREDENTIALS_BASE64 env var for Azure deployment")
    return None


def convert_service_account_to_base64(json_file_path: str) -> str:
    """
    Helper function to convert service account JSON to base64 string.
    
    Usage:
        python -c "from src.utils.azure_gcp_setup import convert_service_account_to_base64; print(convert_service_account_to_base64('service-account.json'))"
    
    Args:
        json_file_path: Path to service-account.json file
        
    Returns:
        Base64 encoded string
    """
    with open(json_file_path, 'r') as f:
        content = f.read()
    
    # Convert to base64
    bytes_content = content.encode('utf-8')
    base64_string = base64.b64encode(bytes_content).decode('utf-8')
    
    return base64_string


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        # Convert mode
        json_path = sys.argv[1]
        if Path(json_path).exists():
            base64_str = convert_service_account_to_base64(json_path)
            print("\n" + "="*80)
            print("Base64 Encoded Service Account Credentials")
            print("="*80)
            print("\nCopy the string below and set as Azure environment variable:")
            print("GOOGLE_APPLICATION_CREDENTIALS_BASE64")
            print("\n" + "-"*80)
            print(base64_str)
            print("-"*80 + "\n")
        else:
            print(f"Error: File not found: {json_path}")
            sys.exit(1)
    else:
        # Test mode
        print("Testing Google Cloud credentials setup...")
        creds_path = setup_google_credentials_azure()
        if creds_path:
            print(f"✅ Success! Credentials available at: {creds_path}")
        else:
            print("❌ No credentials found")
            print("\nTo convert your service account file:")
            print(f"  python {__file__} /path/to/service-account.json")
