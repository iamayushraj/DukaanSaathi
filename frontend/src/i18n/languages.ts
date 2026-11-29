export type AppLanguage =
  | 'hi'
  | 'en'
  | 'hing'
  | 'bn'
  | 'ta'
  | 'te'
  | 'mr'
  | 'gu'
  | 'pa'
  | 'kn'
  | 'ml'
  | 'or'
  | 'bho';

export type VoiceResponseLanguage = 'auto' | AppLanguage;

export type SpeechRecognitionLang =
  | 'hi-IN'
  | 'en-IN'
  | 'bn-IN'
  | 'ta-IN'
  | 'te-IN'
  | 'mr-IN'
  | 'gu-IN'
  | 'pa-IN'
  | 'kn-IN'
  | 'ml-IN'
  | 'or-IN';

export interface LanguageDefinition {
  code: AppLanguage;
  nativeName: string;
  englishName: string;
  shortLabel: string;
  speechLang: SpeechRecognitionLang;
  ttsLang: SpeechRecognitionLang;
  dateLocale: string;
  available: boolean;
}

export const ACTIVE_LANGUAGES: readonly LanguageDefinition[] = [
  {
    code: 'hi',
    nativeName: 'हिन्दी',
    englishName: 'Hindi',
    shortLabel: 'हिन्दी',
    speechLang: 'hi-IN',
    ttsLang: 'hi-IN',
    dateLocale: 'hi-IN',
    available: true,
  },
  {
    code: 'en',
    nativeName: 'English (India)',
    englishName: 'English (India)',
    shortLabel: 'English',
    speechLang: 'en-IN',
    ttsLang: 'en-IN',
    dateLocale: 'en-IN',
    available: true,
  },
  {
    code: 'hing',
    nativeName: 'Hinglish',
    englishName: 'Hinglish (Hindi + English)',
    shortLabel: 'Hinglish',
    speechLang: 'en-IN',
    ttsLang: 'en-IN',
    dateLocale: 'en-IN',
    available: true,
  },
  {
    code: 'bn',
    nativeName: 'বাংলা',
    englishName: 'Bengali',
    shortLabel: 'বাংলা',
    speechLang: 'bn-IN',
    ttsLang: 'bn-IN',
    dateLocale: 'bn-IN',
    available: true,
  },
  {
    code: 'ta',
    nativeName: 'தமிழ்',
    englishName: 'Tamil',
    shortLabel: 'தமிழ்',
    speechLang: 'ta-IN',
    ttsLang: 'ta-IN',
    dateLocale: 'ta-IN',
    available: true,
  },
  {
    code: 'te',
    nativeName: 'తెలుగు',
    englishName: 'Telugu',
    shortLabel: 'తెలుగు',
    speechLang: 'te-IN',
    ttsLang: 'te-IN',
    dateLocale: 'te-IN',
    available: true,
  },
  {
    code: 'mr',
    nativeName: 'मराठी',
    englishName: 'Marathi',
    shortLabel: 'मराठी',
    speechLang: 'mr-IN',
    ttsLang: 'mr-IN',
    dateLocale: 'mr-IN',
    available: true,
  },
  {
    code: 'gu',
    nativeName: 'ગુજરાતી',
    englishName: 'Gujarati',
    shortLabel: 'ગુજરાતી',
    speechLang: 'gu-IN',
    ttsLang: 'gu-IN',
    dateLocale: 'gu-IN',
    available: true,
  },
  {
    code: 'pa',
    nativeName: 'ਪੰਜਾਬੀ',
    englishName: 'Punjabi',
    shortLabel: 'ਪੰਜਾਬੀ',
    speechLang: 'pa-IN',
    ttsLang: 'pa-IN',
    dateLocale: 'pa-IN',
    available: true,
  },
  {
    code: 'kn',
    nativeName: 'ಕನ್ನಡ',
    englishName: 'Kannada',
    shortLabel: 'ಕನ್ನಡ',
    speechLang: 'kn-IN',
    ttsLang: 'kn-IN',
    dateLocale: 'kn-IN',
    available: true,
  },
  {
    code: 'ml',
    nativeName: 'മലയാളം',
    englishName: 'Malayalam',
    shortLabel: 'മലയാളം',
    speechLang: 'ml-IN',
    ttsLang: 'ml-IN',
    dateLocale: 'ml-IN',
    available: true,
  },
  {
    code: 'or',
    nativeName: 'ଓଡ଼ିଆ',
    englishName: 'Odia',
    shortLabel: 'ଓଡ଼ିଆ',
    speechLang: 'or-IN',
    ttsLang: 'or-IN',
    dateLocale: 'or-IN',
    available: true,
  },
  {
    code: 'bho',
    nativeName: 'भोजपुरी',
    englishName: 'Bhojpuri',
    shortLabel: 'भोजपुरी',
    speechLang: 'hi-IN',
    ttsLang: 'hi-IN',
    dateLocale: 'hi-IN',
    available: true,
  },
] as const;

export const PLANNED_LANGUAGES: readonly LanguageDefinition[] = [];

export const ALL_REGISTERED_LANGUAGES: readonly LanguageDefinition[] = ACTIVE_LANGUAGES;

const ACTIVE_CODES = new Set<string>(ACTIVE_LANGUAGES.map((l) => l.code));

const VALID_SPEECH_LANGS = new Set<string>(ACTIVE_LANGUAGES.map((l) => l.speechLang));

const LANG_ALIASES: Record<string, AppLanguage> = {
  hi: 'hi', hindi: 'hi', 'hi-in': 'hi',
  en: 'en', english: 'en', 'en-in': 'en',
  hing: 'hing', hinglish: 'hing',
  bn: 'bn', bengali: 'bn', bangla: 'bn', 'bn-in': 'bn',
  ta: 'ta', tamil: 'ta', 'ta-in': 'ta',
  te: 'te', telugu: 'te', 'te-in': 'te',
  mr: 'mr', marathi: 'mr', 'mr-in': 'mr',
  gu: 'gu', gujarati: 'gu', 'gu-in': 'gu',
  pa: 'pa', punjabi: 'pa', 'pa-in': 'pa',
  kn: 'kn', kannada: 'kn', 'kn-in': 'kn',
  ml: 'ml', malayalam: 'ml', 'ml-in': 'ml',
  or: 'or', odia: 'or', oriya: 'or', 'or-in': 'or',
  bho: 'bho', bhojpuri: 'bho',
};

export function isAppLanguage(value: string | null | undefined): value is AppLanguage {
  return Boolean(value && ACTIVE_CODES.has(value));
}

export function isSpeechRecognitionLang(
  value: string | null | undefined,
): value is SpeechRecognitionLang {
  return Boolean(value && VALID_SPEECH_LANGS.has(value));
}

export function isVoiceResponseLanguage(
  value: string | null | undefined,
): value is VoiceResponseLanguage {
  return value === 'auto' || isAppLanguage(value);
}

export function normalizeVoiceResponseLanguage(
  value: string | null | undefined,
): VoiceResponseLanguage {
  const v = (value ?? '').toLowerCase().trim();
  if (!v || v === 'auto') return 'auto';
  return LANG_ALIASES[v] ?? 'auto';
}

export function normalizeLanguageCode(value: string | null | undefined): AppLanguage {
  const v = (value ?? '').toLowerCase().trim();
  return LANG_ALIASES[v] ?? 'en';
}

export function getLanguageConfig(code: string | null | undefined): LanguageDefinition {
  const normalized = normalizeLanguageCode(code);
  return ACTIVE_LANGUAGES.find((l) => l.code === normalized) ?? ACTIVE_LANGUAGES[1];
}
