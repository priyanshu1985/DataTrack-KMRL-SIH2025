'use client';

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { useAuth } from "@/contexts/auth-context";
import { apiClient } from "@/lib/api-client";
import { CheckCircle, Loader2, XCircle } from "lucide-react";
import { useState } from 'react';

export default function AuthTestPage() {
  const { user } = useAuth();
  const isAuthenticated = !!user;
  const [testResults, setTestResults] = useState<{
    apiTest?: { success: boolean; data?: any; error?: string };
    documentsTest?: { success: boolean; data?: any; error?: string };
  }>({});
  const [loading, setLoading] = useState<string | null>(null);

  const testApiConnection = async () => {
    setLoading('api');
    try {
      const response = await apiClient('/documents/router-test');
      const data = await response.json();

      setTestResults(prev => ({
        ...prev,
        apiTest: { success: true, data }
      }));
    } catch (error) {
      setTestResults(prev => ({
        ...prev,
        apiTest: { success: false, error: error instanceof Error ? error.message : 'Unknown error' }
      }));
    } finally {
      setLoading(null);
    }
  };

  const testUserDocuments = async () => {
    if (!isAuthenticated) {
      setTestResults(prev => ({
        ...prev,
        documentsTest: { success: false, error: 'Not authenticated' }
      }));
      return;
    }

    setLoading('documents');
    try {
      const response = await apiClient('/documents/user');
      const data = await response.json();

      setTestResults(prev => ({
        ...prev,
        documentsTest: { success: true, data }
      }));
    } catch (error) {
      setTestResults(prev => ({
        ...prev,
        documentsTest: { success: false, error: error instanceof Error ? error.message : 'Unknown error' }
      }));
    } finally {
      setLoading(null);
    }
  };

  return (
    <div className="container mx-auto p-6 max-w-4xl">
      <div className="mb-6">
        <h1 className="text-3xl font-bold">Authentication & API Test</h1>
        <p className="text-muted-foreground mt-2">
          Test the Supabase authentication integration and API endpoints
        </p>
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        {/* Auth Status */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              Authentication Status
              {isAuthenticated ? (
                <Badge variant="default" className="bg-green-500">
                  <CheckCircle className="w-3 h-3 mr-1" />
                  Authenticated
                </Badge>
              ) : (
                <Badge variant="secondary">
                  <XCircle className="w-3 h-3 mr-1" />
                  Not Authenticated
                </Badge>
              )}
            </CardTitle>
            <CardDescription>
              Current authentication state from Supabase Auth
            </CardDescription>
          </CardHeader>
          <CardContent>
            {user ? (
              <div className="space-y-2">
                <p><strong>User ID:</strong> {user.id}</p>
                <p><strong>Email:</strong> {user.email}</p>
                <p><strong>Role:</strong> {(user as any)?.user_metadata?.role || 'N/A'}</p>
                <p><strong>Department:</strong> {(user as any)?.user_metadata?.department || 'N/A'}</p>
              </div>
            ) : (
              <p className="text-muted-foreground">No user data available</p>
            )}
          </CardContent>
        </Card>

        {/* API Tests */}
        <Card>
          <CardHeader>
            <CardTitle>API Connection Tests</CardTitle>
            <CardDescription>
              Test backend API endpoints with authentication
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <Button
                onClick={testApiConnection}
                disabled={loading === 'api'}
                className="w-full"
              >
                {loading === 'api' ? (
                  <>
                    <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                    Testing...
                  </>
                ) : (
                  'Test API Connection'
                )}
              </Button>

              {testResults.apiTest && (
                <div className="mt-2 p-3 bg-muted rounded-md">
                  <div className="flex items-center gap-2 mb-2">
                    {testResults.apiTest.success ? (
                      <CheckCircle className="w-4 h-4 text-green-500" />
                    ) : (
                      <XCircle className="w-4 h-4 text-red-500" />
                    )}
                    <span className="font-medium">
                      {testResults.apiTest.success ? 'Success' : 'Error'}
                    </span>
                  </div>
                  <pre className="text-xs overflow-auto">
                    {JSON.stringify(
                      testResults.apiTest.data || testResults.apiTest.error,
                      null,
                      2
                    )}
                  </pre>
                </div>
              )}
            </div>

            <div>
              <Button
                onClick={testUserDocuments}
                disabled={loading === 'documents' || !isAuthenticated}
                className="w-full"
                variant={isAuthenticated ? "default" : "secondary"}
              >
                {loading === 'documents' ? (
                  <>
                    <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                    Testing...
                  </>
                ) : (
                  'Test User Documents (Auth Required)'
                )}
              </Button>

              {testResults.documentsTest && (
                <div className="mt-2 p-3 bg-muted rounded-md">
                  <div className="flex items-center gap-2 mb-2">
                    {testResults.documentsTest.success ? (
                      <CheckCircle className="w-4 h-4 text-green-500" />
                    ) : (
                      <XCircle className="w-4 h-4 text-red-500" />
                    )}
                    <span className="font-medium">
                      {testResults.documentsTest.success ? 'Success' : 'Error'}
                    </span>
                  </div>
                  <pre className="text-xs overflow-auto">
                    {JSON.stringify(
                      testResults.documentsTest.data || testResults.documentsTest.error,
                      null,
                      2
                    )}
                  </pre>
                </div>
              )}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Instructions */}
      <Card className="mt-6">
        <CardHeader>
          <CardTitle>Testing Instructions</CardTitle>
          <CardDescription>
            How to test the complete authentication flow
          </CardDescription>
        </CardHeader>
        <CardContent>
          <ol className="list-decimal list-inside space-y-2">
            <li>
              <strong>Test API Connection:</strong> Tests basic connectivity to the backend (no auth required)
            </li>
            <li>
              <strong>Sign in:</strong> Go to <a href="/login" className="text-blue-500 hover:underline">/login</a> and use the "Quick Login" buttons
            </li>
            <li>
              <strong>Test Auth API:</strong> Once signed in, test the "User Documents" endpoint
            </li>
            <li>
              <strong>Verify JWT:</strong> Check that API requests include proper Authorization headers
            </li>
          </ol>

          <div className="mt-4 p-4 bg-blue-50 dark:bg-blue-950 rounded-md">
            <p className="text-sm">
              <strong>Expected Behavior:</strong> The user documents endpoint should return an empty array
              when authenticated (since no documents exist yet), but it validates that JWT tokens are
              properly sent and RLS is working correctly.
            </p>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
