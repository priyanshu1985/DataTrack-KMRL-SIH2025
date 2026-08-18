# Test script for cleaned DataTrack routes
# Tests all essential endpoints after cleanup

$baseUrl = "http://localhost:8001"
$testUserId = "test-user-$(Get-Random)"

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "Testing DataTrack Clean Routes" -ForegroundColor Cyan
Write-Host "========================================`n" -ForegroundColor Cyan

# Test counter
$passed = 0
$failed = 0

function Test-Endpoint {
    param(
        [string]$Name,
        [string]$Url,
        [string]$Method = "GET",
        [hashtable]$Body = $null,
        [int]$ExpectedStatus = 200
    )

    Write-Host "Testing: $Name" -NoNewline

    try {
        $params = @{
            Uri = $Url
            Method = $Method
            ErrorAction = 'Stop'
        }

        if ($Body) {
            $params.Body = ($Body | ConvertTo-Json)
            $params.ContentType = "application/json"
        }

        $response = Invoke-WebRequest @params

        if ($response.StatusCode -eq $ExpectedStatus) {
            Write-Host " OK PASS" -ForegroundColor Green
            $script:passed++
            return $true
        }
        else {
            Write-Host " X FAIL (Status: $($response.StatusCode))" -ForegroundColor Red
            $script:failed++
            return $false
        }
    }
    catch {
        Write-Host " X FAIL" -ForegroundColor Red
        $script:failed++
        return $false
    }
}

function Test-EndpointRemoved {
    param(
        [string]$Name,
        [string]$Url,
        [string]$Method = "GET"
    )

    Write-Host "Testing (should be removed): $Name" -NoNewline

    try {
        $response = Invoke-WebRequest -Uri $Url -Method $Method -ErrorAction Stop
        Write-Host " X FAIL (Still exists!)" -ForegroundColor Red
        $script:failed++
        return $false
    }
    catch {
        if ($_.Exception.Response.StatusCode.value__ -eq 404) {
            Write-Host " OK PASS (Correctly removed)" -ForegroundColor Green
            $script:passed++
            return $true
        }
        else {
            Write-Host " ? UNKNOWN" -ForegroundColor Yellow
            return $false
        }
    }
}

# ============================================================================
# TEST ESSENTIAL ROUTES (should work)
# ============================================================================

Write-Host "`n--- Essential AI Service Routes ---" -ForegroundColor Yellow

Test-Endpoint -Name "Health Check" -Url "$baseUrl/health"
Test-Endpoint -Name "Root Info" -Url "$baseUrl/"
Test-Endpoint -Name "Metrics (Prometheus)" -Url "$baseUrl/metrics"
Test-Endpoint -Name "API Documentation" -Url "$baseUrl/docs"

Write-Host "`n--- Essential AI Processing Routes ---" -ForegroundColor Yellow

$classifyBody = @{
    text = "Railway maintenance contract for track replacement urgent deadline next week"
    language_hint = "en"
    include_reasoning = $true
}
Test-Endpoint -Name "Classify Document" -Url "$baseUrl/api/classify" -Method POST -Body $classifyBody

$extractBody = @{
    text = "Contract between KMRL and ABC Construction dated 15-Nov-2024 for Rs 5,00,000"
    category = "ENGINEERING"
}
Test-Endpoint -Name "Extract Entities" -Url "$baseUrl/api/extract" -Method POST -Body $extractBody

$priorityBody = @{
    text = "Urgent safety inspection required before December 10th"
    category = "SAFETY"
}
Test-Endpoint -Name "Priority Scoring" -Url "$baseUrl/api/priority" -Method POST -Body $priorityBody

$summarizeBody = @{
    text = "This is a detailed engineering report about railway track maintenance procedures and safety protocols that need to be implemented across all metro stations."
    category = "ENGINEERING"
    include_action_items = $true
}
Test-Endpoint -Name "Summarize Document" -Url "$baseUrl/api/summarize" -Method POST -Body $summarizeBody

$embedBody = @{
    texts = @("Railway maintenance", "Track inspection")
    model = "gemini"
}
Test-Endpoint -Name "Generate Embeddings" -Url "$baseUrl/api/embed" -Method POST -Body $embedBody

$searchBody = @{
    query = "railway maintenance"
    top_k = 5
}
Test-Endpoint -Name "Semantic Search" -Url "$baseUrl/api/search" -Method POST -Body $searchBody

# ============================================================================
# TEST REMOVED ROUTES (should return 404)
# ============================================================================

Write-Host "`n--- Removed AI Routes (should be 404) ---" -ForegroundColor Yellow

Test-EndpointRemoved -Name "Classify with Gemini (removed)" -Url "$baseUrl/api/classify/gemini" -Method POST
Test-EndpointRemoved -Name "Classify Compare (removed)" -Url "$baseUrl/api/classify/compare" -Method POST
Test-EndpointRemoved -Name "Batch Classify (removed)" -Url "$baseUrl/api/classify/batch" -Method POST
Test-EndpointRemoved -Name "Index Document (removed)" -Url "$baseUrl/api/index" -Method POST
Test-EndpointRemoved -Name "Find Similar (removed)" -Url "$baseUrl/api/similar/test-id"
Test-EndpointRemoved -Name "Text Similarity (removed)" -Url "$baseUrl/api/similarity" -Method POST
Test-EndpointRemoved -Name "Metrics Summary (removed)" -Url "$baseUrl/api/metrics/summary"
Test-EndpointRemoved -Name "GCloud Status (removed)" -Url "$baseUrl/api/services/google-cloud/status"
Test-EndpointRemoved -Name "Test 400 Error (removed)" -Url "$baseUrl/api/test/errors/400"
Test-EndpointRemoved -Name "Test 500 Error (removed)" -Url "$baseUrl/api/test/errors/500"
Test-EndpointRemoved -Name "Test Slow Endpoint (removed)" -Url "$baseUrl/api/test/slow-endpoint"

Write-Host "`n--- Removed Document Routes (should be 404) ---" -ForegroundColor Yellow

Test-EndpointRemoved -Name "Document Health (removed)" -Url "$baseUrl/api/documents/health"
Test-EndpointRemoved -Name "Document Test (removed)" -Url "$baseUrl/api/documents/test"
Test-EndpointRemoved -Name "Test Supabase (removed)" -Url "$baseUrl/api/documents/test/supabase"
Test-EndpointRemoved -Name "Test Workflow (removed)" -Url "$baseUrl/api/documents/test/workflow" -Method POST
Test-EndpointRemoved -Name "Presign Upload (removed)" -Url "$baseUrl/api/documents/presign" -Method POST
Test-EndpointRemoved -Name "Upload Proxy (removed)" -Url "$baseUrl/api/documents/upload-proxy" -Method POST

# ============================================================================
# SUMMARY
# ============================================================================

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "Test Summary" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Passed: $passed" -ForegroundColor Green
Write-Host "Failed: $failed" -ForegroundColor Red
Write-Host "Total:  $($passed + $failed)" -ForegroundColor White

if ($failed -eq 0) {
    Write-Host "`nOK All tests passed!" -ForegroundColor Green
}
else {
    Write-Host "`nX Some tests failed" -ForegroundColor Red
}

Write-Host "`n========================================" -ForegroundColor Cyan
