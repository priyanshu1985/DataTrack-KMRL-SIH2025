/**
 * Example React component for document upload using the simplified direct upload endpoint
 *
 * Usage:
 * <DocumentUploadForm userId="current-user-id" onSuccess={(doc) => console.log('Uploaded:', doc)} />
 */

'use client';

import { Button } from '@/components/ui/button';
import { useState } from 'react';

interface UploadedDocument {
  id: string;
  filename: string;
  status: string;
  category?: string;
  file_size: number;
  download_url?: string;
  created_at: string;
}

interface DocumentUploadFormProps {
  userId: string;
  onSuccess?: (document: UploadedDocument) => void;
  onError?: (error: string) => void;
}

export default function DocumentUploadForm({
  userId,
  onSuccess,
  onError
}: DocumentUploadFormProps) {
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [uploadedDoc, setUploadedDoc] = useState<UploadedDocument | null>(null);

  const BACKEND_URL = process.env.NEXT_PUBLIC_BACKEND_URL || 'http://localhost:8001';
  const UPLOAD_ENDPOINT = `${BACKEND_URL}/api/documents/upload`;

  const handleUpload = async () => {
    if (!file) return;

    setUploading(true);
    setProgress(0);
    setUploadedDoc(null);

    try {
      // Prepare form data
      const formData = new FormData();
      formData.append('file', file);
      formData.append('user_id', userId);

      // Upload with progress tracking
      const xhr = new XMLHttpRequest();

      // Track upload progress
      xhr.upload.addEventListener('progress', (e) => {
        if (e.lengthComputable) {
          const percentComplete = (e.loaded / e.total) * 100;
          setProgress(Math.round(percentComplete));
        }
      });

      // Handle completion
      await new Promise<void>((resolve, reject) => {
        xhr.addEventListener('load', () => {
          if (xhr.status === 200) {
            try {
              const response = JSON.parse(xhr.responseText);
              if (response.success && response.data) {
                setUploadedDoc(response.data);
                onSuccess?.(response.data);
                console.log('✅ Upload successful:', response.data);
              } else {
                throw new Error(response.message || 'Upload failed');
              }
              resolve();
            } catch (parseError) {
              reject(new Error('Failed to parse response'));
            }
          } else {
            try {
              const errorResponse = JSON.parse(xhr.responseText);
              reject(new Error(errorResponse.detail || `Upload failed with status ${xhr.status}`));
            } catch {
              reject(new Error(`Upload failed with status ${xhr.status}`));
            }
          }
        });

        xhr.addEventListener('error', () => {
          reject(new Error('Network error during upload'));
        });

        xhr.addEventListener('abort', () => {
          reject(new Error('Upload cancelled'));
        });

        xhr.open('POST', UPLOAD_ENDPOINT);
        xhr.send(formData);
      });

    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : 'Upload failed';
      console.error('❌ Upload error:', errorMessage);
      onError?.(errorMessage);
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="max-w-2xl mx-auto p-6 bg-white rounded-lg shadow-lg">
      <h2 className="text-2xl font-bold mb-6">Upload Document</h2>

      {/* File Input */}
      <div className="mb-4">
        <label className="block text-sm font-medium text-gray-700 mb-2">
          Select Document
        </label>
        <input
          type="file"
          onChange={(e) => setFile(e.target.files?.[0] || null)}
          disabled={uploading}
          className="block w-full text-sm text-gray-900 border border-gray-300 rounded-lg cursor-pointer bg-gray-50 focus:outline-none p-2"
          accept=".pdf,.doc,.docx,.xls,.xlsx,.jpg,.jpeg,.png"
        />
        {file && (
          <p className="mt-2 text-sm text-gray-600">
            Selected: {file.name} ({(file.size / 1024).toFixed(2)} KB)
          </p>
        )}
      </div>

      {/* Upload Button */}
      <Button
        onClick={handleUpload}
        disabled={!file || uploading}
        className={`w-full py-2 px-4 rounded-lg font-medium text-white ${!file || uploading
          ? 'bg-gray-400 cursor-not-allowed'
          : 'bg-blue-600 hover:bg-blue-700 active:bg-blue-800'
          }`}
      >
        {uploading ? 'Uploading...' : 'Upload Document'}
      </Button>

      {/* Progress Bar */}
      {uploading && (
        <div className="mt-4">
          <div className="flex justify-between mb-1">
            <span className="text-sm font-medium text-blue-700">Uploading...</span>
            <span className="text-sm font-medium text-blue-700">{progress}%</span>
          </div>
          <div className="w-full bg-gray-200 rounded-full h-2.5">
            <div
              className="bg-blue-600 h-2.5 rounded-full transition-all duration-300"
              style={{ width: `${progress}%` }}
            />
          </div>
        </div>
      )}

      {/* Success Message */}
      {uploadedDoc && (
        <div className="mt-6 p-4 bg-green-50 border border-green-200 rounded-lg">
          <h3 className="text-lg font-semibold text-green-800 mb-2">
            ✅ Upload Successful!
          </h3>
          <div className="text-sm text-gray-700 space-y-1">
            <p><strong>Document ID:</strong> {uploadedDoc.id}</p>
            <p><strong>Filename:</strong> {uploadedDoc.filename}</p>
            <p><strong>Status:</strong> <span className="font-medium text-blue-600">{uploadedDoc.status}</span></p>
            <p><strong>Category:</strong> {uploadedDoc.category}</p>
            <p><strong>Size:</strong> {(uploadedDoc.file_size / 1024).toFixed(2)} KB</p>
            <p><strong>Uploaded:</strong> {new Date(uploadedDoc.created_at).toLocaleString()}</p>
          </div>

          {uploadedDoc.download_url && (
            <div className="mt-3">
              <a
                href={uploadedDoc.download_url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-block px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700 text-sm"
              >
                📥 Download Document
              </a>
            </div>
          )}

          <div className="mt-3 p-3 bg-blue-50 rounded border border-blue-200">
            <p className="text-sm text-blue-800">
              🚀 <strong>Processing started!</strong> The document is being analyzed with AI.
              Check the status at <code className="bg-blue-100 px-1 rounded">/api/documents/{uploadedDoc.id}</code>
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
