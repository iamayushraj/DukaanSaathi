import { useEffect, useMemo, useState, useCallback } from 'react';
import { Plus, Search, Pencil, Package, History, RefreshCw, Download } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { api } from '../services/api';
import { useApi } from '../hooks/useApi';
import type { Product, ProductCreate, StockMovement } from '../types';
import {
  downloadCsv,
  formatCurrency,
  formatDate,
  formatQuantity,
  getLocaleForAppLanguage,
  toNumber,
} from '../utils';
import {
  getLocalizedCategory,
  getLocalizedProductName,
  getLocalizedUnit,
} from '../utils/productDisplay';
import StatusBadge from '../components/StatusBadge';
import ProductForm from '../components/ProductForm';
import LoadingSpinner from '../components/LoadingSpinner';

type InventoryTab = 'products' | 'movements';

export default function Inventory() {
  const { t, i18n } = useTranslation();
  const locale = getLocaleForAppLanguage(i18n.language);
  const [activeTab, setActiveTab] = useState<InventoryTab>('products');
  const [search, setSearch] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('all');
  const [showForm, setShowForm] = useState(false);
  const [editingProduct, setEditingProduct] = useState<Product | null>(null);
  const [saving, setSaving] = useState(false);
  const [mutationError, setMutationError] = useState<string | null>(null);

  const { data: products, loading, error, execute } = useApi<Product[]>();
  const {
    data: movements,
    loading: movementsLoading,
    error: movementsError,
    execute: executeMovements,
  } = useApi<StockMovement[]>();

  const loadProducts = useCallback(
    (q?: string) => execute(() => api.getProducts(q)),
    [execute],
  );

  const loadMovements = useCallback(
    () => executeMovements(() => api.getStockMovements(50)),
    [executeMovements],
  );

  useEffect(() => {
    const timer = setTimeout(() => {
      loadProducts(search.trim() || undefined);
    }, 200);
    return () => clearTimeout(timer);
  }, [search, loadProducts]);

  useEffect(() => {
    if (activeTab === 'movements') {
      loadMovements();
    }
  }, [activeTab, loadMovements]);

  const categories = useMemo(() => {
    if (!products) return [];
    const set = new Set<string>();
    products.forEach((p) => {
      if (p.category) set.add(p.category);
    });
    return Array.from(set).sort();
  }, [products]);

  const visibleProducts = useMemo(() => {
    if (!products) return [];
    if (categoryFilter === 'all') return products;
    return products.filter((p) => p.category === categoryFilter);
  }, [products, categoryFilter]);

  const handleSave = async (formData: ProductCreate) => {
    setSaving(true);
    setMutationError(null);
    try {
      if (editingProduct) {
        await api.updateProduct(editingProduct.id, formData);
      } else {
        await api.createProduct(formData);
      }
      setShowForm(false);
      setEditingProduct(null);
      await loadProducts(search.trim() || undefined);
    } catch (err) {
      setMutationError(err instanceof Error ? err.message : t('inventory.saveError'));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="max-w-6xl mx-auto space-y-5">
      {/* Tab Toggle: Products | Stock Movements */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="inline-flex items-center gap-1.5 bg-white p-1.5 rounded-xl border border-stone-200/70 shadow-2xs">
          <button
            type="button"
            onClick={() => setActiveTab('products')}
            className={`inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-colors ${
              activeTab === 'products'
                ? 'bg-[#15803D] text-white shadow-2xs'
                : 'text-stone-600 hover:bg-stone-100'
            }`}
          >
            <Package className="w-3.5 h-3.5" />
            {t('inventory.tabs.products')}
          </button>
          <button
            type="button"
            onClick={() => setActiveTab('movements')}
            className={`inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-colors ${
              activeTab === 'movements'
                ? 'bg-[#15803D] text-white shadow-2xs'
                : 'text-stone-600 hover:bg-stone-100'
            }`}
          >
            <History className="w-3.5 h-3.5" />
            {t('inventory.tabs.movements')}
          </button>
        </div>

        {activeTab === 'movements' && (
          <button
            type="button"
            onClick={loadMovements}
            disabled={movementsLoading}
            className="inline-flex items-center gap-1.5 bg-white hover:bg-stone-50 border border-stone-200/80 text-stone-700 px-3.5 py-2 rounded-xl text-xs font-semibold transition-colors shadow-2xs disabled:opacity-50"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${movementsLoading ? 'animate-spin' : ''}`} />
            {t('inventory.movements.refresh')}
          </button>
        )}
      </div>

      {activeTab === 'products' ? (
        <>
          {/* Search, Category Filter & Add Product Bar */}
          <div className="bg-white rounded-2xl border border-stone-200/70 shadow-2xs p-3.5 flex flex-col sm:flex-row sm:items-center gap-3">
            <div className="relative flex-1">
              <Search className="w-4 h-4 text-stone-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder={t('inventory.searchPlaceholder')}
                className="w-full bg-[#F8F7F2] border border-stone-200/80 rounded-xl pl-10 pr-4 py-2 text-sm text-[#1A2421] focus:ring-2 focus:ring-[#15803D] focus:border-transparent outline-none"
              />
            </div>

            <div className="flex items-center gap-2.5 shrink-0">
              <select
                value={categoryFilter}
                onChange={(e) => setCategoryFilter(e.target.value)}
                aria-label={t('inventory.filterCategoryAria')}
                className="bg-[#F8F7F2] border border-stone-200/80 rounded-xl px-3.5 py-2 text-sm text-stone-700 outline-none focus:ring-2 focus:ring-[#15803D]"
              >
                <option value="all">{t('inventory.allCategories')}</option>
                {categories.map((cat) => (
                  <option key={cat} value={cat}>
                    {getLocalizedCategory(cat, t)}
                  </option>
                ))}
              </select>

              <button
                type="button"
                onClick={() =>
                  downloadCsv(
                    'dukaansaathi-inventory.csv',
                    ['ID', 'Product', 'Category', 'Quantity', 'Unit', 'Selling Price (INR)', 'Purchase Price (INR)', 'Minimum Stock', 'Status'],
                    visibleProducts.map((p) => [
                      p.id,
                      p.name,
                      p.category ?? '',
                      toNumber(p.quantity),
                      p.unit,
                      toNumber(p.selling_price),
                      p.purchase_price !== null ? toNumber(p.purchase_price) : '',
                      toNumber(p.minimum_stock),
                      p.stock_status ?? '',
                    ]),
                  )
                }
                disabled={visibleProducts.length === 0}
                className="inline-flex items-center gap-1.5 bg-[#F8F7F2] hover:bg-stone-100 border border-stone-200/80 text-stone-700 px-3.5 py-2 rounded-xl text-xs font-semibold transition-colors disabled:opacity-40"
              >
                <Download className="w-3.5 h-3.5 text-[#15803D]" />
                {t('inventory.exportCsv')}
              </button>

              <button
                type="button"
                onClick={() => {
                  setEditingProduct(null);
                  setMutationError(null);
                  setShowForm(true);
                }}
                className="inline-flex items-center gap-1.5 bg-[#15803D] hover:bg-[#166534] text-white px-4 py-2 rounded-xl text-sm font-semibold transition-colors shadow-xs"
              >
                <Plus className="w-4 h-4" />
                {t('inventory.addProduct')}
              </button>
            </div>
          </div>

          {(error || mutationError) && (
            <div className="bg-red-50 border border-red-200 text-red-700 rounded-2xl p-4 text-sm">
              {mutationError || error}
            </div>
          )}

          {loading && !products && <LoadingSpinner />}

          {products && (
            <div className="bg-white rounded-2xl border border-stone-200/70 shadow-2xs overflow-hidden">
              {visibleProducts.length === 0 ? (
                <p className="text-stone-400 text-sm py-12 text-center">{t('inventory.empty')}</p>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead className="bg-[#F8F7F2]/80 border-b border-stone-100 text-xs font-semibold text-stone-500">
                      <tr>
                        <th className="text-left py-3.5 px-4">{t('inventory.table.product')}</th>
                        <th className="text-left py-3.5 px-4">{t('inventory.table.category')}</th>
                        <th className="text-right py-3.5 px-4">{t('inventory.table.stock')}</th>
                        <th className="text-left py-3.5 px-4">{t('inventory.table.unit')}</th>
                        <th className="text-right py-3.5 px-4">
                          {t('inventory.table.sellingPrice')}
                        </th>
                        <th className="text-left py-3.5 px-4">{t('inventory.table.status')}</th>
                        <th className="text-right py-3.5 px-4">{t('inventory.table.edit')}</th>
                      </tr>
                    </thead>
                    <tbody>
                      {visibleProducts.map((p) => {
                        const isLowOrOut =
                          p.stock_status === 'low' ||
                          p.stock_status === 'low_stock' ||
                          p.stock_status === 'out_of_stock' ||
                          toNumber(p.quantity) <= toNumber(p.minimum_stock);
                        const unitLabel = getLocalizedUnit(p.unit, t);

                        return (
                          <tr
                            key={p.id}
                            className="border-b border-stone-50 last:border-b-0 hover:bg-stone-50/70 transition-colors"
                          >
                            <td className="py-3.5 px-4 font-semibold text-[#1A2421]">
                              {getLocalizedProductName(p.name, t)}
                            </td>
                            <td className="py-3.5 px-4 text-stone-500">
                              {getLocalizedCategory(p.category, t)}
                            </td>
                            <td
                              className={`py-3.5 px-4 text-right font-bold ${
                                isLowOrOut ? 'text-red-500' : 'text-[#1A2421]'
                              }`}
                            >
                              {formatQuantity(p.quantity)}
                            </td>
                            <td className="py-3.5 px-4 text-stone-500">{unitLabel}</td>
                            <td className="py-3.5 px-4 text-right font-medium text-[#1A2421]">
                              {formatCurrency(p.selling_price)}/{unitLabel}
                            </td>
                            <td className="py-3.5 px-4">
                              <StatusBadge status={p.stock_status} />
                            </td>
                            <td className="py-3.5 px-4 text-right">
                              <button
                                type="button"
                                onClick={() => {
                                  setEditingProduct(p);
                                  setMutationError(null);
                                  setShowForm(true);
                                }}
                                className="inline-flex items-center gap-1 text-xs text-stone-500 hover:text-[#15803D] font-medium p-1.5 rounded-lg hover:bg-stone-100"
                                title={t('inventory.editTooltip')}
                              >
                                <Pencil className="w-3.5 h-3.5" />
                              </button>
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}
        </>
      ) : (
        <>
          {movementsError && (
            <div className="bg-red-50 border border-red-200 text-red-700 rounded-2xl p-4 text-sm">
              {t('inventory.movements.loadError', { error: movementsError })}
            </div>
          )}

          {movementsLoading && !movements && <LoadingSpinner />}

          {movements && (
            <div className="bg-white rounded-2xl border border-stone-200/70 shadow-2xs overflow-hidden">
              {movements.length === 0 ? (
                <p className="text-stone-400 text-sm py-12 text-center">
                  {t('inventory.movements.empty')}
                </p>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead className="bg-[#F8F7F2]/80 border-b border-stone-100 text-xs font-semibold text-stone-500">
                      <tr>
                        <th className="text-left py-3.5 px-4">
                          {t('inventory.movements.table.product')}
                        </th>
                        <th className="text-left py-3.5 px-4">
                          {t('inventory.movements.table.type')}
                        </th>
                        <th className="text-right py-3.5 px-4">
                          {t('inventory.movements.table.quantity')}
                        </th>
                        <th className="text-right py-3.5 px-4">
                          {t('inventory.movements.table.purchaseCost')}
                        </th>
                        <th className="text-left py-3.5 px-4">
                          {t('inventory.movements.table.supplier')}
                        </th>
                        <th className="text-left py-3.5 px-4">
                          {t('inventory.movements.table.source')}
                        </th>
                        <th className="text-left py-3.5 px-4">
                          {t('inventory.movements.table.date')}
                        </th>
                      </tr>
                    </thead>
                    <tbody>
                      {movements.map((m) => {
                        const isIn = m.transaction_type === 'STOCK_IN';
                        const isOut = m.transaction_type === 'STOCK_OUT';
                        const unitLabel = getLocalizedUnit(m.unit, t);
                        const cost =
                          m.total_purchase_amount !== null && m.total_purchase_amount !== undefined
                            ? formatCurrency(m.total_purchase_amount)
                            : m.purchase_price !== null && m.purchase_price !== undefined
                              ? `${formatCurrency(m.purchase_price)}/${unitLabel}`
                              : '—';

                        return (
                          <tr
                            key={m.id}
                            className="border-b border-stone-50 last:border-b-0 hover:bg-stone-50/70 transition-colors"
                          >
                            <td className="py-3.5 px-4 font-semibold text-[#1A2421]">
                              {m.product_name
                                ? getLocalizedProductName(m.product_name, t)
                                : t('transactions.productFallback', { id: m.product_id })}
                            </td>
                            <td className="py-3.5 px-4">
                              <span
                                className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border whitespace-nowrap ${
                                  isIn
                                    ? 'bg-emerald-50 text-[#15803D] border-emerald-200/70'
                                    : isOut
                                      ? 'bg-amber-50 text-amber-700 border-amber-200/70'
                                      : 'bg-stone-100 text-stone-700 border-stone-200'
                                }`}
                              >
                                {t(`inventory.movements.types.${m.transaction_type}`, {
                                  defaultValue: m.transaction_type,
                                })}
                              </span>
                            </td>
                            <td
                              className={`py-3.5 px-4 text-right font-bold whitespace-nowrap ${
                                isIn ? 'text-[#15803D]' : isOut ? 'text-amber-700' : 'text-[#1A2421]'
                              }`}
                            >
                              {isIn ? '+' : isOut ? '-' : ''}
                              {formatQuantity(m.quantity)} {unitLabel}
                            </td>
                            <td className="py-3.5 px-4 text-right font-medium text-[#1A2421]">
                              {cost}
                            </td>
                            <td className="py-3.5 px-4 text-stone-600">
                              {m.supplier_name || '—'}
                            </td>
                            <td className="py-3.5 px-4 text-xs text-stone-500">
                              {m.reference_type
                                ? t(`inventory.movements.references.${m.reference_type}`, {
                                    defaultValue: m.reference_type,
                                  })
                                : '—'}
                            </td>
                            <td className="py-3.5 px-4 text-xs text-stone-500 whitespace-nowrap">
                              {formatDate(m.created_at, locale)}
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}
        </>
      )}

      {showForm && (
        <ProductForm
          product={editingProduct}
          onSubmit={handleSave}
          onClose={() => {
            setShowForm(false);
            setEditingProduct(null);
          }}
          saving={saving}
        />
      )}
    </div>
  );
}
