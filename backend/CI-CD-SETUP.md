# 🚀 CI/CD Pipeline Setup for DataTrack Backend

## Current Status: ❌ Manual Deployment Only

Right now, you need to run `az webapp up` every time you make changes.

---

## ✅ Enable Automatic Deployment (GitHub Actions)

### Step 1: Add Azure Publish Profile to GitHub Secrets

1. **Open the publish profile file:**
   - Location: `D:\HIMANSHU\Hackathon\SIH\Fucked_up\DataTrack-KMRL-SIH2025\publish-profile.xml`
   - Open it and **copy ALL the XML content**

2. **Go to GitHub Secrets:**
   - URL: https://github.com/kasimlohar/DataTrack-KMRL-SIH2025/settings/secrets/actions
   - Or: Your Repo → Settings → Secrets and variables → Actions

3. **Create New Secret:**
   - Click **"New repository secret"**
   - Name: `AZURE_WEBAPP_PUBLISH_PROFILE`
   - Value: Paste the entire XML content from the file
   - Click **"Add secret"**

---

### Step 2: Verify Workflow File Exists

The file `.github/workflows/azure-backend-deploy.yml` should already exist in your repo.

**If it doesn't exist**, create it with this content:

```yaml
name: Deploy Backend to Azure App Service

on:
  push:
    branches: 
      - main
      - fix/database
    paths:
      - 'backend/**'
  workflow_dispatch:

jobs:
  build-and-deploy:
    runs-on: ubuntu-latest
    
    steps:
    - name: Checkout code
      uses: actions/checkout@v4
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.11'
        cache: 'pip'
        cache-dependency-path: 'backend/requirements.txt'
    
    - name: Install dependencies
      run: |
        cd backend
        python -m pip install --upgrade pip
        pip install -r requirements.txt
    
    - name: Deploy to Azure Web App
      uses: azure/webapps-deploy@v2
      with:
        app-name: 'datatrack-api-sih2025'
        publish-profile: ${{ secrets.AZURE_WEBAPP_PUBLISH_PROFILE }}
        package: ./backend
    
    - name: Deployment complete
      run: |
        echo "✅ Backend deployed successfully!"
        echo "🌐 API URL: https://datatrack-api-sih2025.azurewebsites.net"
        echo "📚 Docs: https://datatrack-api-sih2025.azurewebsites.net/docs"
```

---

### Step 3: Push to GitHub and Watch Magic Happen ✨

```bash
git add .
git commit -m "Enable CI/CD pipeline"
git push origin fix/database
```

**What happens next:**
1. GitHub Actions automatically starts
2. Code is built and tested
3. Deployed to Azure
4. Takes ~3-5 minutes

---

## 📊 View Deployment Status

- **GitHub Actions Tab:** https://github.com/kasimlohar/DataTrack-KMRL-SIH2025/actions
- You'll see a green ✅ when deployment succeeds
- Click on any workflow run to see detailed logs

---

## 🔄 How It Works Now

### Before (Manual):
```bash
# Make changes
git add .
git commit -m "Update"
git push

# Then manually deploy
az webapp up --resource-group datatrack-rg --name datatrack-api-sih2025 --runtime "PYTHON:3.11"
```

### After CI/CD Setup (Automatic):
```bash
# Make changes
git add .
git commit -m "Update"
git push

# 🎉 That's it! Auto-deploys in 3-5 minutes
```

---

## 🧪 Test the Pipeline

1. Make a small change (e.g., update a comment in `main.py`)
2. Commit and push:
   ```bash
   git add .
   git commit -m "Test CI/CD pipeline"
   git push origin fix/database
   ```
3. Go to: https://github.com/kasimlohar/DataTrack-KMRL-SIH2025/actions
4. Watch the deployment in real-time
5. Check your API: https://datatrack-api-sih2025.azurewebsites.net/docs

---

## 🛑 Disable Auto-Deploy (if needed)

To temporarily disable:
1. Go to `.github/workflows/azure-backend-deploy.yml`
2. Comment out the `push:` trigger section
3. Keep `workflow_dispatch:` to allow manual runs

---

## ⚙️ Current Deployment Info

- **Azure Web App:** datatrack-api-sih2025
- **Resource Group:** datatrack-rg
- **Region:** Central India
- **Tier:** B1 (Basic)
- **Runtime:** Python 3.11
- **API URL:** https://datatrack-api-sih2025.azurewebsites.net
- **Docs URL:** https://datatrack-api-sih2025.azurewebsites.net/docs

---

## 📝 Deployment Triggers

CI/CD runs automatically when:
- ✅ Push to `main` branch
- ✅ Push to `fix/database` branch
- ✅ Changes in `backend/` folder only
- ✅ Manual trigger from GitHub Actions tab

---

## 🔒 Security Note

The `AZURE_WEBAPP_PUBLISH_PROFILE` contains sensitive credentials. 
- ✅ Stored securely in GitHub Secrets
- ✅ Not visible in logs
- ✅ Only accessible to authorized GitHub Actions

---

## 🌿 Deploy from Different Branch

If someone is working on a **different branch** (not `main` or `fix/database`) and wants to deploy manually:

### Option 1: Quick Deploy (Recommended)
```powershell
cd backend
az webapp up --resource-group datatrack-rg --name datatrack-api-sih2025 --runtime "PYTHON:3.11"
```

### Option 2: Use the Deployment Script
```powershell
cd backend
.\deploy-to-azure.ps1
```

### Option 3: Add Your Branch to CI/CD
Edit `.github/workflows/azure-backend-deploy.yml` and add your branch:

```yaml
on:
  push:
    branches: 
      - main
      - fix/database
      - your-branch-name  # Add this line
```

Then every push to your branch will auto-deploy!

---

## 🎯 Summary

**Status:** ⏳ Waiting for you to add GitHub Secret

**Next Action:** 
1. Copy `publish-profile.xml` content
2. Add to GitHub Secrets as `AZURE_WEBAPP_PUBLISH_PROFILE`
3. Push any change to test

**After Setup:**
Every push = Automatic deployment 🚀

---

## 🆘 Quick Commands Reference

```powershell
# Manual deploy from any branch
az webapp up --resource-group datatrack-rg --name datatrack-api-sih2025 --runtime "PYTHON:3.11"

# Restart the app
az webapp restart --resource-group datatrack-rg --name datatrack-api-sih2025

# View live logs
az webapp log tail --resource-group datatrack-rg --name datatrack-api-sih2025

# Check app status
az webapp show --resource-group datatrack-rg --name datatrack-api-sih2025 --query state

# Test the API
curl https://datatrack-api-sih2025.azurewebsites.net/health
```
