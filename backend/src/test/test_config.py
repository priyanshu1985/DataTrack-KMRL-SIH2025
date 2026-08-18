import os
import sys
from pathlib import Path

# Add backend root to path
BACKEND_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(BACKEND_ROOT))

print("=" * 60)
print("DataTrack Backend Configuration Test")
print("=" * 60)

# Test 1: Check .env file location
print("\n1️⃣ Checking .env file...")
ENV_PATH = BACKEND_ROOT / ".env"
print(f"   Looking for: {ENV_PATH}")

if ENV_PATH.exists():
    print("   ✅ .env file found!")

    # Load environment variables
    from dotenv import load_dotenv
    load_dotenv(ENV_PATH)

    # Test 2: Check required environment variables
    print("\n2️⃣ Checking required environment variables...")
    required_vars = {
        "SUPABASE_URL": os.getenv("SUPABASE_URL"),
        "SUPABASE_ANON_KEY": os.getenv("SUPABASE_ANON_KEY"),
        "SUPABASE_SERVICE_ROLE_KEY": os.getenv("SUPABASE_SERVICE_ROLE_KEY"),
        "GEMINI_API_KEY": os.getenv("GEMINI_API_KEY"),
    }

    missing_vars = []
    for var_name, var_value in required_vars.items():
        if not var_value:
            print(f"   ❌ {var_name} is missing")
            missing_vars.append(var_name)
        else:
            # Mask sensitive values
            masked = var_value[:8] + "..." + var_value[-4:] if len(var_value) > 12 else "***"
            print(f"   ✅ {var_name}: {masked}")

    if missing_vars:
        print(f"\n   ⚠️  Missing {len(missing_vars)} required variable(s)")
        print("   Please add them to backend/.env")
        sys.exit(1)

    # Test 3: Test Supabase connection
    print("\n3️⃣ Testing Supabase connection...")
    try:
        from src.clients.supabase_client import get_supabase_admin
        client = get_supabase_admin()

        # Try a simple query
        result = client.table('profiles').select('id').limit(1).execute()
        print(f"   ✅ Supabase connection successful!")
        print(f"   ✅ Can query database tables")

    except Exception as e:
        print(f"   ❌ Supabase connection failed: {str(e)}")
        if "relation" in str(e).lower():
            print("   💡 Hint: Run migrations first (see migration files in backend/migrations/)")
        sys.exit(1)

    # Test 4: Test Supabase Auth
    print("\n4️⃣ Testing Supabase Auth configuration...")
    try:
        # Check if auth is configured
        auth_result = client.auth.get_session()
        print(f"   ✅ Supabase Auth is configured")

    except Exception as e:
        print(f"   ⚠️  Auth check: {str(e)}")
        print("   💡 This is normal if no user is logged in")

    # Test 5: Check database tables
    print("\n5️⃣ Checking database schema...")
    try:
        tables_to_check = ['profiles', 'documents', 'notifications']

        for table_name in tables_to_check:
            try:
                result = client.table(table_name).select('*').limit(1).execute()
                print(f"   ✅ Table '{table_name}' exists")
            except Exception as e:
                print(f"   ❌ Table '{table_name}' not found")
                print(f"      Error: {str(e)}")

    except Exception as e:
        print(f"   ❌ Schema check failed: {str(e)}")

    # Test 6: Test Gemini API
    print("\n6️⃣ Testing Gemini API configuration...")
    gemini_key = os.getenv("GEMINI_API_KEY")
    if gemini_key:
        print(f"   ✅ GEMINI_API_KEY is set")
        print(f"   💡 Run actual API test separately to verify quota/validity")
    else:
        print(f"   ❌ GEMINI_API_KEY not found")

    # Test 7: Check Python dependencies
    print("\n7️⃣ Checking Python dependencies...")
    required_packages = {
        'fastapi': 'FastAPI',
        'supabase': 'Supabase Client',
        'google.generativeai': 'Google Gemini',
        'pydantic': 'Pydantic',
        'dotenv': 'python-dotenv',
    }

    missing_packages = []
    for package, name in required_packages.items():
        try:
            __import__(package)
            print(f"   ✅ {name} installed")
        except ImportError:
            print(f"   ❌ {name} not installed")
            missing_packages.append(package)

    if missing_packages:
        print(f"\n   ⚠️  Missing {len(missing_packages)} package(s)")
        print("   Run: pip install -r requirements.txt")

    # Summary
    print("\n" + "=" * 60)
    print("Configuration Test Summary")
    print("=" * 60)

    if missing_vars or missing_packages:
        print("❌ Configuration incomplete - see errors above")
        sys.exit(1)
    else:
        print("✅ All configuration checks passed!")
        print("✅ Backend is ready to run")
        print("\nNext steps:")
        print("1. Run migrations: Check backend/migrations/ folder")
        print("2. Start server: uvicorn src.main:app --reload --port 8001")
        print("3. Visit: http://localhost:8001/docs")

else:
    print(f"   ❌ .env file NOT found at: {ENV_PATH}")
    print("\n   📝 Create .env file by copying from .env.example:")
    print(f"      cd {BACKEND_ROOT}")
    print("      cp .env.example .env")
    print("      # Then edit .env and add your credentials")
    sys.exit(1)
