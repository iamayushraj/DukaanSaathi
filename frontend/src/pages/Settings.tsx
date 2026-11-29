import { useEffect, useState } from 'react';
import { Store, Mic, Database, Info, Languages, Volume2, Check } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import LanguageSelector from '../components/LanguageSelector';
import {
  ACTIVE_LANGUAGES,
  isVoiceResponseLanguage,
  type VoiceResponseLanguage,
} from '../i18n/languages';
import {
  changeVoiceResponseLanguage,
  getStoredVoiceLanguage,
  VOICE_LANG_EVENT,
} from '../i18n';
import { api } from '../services/api';

export default function Settings() {
  const { t } = useTranslation();
  const [voiceLang, setVoiceLang] = useState<VoiceResponseLanguage>(() => getStoredVoiceLanguage());

  useEffect(() => {
    let active = true;
    api
      .getSettings()
      .then((s) => {
        if (!active) return;
        if (isVoiceResponseLanguage(s.voice_response_language)) {
          setVoiceLang(s.voice_response_language);
          changeVoiceResponseLanguage(s.voice_response_language, { syncBackend: false });
        }
      })
      .catch(() => {});

    const handleVoiceLangChange = (ev: Event) => {
      const detail = (ev as CustomEvent<VoiceResponseLanguage>).detail;
      if (isVoiceResponseLanguage(detail)) {
        setVoiceLang(detail);
      }
    };
    window.addEventListener(VOICE_LANG_EVENT, handleVoiceLangChange);
    return () => {
      active = false;
      window.removeEventListener(VOICE_LANG_EVENT, handleVoiceLangChange);
    };
  }, []);

  const handleSelectVoiceLang = async (code: VoiceResponseLanguage) => {
    setVoiceLang(code);
    await changeVoiceResponseLanguage(code, { syncBackend: true });
  };

  const sections = [
    {
      icon: Store,
      title: t('settings.shopDetailsTitle'),
      description: t('settings.shopDetailsDesc'),
      badge: t('settings.comingSoonBadge'),
    },
    {
      icon: Mic,
      title: t('settings.voiceCardTitle'),
      description: t('settings.voiceCardDesc'),
      badge: t('settings.activeBadge'),
    },
    {
      icon: Database,
      title: t('settings.dataBackupTitle'),
      description: t('settings.dataBackupDesc'),
      badge: t('settings.dataBackupBadge'),
    },
    {
      icon: Info,
      title: t('settings.aboutTitle'),
      description: t('settings.aboutDesc'),
      badge: t('settings.aboutBadge'),
    },
  ];

  const voiceOptions: { code: VoiceResponseLanguage; label: string; sub: string }[] = [
    {
      code: 'auto',
      label: t('settings.voiceResponseOptions.auto'),
      sub: t('settings.voiceResponseOptions.autoSub'),
    },
    ...ACTIVE_LANGUAGES.map((lang) => ({
      code: lang.code as VoiceResponseLanguage,
      label: lang.nativeName,
      sub: lang.englishName,
    })),
  ];

  return (
    <div className="max-w-4xl mx-auto space-y-4">
      {/* Primary Language Settings Card (All 13 Indian Languages Active) */}
      <div className="bg-white rounded-2xl border border-emerald-200/80 shadow-2xs p-5 space-y-4">
        <div className="flex items-start justify-between gap-4">
          <div className="flex items-start gap-3.5">
            <div className="w-10 h-10 rounded-full bg-emerald-50 text-[#15803D] flex items-center justify-center shrink-0">
              <Languages className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-sm font-bold text-[#1A2421]">{t('settings.languageCardTitle')}</h2>
              <p className="text-xs text-stone-500 mt-0.5">{t('settings.languageCardDesc')}</p>
            </div>
          </div>
          <span className="text-[11px] font-semibold px-3 py-1 rounded-full bg-emerald-50 border border-emerald-200 text-[#15803D] shrink-0">
            13 {t('settings.activeBadge')}
          </span>
        </div>

        <LanguageSelector variant="cards" />
      </div>

      {/* Voice Response Language Card (separate from App Interface Language) */}
      <div className="bg-white rounded-2xl border border-stone-200/80 shadow-2xs p-5 space-y-4">
        <div className="flex items-start justify-between gap-4">
          <div className="flex items-start gap-3.5">
            <div className="w-10 h-10 rounded-full bg-orange-50 text-[#FF8A1E] flex items-center justify-center shrink-0">
              <Volume2 className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-sm font-bold text-[#1A2421]">{t('settings.voiceResponseTitle')}</h2>
              <p className="text-xs text-stone-500 mt-0.5">{t('settings.voiceResponseDesc')}</p>
            </div>
          </div>
          <span className="text-[11px] font-semibold px-3 py-1 rounded-full bg-emerald-50 border border-emerald-200 text-[#15803D] shrink-0">
            {voiceLang === 'auto' ? t('settings.voiceResponseBadgeAuto') : t('settings.activeBadge')}
          </span>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2.5">
          {voiceOptions.map((opt) => {
            const isSelected = voiceLang === opt.code;
            return (
              <button
                key={opt.code}
                type="button"
                onClick={() => handleSelectVoiceLang(opt.code)}
                className={`relative flex items-center justify-between gap-2 p-3 rounded-xl border text-left transition-all ${
                  isSelected
                    ? 'bg-emerald-50/90 border-[#15803D] ring-2 ring-[#15803D]/20 text-[#0B3B2C]'
                    : 'bg-[#F8F7F2] border-stone-200/80 hover:border-emerald-300 text-[#1A2421]'
                }`}
              >
                <div className="min-w-0">
                  <p className="text-sm font-bold leading-tight truncate">{opt.label}</p>
                  <p className="text-[11px] text-stone-500 mt-0.5 truncate">{opt.sub}</p>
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
      </div>

      {/* Other Settings Sections */}
      <div className="space-y-3.5">
        {sections.map(({ icon: Icon, title, description, badge }) => (
          <div
            key={title}
            className="bg-white rounded-2xl border border-stone-200/70 shadow-2xs p-4 md:p-5 flex items-center justify-between gap-4"
          >
            <div className="flex items-center gap-3.5">
              <div className="w-10 h-10 rounded-full bg-emerald-50 text-[#15803D] flex items-center justify-center shrink-0">
                <Icon className="w-5 h-5" />
              </div>
              <div>
                <h2 className="text-sm font-bold text-[#1A2421]">{title}</h2>
                <p className="text-xs text-stone-500 mt-0.5">{description}</p>
              </div>
            </div>

            <span className="text-[11px] font-semibold px-3 py-1 rounded-full bg-[#F8F7F2] border border-stone-200 text-stone-600 shrink-0">
              {badge}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}
