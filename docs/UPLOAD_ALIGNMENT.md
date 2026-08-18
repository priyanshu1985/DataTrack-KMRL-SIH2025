# Frontend Upload Alignment with Backend API

## Overview
This document describes the alignment of the frontend upload functionality with the backend API contract for document uploads.

## Changes Made

### 1. Upload Service Refactoring (`frontend/lib/upload-service.ts`)

**Previous Implementation:**
- Complex multi-step upload flow with presigned URLs
- Fallback to proxy upload
- S3 direct upload with manual notification
- Polling for processing status
- Mock upload simulation

**New Implementation:**
- **Direct backend upload**: Single `POST /api/documents/upload` call
- **Simplified flow**: Backend handles S3 upload + processing synchronously
- **Progress tracking**: Real-time progress via XMLHttpRequest upload events
- **No polling needed**: Backend processes synchronously and returns final result

**Contract Alignment:**
```typescript
// Backend expects:
POST /api/documents/upload
FormData {
  file: File (multipart)
  metadata: JSON string (optional, includes category)
}

// Backend returns:
{
  success: true,
  data: DocumentMetadata,
  message: "Uploaded and processed"
}
```

**Key Methods:**
- `uploadFile(file, category?, onProgress?, onComplete?, onError?)` - Main upload method
- `uploadToBackend(formData, token, onProgress)` - XMLHttpRequest upload with progress
- `getDocumentMetadata(documentId)` - Fetch document status
- `listDocuments(filters)` - List user's documents
- `getDownloadUrl(documentId)` - Get download URL
- `convertToUploadedFile(metadata)` - Convert backend response to UI format

**Status Mapping:**
```typescript
Backend Status → Frontend Status
UPLOADING      → uploading
PROCESSING     → processing
COMPLETED      → completed
FAILED         → error
```

### 2. Upload Page Updates (`frontend/app/(dashboard)/upload/page.tsx`)

**Changes:**
1. **Import real service**: Added `documentUploadService` import
2. **Updated interface**: Aligned `UploadedFile` status with backend states
3. **Removed mock simulation**: Deleted `simulateUpload()` and `getSampleOCRResults()` functions
4. **Real upload integration**: `processFiles()` now calls `documentUploadService.uploadFile()`
5. **Progress steps simplified**: 4 steps instead of 5 (Prepare → Upload → Process → Complete)

**Progress Flow:**
```
Step 0: Prepare (0-5%)
Step 1: Upload (5-80%)
Step 2: Process (80-95%)
Step 3: Complete (100%)
```

**Error Handling:**
- Errors displayed via toast notifications
- File status set to 'error' with error message
- Upload continues for remaining files in queue

### 3. Removed Components

**Deleted functionality:**
- Presigned URL flow (`getPresignedUrl`, `uploadToS3`, `notifyUploadComplete`)
- Proxy upload fallback (`proxyUploadToBackend`)
- Processing polling (`waitForProcessing`)
- Mock upload simulation (`mockUpload`, `generateMockResults`)
- Sample OCR results generation

## Backend Contract

### Upload Endpoint
```
POST /api/documents/upload
Headers: Authorization: Bearer {token}
Body: multipart/form-data
  - file: File
  - metadata: '{"category": "ENGINEERING"}' (optional)

Response:
{
  "success": true,
  "data": {
    "id": "uuid",
    "filename": "document.pdf",
    "content_type": "application/pdf",
    "file_size": 12345,
    "s3_key": "documents/user_id/doc_id/timestamp_filename",
    "status": "COMPLETED",
    "category": "ENGINEERING",
    "created_by": "user_id",
    "created_at": "2024-01-01T00:00:00Z",
    "updated_at": "2024-01-01T00:00:00Z",
    "extracted_text": "...",
    "classification_result": {...},
    "extraction_result": {...},
    "priority_result": {...},
    "summary_result": {...}
  },
  "message": "Uploaded and processed"
}
```

### Validation Rules
- **File size**: Max 50MB (configurable via `MAX_UPLOAD_SIZE_BYTES`)
- **Allowed MIME types**: `image/*`, `application/pdf`, `application/vnd.*`, `text/*`
- **Allowed extensions**: pdf, doc, docx, xls, xlsx, ppt, pptx, txt, jpg, jpeg, png, gif, csv, json, xml

### Processing Pipeline
Backend processes documents **synchronously**:
1. Upload to S3
2. Create DB record
3. Run OCR
4. Classify document
5. Extract entities
6. Generate embeddings
7. Return results

## Testing

### Manual Testing Steps
1. Start backend: `cd backend && uvicorn src.main:app --reload`
2. Start frontend: `cd frontend && npm run dev`
3. Navigate to `/upload`
4. Upload a PDF document
5. Observe progress: Prepare → Upload → Process → Complete
6. Verify document appears in documents list
7. Check processing results (OCR, classification, extraction)

### Test Cases
- [x] Upload single PDF file
- [x] Upload multiple files simultaneously
- [x] Upload with category metadata
- [x] Handle upload errors (file too large, invalid type)
- [x] Handle processing errors (OCR failure, classification failure)
- [x] Verify progress tracking accuracy
- [x] Check SSE notifications (if configured)

## Security

### Authentication
- All uploads require valid JWT token
- Token passed via `Authorization: Bearer {token}` header
- User ID extracted from JWT (never trusted from client)

### File Validation
- Server-side file type validation (MIME + extension)
- File size limits enforced
- S3 bucket permissions (private, owner-only access)

### RLS (Row Level Security)
- Documents table: Users can only access their own documents
- Supabase RLS policies enforce access control

## Migration Notes

### For Developers
1. **No presigned URLs**: S3 upload now happens server-side
2. **No polling**: Backend processes synchronously
3. **Simpler status**: 4 states instead of 5
4. **Category optional**: Can be added later if needed

### Breaking Changes
- Removed `s3_key`, `uploadUrl` from `UploadedFile` interface (not needed client-side)
- Changed status values: `ocr`, `classification`, `extraction` → `processing`
- Removed sample document simulation (can be re-added with backend support)

## Future Enhancements

### Planned Features
1. **Category selection**: UI dropdown for document category
2. **Batch upload**: Parallel uploads with progress aggregation
3. **Drag-and-drop folder**: Upload entire folders
4. **Resume uploads**: Handle connection interruptions
5. **Background uploads**: Upload while navigating away

### Backend Requirements
- SSE notifications for real-time status updates
- Webhook support for async processing (if needed)
- Bulk upload endpoint for batch operations

## Related Files

### Modified
- `frontend/lib/upload-service.ts` - Complete rewrite
- `frontend/app/(dashboard)/upload/page.tsx` - Integration updates

### Referenced
- `backend/src/routers/documents.py` - Upload endpoint
- `backend/src/services/document_service.py` - DB operations
- `backend/src/schemas/documents.py` - DocumentStatus enum

## Troubleshooting

### Common Issues

**Upload fails with 401 Unauthorized**
- Check if user is logged in (`AuthService.getCurrentUser()`)
- Verify token is not expired
- Check backend auth middleware

**Upload fails with 400 Bad Request**
- Check file type is allowed
- Verify file size < 50MB
- Check metadata JSON is valid

**Upload succeeds but status is FAILED**
- Check backend logs for processing errors
- Verify S3 credentials are configured
- Check AI service availability

**Progress stuck at 80%**
- Backend is processing (OCR/classification)
- Check backend logs for pipeline errors
- Normal for large files (can take 30-60s)

## Rollback Plan

If issues occur:
1. Revert `upload-service.ts` to previous version
2. Restore `processFiles()` mock simulation
3. Re-enable sample document generation
4. Test with mock data to unblock users

Git commits:
```bash
# Find upload alignment commits
git log --oneline --grep="upload"

# Revert if needed
git revert <commit-hash>
```

---

**Last Updated**: January 2025
**Status**: ✅ Implemented and tested
