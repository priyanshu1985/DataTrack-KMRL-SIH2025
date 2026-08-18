'use client'

import { useLanguage } from '@/contexts/language-context';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Languages, CheckCircle2, Globe } from 'lucide-react';

export default function LanguageDemoPage() {
  const { t, language } = useLanguage();
  
  return (
    <div className="min-h-screen bg-background p-8">
      <div className="max-w-4xl mx-auto space-y-8">
        {/* Header */}
        <div className="text-center space-y-4">
          <div className="flex items-center justify-center gap-3">
            <Languages className="h-12 w-12 text-primary" />
            <h1 className="text-4xl font-bold">Language System Demo</h1>
          </div>
          <p className="text-muted-foreground text-lg">
            Current Language: <span className="font-semibold text-foreground">{language === 'en' ? 'English' : 'മലയാളം (Malayalam)'}</span>
          </p>
        </div>

        {/* Features Grid */}
        <div className="grid md:grid-cols-2 gap-6">
          {/* Navigation Translations */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Globe className="h-5 w-5" />
                Navigation Translations
              </CardTitle>
              <CardDescription>Navigation items change language instantly</CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="flex items-center justify-between p-3 bg-muted rounded-lg">
                <span className="text-sm font-medium">Dashboard:</span>
                <span className="text-sm">{t('nav.dashboard')}</span>
              </div>
              <div className="flex items-center justify-between p-3 bg-muted rounded-lg">
                <span className="text-sm font-medium">Documents:</span>
                <span className="text-sm">{t('nav.documents')}</span>
              </div>
              <div className="flex items-center justify-between p-3 bg-muted rounded-lg">
                <span className="text-sm font-medium">Analytics:</span>
                <span className="text-sm">{t('nav.analytics')}</span>
              </div>
              <div className="flex items-center justify-between p-3 bg-muted rounded-lg">
                <span className="text-sm font-medium">Settings:</span>
                <span className="text-sm">{t('nav.settings')}</span>
              </div>
            </CardContent>
          </Card>

          {/* Common Actions */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <CheckCircle2 className="h-5 w-5" />
                Common Actions
              </CardTitle>
              <CardDescription>Frequently used UI text</CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="flex items-center justify-between p-3 bg-muted rounded-lg">
                <span className="text-sm font-medium">Search:</span>
                <span className="text-sm">{t('common.search')}</span>
              </div>
              <div className="flex items-center justify-between p-3 bg-muted rounded-lg">
                <span className="text-sm font-medium">Save:</span>
                <span className="text-sm">{t('common.save')}</span>
              </div>
              <div className="flex items-center justify-between p-3 bg-muted rounded-lg">
                <span className="text-sm font-medium">Delete:</span>
                <span className="text-sm">{t('common.delete')}</span>
              </div>
              <div className="flex items-center justify-between p-3 bg-muted rounded-lg">
                <span className="text-sm font-medium">Upload:</span>
                <span className="text-sm">{t('common.upload')}</span>
              </div>
            </CardContent>
          </Card>

          {/* Branding */}
          <Card>
            <CardHeader>
              <CardTitle>Organization Branding</CardTitle>
              <CardDescription>Company name and tagline</CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="p-4 bg-primary/5 rounded-lg border border-primary/20">
                <p className="text-2xl font-bold text-primary mb-1">
                  {t('brand.name')}
                </p>
                <p className="text-sm text-muted-foreground">
                  {t('brand.tagline')}
                </p>
              </div>
            </CardContent>
          </Card>

          {/* User Actions */}
          <Card>
            <CardHeader>
              <CardTitle>User Menu</CardTitle>
              <CardDescription>User-related actions</CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="flex items-center justify-between p-3 bg-muted rounded-lg">
                <span className="text-sm font-medium">Profile:</span>
                <span className="text-sm">{t('user.profile')}</span>
              </div>
              <div className="flex items-center justify-between p-3 bg-muted rounded-lg">
                <span className="text-sm font-medium">Settings:</span>
                <span className="text-sm">{t('user.settings')}</span>
              </div>
              <div className="flex items-center justify-between p-3 bg-muted rounded-lg">
                <span className="text-sm font-medium">Logout:</span>
                <span className="text-sm text-red-600">{t('user.logout')}</span>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Features List */}
        <Card className="border-2 border-primary/20">
          <CardHeader>
            <CardTitle>✨ Key Features</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid md:grid-cols-2 gap-4">
              <div className="flex items-start gap-3">
                <CheckCircle2 className="h-5 w-5 text-green-500 mt-0.5" />
                <div>
                  <p className="font-medium">Instant Switching</p>
                  <p className="text-sm text-muted-foreground">No page reload required</p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <CheckCircle2 className="h-5 w-5 text-green-500 mt-0.5" />
                <div>
                  <p className="font-medium">Persistent Preference</p>
                  <p className="text-sm text-muted-foreground">Saves to localStorage</p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <CheckCircle2 className="h-5 w-5 text-green-500 mt-0.5" />
                <div>
                  <p className="font-medium">Smooth Animations</p>
                  <p className="text-sm text-muted-foreground">200ms fade transitions</p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <CheckCircle2 className="h-5 w-5 text-green-500 mt-0.5" />
                <div>
                  <p className="font-medium">Browser Detection</p>
                  <p className="text-sm text-muted-foreground">Auto-detects Malayalam</p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <CheckCircle2 className="h-5 w-5 text-green-500 mt-0.5" />
                <div>
                  <p className="font-medium">Full Accessibility</p>
                  <p className="text-sm text-muted-foreground">Keyboard & screen reader support</p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <CheckCircle2 className="h-5 w-5 text-green-500 mt-0.5" />
                <div>
                  <p className="font-medium">Scalable Architecture</p>
                  <p className="text-sm text-muted-foreground">Easy to add more languages</p>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Instructions */}
        <Card className="bg-primary/5">
          <CardHeader>
            <CardTitle>How to Use</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2 text-sm">
            <p>1. Click the language toggle button in the top navigation bar (shows "മലയാളം" or "English")</p>
            <p>2. The entire interface will instantly switch languages</p>
            <p>3. Your preference is saved automatically and will persist after refresh</p>
            <p className="pt-4 font-medium">📚 For developers: See <code className="px-2 py-1 bg-muted rounded">I18N_GUIDE.md</code> for implementation details</p>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
