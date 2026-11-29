import { useState } from 'react';
import { Check, CheckCircle2, Pencil, X, Trash2, Volume2 } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import type { VoiceParsedItem } from '../types';
import { formatCurrency, formatQuantity, toNumber } from '../utils';
import { getLocalizedProductName, getLocalizedUnit } from '../utils/productDisplay';

export interface EditedSaleDetails {
  customer_name: string | null;
  payment_method: string;
  items: {
    product_name: string;
    product_id: number | null;
    quantity: number;
    unit: string;
    unit_price: number;
  }[];
  total_amount: number;
}

interface ConfirmationCardProps {
  customerName: string | null;
  paymentMethod: string;
  items: VoiceParsedItem[];
  totalAmount: number | null;
  missingTotal?: boolean;
  priceAutoCalculated?: boolean;
  onConfirm: (edited?: EditedSaleDetails) => void;
  onCancel: () => void;
  confirming: boolean;
  onReplay?: () => void;
}

export default function ConfirmationCard({
  customerName,
  paymentMethod,
  items,
  totalAmount,
  missingTotal = false,
  priceAutoCalculated = false,
  onConfirm,
  onCancel,
  confirming,
  onReplay,
}: ConfirmationCardProps) {
  const { t } = useTranslation();

  const initialItems = items.map((i) => ({
    product_name: i.product_name,
    product_id: i.product_id,
    quantity: toNumber(i.quantity),
    unit: i.unit,
    available_stock:
      i.available_stock !== null && i.available_stock !== undefined
        ? toNumber(i.available_stock)
        : null,
    unit_price: toNumber(i.unit_price),
  }));

  const defaultTotal =
    totalAmount !== null && totalAmount !== undefined ? toNumber(totalAmount) : null;

  const [isEditing, setIsEditing] = useState(missingTotal);
  const [editCustomer, setEditCustomer] = useState(customerName ?? '');
  const [editPayment, setEditPayment] = useState(paymentMethod || 'cash');
  const [editItems, setEditItems] = useState(initialItems);
  const [editTotal, setEditTotal] = useState<string>(
    defaultTotal !== null ? String(defaultTotal) : '',
  );

  const recalculateTotal = (nextItems: typeof editItems) => {
    const sum = nextItems.reduce((acc, item) => acc + item.quantity * item.unit_price, 0);
    setEditTotal(String(Math.round(sum * 100) / 100));
  };

  const handleItemChange = (idx: number, field: 'quantity' | 'unit_price', val: string) => {
    const num = Math.max(0, parseFloat(val) || 0);
    const updated = editItems.map((item, i) => (i === idx ? { ...item, [field]: num } : item));
    setEditItems(updated);
    recalculateTotal(updated);
  };

  const handleRemoveItem = (idx: number) => {
    if (editItems.length <= 1) return;
    const updated = editItems.filter((_, i) => i !== idx);
    setEditItems(updated);
    recalculateTotal(updated);
  };

  const parsedEditTotal = editTotal.trim() === '' ? null : parseFloat(editTotal);
  const currentTotal =
    parsedEditTotal !== null && !Number.isNaN(parsedEditTotal) ? parsedEditTotal : null;
  const displayItems = isEditing ? editItems : initialItems;
  const displayTotal = isEditing ? currentTotal : defaultTotal;
  const displayCustomer = isEditing ? editCustomer.trim() || null : customerName;
  const displayPayment = isEditing ? editPayment : paymentMethod || 'cash';

  const hasInvalidItem = displayItems.some(
    (i) =>
      i.product_id === null ||
      i.quantity <= 0 ||
      (i.available_stock !== null && i.quantity > i.available_stock),
  );
  const isTotalMissing = displayTotal === null || displayTotal < 0;

  const handleConfirmClick = () => {
    if (displayTotal === null) return;
    if (isEditing) {
      onConfirm({
        customer_name: editCustomer.trim() || null,
        payment_method: editPayment,
        items: editItems,
        total_amount: displayTotal,
      });
    } else {
      onConfirm();
    }
  };

  return (
    <div className="bg-white rounded-2xl shadow-sm border border-emerald-200/80 p-5 max-w-xl w-full text-left">
      <div className="flex items-center justify-between mb-3 gap-2">
        <div className="flex items-center gap-2">
          <CheckCircle2 className="w-5 h-5 text-[#15803D]" />
          <h3 className="text-base font-bold text-[#1A2421]">{t('confirmation.title')}</h3>
        </div>
        <div className="flex items-center gap-2">
          {onReplay && (
            <button
              type="button"
              onClick={onReplay}
              className="p-1.5 rounded-lg text-stone-400 hover:text-[#15803D] hover:bg-emerald-50 transition-colors"
              title={t('voice.readAloud')}
            >
              <Volume2 className="w-4 h-4" />
            </button>
          )}
          <span className="text-xs px-2.5 py-0.5 rounded-full bg-emerald-50 text-[#15803D] font-medium border border-emerald-200/70">
            {t(`paymentMethods.${displayPayment}`, { defaultValue: displayPayment })}
          </span>
        </div>
      </div>

      {isEditing ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 mb-4">
          <div>
            <label className="block text-xs font-medium text-stone-500 mb-1">
              {t('confirmation.customer')}
            </label>
            <input
              type="text"
              value={editCustomer}
              onChange={(e) => setEditCustomer(e.target.value)}
              placeholder={t('confirmation.walkInCustomer')}
              className="w-full border border-stone-200 rounded-xl px-3 py-1.5 text-sm focus:ring-2 focus:ring-[#15803D] outline-none"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-stone-500 mb-1">
              {t('confirmation.paymentMethod')}
            </label>
            <select
              value={editPayment}
              onChange={(e) => setEditPayment(e.target.value)}
              className="w-full border border-stone-200 rounded-xl px-3 py-1.5 text-sm focus:ring-2 focus:ring-[#15803D] outline-none"
            >
              <option value="cash">{t('paymentMethods.cash')}</option>
              <option value="upi">{t('paymentMethods.upi')}</option>
              <option value="card">{t('paymentMethods.card')}</option>
              <option value="credit">{t('paymentMethods.credit')}</option>
            </select>
          </div>
        </div>
      ) : (
        <p className="text-sm text-stone-500 mb-3">
          {t('confirmation.customer')}:{' '}
          <span className="font-semibold text-[#1A2421]">
            {displayCustomer || t('confirmation.walkInCustomer')}
          </span>
        </p>
      )}

      <div className="overflow-x-auto mb-3">
        <table className="w-full text-sm">
          <thead>
            <tr className="text-left text-xs text-stone-500 border-b border-stone-100">
              <th className="pb-2 font-medium">{t('confirmation.product')}</th>
              <th className="pb-2 text-right font-medium">{t('confirmation.quantity')}</th>
              {isEditing && (
                <th className="pb-2 text-right font-medium">{t('confirmation.priceInr')}</th>
              )}
              {isEditing && editItems.length > 1 && <th className="pb-2 w-8" />}
            </tr>
          </thead>
          <tbody>
            {displayItems.map((item, i) => {
              const overStock =
                item.available_stock !== null && item.quantity > item.available_stock;
              const localizedUnit = getLocalizedUnit(item.unit, t);
              return (
                <tr key={i} className="border-b border-stone-50">
                  <td className="py-2 text-[#1A2421] font-medium">
                    <div>{getLocalizedProductName(item.product_name, t)}</div>
                    {overStock && (
                      <div className="text-[11px] text-red-600 font-normal">
                        {t('confirmation.onlyAvailable', {
                          qty: formatQuantity(item.available_stock!),
                          unit: localizedUnit,
                        })}
                      </div>
                    )}
                  </td>
                  <td className="py-2 text-right">
                    {isEditing ? (
                      <div className="inline-flex items-center gap-1 justify-end">
                        <input
                          type="number"
                          min="0.1"
                          step="any"
                          value={item.quantity}
                          onChange={(e) => handleItemChange(i, 'quantity', e.target.value)}
                          className={`w-16 text-right border rounded-lg px-1.5 py-0.5 text-sm ${
                            overStock ? 'border-red-400 bg-red-50' : 'border-stone-200'
                          }`}
                        />
                        <span className="text-xs text-stone-500">{localizedUnit}</span>
                      </div>
                    ) : (
                      <span
                        className={`font-medium ${overStock ? 'text-red-600' : 'text-[#1A2421]'}`}
                      >
                        {formatQuantity(item.quantity)} {localizedUnit}
                        {priceAutoCalculated && item.unit_price > 0 && (
                          <span className="text-[11px] text-stone-400 font-normal ml-1.5">
                            (@ {formatCurrency(item.unit_price)})
                          </span>
                        )}
                      </span>
                    )}
                  </td>
                  {isEditing && (
                    <td className="py-2 text-right">
                      <input
                        type="number"
                        min="0"
                        step="any"
                        value={item.unit_price}
                        onChange={(e) => handleItemChange(i, 'unit_price', e.target.value)}
                        className="w-20 text-right border border-stone-200 rounded-lg px-1.5 py-0.5 text-sm"
                      />
                    </td>
                  )}
                  {isEditing && editItems.length > 1 && (
                    <td className="py-2 text-right">
                      <button
                        type="button"
                        onClick={() => handleRemoveItem(i)}
                        className="text-red-400 hover:text-red-600 p-1"
                        title={t('confirmation.removeItem')}
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </td>
                  )}
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      <div className="flex items-center justify-between mb-4 pt-2.5 border-t border-stone-100 gap-2">
        <div>
          <span className="text-sm font-semibold text-stone-600">
            {t('confirmation.totalAmount')}
          </span>
          {priceAutoCalculated && !isEditing && (
            <p className="text-[11px] font-medium text-[#15803D] mt-0.5">
              {t('confirmation.autoCalculated')}
            </p>
          )}
        </div>
        {isEditing ? (
          <div className="flex items-center gap-1">
            <span className="text-stone-500 font-bold">₹</span>
            <input
              type="number"
              min="0"
              step="any"
              value={editTotal}
              placeholder={t('confirmation.enterAmount')}
              onChange={(e) => setEditTotal(e.target.value)}
              className={`w-32 text-right border rounded-xl px-2.5 py-1 text-base font-bold text-[#1A2421] ${
                isTotalMissing ? 'border-amber-400 bg-amber-50' : 'border-stone-200'
              }`}
            />
          </div>
        ) : (
          <span className="text-lg font-bold text-[#1A2421]">
            {displayTotal !== null ? formatCurrency(displayTotal) : t('confirmation.notSpecified')}
          </span>
        )}
      </div>

      <div className="flex flex-wrap gap-2">
        <button
          type="button"
          onClick={handleConfirmClick}
          disabled={confirming || hasInvalidItem || isTotalMissing}
          className="flex-1 min-w-[140px] flex items-center justify-center gap-1.5 bg-[#15803D] hover:bg-[#166534] text-white py-2.5 px-4 rounded-xl text-sm font-semibold transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
        >
          <Check className="w-4 h-4" />
          {confirming ? t('confirmation.saving') : t('confirmation.confirmSale')}
        </button>
        <button
          type="button"
          onClick={() => setIsEditing((prev) => !prev)}
          disabled={confirming}
          className="flex items-center justify-center gap-1.5 border border-stone-200 bg-white hover:bg-stone-50 text-[#1A2421] py-2.5 px-4 rounded-xl text-sm font-medium transition-colors disabled:opacity-50"
        >
          <Pencil className="w-3.5 h-3.5" />
          {isEditing ? t('confirmation.done') : t('confirmation.edit')}
        </button>
        <button
          type="button"
          onClick={onCancel}
          disabled={confirming}
          className="flex items-center justify-center gap-1 border border-stone-200 bg-white hover:bg-stone-50 text-stone-600 py-2.5 px-3.5 rounded-xl text-sm font-medium transition-colors disabled:opacity-50"
        >
          <X className="w-4 h-4" />
          {t('confirmation.cancel')}
        </button>
      </div>
    </div>
  );
}
