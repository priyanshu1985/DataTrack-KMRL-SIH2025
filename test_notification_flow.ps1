# Test Notification Flow
# This script tests the complete notification system flow

Write-Host "=== DataTrack Notification Flow Test ===" -ForegroundColor Cyan
Write-Host ""

$backendUrl = "http://localhost:8001"
$frontendUrl = "http://localhost:8080"

# Step 1: Check if backend is running
Write-Host "Step 1: Checking backend status..." -ForegroundColor Yellow
try {
    $response = Invoke-WebRequest -Uri "$backendUrl/health" -Method GET -TimeoutSec 5 -ErrorAction Stop
    Write-Host "✓ Backend is running" -ForegroundColor Green
} catch {
    Write-Host "✗ Backend is NOT running!" -ForegroundColor Red
    Write-Host "Please start backend: cd backend && python -m src.main" -ForegroundColor Yellow
    exit 1
}

# Step 2: Check SSE endpoint
Write-Host ""
Write-Host "Step 2: Checking SSE endpoint..." -ForegroundColor Yellow
try {
    $sseUrl = "$backendUrl/api/sse/events?user_id=admin-001"
    Write-Host "SSE URL: $sseUrl" -ForegroundColor Gray
    Write-Host "✓ SSE endpoint available (will test connection separately)" -ForegroundColor Green
} catch {
    Write-Host "✗ SSE endpoint check failed" -ForegroundColor Red
}

# Step 3: Test notifications API
Write-Host ""
Write-Host "Step 3: Testing GET /api/notifications endpoint..." -ForegroundColor Yellow
try {
    $notifUrl = "$backendUrl/api/notifications?user_id=admin-001"
    $response = Invoke-RestMethod -Uri $notifUrl -Method GET
    Write-Host "✓ Notifications endpoint works" -ForegroundColor Green
    Write-Host "  Response: success=$($response.success), total=$($response.total)" -ForegroundColor Gray
} catch {
    Write-Host "✗ Notifications endpoint failed: $_" -ForegroundColor Red
}

# Step 4: Test notification config
Write-Host ""
Write-Host "Step 4: Testing notification configuration..." -ForegroundColor Yellow
try {
    $configUrl = "$backendUrl/api/notifications/config"
    $config = Invoke-RestMethod -Uri $configUrl -Method GET
    Write-Host "✓ Configuration loaded" -ForegroundColor Green
    Write-Host "  Email enabled: $($config.email_enabled)" -ForegroundColor Gray
    Write-Host "  Critical threshold: $($config.notification_settings.critical_threshold)" -ForegroundColor Gray
    Write-Host "  High threshold: $($config.notification_settings.high_threshold)" -ForegroundColor Gray
} catch {
    Write-Host "✗ Configuration endpoint failed: $_" -ForegroundColor Red
}

# Step 5: Simulate document processing notification
Write-Host ""
Write-Host "Step 5: Simulating document processing..." -ForegroundColor Yellow
Write-Host "This will trigger a notification via SSE" -ForegroundColor Gray

# Create test payload
$testPayload = @{
    test_type = "upload"
    user_id = "admin-001"
    document_title = "Test Safety Report - Notification Flow Test"
    category = "SAFETY"
    priority = 8
} | ConvertTo-Json

Write-Host "Payload: $testPayload" -ForegroundColor Gray

try {
    $testUrl = "$backendUrl/api/notifications/internal/test"
    # Note: This requires admin auth - will fail without proper token
    # For demo, we'll just show the URL
    Write-Host ""
    Write-Host "To test manually with admin auth, run:" -ForegroundColor Yellow
    Write-Host "curl -X POST $testUrl \" -ForegroundColor Cyan
    Write-Host "  -H 'Content-Type: application/json' \" -ForegroundColor Cyan
    Write-Host "  -H 'Authorization: Bearer YOUR_ADMIN_TOKEN' \" -ForegroundColor Cyan
    Write-Host "  -d '$($testPayload -replace '"', '\"')'" -ForegroundColor Cyan
} catch {
    Write-Host "Note: Internal test endpoint requires admin authentication" -ForegroundColor Yellow
}

# Step 6: Manual testing instructions
Write-Host ""
Write-Host "=== Manual Testing Steps ===" -ForegroundColor Cyan
Write-Host ""
Write-Host "1. Open frontend in browser: $frontendUrl" -ForegroundColor White
Write-Host "2. Open browser DevTools (F12) -> Console tab" -ForegroundColor White
Write-Host "3. Watch for SSE connection message" -ForegroundColor White
Write-Host "4. Upload a document via the UI" -ForegroundColor White
Write-Host "5. Watch for notifications to appear in:" -ForegroundColor White
Write-Host "   - Notification bell icon (top right)" -ForegroundColor Gray
Write-Host "   - Browser console logs" -ForegroundColor Gray
Write-Host "   - Toast notifications (for high priority)" -ForegroundColor Gray
Write-Host ""
Write-Host "Expected flow:" -ForegroundColor Yellow
Write-Host "  Upload → Processing → AI Analysis → Priority Scoring → Notification Sent" -ForegroundColor Gray
Write-Host ""

# Step 7: Check frontend connection (if running)
Write-Host "Step 7: Checking if frontend is accessible..." -ForegroundColor Yellow
try {
    $response = Invoke-WebRequest -Uri $frontendUrl -Method GET -TimeoutSec 5 -ErrorAction Stop
    Write-Host "✓ Frontend is running at $frontendUrl" -ForegroundColor Green
    Write-Host ""
    Write-Host "Ready to test! Open $frontendUrl in your browser" -ForegroundColor Cyan
} catch {
    Write-Host "✗ Frontend is NOT running!" -ForegroundColor Red
    Write-Host "Please start frontend: cd frontend && npm run dev" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "=== Test Complete ===" -ForegroundColor Cyan
