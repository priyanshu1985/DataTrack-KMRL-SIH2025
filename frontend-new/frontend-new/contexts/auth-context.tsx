'use client'

import { AuthService, type AuthUser } from '@/lib/auth'
import React, { createContext, useContext, useEffect, useState } from 'react'

/**
 * Minimal local typing for the auth result returned by AuthService methods.
 * We avoid using `any` and keep session/weakPassword as unknown because the
 * concrete types depend on the auth library implementation.
 */
interface AuthResult {
  user: AuthUser | null
  session: unknown
  weakPassword?: unknown
}

interface AuthContextType {
  user: AuthUser | null
  loading: boolean
  error: string | null
  signIn: (email: string, password: string) => Promise<AuthResult>
  signUp: (email: string, password: string, name?: string) => Promise<AuthResult>
  signOut: () => Promise<void>
  clearError: () => void
}

const AuthContext = createContext<AuthContextType | undefined>(undefined)

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    // Get initial user
    AuthService.getCurrentUser()
      .then(setUser)
      .catch((err) => {
        console.error('Failed to get current user:', err)
        setError('Failed to load user session')
        setUser(null)
      })
      .finally(() => setLoading(false))

    // Listen for auth changes
    const { data: { subscription } } = AuthService.onAuthStateChange((newUser) => {
      setUser(newUser)
      setError(null) // Clear errors on successful auth state change
    })

    return () => subscription.unsubscribe()
  }, [])

  const signIn = async (email: string, password: string): Promise<AuthResult> => {
    try {
      setError(null)
      const result = await AuthService.signIn(email, password)
      // User state will be updated via onAuthStateChange
      return result as unknown as AuthResult
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Sign in failed'
      setError(errorMessage)
      throw err
    }
  }

  const signUp = async (email: string, password: string, name?: string): Promise<AuthResult> => {
    try {
      setError(null)
      const result = await AuthService.signUp(email, password, name)
      // User state will be updated via onAuthStateChange
      return result as unknown as AuthResult
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Sign up failed'
      setError(errorMessage)
      throw err
    }
  }

  const signOut = async (): Promise<void> => {
    try {
      setError(null)
      await AuthService.signOut()
      // User state will be updated via onAuthStateChange
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Sign out failed'
      setError(errorMessage)
      throw err
    }
  }

  const clearError = () => {
    setError(null)
  }

  return (
    <AuthContext.Provider value={{ user, loading, error, signIn, signUp, signOut, clearError }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return context
}
