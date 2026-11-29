import { useState, useCallback, useRef, useEffect } from 'react';
import type { SpeechRecognitionLang } from '../i18n/languages';

export type SpeechLang = SpeechRecognitionLang;

export interface SpeechResultPayload {
  transcript: string;
  alternatives: string[];
}

export interface MicErrorInfo {
  key:
    | 'notSupported'
    | 'initFailed'
    | 'permissionDenied'
    | 'noSpeech'
    | 'audioCapture'
    | 'startFailed'
    | 'generic';
  code?: string;
}

interface SpeechRecognitionHook {
  result: SpeechResultPayload | null;
  interimTranscript: string;
  isListening: boolean;
  isSupported: boolean;
  micError: MicErrorInfo | null;
  startListening: (lang?: SpeechLang) => void;
  stopListening: () => void;
  resetTranscript: () => void;
}

interface SpeechRecognitionEvent {
  resultIndex: number;
  results: SpeechRecognitionResultList;
}

interface SpeechRecognitionErrorEvent {
  error: string;
  message?: string;
}

export function useSpeechRecognition(defaultLang: SpeechLang = 'hi-IN'): SpeechRecognitionHook {
  const [result, setResult] = useState<SpeechResultPayload | null>(null);
  const [interimTranscript, setInterimTranscript] = useState('');
  const [isListening, setIsListening] = useState(false);
  const [micError, setMicError] = useState<MicErrorInfo | null>(null);

  const recognitionRef = useRef<ReturnType<typeof createRecognition> | null>(null);
  const silenceTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const finalSegmentsRef = useRef<string[]>([]);
  const altAccumulatorRef = useRef<Set<string>>(new Set());
  const latestInterimRef = useRef('');
  const committedRef = useRef(false);

  const isSupported =
    typeof window !== 'undefined' &&
    ('SpeechRecognition' in window || 'webkitSpeechRecognition' in window);

  const clearSilenceTimer = () => {
    if (silenceTimerRef.current) {
      clearTimeout(silenceTimerRef.current);
      silenceTimerRef.current = null;
    }
  };

  function createRecognition(lang: SpeechLang) {
    const SpeechRecognition =
      (window as unknown as Record<string, unknown>).SpeechRecognition ||
      (window as unknown as Record<string, unknown>).webkitSpeechRecognition;
    if (!SpeechRecognition) return null;
    const recognition = new (SpeechRecognition as new () => {
      lang: string;
      interimResults: boolean;
      continuous: boolean;
      maxAlternatives: number;
      onresult: ((e: SpeechRecognitionEvent) => void) | null;
      onerror: ((e: SpeechRecognitionErrorEvent) => void) | null;
      onend: (() => void) | null;
      start: () => void;
      stop: () => void;
    })();
    recognition.lang = lang;
    recognition.interimResults = true;
    recognition.continuous = true;
    recognition.maxAlternatives = 5;
    return recognition;
  }

  const commitIfReady = useCallback(() => {
    if (committedRef.current) return;
    const combinedFinal = finalSegmentsRef.current.join(' ').trim();
    const text = combinedFinal || latestInterimRef.current.trim();
    if (!text) return;

    committedRef.current = true;
    clearSilenceTimer();
    const alts = Array.from(altAccumulatorRef.current).filter((a) => a && a !== text);
    setInterimTranscript('');
    setResult({ transcript: text, alternatives: alts.slice(0, 5) });
  }, []);

  const startListening = useCallback(
    (langOverride?: SpeechLang) => {
      setMicError(null);
      setResult(null);
      setInterimTranscript('');
      clearSilenceTimer();
      finalSegmentsRef.current = [];
      altAccumulatorRef.current = new Set();
      latestInterimRef.current = '';
      committedRef.current = false;

      if (!isSupported) {
        setMicError({ key: 'notSupported' });
        return;
      }
      const recognition = createRecognition(langOverride ?? defaultLang);
      if (!recognition) {
        setMicError({ key: 'initFailed' });
        return;
      }

      recognitionRef.current = recognition;

      recognition.onresult = (event: SpeechRecognitionEvent) => {
        const finals: string[] = [];
        let interimText = '';

        for (let i = 0; i < event.results.length; i++) {
          const res = event.results[i];
          if (res.isFinal) {
            finals.push(res[0].transcript.trim());
            for (let j = 0; j < res.length; j++) {
              const alt = res[j].transcript.trim();
              if (alt) altAccumulatorRef.current.add(alt);
            }
          } else {
            interimText += ' ' + res[0].transcript;
          }
        }

        finalSegmentsRef.current = finals.filter(Boolean);
        latestInterimRef.current = interimText.trim();

        const livePreview = [finalSegmentsRef.current.join(' '), latestInterimRef.current]
          .filter(Boolean)
          .join(' ')
          .trim();
        setInterimTranscript(livePreview);

        // Auto-stop after 1.6s of silence once speech has been captured
        clearSilenceTimer();
        if (livePreview) {
          silenceTimerRef.current = setTimeout(() => {
            recognitionRef.current?.stop();
          }, 1600);
        }
      };

      recognition.onerror = (event: SpeechRecognitionErrorEvent) => {
        clearSilenceTimer();
        setIsListening(false);
        setInterimTranscript('');
        if (event.error === 'not-allowed' || event.error === 'service-not-allowed') {
          setMicError({ key: 'permissionDenied' });
        } else if (event.error === 'no-speech') {
          if (!finalSegmentsRef.current.length && !latestInterimRef.current) {
            setMicError({ key: 'noSpeech' });
          }
        } else if (event.error === 'audio-capture') {
          setMicError({ key: 'audioCapture' });
        } else if (event.error !== 'aborted') {
          setMicError({ key: 'generic', code: event.error });
        }
      };

      recognition.onend = () => {
        clearSilenceTimer();
        setIsListening(false);
        commitIfReady();
      };

      try {
        setIsListening(true);
        recognition.start();
      } catch {
        setIsListening(false);
        setMicError({ key: 'startFailed' });
      }
    },
    [isSupported, defaultLang, commitIfReady],
  );

  const stopListening = useCallback(() => {
    clearSilenceTimer();
    recognitionRef.current?.stop();
    setIsListening(false);
  }, []);

  const resetTranscript = useCallback(() => {
    clearSilenceTimer();
    setResult(null);
    setInterimTranscript('');
    finalSegmentsRef.current = [];
    altAccumulatorRef.current = new Set();
    latestInterimRef.current = '';
    committedRef.current = false;
    setMicError(null);
  }, []);

  useEffect(() => {
    return () => {
      clearSilenceTimer();
      recognitionRef.current?.stop();
    };
  }, []);

  return {
    result,
    interimTranscript,
    isListening,
    isSupported,
    micError,
    startListening,
    stopListening,
    resetTranscript,
  };
}
