"use client";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Logo } from "@/components/ui/logo";
import { useAuth } from "@/contexts/auth-context";
import { AlertCircle, Eye, EyeOff, Shield } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { toast } from "sonner";
import { useLanguage } from "@/contexts/language-context";

const LoginPage = () => {
  const { t } = useLanguage();
  const [showPassword, setShowPassword] = useState(false);
  const [credentials, setCredentials] = useState({ email: "", password: "" });
  const [loading, setLoading] = useState(false);
  const [errors, setErrors] = useState({ email: "", password: "" });
  const { signIn } = useAuth();
  const router = useRouter();

  // Derived state to determine if user has typed manual inputs
  const hasManualInput = Boolean(credentials.email.trim() || credentials.password.trim());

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
          </div>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleLogin} className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="email">Email</Label>
              <Input
                id="email"
                type="email"
                placeholder="Enter your email address"
                value={credentials.email}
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
                  placeholder="Enter your password"
                  value={credentials.password}
                  onChange={(e) => handleInputChange('password', e.target.value)}
                  required
                  className={errors.password ? "border-red-500 focus:border-red-500" : ""}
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
            <Button type="submit" className="w-full bg-gradient-primary hover:opacity-90" disabled={loading}>
              <Shield className="h-4 w-4 mr-2" />
              {loading ? 'Signing In...' : 'Sign In'}
            </Button>
            <div className="text-center mt-2">
  <button
    type="button"
    onClick={() => router.push("/register")}
    className="text-sm text-blue-600 hover:underline"
  >
    Create a New Account
  </button>
</div>
          </form>

          {!hasManualInput && (
            <div className="mt-6">
              <div className="text-center text-sm font-medium text-muted-foreground mb-3">
                Quick Login (Demo)
              </div>
              <div className="space-y-2">
                <Button
                  variant="outline"
                  size="sm"
                  className="w-full text-xs justify-between"
                  onClick={() => quickLogin("admin@kmrl.gov.in", "Demo@123")}
                  disabled={loading}
                >
                  <span>admin@kmrl.gov.in</span>
                  <span className="text-[10px] text-muted-foreground">{t('auth.roles.admin')}</span>
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  className="w-full text-xs justify-between"
                  onClick={() => quickLogin("safety@kmrl.gov.in", "Demo@123")}
                  disabled={loading}
                >
                  <span>safety@kmrl.gov.in</span>
                  <span className="text-[10px] text-muted-foreground">{t('auth.roles.officer')}</span>
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  className="w-full text-xs justify-between"
                  onClick={() => quickLogin("ops.staff@kmrl.gov.in", "Demo@123")}
                  disabled={loading}
                >
                  <span>ops.staff@kmrl.gov.in</span>
                  <span className="text-[10px] text-muted-foreground">{t('auth.roles.staff')}</span>
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  className="w-full text-xs justify-between"
                  onClick={() => quickLogin("maint.staff@kmrl.gov.in", "Demo@123")}
                  disabled={loading}
                >
                  <span>maint.staff@kmrl.gov.in</span>
                  <span className="text-[10px] text-muted-foreground">{t('auth.roles.staff')}</span>
                </Button>
              </div>
            </div>
          )}
          <div className="mt-6 text-center text-xs text-muted-foreground">
            Kochi Metro Rail Limited - Secure Document Management
          </div>
        </CardContent>
      </Card>
    </div>
  );
};

export default LoginPage;
