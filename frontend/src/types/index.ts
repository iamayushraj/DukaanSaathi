export type Numeric = number | string;

// ─── Product ───
export interface Product {
  id: number;
  name: string;
  category: string | null;
  quantity: Numeric;
  unit: string;
  selling_price: Numeric;
  purchase_price: Numeric | null;
  minimum_stock: Numeric;
  stock_status: 'in_stock' | 'low' | 'low_stock' | 'out_of_stock' | null;
  created_at: string | null;
  updated_at: string | null;
}

export interface ProductCreate {
  name: string;
  category?: string;
  quantity: number;
  unit: string;
  selling_price: number;
  purchase_price?: number;
  minimum_stock?: number;
}

export interface ProductUpdate extends Partial<ProductCreate> {}

// ─── Customer ───
export interface Customer {
  id: number;
  name: string;
  phone_number: string | null;
  created_at: string | null;
  total_orders?: number;
  total_spent?: Numeric;
  last_purchase_at?: string | null;
}

// ─── Sale ───
export interface SaleItem {
  id: number;
  product_id: number;
  product_name?: string | null;
  quantity: Numeric;
  unit_price: Numeric;
  subtotal: Numeric;
}

export interface Sale {
  id: number;
  customer_id: number | null;
  customer_name: string | null;
  total_amount: Numeric;
  payment_method: string;
  status: string;
  items: SaleItem[];
  created_at: string | null;
}

// ─── Dashboard ───
export interface DashboardTransaction {
  id: number;
  customer_name: string | null;
  products: string;
  amount: Numeric;
  payment_method: string;
  date: string | null;
}

export interface LowStockItem {
  id: number;
  name: string;
  quantity: Numeric;
  unit: string;
  minimum_stock: Numeric;
}

export interface DashboardData {
  today_sales: Numeric;
  total_transactions: number;
  total_products: number;
  low_stock_products: number;
  estimated_profit: Numeric;
  recent_transactions: DashboardTransaction[];
  low_stock_items: LowStockItem[];
}

import type { AppLanguage, VoiceResponseLanguage } from '../i18n/languages';
export type { AppLanguage, VoiceResponseLanguage };

export interface UserSettings {
  id: number;
  preferred_language: string;
  voice_response_language: VoiceResponseLanguage;
  onboarding_completed: boolean;
  updated_at?: string | null;
}

export interface UserSettingsUpdate {
  preferred_language?: string;
  voice_response_language?: VoiceResponseLanguage;
  onboarding_completed?: boolean;
}

// ─── Voice & Inventory Voice ───
export interface VoiceParseRequest {
  transcript: string;
  alternatives?: string[];
  preferred_language?: AppLanguage;
  voice_response_language?: VoiceResponseLanguage;
}

export interface VoiceTranscribeResponse {
  status: 'ok' | 'empty' | 'error';
  transcript: string;
  detected_language: string | null;
  raw_whisper_language?: string | null;
  language_probability?: number | null;
  duration_seconds?: number | null;
  model: string;
  error?: string | null;
}

export interface WhisperStatusResponse {
  status: string;
  available: boolean;
  model_size: string;
  device: string;
  compute_type: string;
  cache_dir: string;
  error?: string | null;
}

export interface VoiceParsedItem {
  product_name: string;
  product_id: number | null;
  quantity: Numeric;
  unit: string;
  available_stock?: Numeric | null;
  unit_price: Numeric | null;
}

export interface InventoryPreviewItem {
  product_id: number | null;
  product_name: string;
  current_stock: number | null;
  quantity_added: number | null;
  new_stock: number | null;
  unit: string;
}

export interface InventoryPreview {
  product_id: number | null;
  product_name: string;
  current_stock: number | null;
  quantity_added: number | null;
  new_stock: number | null;
  unit: string;
  purchase_price?: number | null;
  total_purchase_amount?: number | null;
  supplier_name?: string | null;
  purchase_date?: string | null;
  items?: InventoryPreviewItem[];
}

export interface DuplicateProductInfo {
  id: number;
  name: string;
  quantity: number;
  unit: string;
}

export interface NewProductPreview {
  name: string;
  category: string | null;
  quantity: number | null;
  unit: string | null;
  selling_price: number | null;
  purchase_price: number | null;
  minimum_stock: number | null;
  duplicate_product?: DuplicateProductInfo | null;
}

export interface VoiceParseResponse {
  intent: 'sale' | 'stock_check' | 'daily_summary' | 'ADD_STOCK' | 'CREATE_PRODUCT' | 'unknown';
  customer_name: string | null;
  items: VoiceParsedItem[];
  total_amount: Numeric | null;
  payment_method: string;
  missing_fields: string[];
  warnings: string[];
  message: string;
  tts_message?: string | null;
  detected_language?: AppLanguage | string;
  reply_language?: string;
  price_auto_calculated?: boolean;
  needs_confirmation: boolean;
  product?: {
    id: number;
    name: string;
    quantity: number;
    unit: string;
    selling_price: number;
  } | null;
  inventory_preview?: InventoryPreview | null;
  new_product_preview?: NewProductPreview | null;
  today_sales?: Numeric | null;
  transaction_count?: number | null;
}

export interface StockMovement {
  id: number;
  product_id: number;
  product_name: string | null;
  transaction_type: 'STOCK_IN' | 'STOCK_OUT' | 'ADJUSTMENT' | string;
  quantity: Numeric;
  unit: string;
  purchase_price: Numeric | null;
  total_purchase_amount: Numeric | null;
  supplier_name: string | null;
  reference_type: string | null;
  reference_id: number | null;
  created_at: string | null;
}

export interface StockInConfirmRequest {
  product_id: number;
  quantity: number;
  unit?: string;
  purchase_price?: number | null;
  total_purchase_amount?: number | null;
  supplier_name?: string | null;
  idempotency_key?: string;
}

export interface StockInConfirmResponse {
  product?: Product;
  movement?: StockMovement;
  id?: number;
  name?: string;
  quantity?: Numeric;
  unit?: string;
}

export interface CreateProductConfirmRequest {
  name: string;
  category?: string | null;
  quantity: number;
  unit: string;
  selling_price: number;
  purchase_price?: number | null;
  minimum_stock?: number | null;
  idempotency_key?: string;
}

export interface SaleConfirmRequest {
  customer_name: string | null;
  items: { product_id: number; quantity: number; unit_price: number }[];
  total_amount: number;
  payment_method: string;
  idempotency_key?: string;
}

// ─── Reports ───
export interface DailyReport {
  today_sales: Numeric;
  transaction_count: number;
  products_sold: { product_name: string; quantity_sold: Numeric; unit: string }[];
  estimated_gross_profit: Numeric;
  payment_breakdown?: { payment_method: string; count: number; total_amount: Numeric }[];
}
