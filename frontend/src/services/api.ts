import type {
  DashboardData,
  Product,
  ProductCreate,
  ProductUpdate,
  Sale,
  VoiceParseResponse,
  SaleConfirmRequest,
  DailyReport,
  Customer,
  UserSettings,
  UserSettingsUpdate,
  StockMovement,
  StockInConfirmRequest,
  StockInConfirmResponse,
  CreateProductConfirmRequest,
  VoiceTranscribeResponse,
  WhisperStatusResponse,
} from '../types';

const envApiUrl = import.meta.env.VITE_API_URL;
const API_BASE = (envApiUrl !== undefined ? envApiUrl : 'http://localhost:8000').replace(/\/+$/, '');

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const url = `${API_BASE}${path}`;
  const res = await fetch(url, {
    headers: { 'Content-Type': 'application/json', ...options?.headers },
    ...options,
  });
  if (!res.ok) {
    let detail = `API error ${res.status}`;
    try {
      const json = await res.json();
      if (json?.detail) {
        detail = typeof json.detail === 'string' ? json.detail : JSON.stringify(json.detail);
      }
    } catch {
      const text = await res.text().catch(() => '');
      if (text) detail = text;
    }
    throw new Error(detail);
  }
  return res.json();
}

export const api = {
  // Health
  health: () => request<{ status: string }>('/api/health'),

  // Dashboard
  getDashboard: () => request<DashboardData>('/api/dashboard'),

  // Products
  getProducts: (search?: string) => {
    const q = search ? `?search=${encodeURIComponent(search)}` : '';
    return request<Product[]>(`/api/products${q}`);
  },
  createProduct: (data: ProductCreate) =>
    request<Product>('/api/products', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  updateProduct: (id: number, data: ProductUpdate) =>
    request<Product>(`/api/products/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),

  // Sales
  getSales: (filter: 'today' | 'all' = 'today') =>
    request<Sale[]>(`/api/sales?filter=${filter}`),
  getSale: (id: number) => request<Sale>(`/api/sales/${id}`),

  // Voice
  getWhisperStatus: () => request<WhisperStatusResponse>('/api/voice/whisper-status'),
  transcribeAudio: async (
    audioBlob: Blob,
    filename = 'recording.webm',
    language?: string,
  ): Promise<VoiceTranscribeResponse> => {
    const formData = new FormData();
    formData.append('file', audioBlob, filename);
    if (language && language !== 'auto') {
      formData.append('language', language);
    }
    const res = await fetch(`${API_BASE}/api/voice/transcribe`, {
      method: 'POST',
      body: formData,
    });
    if (!res.ok) {
      let detail = `Transcription error ${res.status}`;
      try {
        const json = await res.json();
        if (json?.detail) {
          detail = typeof json.detail === 'string' ? json.detail : JSON.stringify(json.detail);
        }
      } catch {
        const text = await res.text().catch(() => '');
        if (text) detail = text;
      }
      throw new Error(detail);
    }
    return res.json();
  },
  parseVoice: (
    transcript: string,
    alternatives?: string[],
    voiceResponseLanguage?: string,
    preferredLanguage?: string,
  ) =>
    request<VoiceParseResponse>('/api/voice/parse', {
      method: 'POST',
      body: JSON.stringify({
        transcript,
        alternatives,
        ...(voiceResponseLanguage ? { voice_response_language: voiceResponseLanguage } : {}),
        ...(preferredLanguage ? { preferred_language: preferredLanguage } : {}),
      }),
    }),
  confirmSale: (data: SaleConfirmRequest) =>
    request<Sale>('/api/sales/confirm', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  // Inventory Voice & Stock Movements
  parseInventory: (
    transcript: string,
    alternatives?: string[],
    voiceResponseLanguage?: string,
  ) =>
    request<VoiceParseResponse>('/api/inventory/parse', {
      method: 'POST',
      body: JSON.stringify({
        transcript,
        alternatives,
        ...(voiceResponseLanguage ? { voice_response_language: voiceResponseLanguage } : {}),
      }),
    }),
  confirmStockIn: (data: StockInConfirmRequest) =>
    request<StockInConfirmResponse>('/api/inventory/stock-in/confirm', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  confirmStockInBatch: (items: StockInConfirmRequest[], idempotencyKey?: string) =>
    request<StockInConfirmResponse[]>('/api/inventory/stock-in/confirm-batch', {
      method: 'POST',
      body: JSON.stringify({
        items,
        ...(idempotencyKey ? { idempotency_key: idempotencyKey } : {}),
      }),
    }),
  confirmNewProduct: (data: CreateProductConfirmRequest) =>
    request<Product>('/api/inventory/products/confirm', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  getStockMovements: (limit?: number) => {
    const q = limit !== undefined ? `?limit=${limit}` : '';
    return request<StockMovement[]>(`/api/inventory/stock-movements${q}`);
  },

  // Settings
  getSettings: () => request<UserSettings>('/api/settings'),
  updateSettings: (data: UserSettingsUpdate) =>
    request<UserSettings>('/api/settings', {
      method: 'PUT',
      body: JSON.stringify(data),
    }),

  // Reports
  getDailyReport: () => request<DailyReport>('/api/reports/daily'),

  // Customers
  getCustomers: () => request<Customer[]>('/api/customers'),
};
