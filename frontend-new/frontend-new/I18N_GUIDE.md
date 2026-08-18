# Internationalization (i18n) System

This document describes the internationalization system implemented in the DataTrack application for supporting multiple languages.

## Overview

The i18n system supports seamless language switching between English and Malayalam (മലയാളം) with the following features:

- ✅ Real-time language switching without page reload
- ✅ Language preference persistence using localStorage
- ✅ Browser language detection
- ✅ Smooth fade animations during language transitions
- ✅ Full Malayalam Unicode support with proper font rendering
- ✅ Keyboard accessible language toggle
- ✅ Scalable architecture for adding more languages

## Architecture

### 1. Core Components

#### `contexts/language-context.tsx`
The main context provider that manages:
- Current language state
- Translation function `t(key)`
- Language switching logic
- localStorage persistence
- Browser language detection

#### `components/language-toggle.tsx`
A reusable button component that:
- Displays the alternate language name
- Toggles between languages with animation
- Shows appropriate ARIA labels for accessibility

#### `types/i18n.ts`
TypeScript definitions for:
- `Language` type: `'en' | 'ml'`
- `TranslationKey` type: All valid translation keys
- `Translation` interface: Structure for each translation entry

#### `lib/translations.json`
Centralized JSON file containing all translations in the format:
```json
{
  "key.name": {
    "en": "English Text",
    "ml": "മലയാളം ടെക്സ്റ്റ്"
  }
}
```

### 2. Integration Points

#### Root Layout (`app/layout.tsx`)
- Wraps the entire application with `LanguageProvider`
- Ensures language context is available throughout the app

#### Navigation Components
- `Navbar.tsx`: Logo, brand tagline, user menu items
- `Sidebar.tsx`: Navigation links, help section

## Usage Guide

### Using Translations in Components

```tsx
'use client'

import { useLanguage } from '@/contexts/language-context';

export function MyComponent() {
  const { t, language, toggleLanguage } = useLanguage();
  
  return (
    <div>
      <h1>{t('common.title')}</h1>
      <p>Current language: {language}</p>
      <button onClick={toggleLanguage}>Switch Language</button>
    </div>
  );
}
```

### Adding New Translation Keys

1. **Add TypeScript type** in `types/i18n.ts`:
```typescript
export type TranslationKey = 
  | 'existing.keys'
  | 'new.key'  // Add your new key here
```

2. **Add translations** in `lib/translations.json`:
```json
{
  "new.key": {
    "en": "English translation",
    "ml": "Malayalam translation"
  }
}
```

3. **Use in component**:
```tsx
{t('new.key')}
```

### Translation Key Naming Convention

Use a hierarchical naming structure:
- `nav.*` - Navigation items
- `user.*` - User-related actions
- `common.*` - Common/reusable text
- `dashboard.*` - Dashboard-specific
- `documents.*` - Document-related
- `sidebar.*` - Sidebar-specific
- `brand.*` - Branding/company info
- `architecture.*` - System architecture page

## Adding a New Language

To add support for another language (e.g., Hindi):

1. **Update Language type** in `types/i18n.ts`:
```typescript
export type Language = 'en' | 'ml' | 'hi';
```

2. **Update Translation interface**:
```typescript
export interface Translation {
  en: string;
  ml: string;
  hi: string;  // Add new language
}
```

3. **Add translations** in `lib/translations.json`:
```json
{
  "nav.dashboard": {
    "en": "Dashboard",
    "ml": "ഡാഷ്‌ബോർഡ്",
    "hi": "डैशबोर्ड"
  }
}
```

4. **Update LanguageToggle** component to support multi-language selection (replace button with dropdown if needed)

## Features

### Language Persistence
The selected language is automatically saved to `localStorage` with the key `datatrack-language` and restored on page reload.

### Browser Language Detection
On first visit, the system detects the browser's language preference:
- If `navigator.language` starts with `ml`, Malayalam is set as default
- Otherwise, English is used

### Accessibility
- Language toggle button has proper `aria-label` attributes
- Keyboard navigation fully supported
- Focus states clearly visible
- HTML `lang` attribute updates dynamically

### Animation
- 200ms fade transition when switching languages
- Smooth opacity and transform animations
- Respects `prefers-reduced-motion` for accessibility

### Font Support
Malayalam text uses system fonts optimized for Malayalam script:
- Noto Sans Malayalam
- Manjari
- Meera
- System fallbacks

CSS font rendering optimizations:
```css
font-feature-settings: "kern" 1, "liga" 1, "calt" 1;
text-rendering: optimizeLegibility;
-webkit-font-smoothing: antialiased;
```

## Current Translation Coverage

### ✅ Fully Translated
- Navigation bar (logo, user menu)
- Sidebar navigation items
- User profile menu
- Help/documentation section
- Common UI elements

### 🔄 Partial Translation
Additional pages may need translation as they are developed.

### ➕ To Be Added
- Form labels and validation messages
- Error messages and alerts
- Toast notifications
- Modal dialogs
- Dashboard widgets
- Document management UI

## Performance Considerations

- Translations are imported as a JSON module (bundled at build time)
- No runtime API calls for translations
- Minimal re-renders using React context optimization
- Hydration handled properly to prevent mismatches

## Testing

### Manual Testing Checklist
- [ ] Toggle between English and Malayalam
- [ ] Verify text updates across all visible components
- [ ] Refresh page - language preference persists
- [ ] Clear localStorage - defaults to browser language
- [ ] Check Malayalam text renders correctly (no broken characters)
- [ ] Verify no layout shifts when switching languages
- [ ] Test keyboard navigation (Tab, Enter, Space)
- [ ] Test with screen reader

### Browser Compatibility
- ✅ Chrome/Edge (Chromium)
- ✅ Firefox
- ✅ Safari
- ✅ Mobile browsers (iOS Safari, Chrome Android)

## Known Limitations

1. **Server-side rendering**: Initial render always shows English to prevent hydration mismatches. Client-side context loads the correct language immediately after mount.

2. **RTL support**: Currently not implemented. Malayalam is LTR (left-to-right) like English.

3. **Dynamic content**: Content fetched from APIs needs to be translated on the backend or have language-specific endpoints.

## Future Enhancements

- [ ] Add more languages (Hindi, Tamil, Kannada)
- [ ] Implement language selector dropdown (for 3+ languages)
- [ ] Add translation management UI for admins
- [ ] Integrate with translation services (e.g., Google Translate API)
- [ ] Support for pluralization rules
- [ ] Date/time localization
- [ ] Number formatting (decimals, currency)
- [ ] Language-specific route segments (`/en/dashboard`, `/ml/dashboard`)

## Resources

- [Next.js Internationalization](https://nextjs.org/docs/app/building-your-application/routing/internationalization)
- [React i18n Best Practices](https://react.i18next.com/)
- [Malayalam Unicode Standard](https://unicode.org/charts/PDF/U0D00.pdf)
- [Web Accessibility Guidelines](https://www.w3.org/WAI/WCAG21/quickref/)

## Support

For questions or issues related to the i18n system, please contact the development team or create an issue in the project repository.
