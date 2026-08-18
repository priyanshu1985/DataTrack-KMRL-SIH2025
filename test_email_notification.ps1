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

    Write-Host "📧 Email Enabled: " -NoNewline -ForegroundColor White
    if ($config.email_enabled) {
        Write-Host "YES ✅" -ForegroundColor Green
    } else {
        Write-Host "NO ❌" -ForegroundColor Red
        Write-Host "   Please set RESEND_API_KEY in backend/.env" -ForegroundColor Yellow
        exit 1
    }

    Write-Host "📤 From Email: $($config.notification_settings.from_email)" -ForegroundColor Gray
    Write-Host "🎯 Critical Threshold: $($config.notification_settings.critical_threshold)" -ForegroundColor Gray
    Write-Host "📊 High Threshold: $($config.notification_settings.high_threshold)" -ForegroundColor Gray
} catch {
    Write-Host "❌ Failed to fetch config: $_" -ForegroundColor Red
    exit 1
}

# Step 3: Send test critical email
Write-Host "`n[STEP 3] Sending CRITICAL Priority Test Email..." -ForegroundColor Yellow
Write-Host "📮 Recipient: $recipientEmail" -ForegroundColor Cyan

try {
    $response = Invoke-RestMethod -Method POST `
        -Uri "$baseUrl/api/notifications/internal/test" `
        -Headers @{"Content-Type"="application/json"} `
        -Body (@{
            test_type = "critical"
            recipient_email = $recipientEmail
            user_id = "test-user-$(Get-Date -Format 'yyyyMMddHHmmss')"
            document_title = "URGENT: Platform Safety Emergency - Station 5"
            category = "SAFETY"
            priority = 9
        } | ConvertTo-Json)

    Write-Host "✅ $($response.message)" -ForegroundColor Green
} catch {
    Write-Host "❌ Failed to send email: $_" -ForegroundColor Red
    Write-Host $_.Exception.Message -ForegroundColor Red
    exit 1
}

# Step 4: Send test high priority email
Write-Host "`n[STEP 4] Sending HIGH Priority Test Email..." -ForegroundColor Yellow

try {
    $response = Invoke-RestMethod -Method POST `
        -Uri "$baseUrl/api/notifications/internal/test" `
        -Headers @{"Content-Type"="application/json"} `
        -Body (@{
            test_type = "routine"
            recipient_email = $recipientEmail
            user_id = "test-user-$(Get-Date -Format 'yyyyMMddHHmmss')"
            document_title = "Monthly Engineering Report - December 2025"
            category = "ENGINEERING"
            priority = 7
        } | ConvertTo-Json)

    Write-Host "✅ $($response.message)" -ForegroundColor Green
} catch {
    Write-Host "❌ Failed to send email: $_" -ForegroundColor Red
}

# Step 5: Send email-only test
Write-Host "`n[STEP 5] Sending Email-Only Test..." -ForegroundColor Yellow

try {
    $response = Invoke-RestMethod -Method POST `
        -Uri "$baseUrl/api/notifications/internal/test" `
        -Headers @{"Content-Type"="application/json"} `
        -Body (@{
            test_type = "email"
            recipient_email = $recipientEmail
        } | ConvertTo-Json)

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
Write-Host "   From: DataTrack Notifications <noreply@datatrack.onrender.com>" -ForegroundColor Gray
Write-Host "   Subject: [KMRL DataTrack] CRITICAL Document: URGENT: Platform Safety..." -ForegroundColor Gray
Write-Host "   Priority Badge: RED (CRITICAL)" -ForegroundColor Red
Write-Host "`n📨 Email 2: HIGH Priority" -ForegroundColor Cyan
Write-Host "   Subject: [KMRL DataTrack] MEDIUM Document: Monthly Engineering..." -ForegroundColor Gray
Write-Host "   Priority Badge: AMBER (MEDIUM)" -ForegroundColor Yellow
Write-Host "`n📨 Email 3: Test Email" -ForegroundColor Cyan
Write-Host "   Subject: Test notification from DataTrack" -ForegroundColor Gray

Write-Host "`n⚠️ CHECK SPAM FOLDER if not in inbox!" -ForegroundColor Yellow

Write-Host "`n📊 WHAT TO LOOK FOR:" -ForegroundColor Cyan
Write-Host "✓ Professional HTML formatting" -ForegroundColor White
Write-Host "✓ Color-coded priority badges" -ForegroundColor White
Write-Host "✓ Document details (title, category, priority)" -ForegroundColor White
Write-Host "✓ AI summary section" -ForegroundColor White
Write-Host "✓ 'View Document' action button" -ForegroundColor White
Write-Host "✓ KMRL branding and footer" -ForegroundColor White

Write-Host "`n🔍 DEBUGGING:" -ForegroundColor Cyan
Write-Host "   Backend Logs: Check terminal for '✅ Email sent to...'" -ForegroundColor White
Write-Host "   Resend Dashboard: https://resend.com/emails" -ForegroundColor White
Write-Host "   Rate Limits: 1.5s delay between emails (built-in)" -ForegroundColor White

Write-Host "`n========================================`n" -ForegroundColor Cyan
