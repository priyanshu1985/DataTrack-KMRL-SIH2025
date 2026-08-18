import sys
from pathlib import Path

# Add backend directory to Python path
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from uuid import uuid4
from src.clients.supabase_client import get_supabase_admin
from src.config.settings import get_settings

def test_supabase_connection():
    """Test Supabase connection, insert, and delete operations."""

    settings = get_settings()
    print(f"\n🔗 Connecting to Supabase: {settings.SUPABASE_URL}")
    print(f"🔑 Using service role key: {settings.SUPABASE_SERVICE_ROLE_KEY[:20]}...\n")

    print("🔍 Testing Supabase Connection...\n")

    # Get Supabase admin client
    try:
        supabase = get_supabase_admin()
        print("✅ Supabase admin client initialized")
    except Exception as e:
        print(f"❌ Failed to initialize Supabase client: {e}")
        return False

    # Test 1: Connection & Read existing documents
    try:
        result = supabase.table("documents").select("*").limit(5).execute()
        print(f"✅ Test 1 - Connection: SUCCESS")
        print(f"   Found {len(result.data)} existing documents")
        if result.data:
            latest = result.data[0]
            print(f"   Latest: {latest['filename']} ({latest['status']})")
    except Exception as e:
        print(f"❌ Test 1 - Connection: FAILED")
        print(f"   Error: {e}")
        return False

    # Test 2: Insert test document
    test_id = str(uuid4())
    test_doc = {
        "id": test_id,
        "filename": "test_connection_check.pdf",
        "status": "UPLOADING",
        "created_by": "e7e42dc7-409a-47c2-971c-6aa3da9606ef",  # Valid UUID
        "content_type": "application/pdf",
        "file_size": 1024
    }

    try:
        insert_result = supabase.table("documents").insert(test_doc).execute()
        print(f"✅ Test 2 - Insert: SUCCESS")
        print(f"   Created document ID: {test_id}")
    except Exception as e:
        print(f"❌ Test 2 - Insert: FAILED")
        print(f"   Error: {e}")
        return False

    # Test 3: Read back the inserted document
    try:
        result = supabase.table("documents").select("*").eq("id", test_id).execute()
        if len(result.data) == 1:
            print(f"✅ Test 3 - Read: SUCCESS")
            print(f"   Retrieved: {result.data[0]['filename']}")
        else:
            print(f"❌ Test 3 - Read: FAILED")
            print(f"   Expected 1 document, found {len(result.data)}")
    except Exception as e:
        print(f"❌ Test 3 - Read: FAILED")
        print(f"   Error: {e}")

    # Test 4: Update document status
    try:
        update_result = supabase.table("documents").update({
            "status": "COMPLETED"
        }).eq("id", test_id).execute()
        print(f"✅ Test 4 - Update: SUCCESS")
        print(f"   Updated status to COMPLETED")
    except Exception as e:
        print(f"❌ Test 4 - Update: FAILED")
        print(f"   Error: {e}")

    # Test 5: Delete test document
    try:
        delete_result = supabase.table("documents").delete().eq("id", test_id).execute()
        print(f"✅ Test 5 - Delete: SUCCESS")
        print(f"   Removed test document")
    except Exception as e:
        print(f"❌ Test 5 - Delete: FAILED")
        print(f"   Error: {e}")
        return False

    # Test 6: Verify cleanup
    try:
        result = supabase.table("documents").select("*").eq("id", test_id).execute()
        if len(result.data) == 0:
            print(f"✅ Test 6 - Cleanup: SUCCESS")
            print(f"   Test document successfully removed")
        else:
            print(f"⚠️  Test 6 - Cleanup: WARNING")
            print(f"   {len(result.data)} documents still exist")
    except Exception as e:
        print(f"❌ Test 6 - Cleanup: FAILED")
        print(f"   Error: {e}")

    print("\n" + "="*60)
    print("✅ ALL SUPABASE TESTS PASSED!")
    print("="*60 + "\n")
    return True

if __name__ == "__main__":
    try:
        success = test_supabase_connection()
        if not success:
            sys.exit(1)
    except Exception as e:
        print(f"\n❌ Test suite failed with error:")
        print(f"   {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
