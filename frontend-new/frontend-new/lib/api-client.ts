// frontend/lib/api-client.ts
import { AuthService } from './auth';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8001'

/**
 * Enhanced fetch wrapper that automatically includes auth headers and parses JSON.
 * Returns a normalized object { ok, status, data, error, raw }.
 */
export async function apiClient(
  url: string,
  options: RequestInit = {}
): Promise<{ ok: boolean; status: number; data?: any; error?: any; raw?: Response }> {
  // Always try to get token
  const token = await AuthService.getToken()

  const headers: Record<string, string> = {
    ...(options.headers as Record<string, string> || {})
  }

  // only set JSON content-type for JSON body requests; do not force for presigned uploads etc.
  if (options.body && !(options.body instanceof FormData) && !(options.body instanceof URLSearchParams) && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json'
  }

  if (token) {
    headers['Authorization'] = `Bearer ${token}`

    // Debug logging if enabled
    if (process.env.NEXT_PUBLIC_DEBUG === 'true') {
      console.log('API Client: Including auth token in request to', url)
    }
  } else {
    // Debug logging for missing token
    if (process.env.NEXT_PUBLIC_DEBUG === 'true') {
      console.warn('API Client: No auth token available for request to', url)
    }
  }

  const config: RequestInit = {
    ...options,
    headers
  }

  const fullUrl = url.startsWith('http') ? url : `${API_BASE_URL}${url}`

  // Debug logging
  if (process.env.NEXT_PUBLIC_DEBUG === 'true') {
    console.log('API Client: Making request', {
      url: fullUrl,
      method: config.method || 'GET',
      hasAuth: !!token,
      headers: Object.keys(headers)
    })
  }

  try {
    const res = await fetch(fullUrl, config)

    const contentType = res.headers.get('content-type') || ''
    let parsed: any = null
    if (contentType.includes('application/json')) {
      parsed = await res.json()
    } else {
      // not JSON — preserve text
      parsed = await res.text()
    }

    // Debug logging
    if (process.env.NEXT_PUBLIC_DEBUG === 'true') {
      console.log('API Client: Response received', {
        url: fullUrl,
        status: res.status,
        ok: res.ok,
        contentType
      })
    }

    if (!res.ok) {
      // Special handling for 401 Unauthorized
      if (res.status === 401) {
        console.warn('API Client: Received 401 Unauthorized, user may need to re-authenticate')

        // Could trigger auth refresh or redirect here
        if (process.env.NEXT_PUBLIC_DEBUG === 'true') {
          console.log('API Client: 401 error details', parsed)
        }
      }

      return { ok: false, status: res.status, error: parsed, raw: res }
    }

    // Normalized success shape
    return { ok: true, status: res.status, data: parsed, raw: res }
  } catch (err) {
    console.error('API Client: Request failed', { url: fullUrl, error: err })
    return { ok: false, status: 0, error: err, raw: undefined as any }
  }
}

/**
 * Convenience helpers
 */
export const api = {
  get: (url: string, options?: RequestInit) => apiClient(url, { method: 'GET', ...options }),
  post: (url: string, data?: any, options?: RequestInit) =>
    apiClient(url, { method: 'POST', body: data ? JSON.stringify(data) : undefined, ...options }),
  put: (url: string, data?: any, options?: RequestInit) =>
    apiClient(url, { method: 'PUT', body: data ? JSON.stringify(data) : undefined, ...options }),
  delete: (url: string, options?: RequestInit) => apiClient(url, { method: 'DELETE', ...options })
}
