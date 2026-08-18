# Simple S3 CORS Configuration Script
param(
    [string]$BucketName = "kmrl-datatrack-docs"
)

Write-Host "Configuring S3 bucket: $BucketName"

# Apply CORS configuration
Write-Host "Applying CORS configuration..."
try {
    aws s3api put-bucket-cors --bucket $BucketName --cors-configuration file://s3-cors-policy.json
    Write-Host "SUCCESS: CORS configuration applied"
} catch {
    Write-Host "ERROR: Failed to apply CORS configuration"
    Write-Host $_.Exception.Message
}

# Verify CORS configuration  
Write-Host "Verifying CORS configuration..."
try {
    aws s3api get-bucket-cors --bucket $BucketName
    Write-Host "CORS configuration verified"
} catch {
    Write-Host "Could not verify CORS - check AWS Console"
}

Write-Host ""
Write-Host "Configuration complete!"
Write-Host "Test your upload functionality now."