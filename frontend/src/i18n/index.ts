import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';
import enTranslation from '../locales/en/translation.json';
import hiTranslation from '../locales/hi/translation.json';
import hingTranslation from '../locales/hing/translation.json';
import bnTranslation from '../locales/bn/translation.json';
import taTranslation from '../locales/ta/translation.json';
import teTranslation from '../locales/te/translation.json';
import mrTranslation from '../locales/mr/translation.json';
import guTranslation from '../locales/gu/translation.json';
import paTranslation from '../locales/pa/translation.json';
import knTranslation from '../locales/kn/translation.json';
import mlTranslation from '../locales/ml/translation.json';
import orTranslation from '../locales/or/translation.json';
import bhoTranslation from '../locales/bho/translation.json';
import {
  getLanguageConfig,
  isAppLanguage,
  isSpeechRecognitionLang,
  isVoiceResponseLanguage,
  normalizeLanguageCode,
  normalizeVoiceResponseLanguage,
  type AppLanguage,
  type SpeechRecognitionLang,
  type VoiceResponseLanguage,
} from './languages';
import { api } from '../services/api';

export const LANG_STORAGE_KEY = 'dukaansaathi_lang';
export const VOICE_LANG_STORAGE_KEY = 'dukaansaathi_voice_lang';
export const VOICE_INPUT_LANG_STORAGE_KEY = 'dukaansaathi_voice_input_lang';
export const ONBOARDED_STORAGE_KEY = 'dukaansaathi_onboarded';
export const VOICE_LANG_EVENT = 'dukaansaathi:voice-lang-changed';

export function getStoredLanguage(): AppLanguage | null {
  try {
    const raw = localStorage.getItem(LANG_STORAGE_KEY);
    return isAppLanguage(raw) ? raw : null;
  } catch {
    return null;
  }
}

export function getStoredVoiceLanguageRaw(): VoiceResponseLanguage | null {
  try {
    const raw = localStorage.getItem(VOICE_LANG_STORAGE_KEY);
    return isVoiceResponseLanguage(raw) ? raw : null;
  } catch {
    return null;
  }
}

export function getStoredVoiceLanguage(): VoiceResponseLanguage {
  return getStoredVoiceLanguageRaw() ?? 'auto';
}

export function getStoredVoiceInputLang(): SpeechRecognitionLang | null {
  try {
    const raw = localStorage.getItem(VOICE_INPUT_LANG_STORAGE_KEY);
    return isSpeechRecognitionLang(raw) ? raw : null;
  } catch {
    return null;
  }
}

export function saveVoiceInputLang(lang: SpeechRecognitionLang): void {
  try {
    localStorage.setItem(VOICE_INPUT_LANG_STORAGE_KEY, lang);
  } catch {
    // Ignore storage errors
  }
}

export function markOnboardedLocal(): void {
  try {
    localStorage.setItem(ONBOARDED_STORAGE_KEY, 'true');
  } catch {
    // Ignore storage quota errors
  }
}

export function isOnboardedLocal(): boolean {
  try {
    return localStorage.getItem(ONBOARDED_STORAGE_KEY) === 'true';
  } catch {
    return false;
  }
}

const initialLanguage: AppLanguage = getStoredLanguage() ?? 'en';

i18n.use(initReactI18next).init({
  resources: {
    en: { translation: enTranslation },
    hi: { translation: hiTranslation },
    hing: { translation: hingTranslation },
    bn: { translation: bnTranslation },
    ta: { translation: taTranslation },
    te: { translation: teTranslation },
    mr: { translation: mrTranslation },
    gu: { translation: guTranslation },
    pa: { translation: paTranslation },
    kn: { translation: knTranslation },
    ml: { translation: mlTranslation },
    or: { translation: orTranslation },
    bho: { translation: bhoTranslation },
  },
  lng: initialLanguage,
  fallbackLng: 'en',
  interpolation: {
    escapeValue: false,
  },
});

function applyDocumentMeta(lang: AppLanguage) {
  if (typeof document === 'undefined') return;
  document.documentElement.lang = lang === 'hing' ? 'en' : lang;
  document.title = `${i18n.t('brand.name')} - ${i18n.t('brand.tagline')}`;
}

applyDocumentMeta(initialLanguage);

export async function changeAppLanguage(
  lang: string,
  options?: { syncBackend?: boolean; onboardingCompleted?: boolean },
): Promise<AppLanguage> {
  const normalized = normalizeLanguageCode(lang);
  await i18n.changeLanguage(normalized);

  try {
    localStorage.setItem(LANG_STORAGE_KEY, normalized);
  } catch {
    // Ignore storage errors
  }

  saveVoiceInputLang(getLanguageConfig(normalized).speechLang);
  applyDocumentMeta(normalized);

  if (options?.syncBackend !== false) {
    try {
      await api.updateSettings({
        preferred_language: normalized,
        ...(options?.onboardingCompleted !== undefined
          ? { onboarding_completed: options.onboardingCompleted }
          : {}),
      });
    } catch {
      // Silently ignore network errors when offline
    }
  }

  return normalized;
}

export async function changeVoiceResponseLanguage(
  lang: string,
  options?: { syncBackend?: boolean },
): Promise<VoiceResponseLanguage> {
  const normalized = normalizeVoiceResponseLanguage(lang);

  try {
    localStorage.setItem(VOICE_LANG_STORAGE_KEY, normalized);
  } catch {
    // Ignore storage errors
  }

  if (typeof window !== 'undefined') {
    window.dispatchEvent(new CustomEvent(VOICE_LANG_EVENT, { detail: normalized }));
  }

  if (options?.syncBackend !== false) {
    try {
      await api.updateSettings({ voice_response_language: normalized });
    } catch {
      // Silently ignore network errors when offline
    }
  }

  return normalized;
}

export default i18n;
