import { Mic, MicOff, Loader2, Square } from 'lucide-react';
import { useTranslation } from 'react-i18next';

type MicState = 'idle' | 'listening' | 'transcribing' | 'processing';

interface MicButtonProps {
  state: MicState;
  onClick: () => void;
  disabled?: boolean;
  supported?: boolean;
}

export default function MicButton({
  state,
  onClick,
  disabled = false,
  supported = true,
}: MicButtonProps) {
  const { t } = useTranslation();
  const isBusy = state === 'processing' || state === 'transcribing';

  return (
    <div className="relative flex items-center justify-center">
      {/* Soft concentric mint glow rings */}
      <span
        className={`absolute w-40 h-40 rounded-full transition-all duration-500 ${
          state === 'listening' ? 'bg-emerald-400/20 animate-ping' : 'bg-emerald-400/10'
        }`}
      />
      <span
        className={`absolute w-32 h-32 rounded-full transition-all duration-300 ${
          state === 'listening' ? 'bg-emerald-500/25 scale-105' : 'bg-emerald-500/15'
        }`}
      />

      <button
        type="button"
        onClick={onClick}
        disabled={disabled || isBusy}
        aria-label={
          state === 'listening'
            ? t('voice.micAriaStop')
            : isBusy
              ? t('voice.micAriaProcessing')
              : t('voice.micAriaStart')
        }
        className={`relative w-24 h-24 rounded-full flex items-center justify-center text-white transition-all duration-300 focus:outline-none focus:ring-4 focus:ring-emerald-200 ${
          state === 'listening'
            ? 'bg-gradient-to-br from-[#DC2626] to-[#EA580C] shadow-xl shadow-orange-300/60 scale-105'
            : isBusy
              ? 'bg-[#0B3B2C] shadow-lg cursor-wait'
              : 'bg-gradient-to-br from-[#22C55E] to-[#15803D] hover:from-[#16A34A] hover:to-[#166534] shadow-xl shadow-emerald-200/80 hover:scale-105'
        }`}
      >
        {isBusy ? (
          <Loader2 className="w-10 h-10 animate-spin" />
        ) : state === 'listening' ? (
          <Square className="w-8 h-8 fill-white" />
        ) : !supported ? (
          <MicOff className="w-10 h-10" />
        ) : (
          <Mic className="w-10 h-10" />
        )}
      </button>
    </div>
  );
}
