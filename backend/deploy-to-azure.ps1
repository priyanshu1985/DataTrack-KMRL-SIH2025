# DataTrack Backend - Azure Deployment Script
# This script automates the deployment of DataTrack backend to Azure App Service

param(
    [string]$ResourceGroup = "datatrack-rg",
    [string]$AppServicePlan = "datatrack-plan",
    [string]$WebAppName = "datatrack-backend-api",
    [string]$Location = "centralindia",
    [string]$Sku = "B1",
    [switch]$SkipLogin,
    [switch]$SkipResourceCreation
)

Write-Host "🚀 DataTrack Azure Deployment Script" -ForegroundColor Cyan
Write-Host "=====================================" -ForegroundColor Cyan
Write-Host ""

# Check if Azure CLI is installed
try {
    $azVersion = az --version
    Write-Host "✅ Azure CLI detected" -ForegroundColor Green
} catch {
    Write-Host "❌ Azure CLI not found!" -ForegroundColor Red
    Write-Host "   Please install from: https://aka.ms/installazurecli" -ForegroundColor Yellow
    exit 1
}

# Login to Azure
if (-not $SkipLogin) {
    Write-Host "🔐 Logging into Azure..." -ForegroundColor Yellow
    az login
    if ($LASTEXITCODE -ne 0) {
        Write-Host "❌ Azure login failed!" -ForegroundColor Red
        exit 1
    }
    Write-Host "✅ Logged in successfully" -ForegroundColor Green
    Write-Host ""
}

# List subscriptions
Write-Host "📋 Available subscriptions:" -ForegroundColor Yellow
az account list --output table
Write-Host ""

$subscription = Read-Host "Enter subscription ID (or press Enter to use default)"
if ($subscription) {
    az account set --subscription $subscription
    Write-Host "✅ Using subscription: $subscription" -ForegroundColor Green
}

# Create resources if needed
if (-not $SkipResourceCreation) {
    Write-Host ""
    Write-Host "🏗️  Creating Azure resources..." -ForegroundColor Yellow
    
    # Create Resource Group
    Write-Host "   Creating resource group: $ResourceGroup" -ForegroundColor Cyan
    az group create --name $ResourceGroup --location $Location
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "   ✅ Resource group created" -ForegroundColor Green
    }
    
    # Create App Service Plan
    Write-Host "   Creating App Service plan: $AppServicePlan" -ForegroundColor Cyan
    az appservice plan create `
        --name $AppServicePlan `
        --resource-group $ResourceGroup `
        --sku $Sku `
        --is-linux
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "   ✅ App Service plan created" -ForegroundColor Green
    }
    
    # Create Web App
    Write-Host "   Creating Web App: $WebAppName" -ForegroundColor Cyan
    az webapp create `
        --resource-group $ResourceGroup `
        --plan $AppServicePlan `
        --name $WebAppName `
        --runtime "PYTHON:3.11"
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "   ✅ Web App created" -ForegroundColor Green
    } else {
        Write-Host "   ⚠️  Web App might already exist or name is taken" -ForegroundColor Yellow
    }
}

# Configure startup command
Write-Host ""
Write-Host "⚙️  Configuring startup command..." -ForegroundColor Yellow
az webapp config set `
    --resource-group $ResourceGroup `
    --name $WebAppName `
    --startup-file "startup.txt"

if ($LASTEXITCODE -eq 0) {
    Write-Host "✅ Startup command configured" -ForegroundColor Green
}

# Enable logging
Write-Host ""
Write-Host "📊 Enabling application logging..." -ForegroundColor Yellow
az webapp log config `
    --resource-group $ResourceGroup `
    --name $WebAppName `
    --docker-container-logging filesystem `
    --level information

if ($LASTEXITCODE -eq 0) {
    Write-Host "✅ Logging enabled" -ForegroundColor Green
}

# Enable Always On (if not Free tier)
if ($Sku -ne "F1") {
    Write-Host ""
    Write-Host "⚡ Enabling Always On..." -ForegroundColor Yellow
    az webapp config set `
        --resource-group $ResourceGroup `
        --name $WebAppName `
        --always-on true
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✅ Always On enabled" -ForegroundColor Green
    }
}

# Enable HTTPS only
Write-Host ""
Write-Host "🔒 Enforcing HTTPS..." -ForegroundColor Yellow
az webapp update `
    --resource-group $ResourceGroup `
    --name $WebAppName `
    --https-only true

if ($LASTEXITCODE -eq 0) {
    Write-Host "✅ HTTPS enforced" -ForegroundColor Green
}

# Configure deployment
Write-Host ""
Write-Host "📤 Setting up Git deployment..." -ForegroundColor Yellow
$deployUrl = az webapp deployment source config-local-git `
    --resource-group $ResourceGroup `
    --name $WebAppName `
    --query url `
    --output tsv

if ($LASTEXITCODE -eq 0) {
    Write-Host "✅ Git deployment configured" -ForegroundColor Green
    Write-Host "   Deploy URL: $deployUrl" -ForegroundColor Cyan
}

# Show deployment credentials
Write-Host ""
Write-Host "🔑 Getting deployment credentials..." -ForegroundColor Yellow
Write-Host "   ⚠️  Save these credentials securely!" -ForegroundColor Yellow

$creds = az webapp deployment list-publishing-credentials `
    --resource-group $ResourceGroup `
    --name $WebAppName `
    --query "{username:publishingUserName, password:publishingPassword}" `
    --output json | ConvertFrom-Json

Write-Host "   Username: $($creds.username)" -ForegroundColor Cyan
Write-Host "   Password: $($creds.password)" -ForegroundColor Cyan

# Summary
Write-Host ""
Write-Host "=====================================" -ForegroundColor Cyan
Write-Host "🎉 Deployment Setup Complete!" -ForegroundColor Green
Write-Host "=====================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "📝 Next Steps:" -ForegroundColor Yellow
Write-Host ""
Write-Host "1️⃣  Configure environment variables:" -ForegroundColor White
Write-Host "   az webapp config appsettings set \\" -ForegroundColor Gray
Write-Host "     --resource-group $ResourceGroup \\" -ForegroundColor Gray
Write-Host "     --name $WebAppName \\" -ForegroundColor Gray
Write-Host "     --settings GEMINI_API_KEY='your_key' SUPABASE_URL='your_url' ..." -ForegroundColor Gray
Write-Host ""
Write-Host "2️⃣  Deploy your code:" -ForegroundColor White
Write-Host "   cd backend" -ForegroundColor Gray
Write-Host "   git init" -ForegroundColor Gray
Write-Host "   git add ." -ForegroundColor Gray
Write-Host "   git commit -m 'Initial deployment'" -ForegroundColor Gray
Write-Host "   git remote add azure $deployUrl" -ForegroundColor Gray
Write-Host "   git push azure main" -ForegroundColor Gray
Write-Host ""
Write-Host "3️⃣  Monitor deployment:" -ForegroundColor White
Write-Host "   az webapp log tail --resource-group $ResourceGroup --name $WebAppName" -ForegroundColor Gray
Write-Host ""
Write-Host "🌐 Your API will be available at:" -ForegroundColor Yellow
Write-Host "   https://$WebAppName.azurewebsites.net" -ForegroundColor Cyan
Write-Host "   https://$WebAppName.azurewebsites.net/docs" -ForegroundColor Cyan
Write-Host ""
Write-Host "📚 Full deployment guide: backend/AZURE_DEPLOYMENT_GUIDE.md" -ForegroundColor Yellow
Write-Host ""
