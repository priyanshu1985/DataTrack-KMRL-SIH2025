'use client'

import { AuthService, type AuthUser } from '@/lib/auth'
import React, { createContext, useContext, useEffect, useState } from 'react'
import { User } from '@supabase/supabase-js'
import { UserRole } from '@/lib/rbac'
import { supabase } from '@/lib/supabase' // ✅ ADD THIS

interface AuthResult {
  user: AuthUser | null
  session: unknown
  weakPassword?: unknown
}

interface AuthContextType {
  user: User | null
  role: UserRole | null
  loading: boolean
  error: string | null
  signIn: (email: string, password: string) => Promise<AuthResult>
  signUp: (email: string, password: string, name?: string, role?: string, department?: string) => Promise<AuthResult>
  signOut: () => Promise<void>
  clearError: () => void
  refreshUser: () => Promise<void>
}

const AuthContext = createContext<AuthContextType | undefined>(undefined)

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [role, setRole] = useState<UserRole | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  // ✅ Extract role from user
  const extractRole = (user: User | null): UserRole | null => {
    if (!user) return null

    // Try multiple metadata locations
    const roleFromMetadata =
      user.user_metadata?.role ||
      user.app_metadata?.role ||
      'viewer' // Default fallback

    return roleFromMetadata as UserRole
  }

  const loadUser = async () => {
    try {
      setLoading(true)

      // ✅ Get Supabase user (not AuthUser)
      const { data: { session } } = await supabase.auth.getSession()
      const currentUser = session?.user || null

      setUser(currentUser)
      setRole(extractRole(currentUser))

      if (currentUser) {
        console.log('✅ Logged in as:', currentUser.email)
      }
    } catch (error) {
      console.error('Failed to load user:', error)
      setUser(null)
      setRole(null)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadUser()

    // Listen to auth changes
    const { data: { subscription } } = supabase.auth.onAuthStateChange(
      async (event, session) => {

        const newUser = session?.user || null
        setUser(newUser)
        setRole(extractRole(newUser))
        setError(null)
      }
    )

    return () => subscription.unsubscribe()
  }, [])

  const signIn = async (email: string, password: string): Promise<AuthResult> => {
    try {
      setError(null)
      const result = await AuthService.signIn(email, password)

      // Update user and role immediately to prevent AuthGuard redirect race
      const newUser = result.user ?? null
      setUser(newUser as User | null)
      setRole(extractRole(newUser as User | null))

      return result as unknown as AuthResult
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Sign in failed'
      setError(errorMessage)
      throw err
    }
  }

  const signUp = async (email: string, password: string, name?: string, role?: string, department?: string): Promise<AuthResult> => {
    try {
      setError(null)
      const result = await AuthService.signUp(email, password, name, role, department)

      // Update user and role immediately after sign up
      const newUser = result.user ?? null
      setUser(newUser as User | null)
      setRole(extractRole(newUser as User | null))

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
      setUser(null)
      setRole(null)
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
    <AuthContext.Provider value={{
      user,
      role,
      loading,
      error,
      signIn,
      signUp,
      signOut,
      clearError,
      refreshUser: loadUser
    }}>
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
