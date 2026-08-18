# Test email sending to all recipients (including those not in Resend audience)
import asyncio
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from src.services.notification_service import get_notification_service
from src.services.notification_service import NotificationRecipient

async def test_all_recipients():
    """Test sending to all mapped recipients."""
    print("🧪 Testing email sending to all recipients...")

    service = get_notification_service()

    test_recipients = [
        ("kasimlohar2@gmail.com", "Safety Officer"),
        ("lohokanehimanshu@gmail.com", "Operations Staff"),
        ("kasimlohar1@gmail.com", "Admin/MD"),
        ("mankepriyanshu19@gmail.com", "Finance Manager"),
    ]

    results = []
    for email, name in test_recipients:
        print(f"\n📤 Sending to {email} ({name})...")
        try:
            result = await service.send_test_email(
                recipient_email=email,
                document_type="SAFETY",
                priority=8
            )
            results.append((email, name, result))
            if result:
                print(f"✅ Success")
            else:
                print(f"❌ Failed (check logs)")
        except Exception as e:
            print(f"❌ Exception: {e}")
            results.append((email, name, False))

        # Small delay between sends
        await asyncio.sleep(0.5)

    # Summary
    print("\n" + "="*60)
    print("📊 SUMMARY")
    print("="*60)
    for email, name, success in results:
        status = "✅ Sent" if success else "❌ Failed"
        print(f"{status} - {email} ({name})")

    success_count = sum(1 for _, _, s in results if s)
    print(f"\n📈 Total: {success_count}/{len(results)} emails sent successfully")

    if success_count < len(results):
        print("\n💡 TIP: If emails failed with 403 errors, you need to:")
        print("   1. Go to https://resend.com/audiences")
        print("   2. Add the failed email addresses")
        print("   3. Recipients must verify their emails")
        print("   4. Try again!")

if __name__ == "__main__":
    asyncio.run(test_all_recipients())
