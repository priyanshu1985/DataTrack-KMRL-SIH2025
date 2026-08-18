/**
 * Test page for the simplified document upload feature
 *
 * Add to frontend/app/test-upload/page.tsx
 * Access at: http://localhost:8080/test-upload
 */

'use client';

import DocumentUploadForm from '@/components/DocumentUploadForm';

export default function TestUploadPage() {
  // For testing - use a real user ID from Supabase auth.users
  // In production, get this from auth context
  const testUserId = 'b0716042-d9d5-4115-a013-c36479ad7298';

  const handleUploadSuccess = (document: any) => {
    console.log('Upload successful:', document);
    alert(`Document uploaded successfully!\nID: ${document.id}\nStatus: ${document.status}`);
  };

  const handleUploadError = (error: string) => {
    console.error('Upload failed:', error);
    alert(`Upload failed: ${error}`);
  };

  return (
    <div className="min-h-screen bg-gray-100 py-12 px-4">
      <div className="max-w-4xl mx-auto">
        <div className="text-center mb-8">
          <h1 className="text-4xl font-bold text-gray-900 mb-2">
            DataTrack Document Upload Test
          </h1>
          <p className="text-gray-600">
            Testing the simplified direct upload endpoint
          </p>
          <p className="text-sm text-gray-500 mt-2">
            Backend: <code className="bg-gray-200 px-2 py-1 rounded">
              {process.env.NEXT_PUBLIC_BACKEND_URL || 'http://localhost:8001'}
            </code>
          </p>
          <p className="text-sm text-gray-500">
            Test User ID: <code className="bg-gray-200 px-2 py-1 rounded">{testUserId}</code>
          </p>
        </div>

        <DocumentUploadForm
          userId={testUserId}
          onSuccess={handleUploadSuccess}
          onError={handleUploadError}
        />

        <div className="mt-8 p-6 bg-blue-50 border border-blue-200 rounded-lg">
          <h3 className="text-lg font-semibold text-blue-900 mb-3">
            📋 How to Test
          </h3>
          <ol className="list-decimal list-inside space-y-2 text-sm text-blue-800">
            <li>Make sure the backend is running at <code>http://localhost:8001</code></li>
            <li>Run all database migrations in Supabase (000, 001, 002, 004, 005)</li>
            <li>Configure AWS S3 credentials in <code>backend/.env</code></li>
            <li>Select a document file (PDF, DOCX, image, etc.)</li>
            <li>Choose a category</li>
            <li>Click "Upload Document"</li>
            <li>Watch the progress bar</li>
            <li>See the success message with download URL</li>
            <li>Check processing status with the document ID</li>
          </ol>
        </div>

        <div className="mt-6 p-6 bg-yellow-50 border border-yellow-200 rounded-lg">
          <h3 className="text-lg font-semibold text-yellow-900 mb-3">
            🔍 API Endpoints
          </h3>
          <div className="space-y-2 text-sm font-mono text-yellow-800">
            <div>
              <strong>Upload:</strong> POST /api/documents/upload
            </div>
            <div>
              <strong>Get Status:</strong> GET /api/documents/:id
            </div>
            <div>
              <strong>List Documents:</strong> GET /api/documents
            </div>
            <div>
              <strong>Search:</strong> POST /api/documents/search
            </div>
          </div>
        </div>

        <div className="mt-6 p-6 bg-gray-50 border border-gray-200 rounded-lg">
          <h3 className="text-lg font-semibold text-gray-900 mb-3">
            🎯 Expected Processing Flow
          </h3>
          <div className="space-y-3">
            <div className="flex items-start">
              <span className="inline-block w-8 h-8 bg-blue-100 text-blue-600 rounded-full flex items-center justify-center font-bold mr-3 flex-shrink-0">1</span>
              <div>
                <strong className="text-gray-900">Upload</strong>
                <p className="text-sm text-gray-600">File uploaded to S3, document record created</p>
              </div>
            </div>
            <div className="flex items-start">
              <span className="inline-block w-8 h-8 bg-blue-100 text-blue-600 rounded-full flex items-center justify-center font-bold mr-3 flex-shrink-0">2</span>
              <div>
                <strong className="text-gray-900">OCR</strong>
                <p className="text-sm text-gray-600">Google Cloud Vision extracts text from images/PDFs</p>
              </div>
            </div>
            <div className="flex items-start">
              <span className="inline-block w-8 h-8 bg-blue-100 text-blue-600 rounded-full flex items-center justify-center font-bold mr-3 flex-shrink-0">3</span>
              <div>
                <strong className="text-gray-900">Classification</strong>
                <p className="text-sm text-gray-600">Google Gemini determines document type</p>
              </div>
            </div>
            <div className="flex items-start">
              <span className="inline-block w-8 h-8 bg-blue-100 text-blue-600 rounded-full flex items-center justify-center font-bold mr-3 flex-shrink-0">4</span>
              <div>
                <strong className="text-gray-900">Extraction</strong>
                <p className="text-sm text-gray-600">Google Natural Language extracts entities</p>
              </div>
            </div>
            <div className="flex items-start">
              <span className="inline-block w-8 h-8 bg-blue-100 text-blue-600 rounded-full flex items-center justify-center font-bold mr-3 flex-shrink-0">5</span>
              <div>
                <strong className="text-gray-900">Scoring & Summary</strong>
                <p className="text-sm text-gray-600">Gemini calculates priority and generates summary</p>
              </div>
            </div>
            <div className="flex items-start">
              <span className="inline-block w-8 h-8 bg-green-100 text-green-600 rounded-full flex items-center justify-center font-bold mr-3 flex-shrink-0">✓</span>
              <div>
                <strong className="text-gray-900">Complete</strong>
                <p className="text-sm text-gray-600">Document status updated to COMPLETED, ready for search</p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
