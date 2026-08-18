# Email Notification Test Script
# Tests real email delivery using Resend API
# Recipient: kasimlohar2@gmail.com

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "   EMAIL NOTIFICATION TEST" -ForegroundColor Cyan
Write-Host "========================================`n" -ForegroundColor Cyan

$baseUrl = "http://localhost:8001"
$recipientEmail = "kasimlohar2@gmail.com"

# Step 1: Check backend health
Write-Host "[STEP 1] Checking Backend Health..." -ForegroundColor Yellow
try {
    $health = Invoke-RestMethod -Uri "$baseUrl/health" -Method Get
    Write-Host "✅ Backend is healthy: $($health.status)" -ForegroundColor Green
} catch {
    Write-Host "❌ Backend not running. Please start with:" -ForegroundColor Red
    Write-Host "   cd backend" -ForegroundColor White
    Write-Host "   python -m uvicorn src.main:app --reload --host 0.0.0.0 --port 8001" -ForegroundColor White
    exit 1
}

# Step 2: Check email configuration
Write-Host "`n[STEP 2] Checking Email Configuration..." -ForegroundColor Yellow
try {
    $config = Invoke-RestMethod -Uri "$baseUrl/api/notifications/config" -Method Get

    if ($config.email_enabled) {
        Write-Host "✅ Email Enabled: YES" -ForegroundColor Green
    } else {
        Write-Host "❌ Email Enabled: NO" -ForegroundColor Red
        Write-Host "   Please set RESEND_API_KEY in backend/.env" -ForegroundColor Yellow
        exit 1
    }

    Write-Host "📤 From Email: $($config.notification_settings.from_email)" -ForegroundColor Gray
    Write-Host "🎯 Critical Threshold: $($config.notification_settings.critical_threshold)" -ForegroundColor Gray
} catch {
    Write-Host "❌ Failed to fetch config: $_" -ForegroundColor Red
    exit 1
}

# Step 3: Send test critical email
Write-Host "`n[STEP 3] Sending CRITICAL Priority Test Email..." -ForegroundColor Yellow
Write-Host "📮 Recipient: $recipientEmail" -ForegroundColor Cyan

try {
    $body = @{
        test_type = "critical"
        recipient_email = $recipientEmail
        user_id = "test-user-$(Get-Date -Format 'yyyyMMddHHmmss')"
        document_title = "URGENT: Platform Safety Emergency - Station 5"
        category = "SAFETY"
        priority = 9
    } | ConvertTo-Json

    $response = Invoke-RestMethod -Method POST `
        -Uri "$baseUrl/api/notifications/internal/test" `
        -Headers @{"Content-Type"="application/json"} `
        -Body $body

    Write-Host "✅ $($response.message)" -ForegroundColor Green
} catch {
    Write-Host "❌ Failed to send email: $_" -ForegroundColor Red
    Write-Host $_.Exception.Message -ForegroundColor Red
}

# Step 4: Send test high priority email
Write-Host "`n[STEP 4] Sending HIGH Priority Test Email..." -ForegroundColor Yellow

try {
    $body = @{
        test_type = "routine"
        recipient_email = $recipientEmail
        user_id = "test-user-$(Get-Date -Format 'yyyyMMddHHmmss')"
        document_title = "Monthly Engineering Report - December 2025"
        category = "ENGINEERING"
        priority = 7
    } | ConvertTo-Json

    $response = Invoke-RestMethod -Method POST `
        -Uri "$baseUrl/api/notifications/internal/test" `
        -Headers @{"Content-Type"="application/json"} `
        -Body $body

    Write-Host "✅ $($response.message)" -ForegroundColor Green
} catch {
    Write-Host "❌ Failed to send email: $_" -ForegroundColor Red
}

# Step 5: Send email-only test
Write-Host "`n[STEP 5] Sending Email-Only Test..." -ForegroundColor Yellow

try {
    $body = @{
        test_type = "email"
        recipient_email = $recipientEmail
    } | ConvertTo-Json

    $response = Invoke-RestMethod -Method POST `
        -Uri "$baseUrl/api/notifications/internal/test" `
        -Headers @{"Content-Type"="application/json"} `
        -Body $body

    Write-Host "✅ $($response.message)" -ForegroundColor Green
} catch {
    Write-Host "❌ Failed to send email: $_" -ForegroundColor Red
}

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "           TEST SUMMARY" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

Write-Host "`n📬 CHECK YOUR EMAIL INBOX:" -ForegroundColor Green
Write-Host "   Email: $recipientEmail" -ForegroundColor White
Write-Host "   Expected Emails: 3" -ForegroundColor White

Write-Host "`n📨 Email 1: CRITICAL Priority" -ForegroundColor Cyan
Write-Host "   Subject: [KMRL DataTrack] CRITICAL Document..." -ForegroundColor Gray

Write-Host "`n📨 Email 2: HIGH Priority" -ForegroundColor Cyan
Write-Host "   Subject: [KMRL DataTrack] MEDIUM Document..." -ForegroundColor Gray

Write-Host "`n📨 Email 3: Test Email" -ForegroundColor Cyan
Write-Host "   Subject: Test notification from DataTrack" -ForegroundColor Gray

Write-Host "`n⚠️ CHECK SPAM FOLDER if not in inbox!" -ForegroundColor Yellow

Write-Host "`n========================================`n" -ForegroundColor Cyan
