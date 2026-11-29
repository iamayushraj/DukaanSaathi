import { useEffect, useState } from 'react';
import { Link, Outlet, useLocation } from 'react-router-dom';
import { Bell, Mic } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import Sidebar from './Sidebar';
import LanguageSelector from './LanguageSelector';
import OnboardingModal from './OnboardingModal';
import { api } from '../services/api';
import {
  changeAppLanguage,
  changeVoiceResponseLanguage,
  getStoredLanguage,
  getStoredVoiceLanguageRaw,
  isOnboardedLocal,
  markOnboardedLocal,
} from '../i18n';
import { isAppLanguage, isVoiceResponseLanguage } from '../i18n/languages';

const PAGE_HEADER_PATHS = ['/voice', '/sales', '/inventory', '/customers', '/reports', '/settings'] as const;

export default function Layout() {
  const { pathname } = useLocation();
  const { t } = useTranslation();
  const [showOnboarding, setShowOnboarding] = useState(false);

  const hasHeader = (PAGE_HEADER_PATHS as readonly string[]).includes(pathname);
  const isDashboard = pathname === '/';

  useEffect(() => {
    let active = true;
    const syncSettings = async () => {
      try {
        const settings = await api.getSettings();
        if (!active) return;

        const storedLang = getStoredLanguage();
        if (!storedLang && isAppLanguage(settings.preferred_language)) {
          await changeAppLanguage(settings.preferred_language, { syncBackend: false });
        } else if (storedLang && settings.preferred_language !== storedLang) {
          api.updateSettings({ preferred_language: storedLang }).catch(() => {});
        }

        const storedVoiceLang = getStoredVoiceLanguageRaw();
        if (!storedVoiceLang && isVoiceResponseLanguage(settings.voice_response_language)) {
          await changeVoiceResponseLanguage(settings.voice_response_language, {
            syncBackend: false,
          });
        } else if (
          storedVoiceLang &&
          settings.voice_response_language !== storedVoiceLang
        ) {
          api.updateSettings({ voice_response_language: storedVoiceLang }).catch(() => {});
        }

        if (settings.onboarding_completed) {
          markOnboardedLocal();
        } else if (!isOnboardedLocal()) {
          setShowOnboarding(true);
        }
      } catch {
        // Offline or backend unavailable — stay functional with localStorage
      }
    };

    syncSettings();
    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="flex min-h-screen bg-[#F8F7F2]">
      <Sidebar />
      <div className="flex-1 flex flex-col min-w-0">
        {/* Top Bar */}
        <header className="px-4 md:px-8 pt-4 pb-2 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3 min-w-0">
            <Link to="/" className="md:hidden shrink-0" aria-label={t('nav.homeAria')}>
              <img
                src="/logo-icon.png"
                alt={t('brand.name')}
                className="w-8 h-8 object-contain"
              />
            </Link>
            {hasHeader && (
              <div className="min-w-0">
                <h1 className="text-xl md:text-2xl font-bold text-[#1A2421] leading-tight truncate">
                  {t(`header.pages.${pathname}.title`)}
                </h1>
                <p className="text-xs md:text-sm text-stone-500 mt-0.5 truncate">
                  {t(`header.pages.${pathname}.subtitle`)}
                </p>
              </div>
            )}
          </div>

          <div className="flex items-center gap-2.5 sm:gap-3 shrink-0">
            <LanguageSelector variant="compact" />
            {isDashboard && (
              <Link
                to="/voice"
                className="inline-flex items-center gap-1.5 bg-[#15803D] hover:bg-[#166534] text-white text-xs md:text-sm font-medium px-3.5 py-2 rounded-full shadow-xs transition-colors"
              >
                <Mic className="w-3.5 h-3.5" />
                <span className="hidden sm:inline">{t('header.askCta')}</span>
              </Link>
            )}
            <Link
              to="/inventory"
              className="relative p-2 rounded-full bg-white border border-stone-200/80 text-stone-600 hover:text-[#0B3B2C] shadow-2xs transition-colors"
              title={t('header.inventoryAlertTooltip')}
            >
              <Bell className="w-4 h-4" />
              <span className="absolute top-1.5 right-1.5 w-2 h-2 rounded-full bg-amber-500" />
            </Link>
            <div
              className="w-9 h-9 rounded-full bg-rose-100 border border-rose-200 text-rose-700 font-bold text-xs flex items-center justify-center select-none"
              title={t('header.shopOwner')}
            >
              DS
            </div>
          </div>
        </header>

        <main className="flex-1 px-4 md:px-8 py-4 pb-24 md:pb-8 overflow-y-auto">
          <Outlet />
        </main>
      </div>

      {showOnboarding && <OnboardingModal onComplete={() => setShowOnboarding(false)} />}
    </div>
  );
}
