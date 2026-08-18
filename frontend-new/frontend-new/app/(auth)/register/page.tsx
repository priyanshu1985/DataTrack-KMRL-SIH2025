'use client'

import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Logo } from '@/components/ui/logo'
import { supabase } from '@/lib/supabase'
import { AlertCircle, CheckCircle, Eye, EyeOff, Loader2, Shield, Building2, ArrowLeft, UserPlus } from 'lucide-react'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { useState } from 'react'
import { toast } from 'sonner'

export default function RegisterPage() {
  const [formData, setFormData] = useState({
    email: '',
    password: '',
    confirmPassword: '',
    fullName: ''
  })
  const [errors, setErrors] = useState({
    email: '',
    password: '',
    confirmPassword: '',
    general: ''
  })
  const [loading, setLoading] = useState(false)
  const [showPassword, setShowPassword] = useState(false)
  const [showConfirmPassword, setShowConfirmPassword] = useState(false)
  const [signupSuccess, setSignupSuccess] = useState(false)
  const router = useRouter()

  const validateEmail = (email: string): string => {
    if (!email) return 'Email is required'
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
    if (!emailRegex.test(email)) return 'Please enter a valid email address'
    return ''
  }

  const validatePassword = (password: string): string => {
    if (!password) return 'Password is required'
    if (password.length < 8) return 'Password must be at least 8 characters long'
    if (!/(?=.*[a-z])/.test(password)) return 'Password must contain at least one lowercase letter'
    if (!/(?=.*[A-Z])/.test(password)) return 'Password must contain at least one uppercase letter'
    if (!/(?=.*\d)/.test(password)) return 'Password must contain at least one number'
    return ''
  }

  const validateConfirmPassword = (password: string, confirmPassword: string): string => {
    if (!confirmPassword) return 'Please confirm your password'
    if (password !== confirmPassword) return 'Passwords do not match'
    return ''
  }

  const handleInputChange = (field: keyof typeof formData, value: string) => {
    setFormData(prev => ({ ...prev, [field]: value }))

    // Clear errors on input
    if (errors[field as keyof typeof errors]) {
      setErrors(prev => ({ ...prev, [field]: '' }))
    }

    // Clear general error
    if (errors.general) {
      setErrors(prev => ({ ...prev, general: '' }))
    }
  }

  const validateForm = (): boolean => {
    const emailError = validateEmail(formData.email)
    const passwordError = validatePassword(formData.password)
    const confirmPasswordError = validateConfirmPassword(formData.password, formData.confirmPassword)

    setErrors({
      email: emailError,
      password: passwordError,
      confirmPassword: confirmPasswordError,
      general: ''
    })

    return !emailError && !passwordError && !confirmPasswordError
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()

    if (!validateForm()) {
      return
    }

    setLoading(true)

    try {
      const { data, error } = await supabase.auth.signUp({
        email: formData.email,
        password: formData.password,
        options: {
          data: {
            name: formData.fullName || formData.email.split('@')[0],
            full_name: formData.fullName
          }
        }
      })

      if (error) {
        throw error
      }

      if (data.user) {
        setSignupSuccess(true)
        toast.success('Account created successfully!')

        if (data.user.email_confirmed_at) {
          // Email already confirmed (e.g., in development)
          toast.success('You can now sign in with your credentials')
          setTimeout(() => {
            router.push('/login?message=signup-success')
          }, 2000)
        } else {
          // Email confirmation required
          toast.success('Please check your email to confirm your account before signing in')
        }
      }
    } catch (error: any) {
      console.error('Signup error:', error)

      let errorMessage = 'Registration failed. Please try again.'

      // Handle specific Supabase errors
      if (error.message) {
        if (error.message.includes('User already registered')) {
          errorMessage = 'An account with this email already exists. Please sign in instead.'
        } else if (error.message.includes('Password should be at least')) {
          errorMessage = 'Password does not meet security requirements'
        } else if (error.message.includes('Invalid email')) {
          errorMessage = 'Please enter a valid email address'
        } else {
          errorMessage = error.message
        }
      }

      setErrors(prev => ({ ...prev, general: errorMessage }))
      toast.error(errorMessage)
    } finally {
      setLoading(false)
    }
  }

  if (signupSuccess) {
    return (
      <div className="min-h-screen bg-background">
        {/* Header matching landing page */}
        <header className="border-b border-border bg-background">
          <div className="section-container">
            <div className="flex items-center justify-between h-16">
              <div className="flex items-center gap-3">
                <img 
                  src="https://s3-ap-south-1.amazonaws.com/kmrldata/wp-content/uploads/2022/08/12105259/KMRL-logo-300x165.gif" 
                  alt="Kochi Metro Rail Limited" 
                  className="h-12 w-auto"
                />
              </div>
            </div>
          </div>
        </header>

        <main className="section-container py-12 md:py-20">
          <div className="max-w-md mx-auto text-center">
            <div className="mb-8">
              <div className="w-20 h-20 bg-primary/10 rounded-full flex items-center justify-center mx-auto mb-6">
                <CheckCircle className="w-10 h-10 text-primary" />
              </div>
              <h1 className="text-3xl md:text-4xl font-bold text-foreground leading-tight mb-2">
                Account Created!
              </h1>
              <p className="text-lg text-muted-foreground">
                Welcome to KMRL DataTrack
              </p>
            </div>

            <Card className="govt-card border-2">
              <CardContent className="pt-6 space-y-4">
                <p className="text-sm text-muted-foreground">
                  Your account has been created successfully. Please check your email to confirm your account before signing in.
                </p>
                <div className="space-y-2">
                  <Button variant="govt" size="lg" asChild className="w-full">
                    <Link href="/login">
                      <Shield className="h-4 w-4" />
                      Continue to Sign In
                    </Link>
                  </Button>
                  <Button variant="govt-outline" size="lg" asChild className="w-full">
                    <Link href={`/login?email=${encodeURIComponent(formData.email)}`}>
                      Sign In with {formData.email}
                    </Link>
                  </Button>
                </div>
              </CardContent>
            </Card>

            <p className="text-sm text-muted-foreground mt-8">
              Kochi Metro Rail Limited • Secure Document Management System
            </p>
          </div>
        </main>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-background">
      {/* Header matching landing page */}
      <header className="border-b border-border bg-background">
        <div className="section-container">
          <div className="flex items-center justify-between h-16">
            <div className="flex items-center gap-3">
              <img 
                src="https://s3-ap-south-1.amazonaws.com/kmrldata/wp-content/uploads/2022/08/12105259/KMRL-logo-300x165.gif" 
                alt="Kochi Metro Rail Limited" 
                className="h-12 w-auto"
              />
            </div>
            <Button variant="ghost" size="sm" asChild>
              <Link href="/">
                <ArrowLeft className="w-4 h-4" />
                Back to Home
              </Link>
            </Button>
          </div>
        </div>
      </header>

      {/* Main content */}
      <main className="section-container py-8 md:py-12">
        {/* Mobile-only title section at top */}
        <div className="md:hidden mb-8 max-w-6xl mx-auto">
          {/* Badge */}
          <div className="inline-flex items-center gap-2 px-3 py-1.5 bg-muted border border-border rounded text-sm text-muted-foreground mb-4">
            <Building2 className="w-4 h-4" />
            <span>Government of Kerala • New Account Registration</span>
          </div>

          {/* Title */}
          <div>
            <h1 className="text-3xl font-bold text-foreground leading-tight mb-3">
              Create Account
            </h1>
            <p className="text-lg text-muted-foreground">
              Register for access to the DataTrack document management system.
            </p>
          </div>
        </div>

        <div className="flex flex-col-reverse md:grid md:grid-cols-2 gap-8 lg:gap-12 items-start max-w-6xl mx-auto">
          {/* Left Column - Details (appears below on mobile) */}
          <div className="space-y-6">
            {/* Badge - Desktop only */}
            <div className="hidden md:inline-flex items-center gap-2 px-3 py-1.5 bg-muted border border-border rounded text-sm text-muted-foreground">
              <Building2 className="w-4 h-4" />
              <span>Government of Kerala • New Account Registration</span>
            </div>

            {/* Title - Desktop only */}
            <div className="hidden md:block">
              <h1 className="text-3xl md:text-4xl lg:text-5xl font-bold text-foreground leading-tight mb-3">
                Create Account
              </h1>
              <p className="text-lg text-muted-foreground">
                Register for access to the DataTrack document management system.
              </p>
            </div>

            {/* Benefits/Requirements */}
            <div className="space-y-4 pt-4">
              <div className="flex items-start gap-3">
                <div className="w-10 h-10 rounded bg-primary/10 flex items-center justify-center flex-shrink-0">
                  <UserPlus className="w-5 h-5 text-primary" />
                </div>
                <div>
                  <h3 className="font-medium text-foreground mb-1">Quick Registration</h3>
                  <p className="text-sm text-muted-foreground">Create your account in minutes with a simple registration process.</p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <div className="w-10 h-10 rounded bg-secondary/10 flex items-center justify-center flex-shrink-0">
                  <Shield className="w-5 h-5 text-secondary" />
                </div>
                <div>
                  <h3 className="font-medium text-foreground mb-1">Secure Credentials</h3>
                  <p className="text-sm text-muted-foreground">Your password is encrypted and protected with industry-standard security protocols.</p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <div className="w-10 h-10 rounded bg-accent/10 flex items-center justify-center flex-shrink-0">
                  <AlertCircle className="w-5 h-5 text-accent" />
                </div>
                <div>
                  <h3 className="font-medium text-foreground mb-1">Email Verification</h3>
                  <p className="text-sm text-muted-foreground">Verify your email address to activate your account and ensure secure access.</p>
                </div>
              </div>
            </div>

            {/* Password Requirements */}
            <div className="p-4 bg-muted/50 border border-border rounded">
              <h4 className="text-sm font-medium text-foreground mb-2">Password Requirements:</h4>
              <ul className="text-xs text-muted-foreground space-y-1">
                <li>• At least 8 characters long</li>
                <li>• Contains uppercase and lowercase letters</li>
                <li>• Includes at least one number</li>
                <li>• Mix of letters and numbers for security</li>
              </ul>
            </div>
          </div>

          {/* Right Column - Registration Card (appears first on mobile) */}
          <div>
          <Card className="govt-card border-2">
            <CardContent className="pt-6">
              {errors.general && (
                <div className="mb-4 p-3 bg-destructive/10 border border-destructive/20 rounded flex items-center gap-2 text-sm text-destructive">
                  <AlertCircle className="h-4 w-4 flex-shrink-0" />
                  <span>{errors.general}</span>
                </div>
              )}

              <form onSubmit={handleSubmit} className="space-y-5">
                <div className="space-y-2">
                  <Label htmlFor="fullName" className="text-sm font-medium">Full Name (Optional)</Label>
                  <Input
                    id="fullName"
                    type="text"
                    placeholder="Enter your full name"
                    value={formData.fullName}
                    onChange={(e) => handleInputChange('fullName', e.target.value)}
                    disabled={loading}
                  />
                </div>

                <div className="space-y-2">
                  <Label htmlFor="email" className="text-sm font-medium">Email Address</Label>
                  <Input
                    id="email"
                    type="email"
                    placeholder="your.email@kmrl.gov.in"
                    value={formData.email}
                    onChange={(e) => handleInputChange('email', e.target.value)}
                    required
                    className={errors.email ? "border-destructive focus:border-destructive" : ""}
                    disabled={loading}
                  />
                  {errors.email && (
                    <div className="flex items-center gap-1 text-sm text-destructive">
                      <AlertCircle className="h-4 w-4" />
                      {errors.email}
                    </div>
                  )}
                </div>

                <div className="space-y-2">
                  <Label htmlFor="password" className="text-sm font-medium">Password</Label>
                  <div className="relative">
                    <Input
                      id="password"
                      type={showPassword ? "text" : "password"}
                      placeholder="At least 8 characters with mixed case and numbers"
                      value={formData.password}
                      onChange={(e) => handleInputChange('password', e.target.value)}
                      required
                      className={errors.password ? "border-destructive focus:border-destructive pr-10" : "pr-10"}
                      disabled={loading}
                    />
                    <Button
                      type="button"
                      variant="ghost"
                      size="sm"
                      className="absolute right-0 top-0 h-full px-3 py-2 hover:bg-transparent"
                      onClick={() => setShowPassword(!showPassword)}
                      disabled={loading}
                    >
                      {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                    </Button>
                  </div>
                  {errors.password && (
                    <div className="flex items-center gap-1 text-sm text-destructive">
                      <AlertCircle className="h-4 w-4" />
                      {errors.password}
                    </div>
                  )}
                </div>

                <div className="space-y-2">
                  <Label htmlFor="confirmPassword" className="text-sm font-medium">Confirm Password</Label>
                  <div className="relative">
                    <Input
                      id="confirmPassword"
                      type={showConfirmPassword ? "text" : "password"}
                      placeholder="Enter password again"
                      value={formData.confirmPassword}
                      onChange={(e) => handleInputChange('confirmPassword', e.target.value)}
                      required
                      className={errors.confirmPassword ? "border-destructive focus:border-destructive pr-10" : "pr-10"}
                      disabled={loading}
                    />
                    <Button
                      type="button"
                      variant="ghost"
                      size="sm"
                      className="absolute right-0 top-0 h-full px-3 py-2 hover:bg-transparent"
                      onClick={() => setShowConfirmPassword(!showConfirmPassword)}
                      disabled={loading}
                    >
                      {showConfirmPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                    </Button>
                  </div>
                  {errors.confirmPassword && (
                    <div className="flex items-center gap-1 text-sm text-destructive">
                      <AlertCircle className="h-4 w-4" />
                      {errors.confirmPassword}
                    </div>
                  )}
                </div>

                <Button 
                  type="submit" 
                  variant="govt" 
                  size="lg"
                  className="w-full" 
                  disabled={loading}
                >
                  {loading ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" />
                      Creating Account...
                    </>
                  ) : (
                    <>
                      <UserPlus className="h-4 w-4" />
                      Create Account
                    </>
                  )}
                </Button>

                <div className="text-center text-sm">
                  <span className="text-muted-foreground">Already have an account? </span>
                  <Link href="/login" className="text-primary hover:underline font-medium">
                    Sign in here
                  </Link>
                </div>
              </form>

              <div className="mt-6 pt-5 border-t border-border text-center text-xs text-muted-foreground">
                By creating an account, you agree to KMRL's terms of service and privacy policy.
              </div>
            </CardContent>
          </Card>
          </div>
        </div>

        {/* Footer text */}
        <div className="mt-12 text-center max-w-6xl mx-auto">
          <p className="text-sm text-muted-foreground">
            Kochi Metro Rail Limited • Secure Document Management System
          </p>
          <p className="text-xs text-muted-foreground mt-2">
            Protected by enterprise-grade security and encryption
          </p>
        </div>
      </main>
    </div>
  )
}
