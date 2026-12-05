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
  static async signUp(email: string, password: string, name?: string, role?: string, department?: string) {
    const { data, error } = await supabase.auth.signUp({
      email,
      password,
      options: {
        data: {
          name: name || email.split('@')[0],
          role: role || 'viewer',
          department: department || 'ADMINISTRATION'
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
   * Get current user with role from public.users table
   */
  static async getCurrentUser(): Promise<AuthUser | null> {
    const { data: { user } } = await supabase.auth.getUser()

    if (!user) return null

    // Fetch role from public.users table (not user_metadata)
    const { data: userProfile, error } = await supabase
      .from('users')
      .select('name, role, department')
      .eq('id', user.id)
      .maybeSingle() // Use maybeSingle instead of single to avoid error on no rows

    // If no profile found, use defaults (don't treat as error)
    if (!userProfile) {
      if (process.env.NODE_ENV === 'development') {
        console.log('User profile not found in database for:', user.email, '- Using defaults')
        if (error) {
          console.log('Query error details:', JSON.stringify(error, null, 2))
        }
      }
      return {
        id: user.id,
        email: user.email!,
        name: user.user_metadata?.name || user.email!.split('@')[0],
        role: 'viewer' // default role
      }
    }

    if (process.env.NODE_ENV === 'development') {
      console.log('User profile from DB:', userProfile)
    }

    return {
      id: user.id,
      email: user.email!,
      name: userProfile?.name || user.user_metadata?.name || user.email!.split('@')[0],
      role: userProfile?.role || 'viewer'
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
   * Fast, zero-network-hop auth context from the cached local Supabase session.
   * Use for API calls instead of getCurrentUser() to avoid per-request DB round-trips.
   */
  static async getSessionAuth(): Promise<{ userId: string; token: string } | null> {
    try {
      const session = await this.getSession()
      if (!session?.user) {
        return null
      }

      const userId = session.user.id
      const role =
        session.user.user_metadata?.role ||
        session.user.app_metadata?.role ||
        'viewer'

      const token = session.access_token || `demo:${userId}:${role}`
      return { userId, token }
    } catch (error) {
      console.error('Failed to read session auth:', error)
      return null
    }
  }

  /**
   * Get JWT access token for API calls.
   * Returns the real Supabase JWT (access_token) so the backend can properly
   * validate it via JWKS / local cache.
   */
  static async getToken(): Promise<string | null> {
    const auth = await this.getSessionAuth()
    if (!auth) {
      console.warn('No session found')
      return null
    }
    return auth.token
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

      if (!session?.user) {
        callback(null)
        return
      }

      // Fetch role from public.users table
      const { data: userProfile } = await supabase
        .from('users')
        .select('name, role')
        .eq('id', session.user.id)
        .maybeSingle()

      const user = {
        id: session.user.id,
        email: session.user.email!,
        name: userProfile?.name || session.user.user_metadata?.name || session.user.email!.split('@')[0],
        role: userProfile?.role || 'viewer'
      }

      callback(user)
    })
  }
}
