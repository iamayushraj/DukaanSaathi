import { useState } from 'react';
import {
  AlertTriangle,
  ArrowRight,
  Check,
  PackagePlus,
  Pencil,
  PlusCircle,
  Trash2,
  Volume2,
  X,
} from 'lucide-react';
import { useTranslation } from 'react-i18next';
import type {
  CreateProductConfirmRequest,
  InventoryPreview,
  NewProductPreview,
  StockInConfirmRequest,
} from '../types';
import { formatCurrency, formatQuantity } from '../utils';
import {
  getLocalizedCategory,
  getLocalizedProductName,
  getLocalizedUnit,
  STANDARD_CATEGORIES,
  STANDARD_UNITS,
} from '../utils/productDisplay';

interface InventoryConfirmationCardProps {
  mode: 'ADD_STOCK' | 'CREATE_PRODUCT';
  inventoryPreview?: InventoryPreview | null;
  newProductPreview?: NewProductPreview | null;
  missingFields?: string[];
  onConfirmAddStock: (data: StockInConfirmRequest) => void;
  onConfirmAddStockBatch?: (items: StockInConfirmRequest[]) => void;
  onConfirmCreateProduct: (data: CreateProductConfirmRequest) => void;
  onCancel: () => void;
  confirming: boolean;
  onReplay?: () => void;
}

interface EditableAddRow {
  product_id: number | null;
  product_name: string;
  current_stock: number;
  unit: string;
  qtyAdded: string;
}

function parseOptionalNumber(raw: string): number | null {
  const trimmed = raw.trim();
  if (!trimmed) return null;
  const parsed = parseFloat(trimmed);
  return Number.isFinite(parsed) && parsed >= 0 ? parsed : null;
}

export default function InventoryConfirmationCard({
  mode,
  inventoryPreview,
  newProductPreview,
  missingFields = [],
  onConfirmAddStock,
  onConfirmAddStockBatch,
  onConfirmCreateProduct,
  onCancel,
  confirming,
  onReplay,
}: InventoryConfirmationCardProps) {
  const { t } = useTranslation();

  const [activeMode, setActiveMode] = useState<'ADD_STOCK' | 'CREATE_PRODUCT'>(mode);

  const initialRows: EditableAddRow[] =
    inventoryPreview?.items && inventoryPreview.items.length > 0
      ? inventoryPreview.items.map((it) => ({
          product_id: it.product_id,
          product_name: it.product_name,
          current_stock: it.current_stock ?? 0,
          unit: it.unit || 'kg',
          qtyAdded:
            it.quantity_added !== null && it.quantity_added !== undefined
              ? String(it.quantity_added)
              : '',
        }))
      : inventoryPreview
        ? [
            {
              product_id: inventoryPreview.product_id,
              product_name: inventoryPreview.product_name,
              current_stock: inventoryPreview.current_stock ?? 0,
              unit: inventoryPreview.unit || 'kg',
              qtyAdded:
                inventoryPreview.quantity_added !== null &&
                inventoryPreview.quantity_added !== undefined
                  ? String(inventoryPreview.quantity_added)
                  : '',
            },
          ]
        : [];

  const [addRows, setAddRows] = useState<EditableAddRow[]>(initialRows);

  const hasMissingCreateField =
    mode === 'CREATE_PRODUCT' &&
    (missingFields.length > 0 ||
      !newProductPreview?.name ||
      newProductPreview.quantity === null ||
      newProductPreview.quantity === undefined ||
      !newProductPreview.unit ||
      newProductPreview.selling_price === null ||
      newProductPreview.selling_price === undefined);

  const hasMissingAddField =
    mode === 'ADD_STOCK' &&
    (missingFields.length > 0 ||
      addRows.length === 0 ||
      addRows.some((r) => !r.qtyAdded.trim() || parseOptionalNumber(r.qtyAdded) === null));

  const [isEditing, setIsEditing] = useState(hasMissingCreateField || hasMissingAddField);

  const [editPurchasePrice, setEditPurchasePrice] = useState<string>(
    inventoryPreview?.purchase_price !== null && inventoryPreview?.purchase_price !== undefined
      ? String(inventoryPreview.purchase_price)
      : '',
  );
  const [editTotalCost, setEditTotalCost] = useState<string>(
    inventoryPreview?.total_purchase_amount !== null &&
      inventoryPreview?.total_purchase_amount !== undefined
      ? String(inventoryPreview.total_purchase_amount)
      : '',
  );
  const [editSupplier, setEditSupplier] = useState<string>(
    inventoryPreview?.supplier_name ?? '',
  );

  // CREATE_PRODUCT editable state
  const [newName, setNewName] = useState<string>(newProductPreview?.name ?? '');
  const [newCategory, setNewCategory] = useState<string>(
    newProductPreview?.category ?? 'General',
  );
  const [newQuantity, setNewQuantity] = useState<string>(
    newProductPreview?.quantity !== null && newProductPreview?.quantity !== undefined
      ? String(newProductPreview.quantity)
      : '',
  );
  const [newUnit, setNewUnit] = useState<string>(newProductPreview?.unit ?? 'pieces');
  const [newSellingPrice, setNewSellingPrice] = useState<string>(
    newProductPreview?.selling_price !== null && newProductPreview?.selling_price !== undefined
      ? String(newProductPreview.selling_price)
      : '',
  );
  const [newPurchasePrice, setNewPurchasePrice] = useState<string>(
    newProductPreview?.purchase_price !== null && newProductPreview?.purchase_price !== undefined
      ? String(newProductPreview.purchase_price)
      : '',
  );
  const [newMinStock, setNewMinStock] = useState<string>(
    newProductPreview?.minimum_stock !== null && newProductPreview?.minimum_stock !== undefined
      ? String(newProductPreview.minimum_stock)
      : '10',
  );

  const duplicateProduct = newProductPreview?.duplicate_product ?? null;

  const handleSwitchToExistingStock = () => {
    if (!duplicateProduct) return;
    setAddRows([
      {
        product_id: duplicateProduct.id,
        product_name: duplicateProduct.name,
        current_stock: duplicateProduct.quantity,
        unit: duplicateProduct.unit,
        qtyAdded: newQuantity || '1',
      },
    ]);
    setEditPurchasePrice(newPurchasePrice);
    setEditTotalCost('');
    setEditSupplier('');
    setActiveMode('ADD_STOCK');
    setIsEditing(false);
  };

  const primaryRow = addRows[0];
  const addProductId = primaryRow?.product_id ?? null;
  const addProductName = primaryRow?.product_name ?? '';
  const addCurrentStock = primaryRow?.current_stock ?? 0;
  const addUnit = primaryRow?.unit ?? 'kg';
  const parsedQtyAdded = primaryRow ? parseOptionalNumber(primaryRow.qtyAdded) : null;
  const computedNewStock =
    parsedQtyAdded !== null ? Math.round((addCurrentStock + parsedQtyAdded) * 100) / 100 : null;
  const parsedAddPurchasePrice = parseOptionalNumber(editPurchasePrice);
  const parsedAddTotalCost = parseOptionalNumber(editTotalCost);

  const hasUnknownAddItem = addRows.some((r) => r.product_id === null);
  const addInvalid =
    addRows.length === 0 ||
    addRows.some((r) => {
      const q = parseOptionalNumber(r.qtyAdded);
      return r.product_id === null || q === null || q <= 0;
    });

  const parsedNewQty = parseOptionalNumber(newQuantity);
  const parsedNewSelling = parseOptionalNumber(newSellingPrice);
  const parsedNewPurchase = parseOptionalNumber(newPurchasePrice);
  const parsedNewMin = parseOptionalNumber(newMinStock);

  const isUnresolvedDuplicate =
    Boolean(duplicateProduct) &&
    newName.trim().toLowerCase() === duplicateProduct!.name.trim().toLowerCase();

  const createInvalid =
    !newName.trim() ||
    !newUnit.trim() ||
    parsedNewQty === null ||
    parsedNewQty < 0 ||
    parsedNewSelling === null ||
    parsedNewSelling < 0 ||
    isUnresolvedDuplicate;

  const localizedAddName = getLocalizedProductName(addProductName, t);
  const showCanonicalAdd =
    localizedAddName && addProductName && localizedAddName !== addProductName;
  const localizedAddUnit = getLocalizedUnit(addUnit, t);

  const categoryOptions = [...STANDARD_CATEGORIES];
  if (newCategory && !categoryOptions.includes(newCategory)) {
    categoryOptions.unshift(newCategory);
  }
  const unitOptions = [...STANDARD_UNITS];
  if (newUnit && !unitOptions.includes(newUnit)) {
    unitOptions.unshift(newUnit);
  }

  const inputCls =
    'w-full border border-stone-200 rounded-xl px-3 py-1.5 text-sm text-[#1A2421] focus:ring-2 focus:ring-[#15803D] focus:border-transparent outline-none bg-white';

  const handleConfirm = () => {
    if (activeMode === 'ADD_STOCK') {
      if (addInvalid) return;
      if (addRows.length > 1 && onConfirmAddStockBatch) {
        const batch: StockInConfirmRequest[] = addRows.map((row, idx) => ({
          product_id: row.product_id as number,
          quantity: parseOptionalNumber(row.qtyAdded) as number,
          unit: row.unit,
          purchase_price: null,
          total_purchase_amount: idx === 0 ? parsedAddTotalCost : null,
          supplier_name: editSupplier.trim() || null,
        }));
        onConfirmAddStockBatch(batch);
        return;
      }
      if (addProductId === null || parsedQtyAdded === null) return;
      onConfirmAddStock({
        product_id: addProductId,
        quantity: parsedQtyAdded,
        unit: addUnit,
        purchase_price: parsedAddPurchasePrice,
        total_purchase_amount: parsedAddTotalCost,
        supplier_name: editSupplier.trim() || null,
      });
    } else {
      if (createInvalid || parsedNewQty === null || parsedNewSelling === null) return;
      onConfirmCreateProduct({
        name: newName.trim(),
        category: newCategory.trim() || 'General',
        quantity: parsedNewQty,
        unit: newUnit.trim(),
        selling_price: parsedNewSelling,
        purchase_price: parsedNewPurchase,
        minimum_stock: parsedNewMin ?? 10,
      });
    }
  };

  return (
    <div className="bg-white rounded-2xl shadow-sm border border-emerald-200/80 p-5 max-w-xl w-full text-left space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          {activeMode === 'ADD_STOCK' ? (
            <PackagePlus className="w-5 h-5 text-[#15803D]" />
          ) : (
            <PlusCircle className="w-5 h-5 text-[#15803D]" />
          )}
          <h3 className="text-base font-bold text-[#1A2421]">
            {activeMode === 'ADD_STOCK'
              ? t('inventoryConfirmation.addStockTitle')
              : t('inventoryConfirmation.createProductTitle')}
          </h3>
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
          <span
            className={`text-xs px-2.5 py-0.5 rounded-full font-semibold border ${
              activeMode === 'ADD_STOCK'
                ? 'bg-emerald-50 text-[#15803D] border-emerald-200/70'
                : 'bg-orange-50 text-[#EA580C] border-orange-200/70'
            }`}
          >
            {activeMode === 'ADD_STOCK'
              ? t('inventoryConfirmation.addStockBadge')
              : t('inventoryConfirmation.createProductBadge')}
          </span>
        </div>
      </div>

      {/* ADD_STOCK Body */}
      {activeMode === 'ADD_STOCK' && (
        <div className="space-y-3">
          {hasUnknownAddItem && (
            <div className="bg-amber-50 border border-amber-200 rounded-xl p-3 flex items-start gap-2.5 text-xs text-amber-900">
              <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
              <span>{t('inventoryConfirmation.productNotFound')}</span>
            </div>
          )}

          {addRows.length > 1 ? (
            <div className="space-y-2">
              {addRows.map((row, idx) => {
                const rowQty = parseOptionalNumber(row.qtyAdded);
                const rowNew =
                  rowQty !== null ? Math.round((row.current_stock + rowQty) * 100) / 100 : null;
                const locName = getLocalizedProductName(row.product_name, t);
                const locUnit = getLocalizedUnit(row.unit, t);
                return (
                  <div
                    key={`${row.product_name}-${idx}`}
                    className="bg-[#F8F7F2] rounded-xl p-3 border border-stone-200/70 flex flex-wrap items-center justify-between gap-2"
                  >
                    <div className="min-w-0">
                      <p className="text-sm font-bold text-[#1A2421] truncate">
                        {locName || row.product_name}
                      </p>
                      <p className="text-[11px] text-stone-500">
                        {t('inventoryConfirmation.currentStock')}: {formatQuantity(row.current_stock)} {locUnit}
                        {rowNew !== null && (
                          <span className="text-[#0B3B2C] font-semibold">
                            {' → '}
                            {formatQuantity(rowNew)} {locUnit}
                          </span>
                        )}
                      </p>
                    </div>
                    <div className="flex items-center gap-2 shrink-0">
                      {isEditing ? (
                        <div className="flex items-center gap-1">
                          <input
                            type="number"
                            min="0.01"
                            step="any"
                            value={row.qtyAdded}
                            onChange={(e) => {
                              const val = e.target.value;
                              setAddRows((prev) =>
                                prev.map((r, rIdx) => (rIdx === idx ? { ...r, qtyAdded: val } : r)),
                              );
                            }}
                            className="w-20 border border-emerald-300 rounded-lg px-2 py-1 text-sm font-bold text-[#1A2421] bg-white outline-none focus:ring-2 focus:ring-[#15803D]"
                          />
                          <span className="text-xs text-stone-600">{locUnit}</span>
                        </div>
                      ) : (
                        <span className="text-sm font-bold text-[#15803D] bg-emerald-50 border border-emerald-200/70 px-2.5 py-1 rounded-lg">
                          +{rowQty !== null ? formatQuantity(rowQty) : '—'} {locUnit}
                        </span>
                      )}
                      {isEditing && addRows.length > 1 && (
                        <button
                          type="button"
                          onClick={() =>
                            setAddRows((prev) => prev.filter((_, rIdx) => rIdx !== idx))
                          }
                          className="p-1.5 rounded-lg text-stone-400 hover:text-red-600 hover:bg-red-50"
                          title={t('confirmation.removeItem')}
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          ) : (
            <>
              {/* Product Name */}
              <div className="bg-[#F8F7F2] rounded-xl p-3.5 border border-stone-200/70">
                <p className="text-[11px] font-medium text-stone-500 uppercase tracking-wide">
                  {t('inventoryConfirmation.productName')}
                </p>
                <p className="text-base font-bold text-[#1A2421] mt-0.5">
                  {localizedAddName || '—'}
                  {showCanonicalAdd && (
                    <span className="ml-1.5 text-xs font-medium text-stone-500">
                      ({addProductName})
                    </span>
                  )}
                </p>
              </div>

              {/* Stock Comparison Strip */}
              <div className="grid grid-cols-3 gap-2.5">
                <div className="bg-[#F8F7F2] rounded-xl p-3 border border-stone-200/60">
                  <p className="text-[11px] text-stone-500">{t('inventoryConfirmation.currentStock')}</p>
                  <p className="text-sm font-bold text-[#1A2421] mt-0.5">
                    {formatQuantity(addCurrentStock)} {localizedAddUnit}
                  </p>
                </div>
                <div className="bg-emerald-50/70 rounded-xl p-3 border border-emerald-200/70">
                  <p className="text-[11px] text-[#15803D] font-medium">
                    {t('inventoryConfirmation.quantityAdded')}
                  </p>
                  {isEditing ? (
                    <div className="flex items-center gap-1 mt-0.5">
                      <input
                        type="number"
                        min="0.01"
                        step="any"
                        value={primaryRow?.qtyAdded ?? ''}
                        placeholder={t('inventoryConfirmation.quantityPlaceholder')}
                        onChange={(e) => {
                          const val = e.target.value;
                          setAddRows((prev) =>
                            prev.map((r, rIdx) => (rIdx === 0 ? { ...r, qtyAdded: val } : r)),
                          );
                        }}
                        className="w-20 border border-emerald-300 rounded-lg px-2 py-0.5 text-sm font-bold text-[#1A2421] bg-white outline-none focus:ring-2 focus:ring-[#15803D]"
                      />
                      <span className="text-xs text-stone-600">{localizedAddUnit}</span>
                    </div>
                  ) : (
                    <p className="text-sm font-bold text-[#15803D] mt-0.5">
                      +{parsedQtyAdded !== null ? formatQuantity(parsedQtyAdded) : '—'}{' '}
                      {localizedAddUnit}
                    </p>
                  )}
                </div>
                <div className="bg-[#0B3B2C] text-white rounded-xl p-3">
                  <p className="text-[11px] text-emerald-200">{t('inventoryConfirmation.newStock')}</p>
                  <p className="text-sm font-bold mt-0.5">
                    {computedNewStock !== null ? formatQuantity(computedNewStock) : '—'}{' '}
                    {localizedAddUnit}
                  </p>
                </div>
              </div>
            </>
          )}

          {/* Purchase Cost & Supplier */}
          {isEditing ? (
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 pt-1">
              <div>
                <label className="block text-xs font-medium text-stone-500 mb-1">
                  {t('inventoryConfirmation.unitPricePurchase')}
                </label>
                <input
                  type="number"
                  min="0"
                  step="any"
                  value={editPurchasePrice}
                  placeholder={t('inventoryConfirmation.costPlaceholder')}
                  onChange={(e) => setEditPurchasePrice(e.target.value)}
                  className={inputCls}
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-stone-500 mb-1">
                  {t('inventoryConfirmation.totalPurchaseCost')}
                </label>
                <input
                  type="number"
                  min="0"
                  step="any"
                  value={editTotalCost}
                  placeholder={t('inventoryConfirmation.costPlaceholder')}
                  onChange={(e) => setEditTotalCost(e.target.value)}
                  className={inputCls}
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-stone-500 mb-1">
                  {t('inventoryConfirmation.supplierName')}
                </label>
                <input
                  type="text"
                  value={editSupplier}
                  placeholder={t('inventoryConfirmation.supplierPlaceholder')}
                  onChange={(e) => setEditSupplier(e.target.value)}
                  className={inputCls}
                />
              </div>
            </div>
          ) : (
            (parsedAddPurchasePrice !== null ||
              parsedAddTotalCost !== null ||
              editSupplier.trim() ||
              inventoryPreview?.purchase_date) && (
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 pt-1 text-xs">
                {parsedAddPurchasePrice !== null && (
                  <div className="bg-[#F8F7F2] rounded-xl p-2.5 border border-stone-200/60">
                    <span className="text-stone-500 block">
                      {t('inventoryConfirmation.unitPricePurchase')}
                    </span>
                    <span className="font-semibold text-[#1A2421]">
                      {formatCurrency(parsedAddPurchasePrice)}/{localizedAddUnit}
                    </span>
                  </div>
                )}
                {parsedAddTotalCost !== null && (
                  <div className="bg-[#F8F7F2] rounded-xl p-2.5 border border-stone-200/60">
                    <span className="text-stone-500 block">
                      {t('inventoryConfirmation.totalPurchaseCost')}
                    </span>
                    <span className="font-semibold text-[#1A2421]">
                      {formatCurrency(parsedAddTotalCost)}
                    </span>
                  </div>
                )}
                {editSupplier.trim() && (
                  <div className="bg-[#F8F7F2] rounded-xl p-2.5 border border-stone-200/60">
                    <span className="text-stone-500 block">
                      {t('inventoryConfirmation.supplierName')}
                    </span>
                    <span className="font-semibold text-[#1A2421]">{editSupplier.trim()}</span>
                  </div>
                )}
                {inventoryPreview?.purchase_date && (
                  <div className="bg-[#F8F7F2] rounded-xl p-2.5 border border-stone-200/60">
                    <span className="text-stone-500 block">
                      {t('inventoryConfirmation.purchaseDate')}
                    </span>
                    <span className="font-semibold text-[#1A2421]">
                      {inventoryPreview.purchase_date}
                    </span>
                  </div>
                )}
              </div>
            )
          )}
        </div>
      )}

      {/* CREATE_PRODUCT Body */}
      {activeMode === 'CREATE_PRODUCT' && (
        <div className="space-y-3">
          {duplicateProduct && (
            <div className="bg-amber-50 border border-amber-200 rounded-xl p-3.5 space-y-2.5">
              <div className="flex items-start gap-2.5 text-xs text-amber-900">
                <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
                <div>
                  <p className="font-bold">
                    {t('inventoryConfirmation.duplicateTitle', {
                      name: getLocalizedProductName(duplicateProduct.name, t),
                    })}
                  </p>
                  <p className="mt-0.5 text-amber-800">
                    {t('inventoryConfirmation.duplicateDesc', {
                      qty: formatQuantity(duplicateProduct.quantity),
                      unit: getLocalizedUnit(duplicateProduct.unit, t),
                    })}
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={handleSwitchToExistingStock}
                disabled={confirming}
                className="w-full inline-flex items-center justify-center gap-1.5 bg-[#FF8A1E] hover:bg-[#ea7a10] text-white py-2 px-3.5 rounded-xl text-xs font-semibold transition-colors shadow-2xs"
              >
                <span>{t('inventoryConfirmation.addStockInstead')}</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </button>
            </div>
          )}

          {isEditing ? (
            <div className="space-y-3">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-stone-500 mb-1">
                    {t('inventoryConfirmation.productName')}
                  </label>
                  <input
                    type="text"
                    value={newName}
                    placeholder={t('inventoryConfirmation.productNamePlaceholder')}
                    onChange={(e) => setNewName(e.target.value)}
                    className={inputCls}
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-stone-500 mb-1">
                    {t('inventoryConfirmation.category')}
                  </label>
                  <select
                    value={newCategory}
                    onChange={(e) => setNewCategory(e.target.value)}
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

              <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
                <div>
                  <label className="block text-xs font-medium text-stone-500 mb-1">
                    {t('inventoryConfirmation.initialQuantity')}
                  </label>
                  <input
                    type="number"
                    min="0"
                    step="any"
                    value={newQuantity}
                    onChange={(e) => setNewQuantity(e.target.value)}
                    className={inputCls}
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-stone-500 mb-1">
                    {t('inventoryConfirmation.unit')}
                  </label>
                  <select
                    value={newUnit}
                    onChange={(e) => setNewUnit(e.target.value)}
                    className={inputCls}
                  >
                    {unitOptions.map((u) => (
                      <option key={u} value={u}>
                        {getLocalizedUnit(u, t)}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="col-span-2 sm:col-span-1">
                  <label className="block text-xs font-medium text-stone-500 mb-1">
                    {t('inventoryConfirmation.minimumStock')}
                  </label>
                  <input
                    type="number"
                    min="0"
                    step="any"
                    value={newMinStock}
                    onChange={(e) => setNewMinStock(e.target.value)}
                    className={inputCls}
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-stone-500 mb-1">
                    {t('inventoryConfirmation.sellingPrice')}
                  </label>
                  <input
                    type="number"
                    min="0"
                    step="any"
                    value={newSellingPrice}
                    onChange={(e) => setNewSellingPrice(e.target.value)}
                    className={inputCls}
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-stone-500 mb-1">
                    {t('inventoryConfirmation.purchasePrice')}
                  </label>
                  <input
                    type="number"
                    min="0"
                    step="any"
                    value={newPurchasePrice}
                    placeholder={t('inventoryConfirmation.costPlaceholder')}
                    onChange={(e) => setNewPurchasePrice(e.target.value)}
                    className={inputCls}
                  />
                </div>
              </div>
            </div>
          ) : (
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5 text-xs">
              <div className="bg-[#F8F7F2] rounded-xl p-3 border border-stone-200/60 col-span-2 sm:col-span-1">
                <span className="text-stone-500 block">
                  {t('inventoryConfirmation.productName')}
                </span>
                <span className="text-sm font-bold text-[#1A2421] mt-0.5 block">
                  {newName.trim() || '—'}
                </span>
              </div>
              <div className="bg-[#F8F7F2] rounded-xl p-3 border border-stone-200/60">
                <span className="text-stone-500 block">{t('inventoryConfirmation.category')}</span>
                <span className="text-sm font-semibold text-[#1A2421] mt-0.5 block">
                  {getLocalizedCategory(newCategory, t)}
                </span>
              </div>
              <div className="bg-[#F8F7F2] rounded-xl p-3 border border-stone-200/60">
                <span className="text-stone-500 block">
                  {t('inventoryConfirmation.initialQuantity')}
                </span>
                <span className="text-sm font-bold text-[#15803D] mt-0.5 block">
                  {parsedNewQty !== null ? formatQuantity(parsedNewQty) : '—'}{' '}
                  {getLocalizedUnit(newUnit, t)}
                </span>
              </div>
              <div className="bg-[#F8F7F2] rounded-xl p-3 border border-stone-200/60">
                <span className="text-stone-500 block">
                  {t('inventoryConfirmation.sellingPrice')}
                </span>
                <span className="text-sm font-bold text-[#1A2421] mt-0.5 block">
                  {parsedNewSelling !== null
                    ? `${formatCurrency(parsedNewSelling)}/${getLocalizedUnit(newUnit, t)}`
                    : t('inventoryConfirmation.notProvided')}
                </span>
              </div>
              {parsedNewPurchase !== null && (
                <div className="bg-[#F8F7F2] rounded-xl p-3 border border-stone-200/60">
                  <span className="text-stone-500 block">
                    {t('inventoryConfirmation.purchasePrice')}
                  </span>
                  <span className="text-sm font-semibold text-[#1A2421] mt-0.5 block">
                    {formatCurrency(parsedNewPurchase)}/{getLocalizedUnit(newUnit, t)}
                  </span>
                </div>
              )}
              <div className="bg-[#F8F7F2] rounded-xl p-3 border border-stone-200/60">
                <span className="text-stone-500 block">
                  {t('inventoryConfirmation.minimumStock')}
                </span>
                <span className="text-sm font-semibold text-[#1A2421] mt-0.5 block">
                  {parsedNewMin !== null ? formatQuantity(parsedNewMin) : '10'}{' '}
                  {getLocalizedUnit(newUnit, t)}
                </span>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Action Buttons */}
      <div className="flex flex-wrap gap-2 pt-1">
        <button
          type="button"
          onClick={handleConfirm}
          disabled={confirming || (activeMode === 'ADD_STOCK' ? addInvalid : createInvalid)}
          className="flex-1 min-w-[150px] flex items-center justify-center gap-1.5 bg-[#15803D] hover:bg-[#166534] text-white py-2.5 px-4 rounded-xl text-sm font-semibold transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
        >
          <Check className="w-4 h-4" />
          {confirming
            ? t('inventoryConfirmation.saving')
            : activeMode === 'ADD_STOCK'
              ? t('inventoryConfirmation.confirmAddStock')
              : t('inventoryConfirmation.confirmCreateProduct')}
        </button>
        <button
          type="button"
          onClick={() => setIsEditing((prev) => !prev)}
          disabled={confirming}
          className="flex items-center justify-center gap-1.5 border border-stone-200 bg-white hover:bg-stone-50 text-[#1A2421] py-2.5 px-4 rounded-xl text-sm font-medium transition-colors disabled:opacity-50"
        >
          <Pencil className="w-3.5 h-3.5" />
          {isEditing ? t('inventoryConfirmation.done') : t('inventoryConfirmation.edit')}
        </button>
        <button
          type="button"
          onClick={onCancel}
          disabled={confirming}
          className="flex items-center justify-center gap-1 border border-stone-200 bg-white hover:bg-stone-50 text-stone-600 py-2.5 px-3.5 rounded-xl text-sm font-medium transition-colors disabled:opacity-50"
        >
          <X className="w-4 h-4" />
          {t('inventoryConfirmation.cancel')}
        </button>
      </div>
    </div>
  );
}
