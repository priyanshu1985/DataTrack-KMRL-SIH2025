'use client'

import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Logo } from '@/components/ui/logo'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { supabase } from '@/lib/supabase'
import { AlertCircle, CheckCircle, Eye, EyeOff, Loader2, Shield } from 'lucide-react'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { useState } from 'react'
import { toast } from 'sonner'
import { useLanguage } from '@/contexts/language-context'

export default function RegisterPage() {
  const { t } = useLanguage();
  const [formData, setFormData] = useState({
    email: '',
    password: '',
    confirmPassword: '',
    fullName: '',
    role: '',
    department: ''
  })
  const [errors, setErrors] = useState({
    email: '',
    password: '',
    confirmPassword: '',
    role: '',
    department: '',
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

  const validateRole = (role: string): string => {
    if (!role) return 'Please select a role'
    return ''
  }

  const validateDepartment = (department: string): string => {
    if (!department) return 'Please select a department'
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
    const roleError = validateRole(formData.role)
    const departmentError = validateDepartment(formData.department)

    setErrors({
      email: emailError,
      password: passwordError,
      confirmPassword: confirmPasswordError,
      role: roleError,
      department: departmentError,
      general: ''
    })

    return !emailError && !passwordError && !confirmPasswordError && !roleError && !departmentError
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
            full_name: formData.fullName,
            role: formData.role,
            department: formData.department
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
      <div className="min-h-screen bg-gradient-primary flex items-center justify-center p-4">
        <Card className="w-full max-w-md shadow-elevated">
          <CardHeader className="text-center space-y-4">
            <div className="flex flex-col items-center justify-center gap-4">
              <div className="w-16 h-16 bg-green-100 rounded-full flex items-center justify-center">
                <CheckCircle className="w-8 h-8 text-green-600" />
              </div>
              <div>
                <CardTitle className="text-2xl text-green-800">Account Created!</CardTitle>
                <CardDescription className="mt-2">
                  Welcome to KMRL DataTrack
                </CardDescription>
              </div>
            </div>
          </CardHeader>
          <CardContent className="text-center space-y-4">
            <p className="text-sm text-gray-600">
              Your account has been created successfully. Please check your email to confirm your account before signing in.
            </p>
            <div className="space-y-2">
              <Button asChild className="w-full">
                <Link href="/login">
                  Continue to Sign In
                </Link>
              </Button>
              <Button variant="outline" asChild className="w-full">
                <Link href="/login?email={encodeURIComponent(formData.email)}">
                  Sign In with {formData.email}
                </Link>
              </Button>
            </div>
          </CardContent>
        </Card>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gradient-primary flex items-center justify-center p-4">
      <Card className="w-full max-w-md shadow-elevated">
        <CardHeader className="text-center space-y-4">
          <div className="flex flex-col items-center justify-center gap-2">
            <Logo
              variant="icon"
              size="proportional"
              clickable={false}
              showText={true}
              textLayout="vertical"
              textAlign="center"
            />
            <div>
              <CardTitle>Create Account</CardTitle>
              <CardDescription>
                Register for KMRL DataTrack
              </CardDescription>
            </div>
          </div>
        </CardHeader>
        <CardContent>
          {errors.general && (
            <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-lg flex items-center gap-2 text-sm text-red-700">
              <AlertCircle className="h-4 w-4 flex-shrink-0" />
              <span>{errors.general}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="fullName">Full Name (Optional)</Label>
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
              <Label htmlFor="email">Email Address</Label>
              <Input
                id="email"
                type="email"
                placeholder="your.email@kmrl.gov.in"
                value={formData.email}
                onChange={(e) => handleInputChange('email', e.target.value)}
                required
                className={errors.email ? "border-red-500 focus:border-red-500" : ""}
                disabled={loading}
              />
              {errors.email && (
                <div className="flex items-center gap-1 text-sm text-red-600">
                  <AlertCircle className="h-4 w-4" />
                  {errors.email}
                </div>
              )}
            </div>

            <div className="space-y-2">
              <Label htmlFor="password">Password</Label>
              <div className="relative">
                <Input
                  id="password"
                  type={showPassword ? "text" : "password"}
                  placeholder="At least 8 characters with mixed case and numbers"
                  value={formData.password}
                  onChange={(e) => handleInputChange('password', e.target.value)}
                  required
                  className={errors.password ? "border-red-500 focus:border-red-500 pr-10" : "pr-10"}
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
                <div className="flex items-center gap-1 text-sm text-red-600">
                  <AlertCircle className="h-4 w-4" />
                  {errors.password}
                </div>
              )}
            </div>

            <div className="space-y-2">
              <Label htmlFor="confirmPassword">Confirm Password</Label>
              <div className="relative">
                <Input
                  id="confirmPassword"
                  type={showConfirmPassword ? "text" : "password"}
                  placeholder="Enter password again"
                  value={formData.confirmPassword}
                  onChange={(e) => handleInputChange('confirmPassword', e.target.value)}
                  required
                  className={errors.confirmPassword ? "border-red-500 focus:border-red-500 pr-10" : "pr-10"}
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
                <div className="flex items-center gap-1 text-sm text-red-600">
                  <AlertCircle className="h-4 w-4" />
                  {errors.confirmPassword}
                </div>
              )}
            </div>

            <div className="space-y-2">
              <Label htmlFor="role">{t('auth.register.role')}</Label>
              <Select value={formData.role} onValueChange={(value) => handleInputChange('role', value)} disabled={loading}>
                <SelectTrigger className={errors.role ? "border-red-500 focus:border-red-500" : ""}>
                  <SelectValue placeholder={t('auth.register.selectRole')} />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="admin">{t('auth.roles.admin')}</SelectItem>
                  <SelectItem value="manager">{t('auth.roles.manager')}</SelectItem>
                  <SelectItem value="officer">{t('auth.roles.officer')}</SelectItem>
                  <SelectItem value="staff">{t('auth.roles.staff')}</SelectItem>
                  <SelectItem value="viewer">{t('auth.roles.viewer')}</SelectItem>
                </SelectContent>
              </Select>
              {errors.role && (
                <div className="flex items-center gap-1 text-sm text-red-600">
                  <AlertCircle className="h-4 w-4" />
                  {errors.role}
                </div>
              )}
            </div>

            <div className="space-y-2">
              <Label htmlFor="department">{t('auth.register.department')}</Label>
              <Select value={formData.department} onValueChange={(value) => handleInputChange('department', value)} disabled={loading}>
                <SelectTrigger className={errors.department ? "border-red-500 focus:border-red-500" : ""}>
                  <SelectValue placeholder={t('auth.register.selectDepartment')} />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="OPERATIONS">{t('auth.departments.operations')}</SelectItem>
                  <SelectItem value="ENGINEERING">{t('auth.departments.engineering')}</SelectItem>
                  <SelectItem value="FINANCE">{t('auth.departments.finance')}</SelectItem>
                  <SelectItem value="SAFETY">{t('auth.departments.safety')}</SelectItem>
                  <SelectItem value="HR">{t('auth.departments.hr')}</SelectItem>
                  <SelectItem value="IT">{t('auth.departments.it')}</SelectItem>
                  <SelectItem value="LEGAL">{t('auth.departments.legal')}</SelectItem>
                  <SelectItem value="ADMINISTRATION">{t('auth.departments.administration')}</SelectItem>
                  <SelectItem value="MAINTENANCE">{t('auth.departments.maintenance')}</SelectItem>
                </SelectContent>
              </Select>
              {errors.department && (
                <div className="flex items-center gap-1 text-sm text-red-600">
                  <AlertCircle className="h-4 w-4" />
                  {errors.department}
                </div>
              )}
            </div>

            <Button type="submit" className="w-full bg-gradient-primary hover:opacity-90" disabled={loading}>
              {loading ? (
                <>
                  <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                  Creating Account...
                </>
              ) : (
                <>
                  <Shield className="h-4 w-4 mr-2" />
                  Create Account
                </>
              )}
            </Button>
          </form>

          <div className="mt-6 text-center text-sm">
            <span className="text-muted-foreground">Already have an account? </span>
            <Link href="/login" className="text-primary hover:underline font-medium">
              Sign in here
            </Link>
          </div>

          <div className="mt-4 text-center text-xs text-muted-foreground">
            By creating an account, you agree to KMRL's terms of service and privacy policy.
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
