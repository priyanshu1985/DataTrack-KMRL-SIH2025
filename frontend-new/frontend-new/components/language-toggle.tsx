"use client";

import { useLanguage } from '@/contexts/language-context';
import { Button } from '@/components/ui/button';
import { Languages } from 'lucide-react';
import { useState, useEffect } from 'react';

export const LanguageToggle = () => {
  const { language, toggleLanguage } = useLanguage();
  const [isAnimating, setIsAnimating] = useState(false);

  // Handle language toggle with animation
  const handleToggle = () => {
    setIsAnimating(true);
    toggleLanguage();
  };

  // Reset animation state
  useEffect(() => {
    if (isAnimating) {
      const timer = setTimeout(() => setIsAnimating(false), 300);
      return () => clearTimeout(timer);
    }
  }, [isAnimating]);

  return (
    <Button
      variant="ghost"
      size="icon"
      onClick={handleToggle}
      className="relative h-9 w-9 lg:w-auto lg:px-3 rounded-xl hover:bg-muted/80 transition-all duration-200"
      aria-label={`Current language: ${language === 'en' ? 'English' : 'Malayalam'}`}
      title={`Current language: ${language === 'en' ? 'English' : 'Malayalam'}`}
    >
      {/* Icon for mobile, text for desktop */}
      <Languages className="h-4 w-4 lg:hidden" />
      <span 
        className={`hidden lg:inline text-sm font-medium transition-opacity duration-200 ${
          isAnimating ? 'opacity-0' : 'opacity-100'
        }`}
      >
        {language === 'en' ? 'English' : 'മലയാളം'}
      </span>
    </Button>
  );
};
