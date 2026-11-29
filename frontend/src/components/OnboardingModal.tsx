import { useState } from 'react';
import { ArrowRight, Sparkles } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import LanguageSelector from './LanguageSelector';
import { changeAppLanguage, markOnboardedLocal } from '../i18n';
import { normalizeLanguageCode } from '../i18n/languages';

interface OnboardingModalProps {
  onComplete: () => void;
}

export default function OnboardingModal({ onComplete }: OnboardingModalProps) {
  const { t, i18n } = useTranslation();
  const [saving, setSaving] = useState(false);

  const handleContinue = async () => {
    setSaving(true);
    try {
      const current = normalizeLanguageCode(i18n.language);
      markOnboardedLocal();
      await changeAppLanguage(current, {
        syncBackend: true,
        onboardingCompleted: true,
      });
      onComplete();
    } finally {
      setSaving(false);
    }
  };

  return (
    <div
      className="fixed inset-0 bg-[#0B3B2C]/55 backdrop-blur-[2px] flex items-center justify-center z-50 p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="onboarding-title"
    >
      <div className="bg-white rounded-3xl shadow-2xl w-full max-w-lg overflow-hidden border border-stone-200/80">
        {/* Top brand header */}
        <div className="bg-[#0B3B2C] text-white px-6 py-5 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <img
              src="/logo-icon.png"
              alt={t('brand.name')}
              className="w-10 h-10 object-contain shrink-0"
            />
            <div>
              <p className="text-[11px] font-semibold uppercase tracking-wider text-emerald-200">
                {t('onboarding.badge')}
              </p>
              <p className="text-xl font-bold tracking-tight leading-tight">
                <span className="text-white">{t('brand.part1')}</span>
                <span className="text-[#FF8A1E]">{t('brand.part2')}</span>
              </p>
            </div>
          </div>
          <Sparkles className="w-5 h-5 text-[#FF8A1E] shrink-0" />
        </div>

        {/* Body */}
        <div className="p-6 space-y-5">
          <div>
            <h2 id="onboarding-title" className="text-lg font-bold text-[#1A2421]">
              {t('onboarding.title')}
            </h2>
            <p className="text-xs sm:text-sm text-stone-500 mt-1 leading-relaxed">
              {t('onboarding.subtitle')}
            </p>
          </div>

          <div className="max-h-[250px] overflow-y-auto pr-1">
            <LanguageSelector variant="cards" syncBackend={false} />
          </div>

          {/* Live preview box */}
          <div className="bg-[#F8F7F2] border border-stone-200/80 rounded-2xl p-4">
            <p className="text-[11px] font-semibold uppercase tracking-wide text-[#15803D] mb-1">
              {t('onboarding.previewLabel')}
            </p>
            <p className="text-sm font-medium text-[#1A2421] leading-relaxed">
              {t('onboarding.previewGreeting')}
            </p>
          </div>

          <button
            type="button"
            onClick={handleContinue}
            disabled={saving}
            className="w-full inline-flex items-center justify-center gap-2 bg-[#15803D] hover:bg-[#166534] text-white py-3 px-5 rounded-xl text-sm font-semibold shadow-sm transition-colors disabled:opacity-60"
          >
            <span>{saving ? t('onboarding.saving') : t('onboarding.continue')}</span>
            <ArrowRight className="w-4 h-4" />
          </button>
        </div>
      </div>
    </div>
  );
}
