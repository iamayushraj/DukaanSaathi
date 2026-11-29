import { useCallback, useEffect, useMemo, useState } from 'react';
import { getLanguageConfig, normalizeLanguageCode, type AppLanguage } from '../i18n/languages';

export type ReplyLang = AppLanguage | 'hindi' | 'hinglish' | 'english' | string;

const HAS_DEVANAGARI = /[\u0900-\u097F]/;
const MUTE_STORAGE_KEY = 'dukaansaathi_tts_muted';

function getInitialMuted(): boolean {
  try {
    return localStorage.getItem(MUTE_STORAGE_KEY) === 'true';
  } catch {
    return false;
  }
}

function safeGetVoices(): SpeechSynthesisVoice[] {
  if (typeof window === 'undefined' || !('speechSynthesis' in window)) return [];
  try {
    return window.speechSynthesis.getVoices() || [];
  } catch {
    return [];
  }
}

function scoreVoice(voice: SpeechSynthesisVoice, target: AppLanguage): number {
  const lang = (voice.lang || '').toLowerCase();
  const name = (voice.name || '').toLowerCase();
  const targetPrefix = getLanguageConfig(target).ttsLang.toLowerCase();
  const baseLang = targetPrefix.split('-')[0];
  let score = 0;

  if (target === 'hi' || target === 'bho') {
    if (lang === 'hi-in') score += 120;
    else if (lang.startsWith('hi')) score += 90;
    else if (lang === 'en-in') score += 20;
  } else if (target === 'hing') {
    if (lang === 'en-in') score += 120;
    else if (lang === 'hi-in') score += 95;
    else if (lang.startsWith('hi')) score += 80;
    else if (lang.startsWith('en-gb') || lang.startsWith('en-us')) score += 30;
    else if (lang.startsWith('en')) score += 20;
  } else if (target === 'en') {
    if (lang === 'en-in') score += 110;
    else if (lang.startsWith('en-us') || lang.startsWith('en-gb')) score += 85;
    else if (lang.startsWith('en')) score += 70;
  } else {
    if (lang === targetPrefix) score += 130;
    else if (lang.startsWith(baseLang)) score += 100;
    else if (lang === 'hi-in') score += 25;
    else if (lang === 'en-in') score += 20;
  }

  // Prefer natural / neural / Google voices over legacy robotic voices
  if (name.includes('natural')) score += 50;
  if (name.includes('online')) score += 25;
  if (name.includes('google')) score += 40;
  if (
    name.includes('swara') ||
    name.includes('madhur') ||
    name.includes('neerja') ||
    name.includes('prabhat')
  ) {
    score += 35;
  }
  if (
    name.includes('heera') ||
    name.includes('ravi') ||
    name.includes('hemant') ||
    name.includes('kalpana')
  ) {
    score += 20;
  }
  return score;
}

export function useSpeechSynthesis() {
  const isSupported =
    typeof window !== 'undefined' &&
    'speechSynthesis' in window &&
    typeof SpeechSynthesisUtterance !== 'undefined';

  const [voices, setVoices] = useState<SpeechSynthesisVoice[]>([]);
  const [selectedVoiceURI, setSelectedVoiceURI] = useState<string>('');
  const [isMuted, setIsMuted] = useState<boolean>(getInitialMuted);

  useEffect(() => {
    if (!isSupported) return;
    const loadVoices = () => {
      const list = safeGetVoices();
      if (list.length > 0) setVoices(list);
    };
    loadVoices();
    window.speechSynthesis.addEventListener?.('voiceschanged', loadVoices);
    return () => {
      window.speechSynthesis.removeEventListener?.('voiceschanged', loadVoices);
    };
  }, [isSupported]);

  const indianVoices = useMemo(() => {
    const filtered = voices.filter((v) => {
      const l = (v.lang || '').toLowerCase();
      return (
        l.endsWith('-in') ||
        l.startsWith('hi') ||
        l.startsWith('bn') ||
        l.startsWith('ta') ||
        l.startsWith('te') ||
        l.startsWith('mr') ||
        l.startsWith('gu') ||
        l.startsWith('pa') ||
        l.startsWith('kn') ||
        l.startsWith('ml') ||
        l === 'en-gb' ||
        l === 'en-us'
      );
    });
    return filtered.sort((a, b) => scoreVoice(b, 'hi') - scoreVoice(a, 'hi'));
  }, [voices]);

  const toggleMute = useCallback(() => {
    setIsMuted((prev) => {
      const next = !prev;
      try {
        localStorage.setItem(MUTE_STORAGE_KEY, String(next));
      } catch {
        // Ignore storage errors
      }
      if (next && isSupported) {
        try {
          window.speechSynthesis.cancel();
        } catch {
          // Ignore synthesis errors
        }
      }
      return next;
    });
  }, [isSupported]);

  const speak = useCallback(
    (text: string, replyLang?: ReplyLang, options?: { force?: boolean }) => {
      if (!isSupported || !text.trim()) return;
      if (isMuted && !options?.force) return;

      try {
        window.speechSynthesis.cancel();

        const resolvedTarget: AppLanguage = replyLang
          ? normalizeLanguageCode(replyLang)
          : HAS_DEVANAGARI.test(text)
            ? 'hi'
            : 'hing';

        const utterance = new SpeechSynthesisUtterance(text);
        utterance.lang = getLanguageConfig(resolvedTarget).ttsLang;
        utterance.rate = 0.96;
        utterance.pitch = 1;

        const available = voices.length > 0 ? voices : safeGetVoices();
        if (available.length > 0) {
          let chosen: SpeechSynthesisVoice | undefined;
          if (selectedVoiceURI) {
            chosen = available.find((v) => v.voiceURI === selectedVoiceURI);
          }
          if (!chosen) {
            chosen = [...available].sort(
              (a, b) => scoreVoice(b, resolvedTarget) - scoreVoice(a, resolvedTarget),
            )[0];
          }
          if (chosen && scoreVoice(chosen, resolvedTarget) > 0) {
            utterance.voice = chosen;
            utterance.lang = chosen.lang;
          }
        }

        window.speechSynthesis.speak(utterance);
      } catch {
        // Safely ignore if browser speech synthesis fails or no matching voice exists
      }
    },
    [isSupported, isMuted, voices, selectedVoiceURI],
  );

  const stop = useCallback(() => {
    if (!isSupported) return;
    try {
      window.speechSynthesis.cancel();
    } catch {
      // Ignore errors
    }
  }, [isSupported]);

  return {
    speak,
    stop,
    isSupported,
    isMuted,
    toggleMute,
    indianVoices,
    selectedVoiceURI,
    setSelectedVoiceURI,
  };
}
