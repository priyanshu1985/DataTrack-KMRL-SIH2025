# S3 Configuration Instructions

## Problem
You're seeing "Access Denied" when accessing S3 object URLs because:
1. CORS policy is not configured (blocks browser uploads)
2. Bucket policy doesn't allow public read access (blocks file viewing)

## Solution

### Step 1: Configure CORS Policy
1. Go to [AWS S3 Console](https://console.aws.amazon.com/s3/)
2. Click on bucket: `kmrl-datatrack-docs`
3. Go to **Permissions** tab
4. Scroll to **Cross-origin resource sharing (CORS)**
5. Click **Edit**
6. Copy and paste content from `s3-cors-policy.json`
7. Click **Save changes**

### Step 2: Configure Bucket Policy (For Public Access)
1. In the same **Permissions** tab
2. Scroll to **Bucket policy**
3. Click **Edit**
4. Copy and paste content from `s3-bucket-policy.json`
5. Click **Save changes**

### Step 3: Enable Public Access
1. Scroll to **Block public access (bucket settings)**
2. Click **Edit**
3. **Uncheck** "Block all public access"
4. **Uncheck** "Block public access to buckets and objects granted through new public bucket or access point policies"
5. Click **Save changes**
6. Type "confirm" when prompted

## Test After Configuration
1. Try uploading a file via the frontend
2. Check if the S3 URL shows the actual file content instead of Access Denied

## Security Note
This configuration allows public read access to all files in the bucket. For production:
- Consider using presigned URLs for downloads instead
- Implement proper IAM policies
- Add CloudFront for better security and performance
