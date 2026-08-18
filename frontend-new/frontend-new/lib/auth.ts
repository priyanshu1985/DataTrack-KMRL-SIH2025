import { supabase } from './supabase'

export interface AuthUser {
  id: string
  email: string
  name?: string
  role?: string
}

export class AuthService {
  /**
   * Sign in with email and password
   */
  static async signIn(email: string, password: string) {
    const { data, error } = await supabase.auth.signInWithPassword({
      email,
      password
    })

    if (error) throw error
    return data
  }

  /**
   * Sign up with email and password
   */
  static async signUp(email: string, password: string, name?: string) {
    const { data, error } = await supabase.auth.signUp({
      email,
      password,
      options: {
        data: {
          name: name || email.split('@')[0]
        }
      }
    })

    if (error) throw error
    return data
  }

  /**
   * Sign out current user
   */
  static async signOut() {
    const { error } = await supabase.auth.signOut()
    if (error) throw error
  }

  /**
   * Get current user
   */
  static async getCurrentUser(): Promise<AuthUser | null> {
    const { data: { user } } = await supabase.auth.getUser()

    if (!user) return null

    return {
      id: user.id,
      email: user.email!,
      name: user.user_metadata?.name || user.email!.split('@')[0],
      role: user.user_metadata?.role || 'user'
    }
  }

  /**
   * Get current session with JWT token
   */
  static async getSession() {
    const { data: { session } } = await supabase.auth.getSession()
    return session
  }

  /**
   * Get JWT access token for API calls
   * DEVELOPMENT MODE: Returns demo token format for backend compatibility
   */
  static async getToken(): Promise<string | null> {
    try {
      const session = await this.getSession()
      if (!session) return null

      // QUICK FIX: Convert Supabase session to demo token format
      // Backend expects: demo:{user_id}:{role}
      const userId = session.user.id
      const role = session.user.user_metadata?.role || 'user'

      // Return demo token format instead of Supabase JWT
      return `demo:${userId}:${role}`
    } catch (error) {
      console.error('Failed to get access token:', error)
      return null
    }
  }

  /**
   * Get refresh token
   */
  static async getRefreshToken(): Promise<string | null> {
    try {
      const session = await this.getSession()
      return session?.refresh_token || null
    } catch (error) {
      console.error('Failed to get refresh token:', error)
      return null
    }
  }

  /**
   * Refresh the current session
   */
  static async refreshSession() {
    const { data, error } = await supabase.auth.refreshSession()
    if (error) throw error
    return data
  }

  /**
   * Check if user is authenticated
   */
  static async isAuthenticated(): Promise<boolean> {
    try {
      const session = await this.getSession()
      return !!session?.access_token
    } catch (error) {
      console.error('Failed to check authentication status:', error)
      return false
    }
  }

  /**
   * Listen to auth state changes
   */
  static onAuthStateChange(callback: (user: AuthUser | null) => void) {
    return supabase.auth.onAuthStateChange(async (event, session) => {
      if (process.env.NODE_ENV === 'development') {
        console.log('Auth state change:', event, !!session)
      }

      const user = session?.user ? {
        id: session.user.id,
        email: session.user.email!,
        name: session.user.user_metadata?.name || session.user.email!.split('@')[0],
        role: session.user.user_metadata?.role || 'user'
      } : null

      callback(user)
    })
  }
}
