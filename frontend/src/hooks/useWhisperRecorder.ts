import { useState, useCallback, useRef, useEffect } from 'react';
import { api } from '../services/api';
import type { VoiceTranscribeResponse } from '../types';

export interface WhisperErrorInfo {
  key:
    | 'notSupported'
    | 'permissionDenied'
    | 'noSpeech'
    | 'audioCapture'
    | 'startFailed'
    | 'whisperEmpty'
    | 'whisperUnsupportedFormat'
    | 'whisperError';
  detail?: string;
}

const MIME_CANDIDATES: { mime: string; ext: string }[] = [
  { mime: 'audio/webm;codecs=opus', ext: 'webm' },
  { mime: 'audio/webm', ext: 'webm' },
  { mime: 'audio/ogg;codecs=opus', ext: 'ogg' },
  { mime: 'audio/mp4', ext: 'm4a' },
];

const SILENCE_AUTO_STOP_MS = 1250;
const NO_SPEECH_TIMEOUT_MS = 8000;
const MAX_RECORDING_MS = 25000;

function pickRecorderMime(): { mimeType?: string; ext: string } {
  if (typeof MediaRecorder === 'undefined' || typeof MediaRecorder.isTypeSupported !== 'function') {
    return { ext: 'webm' };
  }
  for (const item of MIME_CANDIDATES) {
    if (MediaRecorder.isTypeSupported(item.mime)) {
      return { mimeType: item.mime, ext: item.ext };
    }
  }
  return { ext: 'webm' };
}

function getAudioContextCtor(): typeof AudioContext | null {
  if (typeof window === 'undefined') return null;
  const win = window as unknown as Record<string, unknown>;
  return (win.AudioContext || win.webkitAudioContext || null) as typeof AudioContext | null;
}

export function useWhisperRecorder() {
  const [isRecording, setIsRecording] = useState(false);
  const [isTranscribing, setIsTranscribing] = useState(false);
  const [recordingSeconds, setRecordingSeconds] = useState(0);
  const [transcriptionResult, setTranscriptionResult] = useState<VoiceTranscribeResponse | null>(null);
  const [error, setError] = useState<WhisperErrorInfo | null>(null);

  const recorderRef = useRef<MediaRecorder | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const audioCtxRef = useRef<AudioContext | null>(null);
  const vadTimerRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const maxTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const languageHintRef = useRef<string | undefined>(undefined);
  const activeExtRef = useRef<string>('webm');
  const cancelledRef = useRef(false);

  const isSupported =
    typeof window !== 'undefined' &&
    typeof navigator !== 'undefined' &&
    Boolean(navigator.mediaDevices?.getUserMedia) &&
    typeof MediaRecorder !== 'undefined';

  const cleanupMedia = useCallback(() => {
    if (vadTimerRef.current) {
      clearInterval(vadTimerRef.current);
      vadTimerRef.current = null;
    }
    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
    if (maxTimerRef.current) {
      clearTimeout(maxTimerRef.current);
      maxTimerRef.current = null;
    }
    if (audioCtxRef.current) {
      const ctx = audioCtxRef.current;
      audioCtxRef.current = null;
      ctx.close().catch(() => {});
    }
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => {
        try {
          track.stop();
        } catch {
          // Ignore track stop errors
        }
      });
      streamRef.current = null;
    }
    recorderRef.current = null;
  }, []);

  useEffect(() => {
    return () => {
      cancelledRef.current = true;
      if (recorderRef.current && recorderRef.current.state !== 'inactive') {
        try {
          recorderRef.current.stop();
        } catch {
          // Ignore cleanup errors
        }
      }
      cleanupMedia();
    };
  }, [cleanupMedia]);

  const startRecording = useCallback(
    async (languageHint?: string) => {
      setError(null);
      setTranscriptionResult(null);
      setRecordingSeconds(0);
      cancelledRef.current = false;
      languageHintRef.current = languageHint;
      chunksRef.current = [];

      if (!isSupported) {
        setError({ key: 'notSupported' });
        return;
      }

      try {
        const stream = await navigator.mediaDevices.getUserMedia({
          audio: {
            channelCount: 1,
            sampleRate: 16000,
            echoCancellation: true,
            noiseSuppression: true,
            autoGainControl: true,
          },
        });
        streamRef.current = stream;

        const { mimeType, ext } = pickRecorderMime();
        activeExtRef.current = ext;

        const recorder = mimeType ? new MediaRecorder(stream, { mimeType }) : new MediaRecorder(stream);
        recorderRef.current = recorder;

        let speechDetected = false;
        let stoppedByNoSpeech = false;

        recorder.ondataavailable = (ev: BlobEvent) => {
          if (ev.data && ev.data.size > 0) {
            chunksRef.current.push(ev.data);
          }
        };

        recorder.onerror = () => {
          setIsRecording(false);
          cleanupMedia();
          setError({ key: 'startFailed' });
        };

        recorder.onstop = async () => {
          const blobType = recorder.mimeType || mimeType || 'audio/webm';
          const collected = chunksRef.current;
          chunksRef.current = [];
          setIsRecording(false);
          cleanupMedia();

          if (cancelledRef.current) return;

          if (stoppedByNoSpeech && !speechDetected) {
            setError({ key: 'noSpeech' });
            return;
          }

          const audioBlob = new Blob(collected, { type: blobType });
          if (audioBlob.size < 128) {
            setError({ key: 'noSpeech' });
            return;
          }

          setIsTranscribing(true);
          try {
            const res = await api.transcribeAudio(
              audioBlob,
              `voice-command.${activeExtRef.current}`,
              languageHintRef.current,
            );
            if (cancelledRef.current) return;

            if (res.status === 'empty' || !res.transcript.trim()) {
              setError({ key: 'whisperEmpty', detail: res.error ?? undefined });
              return;
            }
            setTranscriptionResult(res);
          } catch (err) {
            if (cancelledRef.current) return;
            const detail = err instanceof Error ? err.message : '';
            if (/unsupported|format|media type/i.test(detail)) {
              setError({ key: 'whisperUnsupportedFormat', detail });
            } else {
              setError({ key: 'whisperError', detail });
            }
          } finally {
            if (!cancelledRef.current) {
              setIsTranscribing(false);
            }
          }
        };

        recorder.start(250);
        setIsRecording(true);
        timerRef.current = setInterval(() => {
          setRecordingSeconds((s) => s + 1);
        }, 1000);

        // Automatic silence detection via Web Audio AnalyserNode:
        // auto-stops ~1.5s after the user finishes speaking, just like hands-free voice assistants.
        const AudioCtx = getAudioContextCtor();
        if (AudioCtx) {
          try {
            const audioCtx = new AudioCtx();
            audioCtxRef.current = audioCtx;
            if (audioCtx.state === 'suspended') {
              void audioCtx.resume().catch(() => {});
            }
            const source = audioCtx.createMediaStreamSource(stream);
            const analyser = audioCtx.createAnalyser();
            analyser.fftSize = 1024;
            source.connect(analyser);

            const sampleBuf = new Float32Array(analyser.fftSize);
            const byteBuf = new Uint8Array(analyser.fftSize);
            const startedAt = Date.now();
            let lastSpeechAt = startedAt;
            let minBaseline = 0.01;

            vadTimerRef.current = setInterval(() => {
              if (!recorderRef.current || recorderRef.current.state !== 'recording') {
                return;
              }
              let sumSq = 0;
              if (typeof analyser.getFloatTimeDomainData === 'function') {
                analyser.getFloatTimeDomainData(sampleBuf);
                for (let i = 0; i < sampleBuf.length; i++) {
                  const v = sampleBuf[i];
                  sumSq += v * v;
                }
              } else {
                analyser.getByteTimeDomainData(byteBuf);
                for (let i = 0; i < byteBuf.length; i++) {
                  const v = (byteBuf[i] - 128) / 128;
                  sumSq += v * v;
                }
              }
              const rms = Math.sqrt(sumSq / analyser.fftSize);

              // Track ambient noise floor without letting loud speech skew it upwards
              if (rms > 0.0005 && rms < minBaseline) {
                minBaseline = rms;
              }
              const threshold = Math.max(0.016, Math.min(0.045, minBaseline * 2.6 + 0.008));
              const now = Date.now();

              if (rms >= threshold) {
                speechDetected = true;
                lastSpeechAt = now;
              } else if (speechDetected && now - lastSpeechAt >= SILENCE_AUTO_STOP_MS) {
                if (vadTimerRef.current) {
                  clearInterval(vadTimerRef.current);
                  vadTimerRef.current = null;
                }
                recorderRef.current.stop();
              } else if (!speechDetected && now - startedAt >= NO_SPEECH_TIMEOUT_MS) {
                stoppedByNoSpeech = true;
                if (vadTimerRef.current) {
                  clearInterval(vadTimerRef.current);
                  vadTimerRef.current = null;
                }
                recorderRef.current.stop();
              }
            }, 100);
          } catch {
            // If Web Audio VAD isn't available, fall back smoothly to manual stop / max timer
          }
        }

        // Guardrail: auto-stop after 25s so recordings stay responsive on CPU
        maxTimerRef.current = setTimeout(() => {
          if (recorderRef.current && recorderRef.current.state === 'recording') {
            recorderRef.current.stop();
          }
        }, MAX_RECORDING_MS);
      } catch (err) {
        cleanupMedia();
        setIsRecording(false);
        const name = err instanceof Error ? err.name : '';
        if (name === 'NotAllowedError' || name === 'PermissionDeniedError') {
          setError({ key: 'permissionDenied' });
        } else if (name === 'NotFoundError' || name === 'DevicesNotFoundError') {
          setError({ key: 'audioCapture' });
        } else {
          setError({ key: 'startFailed' });
        }
      }
    },
    [isSupported, cleanupMedia],
  );

  const stopRecording = useCallback(() => {
    if (recorderRef.current && recorderRef.current.state === 'recording') {
      recorderRef.current.stop();
    } else {
      setIsRecording(false);
      cleanupMedia();
    }
  }, [cleanupMedia]);

  const resetRecorder = useCallback(() => {
    cancelledRef.current = true;
    if (recorderRef.current && recorderRef.current.state !== 'inactive') {
      try {
        recorderRef.current.stop();
      } catch {
        // Ignore stop errors
      }
    }
    cleanupMedia();
    setIsRecording(false);
    setIsTranscribing(false);
    setRecordingSeconds(0);
    setTranscriptionResult(null);
    setError(null);
  }, [cleanupMedia]);

  return {
    isRecording,
    isTranscribing,
    recordingSeconds,
    transcriptionResult,
    recorderError: error,
    isSupported,
    startRecording,
    stopRecording,
    resetRecorder,
  };
}
