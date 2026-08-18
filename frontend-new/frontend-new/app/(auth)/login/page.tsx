"use client";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Logo } from "@/components/ui/logo";
import { useAuth } from "@/contexts/auth-context";
import { AlertCircle, Eye, EyeOff, Shield, Building2, ArrowLeft } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { toast } from "sonner";
import Link from "next/link";

const LoginPage = () => {
  const [showPassword, setShowPassword] = useState(false);
  const [credentials, setCredentials] = useState({ email: "", password: "" });
  const [loading, setLoading] = useState(false);
  const [errors, setErrors] = useState({ email: "", password: "" });
  const [hasManualInput, setHasManualInput] = useState(false);
  const { signIn } = useAuth();
  const router = useRouter();

  const validateEmail = (email: string): string => {
    if (!email) return "Email is required";
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    if (!emailRegex.test(email)) return "Please enter a valid email address";
    return "";
  };

  const validatePassword = (password: string): string => {
    if (!password) return "Password is required";
    if (password.length < 6) return "Password must be at least 6 characters";
    return "";
  };

  const handleInputChange = (field: 'email' | 'password', value: string) => {
    setCredentials(prev => ({ ...prev, [field]: value }));
    setHasManualInput(true);

    // Clear errors on input
    if (errors[field]) {
      setErrors(prev => ({ ...prev, [field]: "" }));
    }
  };

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();

    // Validate inputs
    const emailError = validateEmail(credentials.email);
    const passwordError = validatePassword(credentials.password);

    if (emailError || passwordError) {
      setErrors({ email: emailError, password: passwordError });
      return;
    }

    setErrors({ email: "", password: "" });
    setLoading(true);

    try {
      await signIn(credentials.email, credentials.password);
      toast.success('Signed in successfully!');
      router.push("/dashboard");
    } catch (error: any) {
      const errorMessage = error.message || 'Sign in failed';
      toast.error(errorMessage);

      // Set specific field errors based on error message
      if (errorMessage.toLowerCase().includes('email')) {
        setErrors(prev => ({ ...prev, email: errorMessage }));
      } else if (errorMessage.toLowerCase().includes('password')) {
        setErrors(prev => ({ ...prev, password: errorMessage }));
      }
    } finally {
      setLoading(false);
    }
  };

  const quickLogin = async (email: string, password: string) => {
    setLoading(true);
    try {
      await signIn(email, password);
      toast.success('Signed in successfully!');
      router.push("/dashboard");
    } catch (error: any) {
      toast.error(error.message || 'Sign in failed');
    } finally {
      setLoading(false);
    }
  };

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
            <span>Government of Kerala • Secure Portal</span>
          </div>

          {/* Title */}
          <div>
            <h1 className="text-3xl font-bold text-foreground leading-tight mb-3">
              Internal Portal Login
            </h1>
            <p className="text-lg text-muted-foreground">
              Sign in to access the DataTrack document management system.
            </p>
          </div>
        </div>

        <div className="flex flex-col-reverse md:grid md:grid-cols-2 gap-8 lg:gap-12 items-start max-w-6xl mx-auto">
          {/* Left Column - Details (appears below on mobile) */}
          <div className="space-y-6">
            {/* Badge - Desktop only */}
            <div className="hidden md:inline-flex items-center gap-2 px-3 py-1.5 bg-muted border border-border rounded text-sm text-muted-foreground">
              <Building2 className="w-4 h-4" />
              <span>Government of Kerala • Secure Portal</span>
            </div>

            {/* Title - Desktop only */}
            <div className="hidden md:block">
              <h1 className="text-3xl md:text-4xl lg:text-5xl font-bold text-foreground leading-tight mb-3">
                Internal Portal Login
              </h1>
              <p className="text-lg text-muted-foreground">
                Sign in to access the DataTrack document management system.
              </p>
            </div>

            {/* Features/Benefits */}
            <div className="space-y-4 pt-4">
              <div className="flex items-start gap-3">
                <div className="w-10 h-10 rounded bg-primary/10 flex items-center justify-center flex-shrink-0">
                  <Shield className="w-5 h-5 text-primary" />
                </div>
                <div>
                  <h3 className="font-medium text-foreground mb-1">Secure Access</h3>
                  <p className="text-sm text-muted-foreground">Enterprise-grade security with encrypted connections and multi-factor authentication support.</p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <div className="w-10 h-10 rounded bg-secondary/10 flex items-center justify-center flex-shrink-0">
                  <Building2 className="w-5 h-5 text-secondary" />
                </div>
                <div>
                  <h3 className="font-medium text-foreground mb-1">Centralized System</h3>
                  <p className="text-sm text-muted-foreground">Access all department documents and workflows from a single, unified platform.</p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <div className="w-10 h-10 rounded bg-accent/10 flex items-center justify-center flex-shrink-0">
                  <AlertCircle className="w-5 h-5 text-accent" />
                </div>
                <div>
                  <h3 className="font-medium text-foreground mb-1">24/7 Availability</h3>
                  <p className="text-sm text-muted-foreground">Access your documents anytime, anywhere with 99.9% uptime guarantee.</p>
                </div>
              </div>
            </div>
          </div>

          {/* Right Column - Login Card (appears first on mobile) */}
          <div>
          <Card className="govt-card border-2">
            <CardContent className="pt-6">
              <form onSubmit={handleLogin} className="space-y-5">
                <div className="space-y-2">
                  <Label htmlFor="email" className="text-sm font-medium">Email Address</Label>
                  <Input
                    id="email"
                    type="email"
                    placeholder="Enter your email address"
                    value={credentials.email}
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
                      placeholder="Enter your password"
                      value={credentials.password}
                      onChange={(e) => handleInputChange('password', e.target.value)}
                      required
                      className={errors.password ? "border-destructive focus:border-destructive" : ""}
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

                <Button 
                  type="submit" 
                  variant="govt" 
                  size="lg"
                  className="w-full" 
                  disabled={loading}
                >
                  <Shield className="h-4 w-4" />
                  {loading ? 'Signing In...' : 'Sign In to Portal'}
                </Button>

                <div className="text-center">
                  <button
                    type="button"
                    onClick={() => router.push("/register")}
                    className="text-sm text-primary hover:underline font-medium"
                  >
                    Create a New Account
                  </button>
                </div>
              </form>

              {!hasManualInput && (
                <>
                  <div className="govt-divider my-6"></div>
                  <div>
                    <div className="text-center text-sm font-medium text-muted-foreground mb-3">
                      Quick Login (Demo Accounts)
                    </div>
                    <div className="space-y-2">
                      <Button
                        variant="govt-outline"
                        size="sm"
                        className="w-full text-xs justify-start"
                        onClick={() => quickLogin("admin@kmrl.gov.in", "admin123")}
                        disabled={loading}
                      >
                        <Shield className="h-3 w-3" />
                        Admin: admin@kmrl.gov.in
                      </Button>
                      <Button
                        variant="govt-outline"
                        size="sm"
                        className="w-full text-xs justify-start"
                        onClick={() => quickLogin("test@kmrl.co.in", "password123")}
                        disabled={loading}
                      >
                        <Shield className="h-3 w-3" />
                        Test User: test@kmrl.co.in
                      </Button>
                      <Button
                        variant="govt-outline"
                        size="sm"
                        className="w-full text-xs justify-start"
                        onClick={() => quickLogin("safety@kmrl.gov.in", "safety123")}
                        disabled={loading}
                      >
                        <Shield className="h-3 w-3" />
                        Safety Dept: safety@kmrl.gov.in
                      </Button>
                    </div>
                  </div>
                </>
              )}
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
  );
};

export default LoginPage;
