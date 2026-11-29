import { useState, type FormEvent } from 'react';
import { X } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import type { ProductCreate, Product } from '../types';
import { toNumber } from '../utils';
import { getLocalizedCategory, getLocalizedUnit } from '../utils/productDisplay';

interface ProductFormProps {
  product?: Product | null;
  onSubmit: (data: ProductCreate) => void;
  onClose: () => void;
  saving: boolean;
}

const CATEGORIES = [
  'Grocery',
  'Snacks',
  'Dairy',
  'Beverages',
  'Personal Care',
  'Household',
  'Stationery',
  'General',
];
const UNITS = ['kg', 'g', 'litre', 'ml', 'packets', 'pieces', 'dozen', 'box'];

export default function ProductForm({ product, onSubmit, onClose, saving }: ProductFormProps) {
  const { t } = useTranslation();
  const [form, setForm] = useState<ProductCreate>({
    name: product?.name ?? '',
    category: product?.category ?? 'Grocery',
    quantity: product ? toNumber(product.quantity) : 0,
    unit: product?.unit ?? 'kg',
    selling_price: product ? toNumber(product.selling_price) : 0,
    purchase_price: product?.purchase_price != null ? toNumber(product.purchase_price) : 0,
    minimum_stock: product ? toNumber(product.minimum_stock) : 10,
  });

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    onSubmit(form);
  };

  const categoryOptions = [...CATEGORIES];
  if (form.category && !categoryOptions.includes(form.category)) {
    categoryOptions.unshift(form.category);
  }

  const unitOptions = [...UNITS];
  if (form.unit && !unitOptions.includes(form.unit)) {
    unitOptions.unshift(form.unit);
  }

  const inputCls =
    'w-full border border-stone-200 rounded-xl px-3.5 py-2 text-sm text-[#1A2421] focus:ring-2 focus:ring-[#15803D] focus:border-transparent outline-none bg-white';

  return (
    <div className="fixed inset-0 bg-black/45 backdrop-blur-[1px] flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-2xl shadow-2xl w-full max-w-lg p-6 border border-stone-200/70">
        <div className="flex items-center justify-between mb-5">
          <h3 className="text-lg font-bold text-[#1A2421]">
            {product ? t('inventory.form.editTitle') : t('inventory.form.addTitle')}
          </h3>
          <button
            type="button"
            onClick={onClose}
            className="text-stone-400 hover:text-stone-600 p-1 rounded-lg hover:bg-stone-100"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
            <div>
              <label className="block text-xs font-semibold text-stone-700 mb-1.5">
                {t('inventory.form.productName')} <span className="text-red-500">*</span>
              </label>
              <input
                type="text"
                placeholder={t('inventory.form.productNamePlaceholder')}
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
                className={inputCls}
                required
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-stone-700 mb-1.5">
                {t('inventory.form.category')}
              </label>
              <select
                value={form.category ?? 'Grocery'}
                onChange={(e) => setForm({ ...form, category: e.target.value })}
                className={inputCls}
              >
                {categoryOptions.map((c) => (
                  <option key={c} value={c}>
                    {getLocalizedCategory(c, t)}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
            <div>
              <label className="block text-xs font-semibold text-stone-700 mb-1.5">
                {t('inventory.form.sellingPrice')} <span className="text-red-500">*</span>
              </label>
              <input
                type="number"
                step="any"
                min="0"
                placeholder={t('inventory.form.sellingPricePlaceholder')}
                value={form.selling_price}
                onChange={(e) =>
                  setForm({ ...form, selling_price: parseFloat(e.target.value) || 0 })
                }
                className={inputCls}
                required
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-stone-700 mb-1.5">
                {t('inventory.form.purchasePrice')}
              </label>
              <input
                type="number"
                step="any"
                min="0"
                placeholder={t('inventory.form.purchasePricePlaceholder')}
                value={form.purchase_price ?? 0}
                onChange={(e) =>
                  setForm({ ...form, purchase_price: parseFloat(e.target.value) || 0 })
                }
                className={inputCls}
              />
            </div>
          </div>

          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className="block text-xs font-semibold text-stone-700 mb-1.5">
                {t('inventory.form.quantity')} <span className="text-red-500">*</span>
              </label>
              <input
                type="number"
                step="any"
                min="0"
                placeholder={t('inventory.form.quantityPlaceholder')}
                value={form.quantity}
                onChange={(e) =>
                  setForm({ ...form, quantity: parseFloat(e.target.value) || 0 })
                }
                className={inputCls}
                required
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-stone-700 mb-1.5">
                {t('inventory.form.unit')} <span className="text-red-500">*</span>
              </label>
              <select
                value={form.unit}
                onChange={(e) => setForm({ ...form, unit: e.target.value })}
                className={inputCls}
              >
                {unitOptions.map((u) => (
                  <option key={u} value={u}>
                    {getLocalizedUnit(u, t)}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-stone-700 mb-1.5">
                {t('inventory.form.minimumStock')}
              </label>
              <input
                type="number"
                step="any"
                min="0"
                placeholder={t('inventory.form.minimumStockPlaceholder')}
                value={form.minimum_stock ?? 10}
                onChange={(e) =>
                  setForm({ ...form, minimum_stock: parseFloat(e.target.value) || 0 })
                }
                className={inputCls}
              />
            </div>
          </div>

          <div className="flex items-center justify-end gap-2.5 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 rounded-xl border border-stone-200 text-sm font-medium text-stone-600 hover:bg-stone-50 transition-colors"
            >
              {t('inventory.form.cancel')}
            </button>
            <button
              type="submit"
              disabled={saving}
              className="px-5 py-2 rounded-xl bg-[#15803D] hover:bg-[#166534] text-white text-sm font-semibold transition-colors disabled:opacity-50"
            >
              {saving
                ? t('inventory.form.saving')
                : product
                  ? t('inventory.form.updateProduct')
                  : t('inventory.form.addProduct')}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
