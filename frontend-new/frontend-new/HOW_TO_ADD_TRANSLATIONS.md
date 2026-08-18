# How to Add Translations to Pages - Step by Step Guide

## Quick Start: 3 Simple Steps

### Step 1: Import the translation hook
```tsx
'use client'

import { useLanguage } from '@/contexts/language-context';

export default function YourPage() {
  const { t } = useLanguage(); // Get translation function
  
  // ... rest of your code
}
```

### Step 2: Replace hardcoded text with translation keys
```tsx
// ❌ Before (hardcoded English)
<h1>Dashboard</h1>
<p>Welcome Back</p>
<Button>Upload Document</Button>

// ✅ After (translated)
<h1>{t('page.dashboard.title')}</h1>
<p>{t('page.dashboard.welcome')}</p>
<Button>{t('common.upload')}</Button>
```

### Step 3: Done! The text will now switch languages automatically

---

## Complete Examples for Each Page

### 📊 Dashboard Page

**File**: `app/(dashboard)/dashboard/page.tsx`

```tsx
'use client'

import { useLanguage } from '@/contexts/language-context';

export default function DashboardPage() {
  const { t } = useLanguage();
  
  return (
    <div>
      {/* Page Title */}
      <h1>{t('page.dashboard.title')}</h1>
      
      {/* Welcome Message */}
      <p>{t('page.dashboard.welcome')}</p>
      
      {/* Stats Cards */}
      <Card>
        <CardTitle>{t('page.dashboard.totalDocuments')}</CardTitle>
        <CardContent>{documentCount}</CardContent>
      </Card>
      
      <Card>
        <CardTitle>{t('page.dashboard.recentUploads')}</CardTitle>
        {/* ... */}
      </Card>
      
      <Card>
        <CardTitle>{t('page.dashboard.pendingReview')}</CardTitle>
        {/* ... */}
      </Card>
      
      {/* Health Status */}
      <Badge>
        {t('page.dashboard.healthStatus')}: {t('page.dashboard.systemHealthy')}
      </Badge>
      
      {/* Quick Actions */}
      <div>
        <h2>{t('page.dashboard.quickActions')}</h2>
        <Button onClick={() => router.push('/upload')}>
          {t('page.dashboard.uploadNew')}
        </Button>
        <Button onClick={() => router.push('/search')}>
          {t('page.dashboard.searchDocuments')}
        </Button>
        <Button onClick={() => router.push('/analytics')}>
          {t('page.dashboard.viewAnalytics')}
        </Button>
      </div>
      
      {/* Recent Documents */}
      <h2>{t('page.dashboard.recentDocuments')}</h2>
      {/* Document list */}
      <Button>{t('page.dashboard.viewAll')}</Button>
    </div>
  );
}
```

---

### 📤 Upload Documents Page

**File**: `app/(dashboard)/upload/page.tsx`

```tsx
'use client'

import { useLanguage } from '@/contexts/language-context';

export default function UploadPage() {
  const { t } = useLanguage();
  
  return (
    <div>
      {/* Page Title */}
      <h1>{t('page.upload.title')}</h1>
      
      {/* Upload Area */}
      <div className="upload-zone">
        <p>{t('page.upload.dragDrop')}</p>
        <p>{t('page.upload.orBrowse')}</p>
        <Button>{t('page.upload.selectFiles')}</Button>
      </div>
      
      {/* Upload Progress */}
      <h2>{t('page.upload.uploadProgress')}</h2>
      {files.map(file => (
        <div key={file.id}>
          <p>{file.name}</p>
          <Badge>
            {file.status === 'processing' && t('page.upload.processing')}
            {file.status === 'completed' && t('page.upload.completed')}
            {file.status === 'failed' && t('page.upload.failed')}
          </Badge>
        </div>
      ))}
      
      {/* Document Details Form */}
      <h2>{t('page.upload.documentDetails')}</h2>
      <Label>{t('page.upload.category')}</Label>
      <Select>...</Select>
      
      <Label>{t('page.upload.department')}</Label>
      <Select>...</Select>
      
      <Label>{t('page.upload.priority')}</Label>
      <Select>...</Select>
      
      <Label>{t('page.upload.description')}</Label>
      <Textarea placeholder={t('page.upload.description')} />
      
      {/* Actions */}
      <Button>{t('common.submit')}</Button>
      <Button>{t('common.cancel')}</Button>
    </div>
  );
}
```

---

### 🔍 Search & Browse Page

**File**: `app/(dashboard)/search/page.tsx`

```tsx
'use client'

import { useLanguage } from '@/contexts/language-context';

export default function SearchPage() {
  const { t } = useLanguage();
  
  return (
    <div>
      {/* Page Title */}
      <h1>{t('page.search.title')}</h1>
      
      {/* Search Bar */}
      <Input 
        placeholder={t('page.search.searchPlaceholder')}
        value={searchQuery}
        onChange={(e) => setSearchQuery(e.target.value)}
      />
      <Button><Search /> {t('common.search')}</Button>
      
      {/* Filters */}
      <div className="filters">
        <h2>{t('page.search.filters')}</h2>
        
        <Label>{t('page.upload.category')}</Label>
        <Select>
          <SelectItem value="all">{t('page.search.allCategories')}</SelectItem>
        </Select>
        
        <Label>{t('page.users.status')}</Label>
        <Select>
          <SelectItem value="all">{t('page.search.allStatus')}</SelectItem>
        </Select>
        
        <Label>{t('page.search.sortBy')}</Label>
        <Select>
          <SelectItem value="date">{t('page.search.date')}</SelectItem>
          <SelectItem value="relevance">{t('page.search.relevance')}</SelectItem>
        </Select>
      </div>
      
      {/* Results */}
      <h2>{t('page.search.results')}</h2>
      {documents.length === 0 ? (
        <p>{t('page.search.noResults')}</p>
      ) : (
        documents.map(doc => (
          <Card key={doc.id}>
            <CardTitle>{doc.title}</CardTitle>
            <CardContent>
              <Badge>{t(`status.${doc.status.toLowerCase()}`)}</Badge>
              <Button>{t('action.view')}</Button>
              <Button>{t('action.download')}</Button>
            </CardContent>
          </Card>
        ))
      )}
    </div>
  );
}
```

---

### ✅ Compliance Page

**File**: `app/(dashboard)/compliance/page.tsx`

```tsx
'use client'

import { useLanguage } from '@/contexts/language-context';

export default function CompliancePage() {
  const { t } = useLanguage();
  
  return (
    <div>
      <h1>{t('page.compliance.title')}</h1>
      <h2>{t('page.compliance.overview')}</h2>
      
      {/* Status Cards */}
      <Card>
        <CardTitle>{t('page.compliance.compliant')}</CardTitle>
        <CardContent>{compliantCount}</CardContent>
      </Card>
      
      <Card>
        <CardTitle>{t('page.compliance.nonCompliant')}</CardTitle>
        <CardContent>{nonCompliantCount}</CardContent>
      </Card>
      
      <Card>
        <CardTitle>{t('page.compliance.pending')}</CardTitle>
        <CardContent>{pendingCount}</CardContent>
      </Card>
    </div>
  );
}
```

---

### 📈 Analytics Page

**File**: `app/(dashboard)/analytics/page.tsx`

```tsx
'use client'

import { useLanguage } from '@/contexts/language-context';

export default function AnalyticsPage() {
  const { t } = useLanguage();
  
  return (
    <div>
      <h1>{t('page.analytics.title')}</h1>
      
      <Tabs>
        <TabsList>
          <TabsTrigger value="trends">{t('page.analytics.documentTrends')}</TabsTrigger>
          <TabsTrigger value="stats">{t('page.analytics.processingStats')}</TabsTrigger>
          <TabsTrigger value="dept">{t('page.analytics.departmentBreakdown')}</TabsTrigger>
        </TabsList>
      </Tabs>
      
      {/* Time Range Selector */}
      <Label>{t('page.analytics.timeRange')}</Label>
      <Select>...</Select>
    </div>
  );
}
```

---

### 👥 User Management Page

**File**: `app/(dashboard)/users/page.tsx`

```tsx
'use client'

import { useLanguage } from '@/contexts/language-context';

export default function UsersPage() {
  const { t } = useLanguage();
  
  return (
    <div>
      <h1>{t('page.users.title')}</h1>
      
      <Button>{t('page.users.addUser')}</Button>
      
      <Table>
        <TableHead>
          <TableRow>
            <TableCell>{t('common.name')}</TableCell>
            <TableCell>{t('common.email')}</TableCell>
            <TableCell>{t('page.users.role')}</TableCell>
            <TableCell>{t('page.users.status')}</TableCell>
            <TableCell>{t('common.actions')}</TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {users.map(user => (
            <TableRow key={user.id}>
              <TableCell>{user.name}</TableCell>
              <TableCell>{user.email}</TableCell>
              <TableCell>{user.role}</TableCell>
              <TableCell>
                <Badge>
                  {user.isActive ? t('page.users.active') : t('page.users.inactive')}
                </Badge>
              </TableCell>
              <TableCell>
                <Button>{t('action.edit')}</Button>
                <Button>{t('action.delete')}</Button>
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
}
```

---

### ⚙️ Settings Page

**File**: `app/(dashboard)/settings/page.tsx`

```tsx
'use client'

import { useLanguage } from '@/contexts/language-context';

export default function SettingsPage() {
  const { t } = useLanguage();
  
  return (
    <div>
      <h1>{t('page.settings.title')}</h1>
      
      <Tabs>
        <TabsList>
          <TabsTrigger value="general">{t('page.settings.general')}</TabsTrigger>
          <TabsTrigger value="notifications">{t('page.settings.notifications')}</TabsTrigger>
          <TabsTrigger value="security">{t('page.settings.security')}</TabsTrigger>
          <TabsTrigger value="preferences">{t('page.settings.preferences')}</TabsTrigger>
        </TabsList>
      </Tabs>
      
      {/* Settings content */}
      <Button>{t('common.save')}</Button>
      <Button>{t('common.cancel')}</Button>
    </div>
  );
}
```

---

## Common Translation Keys Reference

### Status Badges
```tsx
<Badge>{t('status.uploading')}</Badge>
<Badge>{t('status.processing')}</Badge>
<Badge>{t('status.completed')}</Badge>
<Badge>{t('status.failed')}</Badge>
```

### Action Buttons
```tsx
<Button>{t('action.view')}</Button>
<Button>{t('action.edit')}</Button>
<Button>{t('action.delete')}</Button>
<Button>{t('action.download')}</Button>
<Button>{t('action.share')}</Button>
<Button>{t('action.export')}</Button>
```

### Common UI Elements
```tsx
<Button>{t('common.save')}</Button>
<Button>{t('common.cancel')}</Button>
<Button>{t('common.submit')}</Button>
<Button>{t('common.close')}</Button>
<Button>{t('common.back')}</Button>
<Button>{t('common.next')}</Button>
<Input placeholder={t('common.search')} />
```

---

## Adding New Translation Keys

If you need a translation key that doesn't exist:

### 1. Add to `lib/translations.json`:
```json
{
  "your.new.key": {
    "en": "English Text",
    "ml": "മലയാളം ടെക്സ്റ്റ്"
  }
}
```

### 2. Use in your component:
```tsx
{t('your.new.key')}
```

---

## Tips & Best Practices

### ✅ DO:
- Always use `'use client'` directive when using translations
- Import `useLanguage` hook at the top
- Use descriptive translation keys (e.g., `page.dashboard.title`)
- Test in both languages after adding translations

### ❌ DON'T:
- Don't use translations in server components (they need 'use client')
- Don't hardcode English text - use translation keys
- Don't forget to add both English AND Malayalam translations

---

## Testing Your Translations

1. Start the dev server: `npm run dev`
2. Visit your page: `http://localhost:8080/your-page`
3. Click the language toggle in the navbar
4. Verify all text switches between English and Malayalam
5. Check for any missing translations (will show the key name)

---

## Need Help?

- See `I18N_GUIDE.md` for complete documentation
- Check `/language-demo` page for live examples
- All translations are in `lib/translations.json`
