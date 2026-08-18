"use client";

import React, { createContext, useContext, useEffect, useState, useCallback } from 'react';
import type { Language, TranslationKey } from '@/types/i18n';
import translations from '@/lib/translations.json';

interface LanguageContextType {
  language: Language;
  setLanguage: (lang: Language) => void;
  t: (key: TranslationKey) => string;
  toggleLanguage: () => void;
}

const LanguageContext = createContext<LanguageContextType | undefined>(undefined);

const STORAGE_KEY = 'datatrack-language';

// Detect browser language preference
const detectBrowserLanguage = (): Language => {
  if (typeof window === 'undefined') return 'en';
  
  const browserLang = navigator.language.toLowerCase();
  if (browserLang.startsWith('ml')) {
    return 'ml';
  }
  return 'en';
};

// Load language from localStorage or detect from browser
const loadLanguage = (): Language => {
  if (typeof window === 'undefined') return 'en';
  
  try {
    const stored = localStorage.getItem(STORAGE_KEY);
    if (stored === 'en' || stored === 'ml') {
      return stored;
    }
  } catch (error) {
    console.warn('Failed to load language from localStorage:', error);
  }
  
  // Fallback to browser language detection
  return detectBrowserLanguage();
};

// Save language to localStorage
const saveLanguage = (lang: Language): void => {
  if (typeof window === 'undefined') return;
  
  try {
    localStorage.setItem(STORAGE_KEY, lang);
  } catch (error) {
    console.warn('Failed to save language to localStorage:', error);
  }
};

export const LanguageProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [language, setLanguageState] = useState<Language>('en');
  const [isHydrated, setIsHydrated] = useState(false);

  // Initialize language on mount (client-side only)
  useEffect(() => {
    const initialLanguage = loadLanguage();
    setLanguageState(initialLanguage);
    setIsHydrated(true);
  }, []);

  // Translation function
  const t = useCallback((key: TranslationKey): string => {
    const translation = translations[key as keyof typeof translations];
    if (!translation) {
      console.warn(`Translation missing for key: ${key}`);
      return key;
    }
    return translation[language] || translation.en || key;
  }, [language]);

  // Set language and persist
  const setLanguage = useCallback((lang: Language) => {
    setLanguageState(lang);
    saveLanguage(lang);
    
    // Update HTML lang attribute for accessibility
    if (typeof document !== 'undefined') {
      document.documentElement.lang = lang === 'ml' ? 'ml' : 'en';
    }
  }, []);

  // Toggle between languages
  const toggleLanguage = useCallback(() => {
    setLanguage(language === 'en' ? 'ml' : 'en');
  }, [language, setLanguage]);

  const value: LanguageContextType = {
    language,
    setLanguage,
    t,
    toggleLanguage,
  };

  // Prevent hydration mismatch by rendering children only after client-side initialization
  if (!isHydrated) {
    return null;
  }

  return (
    <LanguageContext.Provider value={value}>
      {children}
    </LanguageContext.Provider>
  );
};

// Custom hook to use language context
export const useLanguage = (): LanguageContextType => {
  const context = useContext(LanguageContext);
  if (!context) {
    throw new Error('useLanguage must be used within a LanguageProvider');
  }
  return context;
};
