# Ready-to-Use Translation Code Snippets

Copy and paste these snippets directly into your pages!

## 🎯 Complete Page Templates

### Dashboard Page Template
```tsx
'use client'

import { useLanguage } from '@/contexts/language-context';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';

export default function DashboardPage() {
  const { t } = useLanguage();
  
  return (
    <div className="p-6 space-y-6">
      <h1 className="text-3xl font-bold">{t('page.dashboard.title')}</h1>
      
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <Card>
          <CardHeader>
            <CardTitle>{t('page.dashboard.totalDocuments')}</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">1,234</div>
          </CardContent>
        </Card>
        
        <Card>
          <CardHeader>
            <CardTitle>{t('page.dashboard.recentUploads')}</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">56</div>
          </CardContent>
        </Card>
        
        <Card>
          <CardHeader>
            <CardTitle>{t('page.dashboard.pendingReview')}</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">12</div>
          </CardContent>
        </Card>
      </div>
      
      <div className="space-y-2">
        <h2 className="text-xl font-semibold">{t('page.dashboard.quickActions')}</h2>
        <div className="flex gap-2">
          <Button>{t('page.dashboard.uploadNew')}</Button>
          <Button variant="outline">{t('page.dashboard.searchDocuments')}</Button>
          <Button variant="outline">{t('page.dashboard.viewAnalytics')}</Button>
        </div>
      </div>
    </div>
  );
}
```

### Upload Page Template
```tsx
'use client'

import { useLanguage } from '@/contexts/language-context';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Textarea } from '@/components/ui/textarea';
import { Upload } from 'lucide-react';

export default function UploadPage() {
  const { t } = useLanguage();
  
  return (
    <div className="p-6 space-y-6">
      <h1 className="text-3xl font-bold">{t('page.upload.title')}</h1>
      
      <div className="border-2 border-dashed border-gray-300 rounded-lg p-12 text-center">
        <Upload className="mx-auto h-12 w-12 text-gray-400" />
        <p className="mt-2 text-sm text-gray-600">{t('page.upload.dragDrop')}</p>
        <p className="text-sm text-gray-500">{t('page.upload.orBrowse')}</p>
        <Button className="mt-4">{t('page.upload.selectFiles')}</Button>
      </div>
      
      <div className="space-y-4">
        <h2 className="text-xl font-semibold">{t('page.upload.documentDetails')}</h2>
        
        <div>
          <Label>{t('page.upload.category')}</Label>
          <Select>
            <SelectTrigger>
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="contract">Contract</SelectItem>
              <SelectItem value="invoice">Invoice</SelectItem>
            </SelectContent>
          </Select>
        </div>
        
        <div>
          <Label>{t('page.upload.department')}</Label>
          <Select>
            <SelectTrigger>
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="operations">Operations</SelectItem>
              <SelectItem value="finance">Finance</SelectItem>
            </SelectContent>
          </Select>
        </div>
        
        <div>
          <Label>{t('page.upload.priority')}</Label>
          <Select>
            <SelectTrigger>
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="high">High</SelectItem>
              <SelectItem value="medium">Medium</SelectItem>
              <SelectItem value="low">Low</SelectItem>
            </SelectContent>
          </Select>
        </div>
        
        <div>
          <Label>{t('page.upload.description')}</Label>
          <Textarea placeholder={t('page.upload.description')} />
        </div>
        
        <div className="flex gap-2">
          <Button>{t('common.submit')}</Button>
          <Button variant="outline">{t('common.cancel')}</Button>
        </div>
      </div>
    </div>
  );
}
```

### Search Page Template
```tsx
'use client'

import { useLanguage } from '@/contexts/language-context';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Search, Download, Eye } from 'lucide-react';

export default function SearchPage() {
  const { t } = useLanguage();
  const [searchQuery, setSearchQuery] = useState('');
  const [documents, setDocuments] = useState([]);
  
  return (
    <div className="p-6 space-y-6">
      <h1 className="text-3xl font-bold">{t('page.search.title')}</h1>
      
      <div className="flex gap-2">
        <Input
          placeholder={t('page.search.searchPlaceholder')}
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          className="flex-1"
        />
        <Button>
          <Search className="h-4 w-4 mr-2" />
          {t('common.search')}
        </Button>
      </div>
      
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <Card>
          <CardHeader>
            <CardTitle className="text-sm">{t('page.search.filters')}</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <Select>
              <SelectTrigger>
                <SelectValue placeholder={t('page.search.allCategories')} />
              </SelectTrigger>
            </Select>
            
            <Select>
              <SelectTrigger>
                <SelectValue placeholder={t('page.search.allStatus')} />
              </SelectTrigger>
            </Select>
            
            <div>
              <Label>{t('page.search.sortBy')}</Label>
              <Select>
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="date">{t('page.search.date')}</SelectItem>
                  <SelectItem value="relevance">{t('page.search.relevance')}</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </CardContent>
        </Card>
        
        <div className="md:col-span-3 space-y-4">
          <h2 className="text-xl font-semibold">{t('page.search.results')}</h2>
          
          {documents.length === 0 ? (
            <p className="text-muted-foreground">{t('page.search.noResults')}</p>
          ) : (
            documents.map((doc) => (
              <Card key={doc.id}>
                <CardHeader>
                  <CardTitle>{doc.title}</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="flex items-center justify-between">
                    <Badge>{t(`status.${doc.status.toLowerCase()}`)}</Badge>
                    <div className="flex gap-2">
                      <Button size="sm" variant="outline">
                        <Eye className="h-4 w-4 mr-2" />
                        {t('action.view')}
                      </Button>
                      <Button size="sm" variant="outline">
                        <Download className="h-4 w-4 mr-2" />
                        {t('action.download')}
                      </Button>
                    </div>
                  </div>
                </CardContent>
              </Card>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
```

---

## 📋 Common Component Snippets

### Status Badge
```tsx
const { t } = useLanguage();

<Badge>
  {status === 'uploading' && t('status.uploading')}
  {status === 'processing' && t('status.processing')}
  {status === 'completed' && t('status.completed')}
  {status === 'failed' && t('status.failed')}
</Badge>
```

### Action Buttons Group
```tsx
const { t } = useLanguage();

<div className="flex gap-2">
  <Button onClick={handleView}>
    <Eye className="h-4 w-4 mr-2" />
    {t('action.view')}
  </Button>
  <Button onClick={handleEdit}>
    <Edit className="h-4 w-4 mr-2" />
    {t('action.edit')}
  </Button>
  <Button onClick={handleDownload}>
    <Download className="h-4 w-4 mr-2" />
    {t('action.download')}
  </Button>
  <Button onClick={handleDelete} variant="destructive">
    <Trash className="h-4 w-4 mr-2" />
    {t('action.delete')}
  </Button>
</div>
```

### Stats Card
```tsx
const { t } = useLanguage();

<Card>
  <CardHeader>
    <CardTitle>{t('page.dashboard.totalDocuments')}</CardTitle>
  </CardHeader>
  <CardContent>
    <div className="text-2xl font-bold">{totalCount}</div>
    <p className="text-xs text-muted-foreground">
      {t('page.dashboard.recentUploads')}: {recentCount}
    </p>
  </CardContent>
</Card>
```

### Form with Labels
```tsx
const { t } = useLanguage();

<div className="space-y-4">
  <div>
    <Label>{t('page.upload.category')}</Label>
    <Select>
      <SelectTrigger>
        <SelectValue placeholder={t('page.upload.category')} />
      </SelectTrigger>
      <SelectContent>
        {/* options */}
      </SelectContent>
    </Select>
  </div>
  
  <div>
    <Label>{t('page.upload.description')}</Label>
    <Textarea 
      placeholder={t('page.upload.description')}
    />
  </div>
  
  <div className="flex gap-2">
    <Button type="submit">{t('common.submit')}</Button>
    <Button type="button" variant="outline">{t('common.cancel')}</Button>
  </div>
</div>
```

### Table with Headers
```tsx
const { t } = useLanguage();

<Table>
  <TableHeader>
    <TableRow>
      <TableHead>{t('common.name')}</TableHead>
      <TableHead>{t('common.email')}</TableHead>
      <TableHead>{t('page.users.role')}</TableHead>
      <TableHead>{t('page.users.status')}</TableHead>
      <TableHead>{t('common.actions')}</TableHead>
    </TableRow>
  </TableHeader>
  <TableBody>
    {users.map((user) => (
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
          <Button size="sm">{t('action.edit')}</Button>
        </TableCell>
      </TableRow>
    ))}
  </TableBody>
</Table>
```

### Tabs with Translated Labels
```tsx
const { t } = useLanguage();

<Tabs defaultValue="general">
  <TabsList>
    <TabsTrigger value="general">{t('page.settings.general')}</TabsTrigger>
    <TabsTrigger value="notifications">{t('page.settings.notifications')}</TabsTrigger>
    <TabsTrigger value="security">{t('page.settings.security')}</TabsTrigger>
    <TabsTrigger value="preferences">{t('page.settings.preferences')}</TabsTrigger>
  </TabsList>
  
  <TabsContent value="general">
    {/* General settings */}
  </TabsContent>
  
  <TabsContent value="notifications">
    {/* Notification settings */}
  </TabsContent>
</Tabs>
```

---

## 🔧 Hook Usage Patterns

### Basic Usage
```tsx
const { t } = useLanguage();
```

### With Language State
```tsx
const { t, language } = useLanguage();

// Show different content based on language
{language === 'en' ? <EnglishContent /> : <MalayalamContent />}
```

### With Toggle Function
```tsx
const { t, language, toggleLanguage } = useLanguage();

<Button onClick={toggleLanguage}>
  {language === 'en' ? 'മലയാളം' : 'English'}
</Button>
```

---

## 💡 Pro Tips

### Dynamic Translation Keys
```tsx
const { t } = useLanguage();

// Works for dynamic keys
const statusKey = `status.${doc.status.toLowerCase()}`;
<Badge>{t(statusKey)}</Badge>
```

### Conditional Translations
```tsx
const { t } = useLanguage();

<Badge>
  {isActive ? t('page.users.active') : t('page.users.inactive')}
</Badge>
```

### Translation in Props
```tsx
const { t } = useLanguage();

<Input
  placeholder={t('page.search.searchPlaceholder')}
  aria-label={t('common.search')}
  title={t('common.search')}
/>
```

---

## 🚀 Quick Implementation Checklist

- [ ] Add `'use client'` at the top of your file
- [ ] Import `useLanguage` hook
- [ ] Destructure `t` function
- [ ] Replace all hardcoded English text with `t('key')`
- [ ] Test by toggling language in navbar
- [ ] Verify all text switches properly

---

## 📝 Example: Converting Existing Page

### Before (Hardcoded):
```tsx
export default function MyPage() {
  return (
    <div>
      <h1>Dashboard</h1>
      <p>Welcome Back</p>
      <Button>Upload Document</Button>
      <Button>Search</Button>
    </div>
  );
}
```

### After (Translated):
```tsx
'use client'

import { useLanguage } from '@/contexts/language-context';

export default function MyPage() {
  const { t } = useLanguage();
  
  return (
    <div>
      <h1>{t('page.dashboard.title')}</h1>
      <p>{t('page.dashboard.welcome')}</p>
      <Button>{t('page.upload.title')}</Button>
      <Button>{t('common.search')}</Button>
    </div>
  );
}
```

---

That's it! Just copy these snippets and customize as needed. All translations will automatically work in both English and Malayalam! 🎉
