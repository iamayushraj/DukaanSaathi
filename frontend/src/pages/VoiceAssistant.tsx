import { useState, useEffect, useRef } from 'react';
import { useTranslation } from 'react-i18next';
import {
  Send,
  AlertTriangle,
  CheckCircle2,
  Package,
  PackagePlus,
  PlusCircle,
  BarChart3,
  ShoppingCart,
  Volume2,
  VolumeX,
  RotateCcw,
  Info,
  Loader2,
  Pencil,
  Mic,
  Languages,
} from 'lucide-react';
import { api } from '../services/api';
import { useSpeechRecognition } from '../hooks/useSpeechRecognition';
import { useSpeechSynthesis } from '../hooks/useSpeechSynthesis';
import { useWhisperRecorder } from '../hooks/useWhisperRecorder';
import type {
  VoiceParseResponse,
  Sale,
  StockInConfirmRequest,
  CreateProductConfirmRequest,
  WhisperStatusResponse,
} from '../types';
import { formatCurrency, formatQuantity, toNumber } from '../utils';
import {
  ACTIVE_LANGUAGES,
  getLanguageConfig,
  isAppLanguage,
  isVoiceResponseLanguage,
  normalizeLanguageCode,
  type AppLanguage,
  type VoiceResponseLanguage,
} from '../i18n/languages';
import {
  changeVoiceResponseLanguage,
  getStoredVoiceLanguage,
  VOICE_LANG_EVENT,
} from '../i18n';
import { getLocalizedProductName, getLocalizedUnit } from '../utils/productDisplay';
import MicButton from '../components/MicButton';
import ConfirmationCard, { type EditedSaleDetails } from '../components/ConfirmationCard';
import InventoryConfirmationCard from '../components/InventoryConfirmationCard';

type AssistantState =
  | 'idle'
  | 'listening'
  | 'transcribing'
  | 'processing'
  | 'confirmation'
  | 'success'
  | 'error';

type InventorySuccessInfo =
  | {
      type: 'stock_in';
      productName: string;
      oldQty: number | null;
      newQty: number;
      unit: string;
      summaryItems?: { productName: string; oldQty: number | null; newQty: number; unit: string }[];
    }
  | {
      type: 'create_product';
      productName: string;
      qty: number;
      unit: string;
    };

export default function VoiceAssistant() {
  const { t, i18n } = useTranslation();
  const currentLang = normalizeLanguageCode(i18n.language);
  const langConfig = getLanguageConfig(currentLang);

  const [whisperStatus, setWhisperStatus] = useState<WhisperStatusResponse | null>(null);
  const [voiceInputChoice, setVoiceInputChoice] = useState<'auto' | AppLanguage>(() => {
    try {
      const saved = localStorage.getItem('dukaansaathi_voice_input_choice');
      if (saved === 'auto') return 'auto';
      if (isAppLanguage(saved)) return saved;
    } catch {
      // Ignore storage errors
    }
    return 'auto';
  });

  const resolvedSpeechLang =
    voiceInputChoice === 'auto'
      ? langConfig.speechLang
      : getLanguageConfig(voiceInputChoice).speechLang;

  const [voiceReplyLang, setVoiceReplyLang] = useState<VoiceResponseLanguage>(() =>
    getStoredVoiceLanguage(),
  );

  useEffect(() => {
    let active = true;
    api
      .getWhisperStatus()
      .then((st) => {
        if (active) setWhisperStatus(st);
      })
      .catch(() => {
        if (active) setWhisperStatus(null);
      });

    api
      .getSettings()
      .then((s) => {
        if (!active) return;
        if (isVoiceResponseLanguage(s.voice_response_language)) {
          setVoiceReplyLang(s.voice_response_language);
          changeVoiceResponseLanguage(s.voice_response_language, { syncBackend: false });
        }
      })
      .catch(() => {});

    const handleVoiceLangChange = (ev: Event) => {
      const detail = (ev as CustomEvent<VoiceResponseLanguage>).detail;
      if (isVoiceResponseLanguage(detail)) {
        setVoiceReplyLang(detail);
      }
    };
    window.addEventListener(VOICE_LANG_EVENT, handleVoiceLangChange);
    return () => {
      active = false;
      window.removeEventListener(VOICE_LANG_EVENT, handleVoiceLangChange);
    };
  }, []);

  const handleVoiceInputChoiceChange = (choice: 'auto' | AppLanguage) => {
    if (isListening || whisperRecording || whisperTranscribing) return;
    setVoiceInputChoice(choice);
    try {
      localStorage.setItem('dukaansaathi_voice_input_choice', choice);
    } catch {
      // Ignore storage errors
    }
  };

  const handleVoiceReplyChange = async (lang: VoiceResponseLanguage) => {
    setVoiceReplyLang(lang);
    await changeVoiceResponseLanguage(lang, { syncBackend: true });
  };

  const {
    isRecording: whisperRecording,
    isTranscribing: whisperTranscribing,
    recordingSeconds,
    transcriptionResult,
    recorderError,
    isSupported: whisperMicSupported,
    startRecording: startWhisperRecording,
    stopRecording: stopWhisperRecording,
    resetRecorder,
  } = useWhisperRecorder();

  const {
    result: speechResult,
    interimTranscript,
    isListening,
    isSupported: browserSpeechSupported,
    micError,
    startListening,
    stopListening,
    resetTranscript,
  } = useSpeechRecognition(resolvedSpeechLang);

  const canUseWhisper = Boolean(whisperStatus?.available && whisperMicSupported);
  const [sttMode, setSttMode] = useState<'whisper' | 'browser'>(() => {
    try {
      const saved = localStorage.getItem('dukaansaathi_stt_mode');
      return saved === 'browser' ? 'browser' : 'whisper';
    } catch {
      return 'whisper';
    }
  });

  const handleSttModeChange = (mode: 'whisper' | 'browser') => {
    if (isListening || whisperRecording || whisperTranscribing) return;
    setSttMode(mode);
    try {
      localStorage.setItem('dukaansaathi_stt_mode', mode);
    } catch {
      // Ignore storage errors
    }
  };

  const useWhisper = canUseWhisper && (sttMode === 'whisper' || !browserSpeechSupported);
  const micSupported = useWhisper || browserSpeechSupported;
  const isAnyListening = useWhisper ? whisperRecording : isListening;

  const {
    speak,
    stop: stopSpeech,
    isSupported: ttsSupported,
    isMuted,
    toggleMute,
    indianVoices,
    selectedVoiceURI,
    setSelectedVoiceURI,
  } = useSpeechSynthesis();

  const [state, setState] = useState<AssistantState>('idle');
  const [inputText, setInputText] = useState('');
  const [pendingTranscript, setPendingTranscript] = useState<string | null>(null);
  const [pendingAlternatives, setPendingAlternatives] = useState<string[]>([]);
  const [activeTranscript, setActiveTranscript] = useState('');
  const [inputSource, setInputSource] = useState<'mic' | 'text' | 'sample'>('text');
  const [parsed, setParsed] = useState<VoiceParseResponse | null>(null);
  const [confirmedSale, setConfirmedSale] = useState<Sale | null>(null);
  const [inventorySuccess, setInventorySuccess] = useState<InventorySuccessInfo | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [confirming, setConfirming] = useState(false);
  const [idempotencyKey, setIdempotencyKey] = useState<string>('');
  const [lastSuccessSpeech, setLastSuccessSpeech] = useState<string>('');

  const fallbackReplyLang = voiceReplyLang === 'auto' ? currentLang : voiceReplyLang;

  // Browser Web Speech API result -> pass straight into parser preview (with inline edit & confirmation card)
  useEffect(() => {
    if (speechResult?.transcript) {
      const txt = speechResult.transcript.trim();
      setInputText(txt);
      void handleParse(txt, 'mic', speechResult.alternatives ?? []);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [speechResult]);

  // Self-hosted Whisper transcription result -> pass cleanly into existing parser preview workflow (never auto-saves)
  useEffect(() => {
    if (transcriptionResult?.status === 'ok' && transcriptionResult.transcript.trim()) {
      const txt = transcriptionResult.transcript.trim();
      setInputText(txt);
      void handleParse(txt, 'mic', undefined, transcriptionResult.detected_language ?? undefined);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [transcriptionResult]);

  useEffect(() => {
    if (whisperTranscribing) {
      setState('transcribing');
    } else if (isAnyListening) {
      setState('listening');
    } else if (state === 'listening' || state === 'transcribing') {
      setState('idle');
    }
  }, [isAnyListening, whisperTranscribing, state]);

  useEffect(() => {
    if (recorderError) {
      const msg =
        recorderError.key === 'whisperError'
          ? t('voice.micErrors.whisperError', { detail: recorderError.detail ?? 'unknown' })
          : t(`voice.micErrors.${recorderError.key}`);
      setErrorMsg(msg);
      setState('error');
    }
  }, [recorderError, t]);

  useEffect(() => {
    if (micError) {
      const msg =
        micError.key === 'generic'
          ? t('voice.micErrors.generic', { code: micError.code ?? 'unknown' })
          : t(`voice.micErrors.${micError.key}`);
      setErrorMsg(msg);
      setState('error');
    }
  }, [micError, t]);

  const handleParse = async (
    text: string,
    source: 'mic' | 'text' | 'sample',
    alternatives?: string[],
    preferredOverride?: string,
  ) => {
    const trimmed = text.trim();
    if (!trimmed) return;

    setPendingTranscript(null);
    setPendingAlternatives([]);
    setInputSource(source);
    setActiveTranscript(trimmed);
    setParsed(null);
    setConfirmedSale(null);
    setInventorySuccess(null);
    setErrorMsg(null);
    setLastSuccessSpeech('');
    setState('processing');

    try {
      const res = await api.parseVoice(
        trimmed,
        alternatives,
        voiceReplyLang,
        preferredOverride ?? currentLang,
      );
      setParsed(res);
      setIdempotencyKey(`${Date.now()}-${Math.random().toString(36).slice(2, 10)}`);

      const spoken = res.tts_message || res.message;
      const replyLang = res.reply_language ?? fallbackReplyLang;
      if (
        (res.intent === 'sale' ||
          res.intent === 'ADD_STOCK' ||
          res.intent === 'CREATE_PRODUCT') &&
        res.needs_confirmation
      ) {
        setState('confirmation');
        if (spoken) speak(spoken, replyLang);
      } else {
        setState('idle');
        if (spoken) speak(spoken, replyLang);
      }
    } catch (err) {
      const msg = err instanceof Error ? err.message : t('voice.backendError');
      setErrorMsg(msg);
      setState('error');
    }
  };

  const handleMicClick = () => {
    if (whisperTranscribing || state === 'processing') return;
    if (useWhisper) {
      if (whisperRecording) {
        stopWhisperRecording();
        return;
      }
      stopSpeech();
      setErrorMsg(null);
      setParsed(null);
      setConfirmedSale(null);
      setInventorySuccess(null);
      setPendingTranscript(null);
      setPendingAlternatives([]);
      resetRecorder();
      void startWhisperRecording(voiceInputChoice);
      return;
    }

    if (isListening) {
      stopListening();
      return;
    }
    stopSpeech();
    setErrorMsg(null);
    setParsed(null);
    setConfirmedSale(null);
    setInventorySuccess(null);
    setPendingTranscript(null);
    setPendingAlternatives([]);
    resetTranscript();
    startListening(resolvedSpeechLang);
  };

  const handleConfirmSale = async (edited?: EditedSaleDetails) => {
    if (!parsed || confirming) return;
    setConfirming(true);
    setErrorMsg(null);

    try {
      const itemsToConfirm = edited
        ? edited.items
            .filter((i) => i.product_id !== null)
            .map((i) => ({
              product_id: i.product_id as number,
              quantity: i.quantity,
              unit_price: i.unit_price,
            }))
        : parsed.items
            .filter((i) => i.product_id !== null)
            .map((i) => ({
              product_id: i.product_id as number,
              quantity: toNumber(i.quantity),
              unit_price: toNumber(i.unit_price),
            }));

      const totalAmount = edited
        ? edited.total_amount
        : parsed.total_amount !== null && parsed.total_amount !== undefined
          ? toNumber(parsed.total_amount)
          : itemsToConfirm.reduce((s, i) => s + i.quantity * i.unit_price, 0);

      const sale = await api.confirmSale({
        customer_name: edited ? edited.customer_name : parsed.customer_name,
        items: itemsToConfirm,
        total_amount: totalAmount,
        payment_method: edited ? edited.payment_method : parsed.payment_method || 'cash',
        idempotency_key: idempotencyKey || undefined,
      });

      setConfirmedSale(sale);
      setState('success');

      const totalStr = toNumber(sale.total_amount);
      const replyLang = normalizeLanguageCode(parsed.reply_language ?? fallbackReplyLang);
      const customerPart = sale.customer_name
        ? t('voice.successSpeechCustomer', { name: sale.customer_name, lng: replyLang })
        : '';
      const successSpeech = t('voice.successSpeech', {
        customerPart,
        amount: totalStr,
        lng: replyLang,
      });
      setLastSuccessSpeech(successSpeech);
      speak(successSpeech, replyLang);
    } catch (err) {
      const msg = err instanceof Error ? err.message : t('voice.saveSaleError');
      setErrorMsg(msg);
      setState('error');
    } finally {
      setConfirming(false);
    }
  };

  const handleConfirmStockIn = async (payload: StockInConfirmRequest) => {
    if (!parsed || confirming) return;
    setConfirming(true);
    setErrorMsg(null);

    try {
      const res = await api.confirmStockIn({
        ...payload,
        idempotency_key: idempotencyKey || undefined,
      });

      const updatedProd = res.product ?? (res.id ? res : null);
      const dup = parsed.new_product_preview?.duplicate_product;
      const oldQty =
        parsed.inventory_preview?.product_id === payload.product_id
          ? parsed.inventory_preview.current_stock
          : dup?.id === payload.product_id
            ? dup.quantity
            : null;

      const newQty =
        updatedProd?.quantity !== undefined
          ? toNumber(updatedProd.quantity)
          : oldQty !== null
            ? Math.round((oldQty + payload.quantity) * 100) / 100
            : payload.quantity;

      const productName =
        updatedProd?.name ??
        parsed.inventory_preview?.product_name ??
        dup?.name ??
        '';
      const unit =
        updatedProd?.unit ??
        payload.unit ??
        parsed.inventory_preview?.unit ??
        dup?.unit ??
        '';

      setInventorySuccess({
        type: 'stock_in',
        productName,
        oldQty,
        newQty,
        unit,
      });
      setState('success');

      const replyLang = normalizeLanguageCode(parsed.reply_language ?? fallbackReplyLang);
      const replyT = i18n.getFixedT(replyLang);
      const localizedProduct = getLocalizedProductName(productName, replyT);
      const localizedUnit = getLocalizedUnit(unit, replyT);
      const successSpeech = t('voice.stockInSuccessSpeech', {
        product: localizedProduct,
        newQty: formatQuantity(newQty),
        unit: localizedUnit,
        lng: replyLang,
      });
      setLastSuccessSpeech(successSpeech);
      speak(successSpeech, replyLang);
    } catch (err) {
      const msg = err instanceof Error ? err.message : t('voice.saveInventoryError');
      setErrorMsg(msg);
      setState('error');
    } finally {
      setConfirming(false);
    }
  };

  const handleConfirmStockInBatch = async (items: StockInConfirmRequest[]) => {
    if (!parsed || confirming || items.length === 0) return;
    setConfirming(true);
    setErrorMsg(null);

    try {
      const results = await api.confirmStockInBatch(items, idempotencyKey || undefined);
      const previewList = parsed.inventory_preview?.items ?? [];

      const summaryItems = results.map((res, idx) => {
        const reqItem = items[idx];
        const prevMatch = previewList.find((p) => p.product_id === reqItem?.product_id);
        const updatedProd = res.product;
        const oldQty = prevMatch?.current_stock ?? null;
        const newQty =
          updatedProd?.quantity !== undefined
            ? toNumber(updatedProd.quantity)
            : oldQty !== null
              ? Math.round((oldQty + (reqItem?.quantity ?? 0)) * 100) / 100
              : (reqItem?.quantity ?? 0);
        return {
          productName: updatedProd?.name ?? prevMatch?.product_name ?? '',
          oldQty,
          newQty,
          unit: updatedProd?.unit ?? reqItem?.unit ?? prevMatch?.unit ?? '',
        };
      });

      const first = summaryItems[0];
      setInventorySuccess({
        type: 'stock_in',
        productName: first?.productName ?? '',
        oldQty: first?.oldQty ?? null,
        newQty: first?.newQty ?? 0,
        unit: first?.unit ?? '',
        summaryItems,
      });
      setState('success');

      const replyLang = normalizeLanguageCode(parsed.reply_language ?? fallbackReplyLang);
      const replyT = i18n.getFixedT(replyLang);
      const spokenParts = summaryItems
        .map((it) =>
          t('voice.stockInSuccessSpeech', {
            product: getLocalizedProductName(it.productName, replyT),
            newQty: formatQuantity(it.newQty),
            unit: getLocalizedUnit(it.unit, replyT),
            lng: replyLang,
          }),
        )
        .join(' ');
      setLastSuccessSpeech(spokenParts);
      speak(spokenParts, replyLang);
    } catch (err) {
      const msg = err instanceof Error ? err.message : t('voice.saveInventoryError');
      setErrorMsg(msg);
      setState('error');
    } finally {
      setConfirming(false);
    }
  };

  const handleConfirmCreateProduct = async (payload: CreateProductConfirmRequest) => {
    if (!parsed || confirming) return;
    setConfirming(true);
    setErrorMsg(null);

    try {
      const created = await api.confirmNewProduct({
        ...payload,
        idempotency_key: idempotencyKey || undefined,
      });

      const qty = toNumber(created.quantity);
      setInventorySuccess({
        type: 'create_product',
        productName: created.name,
        qty,
        unit: created.unit,
      });
      setState('success');

      const replyLang = normalizeLanguageCode(parsed.reply_language ?? fallbackReplyLang);
      const replyT = i18n.getFixedT(replyLang);
      const localizedUnit = getLocalizedUnit(created.unit, replyT);
      const successSpeech = t('voice.createProductSuccessSpeech', {
        product: created.name,
        qty: formatQuantity(qty),
        unit: localizedUnit,
        lng: replyLang,
      });
      setLastSuccessSpeech(successSpeech);
      speak(successSpeech, replyLang);
    } catch (err) {
      const msg = err instanceof Error ? err.message : t('voice.saveInventoryError');
      setErrorMsg(msg);
      setState('error');
    } finally {
      setConfirming(false);
    }
  };

  const handleReset = () => {
    stopSpeech();
    setState('idle');
    setInputText('');
    setPendingTranscript(null);
    setPendingAlternatives([]);
    setActiveTranscript('');
    setParsed(null);
    setConfirmedSale(null);
    setInventorySuccess(null);
    setErrorMsg(null);
    setLastSuccessSpeech('');
    resetRecorder();
    resetTranscript();
  };

  const featuredSamples = [
    {
      cmd: t('voice.samples.sale'),
      icon: ShoppingCart,
      iconBg: 'bg-emerald-50 text-[#15803D]',
    },
    {
      cmd: t('voice.samples.addStock'),
      icon: PackagePlus,
      iconBg: 'bg-teal-50 text-teal-700',
    },
    {
      cmd: t('voice.samples.createProduct'),
      icon: PlusCircle,
      iconBg: 'bg-orange-50 text-[#EA580C]',
    },
    {
      cmd: t('voice.samples.stock'),
      icon: Package,
      iconBg: 'bg-amber-50 text-amber-600',
    },
    {
      cmd: t('voice.samples.summary'),
      icon: BarChart3,
      iconBg: 'bg-sky-50 text-sky-700',
    },
  ];

  const micState =
    state === 'listening'
      ? 'listening'
      : state === 'transcribing'
        ? 'transcribing'
        : state === 'processing'
          ? 'processing'
          : 'idle';

  return (
    <div className="max-w-4xl mx-auto space-y-5">
      {/* Main Hero Card with Soft Mint Radial Wave */}
      <div className="relative overflow-hidden bg-white rounded-2xl border border-stone-200/70 shadow-2xs p-6 md:p-8">
        <div
          className="pointer-events-none absolute inset-x-0 top-0 h-56 opacity-60"
          style={{
            background:
              'radial-gradient(ellipse at center top, rgba(34, 197, 94, 0.16) 0%, rgba(16, 185, 129, 0.06) 45%, transparent 75%)',
          }}
        />

        <div className="relative flex flex-col items-center text-center space-y-4">
          <div className="inline-flex flex-wrap items-center justify-center gap-2 px-3.5 py-1.5 rounded-full bg-white border border-stone-200/80 shadow-2xs">
            <img src="/logo-icon.png" alt={t('brand.name')} className="w-5 h-5 object-contain" />
            <span className="text-xs font-bold tracking-tight">
              <span className="text-[#0B3B2C]">{t('brand.part1')}</span>
              <span className="text-[#EA580C]">{t('brand.part2')}</span>
            </span>
            {canUseWhisper && browserSpeechSupported ? (
              <div className="inline-flex items-center gap-0.5 bg-[#F8F7F2] p-0.5 rounded-full border border-stone-200 text-[10px] font-semibold">
                <button
                  type="button"
                  onClick={() => handleSttModeChange('whisper')}
                  className={`px-2 py-0.5 rounded-full transition-colors ${
                    useWhisper
                      ? 'bg-[#0B3B2C] text-white'
                      : 'text-stone-600 hover:text-[#1A2421]'
                  }`}
                >
                  {t('voice.whisperReadyBadge', { model: whisperStatus?.model_size ?? 'small' })}
                </button>
                <button
                  type="button"
                  onClick={() => handleSttModeChange('browser')}
                  className={`px-2 py-0.5 rounded-full transition-colors ${
                    !useWhisper
                      ? 'bg-[#15803D] text-white'
                      : 'text-stone-600 hover:text-[#1A2421]'
                  }`}
                >
                  {t('voice.browserSttBadge')}
                </button>
              </div>
            ) : (
              <span
                className={`text-[10px] font-semibold px-2 py-0.5 rounded-full border ${
                  useWhisper
                    ? 'bg-emerald-50 border-emerald-200 text-[#15803D]'
                    : browserSpeechSupported
                      ? 'bg-amber-50 border-amber-200 text-amber-800'
                      : 'bg-stone-100 border-stone-200 text-stone-600'
                }`}
              >
                {useWhisper
                  ? t('voice.whisperReadyBadge', { model: whisperStatus?.model_size ?? 'small' })
                  : browserSpeechSupported
                    ? t('voice.browserSttBadge')
                    : t('voice.manualFallbackBadge')}
              </span>
            )}
          </div>

          <div className="py-2">
            <MicButton state={micState} onClick={handleMicClick} supported={micSupported} />
          </div>

          <div>
            <h2 className="text-lg font-bold text-[#1A2421]">
              {state === 'listening'
                ? useWhisper
                  ? t('voice.recordingPrompt', { seconds: recordingSeconds })
                  : t('voice.listeningPrompt')
                : state === 'transcribing'
                  ? t('voice.transcribingPrompt')
                  : state === 'processing'
                    ? t('voice.processingPrompt')
                    : micSupported
                      ? t('voice.tapAndSpeak')
                      : t('voice.fallbackPrompt')}
            </h2>
            <p className="text-xs text-stone-500 mt-1">
              {micSupported ? t('voice.exampleHint') : t('voice.unsupportedHint')}
            </p>
            {interimTranscript && (
              <p className="text-sm text-[#15803D] bg-emerald-50 border border-emerald-200 px-3.5 py-1 rounded-full mt-2 inline-block">
                “{interimTranscript}…”
              </p>
            )}
          </div>

          {/* Language & Voice Controls (independent of UI language) */}
          <div className="flex flex-wrap items-center justify-center gap-2">
            {/* Voice Input Selector: Auto-detect + all 13 Indian languages */}
            <div
              className="inline-flex items-center gap-1.5 bg-[#F8F7F2] px-3 py-1.5 rounded-full border border-stone-200 text-xs"
              role="group"
              aria-label={t('voice.voiceInputLabel')}
            >
              <Mic className="w-3.5 h-3.5 text-[#15803D] shrink-0" />
              <span className="text-[11px] font-medium text-stone-500 hidden sm:inline">
                {t('voice.voiceInputLabel')}:
              </span>
              <select
                value={voiceInputChoice}
                disabled={isAnyListening || whisperTranscribing}
                onChange={(e) => {
                  const val = e.target.value;
                  if (val === 'auto' || isAppLanguage(val)) {
                    handleVoiceInputChoiceChange(val);
                  }
                }}
                aria-label={t('voice.voiceInputLabel')}
                className="bg-transparent outline-none text-xs font-semibold text-[#1A2421] cursor-pointer disabled:opacity-60"
              >
                <option value="auto">{t('voice.voiceInputAuto')}</option>
                {ACTIVE_LANGUAGES.map((lang) => (
                  <option key={lang.code} value={lang.code}>
                    {lang.nativeName}
                    {!useWhisper ? ` (${lang.speechLang})` : ''}
                  </option>
                ))}
              </select>
            </div>

            {/* Compact Voice Reply Selector (all 13 languages + Auto) */}
            <div className="inline-flex items-center gap-1.5 bg-[#F8F7F2] px-3 py-1.5 rounded-full border border-stone-200 text-xs text-stone-600">
              <Languages className="w-3.5 h-3.5 text-[#FF8A1E] shrink-0" />
              <span className="text-[11px] font-medium text-stone-500">
                {t('voice.voiceReplyLabel')}:
              </span>
              <select
                value={voiceReplyLang}
                onChange={(e) =>
                  handleVoiceReplyChange(e.target.value as VoiceResponseLanguage)
                }
                aria-label={t('voice.voiceReplyLabel')}
                className="bg-transparent outline-none text-xs font-semibold text-[#1A2421] cursor-pointer"
              >
                <option value="auto">{t('voice.voiceReplyOptions.auto')}</option>
                {ACTIVE_LANGUAGES.map((lang) => (
                  <option key={lang.code} value={lang.code}>
                    {lang.nativeName}
                  </option>
                ))}
              </select>
            </div>

            {ttsSupported && (
              <button
                type="button"
                onClick={toggleMute}
                title={isMuted ? t('voice.unmute') : t('voice.mute')}
                className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full border text-xs font-medium transition-colors ${
                  isMuted
                    ? 'bg-amber-50 border-amber-200 text-amber-800'
                    : 'bg-[#F8F7F2] border-stone-200 text-stone-700 hover:border-emerald-300'
                }`}
              >
                {isMuted ? (
                  <VolumeX className="w-3.5 h-3.5 text-amber-600" />
                ) : (
                  <Volume2 className="w-3.5 h-3.5 text-[#15803D]" />
                )}
                <span>{isMuted ? t('voice.mutedBadge') : t('voice.soundOnBadge')}</span>
              </button>
            )}

            {ttsSupported && indianVoices.length > 0 && (
              <div className="inline-flex items-center gap-1.5 bg-[#F8F7F2] px-3 py-1.5 rounded-full border border-stone-200 text-xs text-stone-600">
                <Volume2 className="w-3.5 h-3.5 text-[#15803D]" />
                <select
                  value={selectedVoiceURI}
                  onChange={(e) => setSelectedVoiceURI(e.target.value)}
                  aria-label={t('voice.voiceSelectAria')}
                  className="bg-transparent outline-none text-xs text-[#1A2421] max-w-[180px] truncate"
                >
                  <option value="">{t('voice.voiceAuto')}</option>
                  {indianVoices.map((v) => (
                    <option key={v.voiceURI} value={v.voiceURI}>
                      {v.name} ({v.lang})
                    </option>
                  ))}
                </select>
              </div>
            )}
          </div>

          {!useWhisper && resolvedSpeechLang === 'en-IN' && micSupported && (
            <p className="text-[11px] text-stone-500 max-w-md">{t('language.hinglishHint')}</p>
          )}

          {/* Recognised Transcript Review & Edit Box (before processing) */}
          {pendingTranscript !== null && (
            <div className="w-full text-left bg-emerald-50/75 border border-emerald-200 rounded-2xl p-4 space-y-3">
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <Pencil className="w-4 h-4 text-[#15803D]" />
                  <h3 className="text-sm font-bold text-[#0B3B2C]">{t('voice.reviewTitle')}</h3>
                </div>
                <span className="text-[11px] px-2 py-0.5 rounded-full bg-white text-[#15803D] border border-emerald-200 font-medium">
                  {t('voice.sourceMic')}
                </span>
              </div>
              <p className="text-xs text-stone-600">{t('voice.reviewHint')}</p>

              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  handleParse(pendingTranscript, 'mic', pendingAlternatives);
                }}
                className="flex flex-col sm:flex-row gap-2"
              >
                <input
                  type="text"
                  value={pendingTranscript}
                  onChange={(e) => {
                    setPendingTranscript(e.target.value);
                    setInputText(e.target.value);
                  }}
                  placeholder={t('voice.reviewPlaceholder')}
                  className="flex-1 bg-white border border-emerald-300 rounded-xl px-3.5 py-2 text-sm font-medium text-[#1A2421] outline-none focus:ring-2 focus:ring-[#15803D]"
                />
                <div className="flex items-center gap-2 shrink-0">
                  <button
                    type="submit"
                    disabled={!pendingTranscript.trim() || state === 'processing'}
                    className="inline-flex items-center gap-1.5 bg-[#15803D] hover:bg-[#166534] text-white px-4 py-2 rounded-xl text-sm font-semibold transition-colors disabled:opacity-50"
                  >
                    <Send className="w-3.5 h-3.5" />
                    {t('voice.processCommand')}
                  </button>
                  <button
                    type="button"
                    onClick={handleReset}
                    className="px-3 py-2 rounded-xl border border-stone-200 bg-white hover:bg-stone-50 text-xs font-medium text-stone-600"
                  >
                    {t('voice.reRecord')}
                  </button>
                </div>
              </form>

              {pendingAlternatives.length > 0 && (
                <div className="flex flex-wrap items-center gap-1.5 pt-1">
                  <span className="text-[11px] text-stone-500">{t('voice.alternativesLabel')}</span>
                  {pendingAlternatives.map((alt, idx) => (
                    <button
                      key={idx}
                      type="button"
                      onClick={() => {
                        setPendingTranscript(alt);
                        setInputText(alt);
                      }}
                      className="text-[11px] px-2.5 py-0.5 rounded-full bg-white border border-stone-200 hover:border-emerald-300 text-stone-700"
                    >
                      {alt}
                    </button>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* Try Saying (click to use) */}
          <div className="w-full pt-2 text-left">
            <p className="text-xs font-semibold text-stone-600 mb-2.5">{t('voice.trySaying')}</p>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2.5">
              {featuredSamples.map(({ cmd, icon: Icon, iconBg }) => (
                <button
                  key={cmd}
                  type="button"
                  onClick={() => {
                    setPendingTranscript(null);
                    setInputText(cmd);
                    handleParse(cmd, 'sample');
                  }}
                  disabled={state === 'processing'}
                  className="flex items-start gap-2.5 p-3 rounded-xl bg-[#F8F7F2] hover:bg-emerald-50/70 border border-stone-200/80 hover:border-emerald-200 text-left transition-colors"
                >
                  <span className={`p-1.5 rounded-lg shrink-0 ${iconBg}`}>
                    <Icon className="w-4 h-4" />
                  </span>
                  <span className="text-xs text-[#1A2421] font-medium leading-relaxed">
                    “{cmd}”
                  </span>
                </button>
              ))}
            </div>
          </div>

          {/* Or type your command */}
          <div className="w-full text-left pt-1">
            <p className="text-xs font-semibold text-stone-600 mb-2">{t('voice.orType')}</p>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                handleParse(inputText, 'text');
              }}
              className="flex items-center gap-2 bg-white border border-stone-200 rounded-xl p-1.5 focus-within:ring-2 focus-within:ring-[#15803D] focus-within:border-transparent"
            >
              <input
                type="text"
                value={inputText}
                onChange={(e) => setInputText(e.target.value)}
                placeholder={t('voice.inputPlaceholder')}
                className="flex-1 px-3 py-1.5 text-sm text-[#1A2421] outline-none bg-transparent"
              />
              <button
                type="submit"
                disabled={!inputText.trim() || state === 'processing'}
                className="bg-[#15803D] hover:bg-[#166534] text-white p-2.5 rounded-lg transition-colors disabled:opacity-40"
                title={t('voice.sendCommand')}
              >
                <Send className="w-4 h-4" />
              </button>
            </form>
          </div>
        </div>
      </div>

      {/* Transcript Banner */}
      {activeTranscript && (
        <div className="bg-white rounded-2xl border border-stone-200/70 shadow-2xs p-4 flex items-start justify-between gap-3 border-l-4 border-l-[#15803D]">
          <div>
            <div className="flex flex-wrap items-center gap-2 mb-1">
              <span className="text-[11px] font-semibold uppercase tracking-wide text-stone-400">
                {t('voice.transcript')}
              </span>
              <span
                className={`text-[11px] px-2 py-0.5 rounded-full font-medium ${
                  inputSource === 'mic'
                    ? 'bg-emerald-50 text-[#15803D]'
                    : inputSource === 'sample'
                      ? 'bg-amber-50 text-amber-700'
                      : 'bg-sky-50 text-sky-700'
                }`}
              >
                {inputSource === 'mic'
                  ? t('voice.sourceMic')
                  : inputSource === 'sample'
                    ? t('voice.sourceSample')
                    : t('voice.sourceText')}
              </span>
              {parsed?.detected_language && (
                <span className="text-[11px] px-2 py-0.5 rounded-full font-medium bg-[#F8F7F2] text-stone-600 border border-stone-200">
                  {t('voice.detectedLabel', {
                    lang: t(`voice.detectedLangNames.${parsed.detected_language}`, {
                      defaultValue: parsed.detected_language,
                    }),
                  })}
                </span>
              )}
            </div>
            <p className="text-sm font-medium text-[#1A2421]">“{activeTranscript}”</p>
          </div>
          <div className="flex items-center gap-1 shrink-0">
            <button
              type="button"
              onClick={() => {
                setPendingTranscript(activeTranscript);
                setInputText(activeTranscript);
              }}
              className="text-stone-400 hover:text-[#15803D] p-1.5 rounded-lg hover:bg-emerald-50"
              title={t('confirmation.edit')}
            >
              <Pencil className="w-4 h-4" />
            </button>
            <button
              onClick={handleReset}
              className="text-stone-400 hover:text-stone-600 p-1.5 rounded-lg hover:bg-stone-100"
              title={t('voice.clear')}
            >
              <RotateCcw className="w-4 h-4" />
            </button>
          </div>
        </div>
      )}

      {/* Active Listening / Transcribing / Processing Visual Cards */}
      {state === 'listening' && (
        <div className="bg-white rounded-2xl border border-emerald-200/70 shadow-2xs p-6 flex flex-col items-center justify-center gap-3">
          <div className="flex items-center gap-1.5 h-8">
            <span className="w-1 h-7 bg-[#15803D] rounded-full animate-eq-1" />
            <span className="w-1 h-8 bg-[#15803D] rounded-full animate-eq-2" />
            <span className="w-1 h-6 bg-[#15803D] rounded-full animate-eq-3" />
            <span className="w-1 h-8 bg-[#15803D] rounded-full animate-eq-4" />
            <span className="w-1 h-5 bg-[#15803D] rounded-full animate-eq-5" />
          </div>
          <p className="text-sm font-semibold text-[#1A2421]">
            {useWhisper
              ? t('voice.recordingPrompt', { seconds: recordingSeconds })
              : t('voice.listening')}
          </p>
        </div>
      )}

      {state === 'transcribing' && (
        <div className="bg-white rounded-2xl border border-emerald-200/80 shadow-2xs p-6 flex flex-col items-center justify-center gap-3">
          <Loader2 className="w-8 h-8 text-[#FF8A1E] animate-spin" />
          <p className="text-sm font-semibold text-[#1A2421]">{t('voice.transcribingPrompt')}</p>
        </div>
      )}

      {state === 'processing' && (
        <div className="bg-white rounded-2xl border border-stone-200/70 shadow-2xs p-6 flex flex-col items-center justify-center gap-3">
          <Loader2 className="w-8 h-8 text-[#15803D] animate-spin" />
          <p className="text-sm font-semibold text-[#1A2421]">{t('voice.processing')}</p>
        </div>
      )}

      {/* Error Card */}
      {state === 'error' && errorMsg && (
        <div className="bg-red-50 border border-red-200 text-red-700 rounded-2xl p-4 flex items-start gap-3">
          <AlertTriangle className="w-5 h-5 shrink-0 mt-0.5" />
          <div className="flex-1 text-sm">
            <p className="font-semibold">{t('voice.errorTitle')}</p>
            <p className="mt-0.5">{errorMsg}</p>
          </div>
        </div>
      )}

      {/* Sale Success Card */}
      {state === 'success' && confirmedSale && (
        <div className="bg-white rounded-2xl border border-emerald-200 shadow-2xs p-6 text-center space-y-3">
          <div className="w-12 h-12 rounded-full bg-emerald-50 text-[#15803D] flex items-center justify-center mx-auto">
            <CheckCircle2 className="w-7 h-7" />
          </div>
          <h3 className="text-lg font-bold text-[#1A2421]">{t('voice.successTitle')}</h3>
          <p className="text-sm text-stone-600 max-w-md mx-auto">
            {t('voice.successBody', {
              customerPart: confirmedSale.customer_name
                ? t('voice.successCustomerPart', { name: confirmedSale.customer_name })
                : '',
              amount: formatCurrency(confirmedSale.total_amount),
            })}
          </p>
          <div className="pt-1 flex items-center justify-center gap-2.5 flex-wrap">
            <button
              onClick={handleReset}
              className="inline-flex items-center gap-2 bg-[#15803D] hover:bg-[#166534] text-white px-5 py-2.5 rounded-xl text-sm font-semibold transition-colors"
            >
              {t('voice.recordAnother')}
            </button>
            {ttsSupported && lastSuccessSpeech && (
              <button
                type="button"
                onClick={() =>
                  speak(lastSuccessSpeech, parsed?.reply_language ?? fallbackReplyLang, {
                    force: true,
                  })
                }
                className="inline-flex items-center gap-1.5 border border-stone-200 bg-white hover:bg-stone-50 text-[#1A2421] px-4 py-2.5 rounded-xl text-sm font-medium transition-colors"
              >
                <Volume2 className="w-4 h-4 text-[#15803D]" />
                {t('voice.replay')}
              </button>
            )}
          </div>
        </div>
      )}

      {/* Inventory Success Card (Stock In / Create Product) */}
      {state === 'success' && inventorySuccess && (
        <div className="bg-white rounded-2xl border border-emerald-200 shadow-2xs p-6 text-center space-y-3">
          <div className="w-12 h-12 rounded-full bg-emerald-50 text-[#15803D] flex items-center justify-center mx-auto">
            <CheckCircle2 className="w-7 h-7" />
          </div>
          <h3 className="text-lg font-bold text-[#1A2421]">
            {inventorySuccess.type === 'stock_in'
              ? t('voice.stockInSuccessTitle')
              : t('voice.createProductSuccessTitle')}
          </h3>
          <p className="text-sm font-semibold text-[#0B3B2C] max-w-md mx-auto bg-[#F8F7F2] px-4 py-2.5 rounded-xl border border-stone-200/70">
            {inventorySuccess.type === 'stock_in'
              ? inventorySuccess.summaryItems && inventorySuccess.summaryItems.length > 1
                ? inventorySuccess.summaryItems
                    .map((it) =>
                      it.oldQty !== null
                        ? t('voice.stockInSuccessBody', {
                            product: getLocalizedProductName(it.productName, t),
                            oldQty: formatQuantity(it.oldQty),
                            newQty: formatQuantity(it.newQty),
                            unit: getLocalizedUnit(it.unit, t),
                          })
                        : t('voice.stockInSuccessSpeech', {
                            product: getLocalizedProductName(it.productName, t),
                            newQty: formatQuantity(it.newQty),
                            unit: getLocalizedUnit(it.unit, t),
                          }),
                    )
                    .join(' • ')
                : inventorySuccess.oldQty !== null
                  ? t('voice.stockInSuccessBody', {
                      product: getLocalizedProductName(inventorySuccess.productName, t),
                      oldQty: formatQuantity(inventorySuccess.oldQty),
                      newQty: formatQuantity(inventorySuccess.newQty),
                      unit: getLocalizedUnit(inventorySuccess.unit, t),
                    })
                  : t('voice.stockInSuccessSpeech', {
                      product: getLocalizedProductName(inventorySuccess.productName, t),
                      newQty: formatQuantity(inventorySuccess.newQty),
                      unit: getLocalizedUnit(inventorySuccess.unit, t),
                    })
              : t('voice.createProductSuccessBody', {
                  product: inventorySuccess.productName,
                  qty: formatQuantity(inventorySuccess.qty),
                  unit: getLocalizedUnit(inventorySuccess.unit, t),
                })}
          </p>
          <div className="pt-1 flex items-center justify-center gap-2.5 flex-wrap">
            <button
              onClick={handleReset}
              className="inline-flex items-center gap-2 bg-[#15803D] hover:bg-[#166534] text-white px-5 py-2.5 rounded-xl text-sm font-semibold transition-colors"
            >
              {t('voice.recordAnotherCommand')}
            </button>
            {ttsSupported && lastSuccessSpeech && (
              <button
                type="button"
                onClick={() =>
                  speak(lastSuccessSpeech, parsed?.reply_language ?? fallbackReplyLang, {
                    force: true,
                  })
                }
                className="inline-flex items-center gap-1.5 border border-stone-200 bg-white hover:bg-stone-50 text-[#1A2421] px-4 py-2.5 rounded-xl text-sm font-medium transition-colors"
              >
                <Volume2 className="w-4 h-4 text-[#15803D]" />
                {t('voice.replay')}
              </button>
            )}
          </div>
        </div>
      )}

      {/* Parsed Results */}
      {parsed && state !== 'success' && (
        <div className="space-y-4 flex flex-col items-center">
          {/* Warnings */}
          {parsed.warnings.length > 0 && (
            <div className="w-full bg-amber-50 border border-amber-200 text-amber-800 rounded-2xl p-4 flex items-start gap-3">
              <AlertTriangle className="w-5 h-5 shrink-0 mt-0.5 text-amber-600" />
              <div className="text-sm">
                <p className="font-semibold">{t('voice.attentionNeeded')}</p>
                <ul className="list-disc list-inside mt-1 space-y-0.5">
                  {parsed.warnings.map((w, i) => (
                    <li key={i}>{w}</li>
                  ))}
                </ul>
              </div>
            </div>
          )}

          {/* Missing Fields */}
          {parsed.missing_fields.length > 0 && (
            <div className="w-full bg-sky-50 border border-sky-200 text-[#1A2421] rounded-2xl p-4 flex items-start gap-3">
              <Info className="w-5 h-5 shrink-0 mt-0.5 text-sky-600" />
              <div className="text-sm">
                <p className="font-semibold">{t('voice.missingDetails')}</p>
                <p className="mt-0.5 text-stone-600">
                  {t('voice.pleaseProvide')}{' '}
                  <span className="font-medium text-[#1A2421]">
                    {parsed.missing_fields.join(', ')}
                  </span>
                  {parsed.message && ` — ${parsed.message}`}
                </p>
              </div>
            </div>
          )}

          {/* Sale Confirmation Card */}
          {parsed.intent === 'sale' &&
            (parsed.needs_confirmation ||
              (parsed.items.length > 0 && parsed.items.some((i) => i.product_id !== null))) && (
              <ConfirmationCard
                key={idempotencyKey}
                customerName={parsed.customer_name}
                paymentMethod={parsed.payment_method}
                items={parsed.items}
                totalAmount={parsed.total_amount !== null ? toNumber(parsed.total_amount) : null}
                missingTotal={parsed.missing_fields.includes('total_amount')}
                priceAutoCalculated={Boolean(parsed.price_auto_calculated)}
                onConfirm={handleConfirmSale}
                onCancel={handleReset}
                confirming={confirming}
                onReplay={
                  ttsSupported && (parsed.tts_message || parsed.message)
                    ? () =>
                        speak(
                          parsed.tts_message || parsed.message,
                          parsed.reply_language ?? fallbackReplyLang,
                          { force: true },
                        )
                    : undefined
                }
              />
            )}

          {/* Inventory Confirmation Card (ADD_STOCK / CREATE_PRODUCT) */}
          {(parsed.intent === 'ADD_STOCK' || parsed.intent === 'CREATE_PRODUCT') &&
            (parsed.inventory_preview || parsed.new_product_preview ? (
              <InventoryConfirmationCard
                key={idempotencyKey}
                mode={parsed.intent}
                inventoryPreview={parsed.inventory_preview}
                newProductPreview={parsed.new_product_preview}
                missingFields={parsed.missing_fields}
                onConfirmAddStock={handleConfirmStockIn}
                onConfirmAddStockBatch={handleConfirmStockInBatch}
                onConfirmCreateProduct={handleConfirmCreateProduct}
                onCancel={handleReset}
                confirming={confirming}
                onReplay={
                  ttsSupported && (parsed.tts_message || parsed.message)
                    ? () =>
                        speak(
                          parsed.tts_message || parsed.message,
                          parsed.reply_language ?? fallbackReplyLang,
                          { force: true },
                        )
                    : undefined
                }
              />
            ) : (
              parsed.message && (
                <div className="w-full bg-white rounded-2xl shadow-2xs p-5 border border-stone-200/70 flex items-start justify-between gap-4">
                  <div className="flex items-start gap-3">
                    <div className="p-2.5 rounded-xl bg-emerald-50 text-[#15803D]">
                      <PackagePlus className="w-6 h-6" />
                    </div>
                    <p className="text-sm text-[#1A2421] font-medium mt-1">{parsed.message}</p>
                  </div>
                  {ttsSupported && (
                    <button
                      type="button"
                      onClick={() =>
                        speak(
                          parsed.tts_message || parsed.message,
                          parsed.reply_language ?? fallbackReplyLang,
                          { force: true },
                        )
                      }
                      className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs font-medium text-stone-500 hover:text-[#15803D] hover:bg-emerald-50 shrink-0"
                      title={t('voice.readAloud')}
                    >
                      <Volume2 className="w-4 h-4" />
                      <span>{t('voice.replay')}</span>
                    </button>
                  )}
                </div>
              )
            ))}

          {/* Stock Check Card */}
          {parsed.intent === 'stock_check' && (
            <div className="w-full bg-white rounded-2xl shadow-2xs p-5 border border-stone-200/70 flex items-start justify-between gap-4">
              <div className="flex items-start gap-3">
                <div className="p-2.5 rounded-xl bg-amber-50 text-amber-600">
                  <Package className="w-6 h-6" />
                </div>
                <div>
                  <h3 className="font-bold text-[#1A2421]">{t('voice.stockCheckTitle')}</h3>
                  <p className="text-stone-700 mt-1 text-sm">{parsed.message}</p>
                  {parsed.product && (
                    <p className="text-xs text-stone-500 mt-2">
                      {getLocalizedProductName(parsed.product.name, t)} •{' '}
                      {t('voice.availableLabel')}:{' '}
                      <span className="font-semibold text-[#1A2421]">
                        {formatQuantity(parsed.product.quantity)}{' '}
                        {getLocalizedUnit(parsed.product.unit, t)}
                      </span>{' '}
                      • {t('voice.priceLabel')}: {formatCurrency(parsed.product.selling_price)}/
                      {getLocalizedUnit(parsed.product.unit, t)}
                    </p>
                  )}
                </div>
              </div>
              {ttsSupported && (
                <button
                  onClick={() =>
                    speak(
                      parsed.tts_message || parsed.message,
                      parsed.reply_language ?? fallbackReplyLang,
                      { force: true },
                    )
                  }
                  className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs font-medium text-stone-500 hover:text-[#15803D] hover:bg-emerald-50 shrink-0"
                  title={t('voice.readAloud')}
                >
                  <Volume2 className="w-4 h-4" />
                  <span>{t('voice.replay')}</span>
                </button>
              )}
            </div>
          )}

          {/* Daily Summary Card */}
          {parsed.intent === 'daily_summary' && (
            <div className="w-full bg-white rounded-2xl shadow-2xs p-5 border border-stone-200/70 space-y-4">
              <div className="flex items-start justify-between gap-3">
                <div className="flex items-center gap-3">
                  <div className="p-2.5 rounded-xl bg-emerald-50 text-[#15803D]">
                    <BarChart3 className="w-6 h-6" />
                  </div>
                  <div>
                    <h3 className="font-bold text-[#1A2421]">{t('voice.dailySummaryTitle')}</h3>
                    <p className="text-sm text-stone-600 mt-0.5">{parsed.message}</p>
                  </div>
                </div>
                {ttsSupported && (
                  <button
                    onClick={() =>
                      speak(
                        parsed.tts_message || parsed.message,
                        parsed.reply_language ?? fallbackReplyLang,
                        { force: true },
                      )
                    }
                    className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs font-medium text-stone-500 hover:text-[#15803D] hover:bg-emerald-50 shrink-0"
                    title={t('voice.readAloud')}
                  >
                    <Volume2 className="w-4 h-4" />
                    <span>{t('voice.replay')}</span>
                  </button>
                )}
              </div>
              <div className="grid grid-cols-2 gap-3 pt-2 border-t border-stone-100">
                <div className="bg-[#F8F7F2] rounded-xl p-3.5">
                  <p className="text-xs text-stone-500">{t('voice.totalSalesToday')}</p>
                  <p className="text-xl font-bold text-[#15803D] mt-0.5">
                    {formatCurrency(parsed.today_sales ?? parsed.total_amount ?? 0)}
                  </p>
                </div>
                <div className="bg-[#F8F7F2] rounded-xl p-3.5">
                  <p className="text-xs text-stone-500">{t('voice.transactionsCount')}</p>
                  <p className="text-xl font-bold text-[#1A2421] mt-0.5">
                    {parsed.transaction_count ?? 0}
                  </p>
                </div>
              </div>
            </div>
          )}

          {/* Unknown Intent */}
          {parsed.intent === 'unknown' && (
            <div className="w-full bg-white rounded-2xl shadow-2xs p-5 border border-stone-200/70 text-center space-y-2">
              <p className="text-[#1A2421] font-semibold text-sm">{parsed.message}</p>
              <p className="text-xs text-stone-500">{t('voice.unknownHint')}</p>
              {ttsSupported && (parsed.tts_message || parsed.message) && (
                <button
                  type="button"
                  onClick={() =>
                    speak(
                      parsed.tts_message || parsed.message,
                      parsed.reply_language ?? fallbackReplyLang,
                      { force: true },
                    )
                  }
                  className="inline-flex items-center gap-1 px-3 py-1 rounded-lg text-xs font-medium text-stone-500 hover:text-[#15803D] hover:bg-emerald-50"
                >
                  <Volume2 className="w-3.5 h-3.5" />
                  <span>{t('voice.replay')}</span>
                </button>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
