# Quick test for Resend SDK implementation
import asyncio
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from src.services.notification_service import get_notification_service

async def test_resend_sdk():
    """Test the new Resend SDK implementation."""
    print("🧪 Testing Resend SDK implementation...")

    service = get_notification_service()

    # Test 1: Check initialization
    if service.resend_enabled:
        print("✅ Resend API initialized")
    else:
        print("❌ Resend API NOT initialized")
        return

    # Test 2: Check email mapping
    print(f"📧 Email mappings loaded: {len(service.email_mapping)}")
    for mock, real in service.email_mapping.items():
        print(f"   {mock} → {real}")

    # Test 3: Send test email
    print("\n📤 Sending test email to kasimlohar2@gmail.com...")
    result = await service.send_test_email(
        recipient_email="kasimlohar2@gmail.com",
        document_type="SAFETY",
        priority=8
    )

    if result:
        print("✅ Test email sent successfully!")
    else:
        print("❌ Test email failed")

    print("\n✅ All tests complete!")

if __name__ == "__main__":
    asyncio.run(test_resend_sdk())
