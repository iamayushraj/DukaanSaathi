import { Languages, Check } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import {
  ACTIVE_LANGUAGES,
  normalizeLanguageCode,
  type AppLanguage,
} from '../i18n/languages';
import { changeAppLanguage } from '../i18n';

interface LanguageSelectorProps {
  variant?: 'compact' | 'pill' | 'cards';
  syncBackend?: boolean;
  disabled?: boolean;
  onSelect?: (lang: AppLanguage) => void;
  className?: string;
}

export default function LanguageSelector({
  variant = 'compact',
  syncBackend = true,
  disabled = false,
  onSelect,
  className = '',
}: LanguageSelectorProps) {
  const { i18n, t } = useTranslation();
  const currentLang = normalizeLanguageCode(i18n.language);

  const handleChange = async (lang: AppLanguage) => {
    if (disabled) return;
    await changeAppLanguage(lang, { syncBackend });
    onSelect?.(lang);
  };

  if (variant === 'cards') {
    return (
      <div className={`grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-2.5 ${className}`}>
        {ACTIVE_LANGUAGES.map((lang) => {
          const isSelected = currentLang === lang.code;
          return (
            <button
              key={lang.code}
              type="button"
              disabled={disabled}
              onClick={() => handleChange(lang.code)}
              className={`relative flex items-center justify-between gap-2 p-3.5 rounded-xl border text-left transition-all ${
                isSelected
                  ? 'bg-emerald-50/90 border-[#15803D] ring-2 ring-[#15803D]/20 text-[#0B3B2C]'
                  : 'bg-[#F8F7F2] border-stone-200/80 hover:border-emerald-300 text-[#1A2421]'
              } disabled:opacity-60`}
            >
              <div className="min-w-0">
                <p className="text-sm font-bold leading-tight truncate">{lang.nativeName}</p>
                <p className="text-[11px] text-stone-500 mt-0.5 truncate">{lang.englishName}</p>
              </div>
              <span
                className={`w-5 h-5 rounded-full flex items-center justify-center shrink-0 border ${
                  isSelected
                    ? 'bg-[#15803D] border-[#15803D] text-white'
                    : 'bg-white border-stone-300 text-transparent'
                }`}
              >
                <Check className="w-3 h-3" />
              </span>
            </button>
          );
        })}
      </div>
    );
  }

  if (variant === 'pill') {
    return (
      <div
        className={`inline-flex flex-wrap items-center gap-1 bg-[#F8F7F2] p-1 rounded-full border border-stone-200 text-xs ${className}`}
        role="group"
        aria-label={t('language.selectLanguage')}
      >
        <span className="pl-2 pr-1 text-[#15803D] flex items-center">
          <Languages className="w-3.5 h-3.5" />
        </span>
        {ACTIVE_LANGUAGES.map((lang) => {
          const active = currentLang === lang.code;
          return (
            <button
              key={lang.code}
              type="button"
              disabled={disabled}
              onClick={() => handleChange(lang.code)}
              className={`px-3 py-1 rounded-full font-medium transition-colors ${
                active
                  ? 'bg-[#0B3B2C] text-white shadow-2xs'
                  : 'text-stone-600 hover:text-[#1A2421]'
              } disabled:opacity-60`}
            >
              {lang.nativeName}
            </button>
          );
        })}
      </div>
    );
  }

  return (
    <div
      className={`inline-flex items-center gap-1.5 bg-white border border-stone-200/80 rounded-full px-2.5 py-1.5 shadow-2xs text-xs ${className}`}
    >
      <Languages className="w-3.5 h-3.5 text-[#15803D] shrink-0" />
      <select
        value={currentLang}
        disabled={disabled}
        onChange={(e) => handleChange(normalizeLanguageCode(e.target.value))}
        aria-label={t('language.selectLanguage')}
        className="bg-transparent outline-none font-semibold text-[#1A2421] cursor-pointer pr-1"
      >
        {ACTIVE_LANGUAGES.map((lang) => (
          <option key={lang.code} value={lang.code}>
            {lang.nativeName}
          </option>
        ))}
      </select>
    </div>
  );
}
