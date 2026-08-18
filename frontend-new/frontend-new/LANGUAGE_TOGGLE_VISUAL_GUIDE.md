# Language Toggle - Visual Guide

## 🎨 UI Preview

### Navbar Layout (English Active)
```
┌─────────────────────────────────────────────────────────────────────────┐
│  🏛️ DataTrack            [മലയാളം] [🌙] [🔔] [👤 User Menu ▼]          │
│     KOCHI METRO RAIL LTD                                                │
└─────────────────────────────────────────────────────────────────────────┘
```

### Navbar Layout (Malayalam Active)
```
┌─────────────────────────────────────────────────────────────────────────┐
│  🏛️ ഡാറ്റാട്രാക്ക്          [English] [🌙] [🔔] [👤 User Menu ▼]     │
│     കൊച്ചി മെട്രോ റെയിൽ ലിമിറ്റഡ്                                      │
└─────────────────────────────────────────────────────────────────────────┘
```

## 🔘 Language Toggle Button States

### State 1: English Active (shows Malayalam option)
```
┌─────────────┐
│ 🌐 മലയാളം   │  ← Shows alternate language
└─────────────┘
```

### State 2: Malayalam Active (shows English option)
```
┌─────────────┐
│ 🌐 English  │  ← Shows alternate language
└─────────────┘
```

### Hover State
```
┌─────────────┐
│ 🌐 മലയാളം   │  ← Subtle background highlight
└─────────────┘
   ↑ cursor
```

### Focus State (Keyboard Navigation)
```
┌═════════════┐
║ 🌐 മലയാളം   ║  ← Visible focus ring
┕━━━━━━━━━━━━━┙
```

## 📱 Responsive Behavior

### Desktop (≥ 1024px)
- Button shows icon + text
- Full label visible: "🌐 മലയാളം" or "🌐 English"
- Placed between theme toggle and notifications

### Tablet (768px - 1023px)
- Button shows icon + text
- Same as desktop

### Mobile (< 768px)
- Button may show icon only (depending on navbar space)
- Tooltip on hover shows full language name

## 🎭 Animation Sequence

### On Click:
```
1. Button Press
   └─> Opacity: 1 → 0 (200ms)

2. Language Switch
   └─> Update all text content

3. Button Release
   └─> Opacity: 0 → 1 (200ms)
```

### Text Transition:
```
Before:                After:
"Dashboard"     →      "ഡാഷ്‌ബോർഡ്"
   ↓ 200ms fade
```

## 🎨 Design Specifications

### Button
- **Height**: 36px (h-9)
- **Padding**: 12px horizontal (px-3)
- **Border Radius**: 12px (rounded-xl)
- **Background**: Transparent (hover: muted/80)
- **Font Size**: 14px (text-sm)
- **Font Weight**: Medium (font-medium)

### Icon
- **Size**: 16px × 16px (h-4 w-4)
- **Margin**: 8px right (mr-2)
- **Color**: Muted foreground

### Colors (Light Mode)
- **Text**: Default foreground
- **Icon**: Muted foreground (#6B7280)
- **Hover**: Muted background with 80% opacity
- **Focus**: Primary color ring

### Colors (Dark Mode)
- **Text**: Light gray (#E5E5E5)
- **Icon**: Medium gray (#A3A3A3)
- **Hover**: Dark muted background
- **Focus**: Primary color ring

## 🧭 User Journey

### First Visit
```
1. User opens site
   ├─> Check localStorage
   │   └─> No preference found
   ├─> Check browser language
   │   ├─> navigator.language = "ml" → Set Malayalam
   │   └─> navigator.language = "en" → Set English
   └─> Show corresponding UI
```

### Switching Language
```
1. User clicks language toggle
   ├─> Trigger fade-out animation (200ms)
   ├─> Toggle language state (en ↔ ml)
   ├─> Save to localStorage
   ├─> Update HTML lang attribute
   ├─> All text updates via context
   └─> Trigger fade-in animation (200ms)
```

### Return Visit
```
1. User opens site
   ├─> Check localStorage
   │   └─> Preference found: "ml"
   ├─> Set language to Malayalam
   └─> Render UI in Malayalam
```

## 🖱️ Interaction Methods

### Mouse
- Hover → Shows background highlight
- Click → Toggles language

### Keyboard
- Tab → Focus on button
- Enter/Space → Toggles language
- Shift+Tab → Focus previous element

### Touch
- Tap → Toggles language
- Shows active state feedback

## ♿ Accessibility Features

### ARIA Attributes
```html
<button
  aria-label="Switch to Malayalam"
  title="Switch to Malayalam"
  role="button"
>
  🌐 മലയാളം
</button>
```

### Screen Reader Announcement
```
When focused: "Language toggle button, Switch to Malayalam"
After click: "Language switched to Malayalam"
```

### Keyboard Navigation
- Fully navigable via Tab key
- Clear focus indicator (visible ring)
- Standard button activation (Enter/Space)

## 🎯 Placement Strategy

### Navigation Bar Right Section
```
[Logo + Brand] ────────────────── [Language] [Theme] [Notifications] [User Menu]
                    ↑ Spacer                    ↑ Language Toggle
```

### Priority Order (Left to Right)
1. Logo + Brand (left-aligned)
2. **Language Toggle** ← Added here
3. Theme Toggle (dark/light mode)
4. Notifications Center
5. User Profile Menu

## 🌈 Theme Integration

### Light Theme
```css
background: transparent
hover: rgb(240 240 240 / 0.8)
text: rgb(0 0 0 / 0.9)
icon: rgb(107 114 128)
```

### Dark Theme
```css
background: transparent
hover: rgb(38 38 38 / 0.8)
text: rgb(229 229 229)
icon: rgb(163 163 163)
```

## 📊 Browser Compatibility

| Browser | Version | Status |
|---------|---------|--------|
| Chrome | 90+ | ✅ Full support |
| Firefox | 88+ | ✅ Full support |
| Safari | 14+ | ✅ Full support |
| Edge | 90+ | ✅ Full support |
| Opera | 76+ | ✅ Full support |
| Mobile Safari | iOS 14+ | ✅ Full support |
| Chrome Android | 90+ | ✅ Full support |

## 🔤 Font Stack

### English Text
```css
font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif
```

### Malayalam Text
```css
font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", 
             "Noto Sans Malayalam", "Manjari", "Meera", 
             system-ui, sans-serif
```

---

**Note**: This visual guide is for reference. Actual implementation may vary slightly based on viewport size and theme settings.
