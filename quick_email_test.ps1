# Quick Email Notification Test Script for DataTrack

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "  DataTrack Email Notification Test" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Testing email delivery to kasimlohar2@gmail.com`n" -ForegroundColor Yellow

# Check if server is running
Write-Host "Checking if backend server is running..." -ForegroundColor White
try {
    $health = Invoke-RestMethod -Method GET -Uri "http://localhost:8001/health" -ErrorAction Stop
    Write-Host "✅ Backend server is running`n" -ForegroundColor Green
} catch {
    Write-Host "❌ Backend server is not running!" -ForegroundColor Red
    Write-Host "Please start the server first:" -ForegroundColor Yellow
    Write-Host "  cd 'D:\SIH 2025\KMRL Project\DataTrack-KMRL-SIH2025\backend'" -ForegroundColor White
    Write-Host "  python -m uvicorn src.main:app --host 0.0.0.0 --port 8001`n" -ForegroundColor White
    exit 1
}

# Test 1: Critical Safety Document
Write-Host "[Test 1/3] CRITICAL SAFETY notification (Priority 9)..." -ForegroundColor Magenta
$body1 = @{
    test_type = "email"
    recipient_email = "kasimlohar2@gmail.com"
    priority = 9
    category = "SAFETY"
} | ConvertTo-Json

try {
    $response1 = Invoke-RestMethod -Method POST `
        -Uri "http://localhost:8001/api/notifications/internal/test" `
        -Headers @{"Content-Type"="application/json"} `
        -Body $body1 `
        -ErrorAction Stop
    Write-Host "   ✅ $($response1.message)" -ForegroundColor Green
} catch {
    Write-Host "   ❌ Failed: $($_.Exception.Message)" -ForegroundColor Red
}

Start-Sleep -Seconds 2

# Test 2: High Priority Engineering Document
Write-Host "`n[Test 2/3] HIGH PRIORITY ENGINEERING notification (Priority 7)..." -ForegroundColor Magenta
$body2 = @{
    test_type = "email"
    recipient_email = "kasimlohar2@gmail.com"
    priority = 7
    category = "ENGINEERING"
} | ConvertTo-Json

try {
    $response2 = Invoke-RestMethod -Method POST `
        -Uri "http://localhost:8001/api/notifications/internal/test" `
        -Headers @{"Content-Type"="application/json"} `
        -Body $body2 `
        -ErrorAction Stop
    Write-Host "   ✅ $($response2.message)" -ForegroundColor Green
} catch {
    Write-Host "   ❌ Failed: $($_.Exception.Message)" -ForegroundColor Red
}

Start-Sleep -Seconds 2

# Test 3: Normal Priority Document
Write-Host "`n[Test 3/3] NORMAL PRIORITY notification (Priority 4)..." -ForegroundColor Magenta
$body3 = @{
    test_type = "routine"
    recipient_email = "kasimlohar2@gmail.com"
} | ConvertTo-Json

try {
    $response3 = Invoke-RestMethod -Method POST `
        -Uri "http://localhost:8001/api/notifications/internal/test" `
        -Headers @{"Content-Type"="application/json"} `
        -Body $body3 `
        -ErrorAction Stop
    Write-Host "   ✅ $($response3.message)" -ForegroundColor Green
} catch {
    Write-Host "   ❌ Failed: $($_.Exception.Message)" -ForegroundColor Red
}

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "           Test Complete!" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "`nNext Steps:" -ForegroundColor Yellow
Write-Host "1. Check kasimlohar2@gmail.com inbox" -ForegroundColor White
Write-Host "2. Also check SPAM/JUNK folder" -ForegroundColor White
Write-Host "3. Look for 3 emails with different priority badges:" -ForegroundColor White
Write-Host "   • CRITICAL (Red badge) - Safety document" -ForegroundColor Red
Write-Host "   • HIGH PRIORITY (Orange badge) - Engineering document" -ForegroundColor DarkYellow
Write-Host "   • NORMAL/MEDIUM (Amber badge) - Routine document" -ForegroundColor Yellow
Write-Host "`n4. Emails should arrive within 30-60 seconds" -ForegroundColor White
Write-Host "`nSender: DataTrack Notifications <noreply@datatrack.onrender.com>`n" -ForegroundColor Gray
