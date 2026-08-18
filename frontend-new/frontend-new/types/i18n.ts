export type Language = 'en' | 'ml';

export type TranslationKey = string;

export interface Translation {
  en: string;
  ml: string;
}

export type Translations = Record<TranslationKey, Translation>;
