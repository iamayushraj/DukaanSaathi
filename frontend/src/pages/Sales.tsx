import { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { ArrowLeft, Download, MoreHorizontal, Plus, Search, ShoppingBag } from 'lucide-react';
import { api } from '../services/api';
import { useApi } from '../hooks/useApi';
import type { Sale } from '../types';
import {
  downloadCsv,
  formatCurrency,
  formatDate,
  formatQuantity,
  getLocaleForAppLanguage,
  toNumber,
} from '../utils';
import { getLocalizedProductName } from '../utils/productDisplay';
import LoadingSpinner from '../components/LoadingSpinner';

type SalesTab = 'all' | 'today' | 'week' | 'month';

function parseUtcDate(dateStr: string | null): Date | null {
  if (!dateStr) return null;
  const normalized = dateStr.endsWith('Z') || dateStr.includes('+') ? dateStr : `${dateStr}Z`;
  const d = new Date(normalized);
  return Number.isNaN(d.getTime()) ? null : d;
}

export default function Sales() {
  const { t, i18n } = useTranslation();
  const locale = getLocaleForAppLanguage(i18n.language);
  const [tab, setTab] = useState<SalesTab>('all');
  const [search, setSearch] = useState('');
  const [selectedSale, setSelectedSale] = useState<Sale | null>(null);
  const { data: sales, loading, error, execute } = useApi<Sale[]>();

  useEffect(() => {
    const apiFilter = tab === 'today' ? 'today' : 'all';
    execute(() => api.getSales(apiFilter));
  }, [tab, execute]);

  const filteredSales = useMemo(() => {
    if (!sales) return [];
    let list = sales;
    if (tab === 'week' || tab === 'month') {
      const now = new Date();
      const cutoff = new Date(now);
      if (tab === 'week') cutoff.setDate(now.getDate() - 7);
      if (tab === 'month') cutoff.setDate(now.getDate() - 30);

      list = sales.filter((s) => {
        const d = parseUtcDate(s.created_at);
        return d ? d >= cutoff : true;
      });
    }

    const q = search.trim().toLowerCase();
    if (!q) return list;

    return list.filter((s) => {
      const code = `#s${1000 + s.id}`;
      const customer = (s.customer_name || t('sales.walkIn')).toLowerCase();
      const itemsMatch = s.items.some((i) =>
        (i.product_name || '').toLowerCase().includes(q) ||
        getLocalizedProductName(i.product_name, t).toLowerCase().includes(q),
      );
      return code.includes(q) || String(s.id) === q || customer.includes(q) || itemsMatch;
    });
  }, [sales, tab, search, t]);

  const handleExportCsv = () => {
    if (!filteredSales.length) return;
    downloadCsv(
      `dukaansaathi-sales-${tab}.csv`,
      ['Sale ID', 'Customer', 'Items', 'Amount (INR)', 'Payment', 'Status', 'Date'],
      filteredSales.map((s) => [
        `#S${1000 + s.id}`,
        s.customer_name || 'Walk-in',
        s.items.map((i) => `${i.product_name || i.product_id} (${i.quantity})`).join('; '),
        toNumber(s.total_amount),
        s.payment_method,
        s.status,
        s.created_at ?? '',
      ]),
    );
  };

  if (selectedSale) {
    return (
      <div className="max-w-4xl mx-auto space-y-5">
        <button
          type="button"
          onClick={() => setSelectedSale(null)}
          className="inline-flex items-center gap-1.5 text-sm font-semibold text-[#1A2421] hover:text-[#15803D] transition-colors"
        >
          <ArrowLeft className="w-4 h-4" />
          {t('sales.detailsTitle')}
        </button>

        <div className="bg-white rounded-2xl border border-stone-200/70 shadow-2xs p-6 space-y-6">
          <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-stone-100">
            <div className="flex items-center gap-3">
              <div className="w-11 h-11 rounded-xl bg-emerald-50 text-[#15803D] flex items-center justify-center">
                <ShoppingBag className="w-5 h-5" />
              </div>
              <div>
                <h2 className="text-lg font-bold text-[#1A2421]">
                  {t('sales.saleCode', { code: 1000 + selectedSale.id })}
                </h2>
                <p className="text-xs text-stone-500">
                  {formatDate(selectedSale.created_at, locale)}
                </p>
              </div>
            </div>

            <span className="px-3 py-1 rounded-full text-xs font-semibold bg-emerald-50 text-[#15803D] border border-emerald-200/70">
              {t(`saleStatus.${selectedSale.status}`, { defaultValue: selectedSale.status })}
            </span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 pb-5 border-b border-stone-100">
            <div>
              <p className="text-xs text-stone-500">{t('sales.customerLabel')}</p>
              <p className="text-sm font-bold text-[#1A2421] mt-1">
                {selectedSale.customer_name || t('confirmation.walkInCustomer')}
              </p>
            </div>
            <div>
              <p className="text-xs text-stone-500">{t('sales.paymentMethodLabel')}</p>
              <p className="text-sm font-bold text-[#1A2421] mt-1">
                {t(`paymentMethods.${selectedSale.payment_method}`, {
                  defaultValue: selectedSale.payment_method,
                })}
              </p>
            </div>
            <div>
              <p className="text-xs text-stone-500">{t('sales.totalAmountLabel')}</p>
              <p className="text-lg font-bold text-[#1A2421] mt-0.5">
                {formatCurrency(selectedSale.total_amount)}
              </p>
            </div>
          </div>

          <div>
            <h3 className="text-sm font-bold text-[#1A2421] mb-3">{t('sales.itemsHeading')}</h3>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-left text-xs font-medium text-stone-400 border-b border-stone-100">
                    <th className="pb-2.5 pr-4">{t('sales.productCol')}</th>
                    <th className="pb-2.5 pr-4 text-right">{t('sales.quantityCol')}</th>
                    <th className="pb-2.5 pr-4 text-right">{t('sales.unitPriceCol')}</th>
                    <th className="pb-2.5 text-right">{t('sales.subtotalCol')}</th>
                  </tr>
                </thead>
                <tbody>
                  {selectedSale.items.map((item) => (
                    <tr key={item.id} className="border-b border-stone-50 last:border-b-0">
                      <td className="py-3 pr-4 font-medium text-[#1A2421]">
                        {item.product_name
                          ? getLocalizedProductName(item.product_name, t)
                          : t('transactions.productFallback', { id: item.product_id })}
                      </td>
                      <td className="py-3 pr-4 text-right text-stone-600">
                        {formatQuantity(item.quantity)}
                      </td>
                      <td className="py-3 pr-4 text-right text-stone-600">
                        {formatCurrency(item.unit_price)}
                      </td>
                      <td className="py-3 text-right font-semibold text-[#1A2421]">
                        {formatCurrency(item.subtotal)}
                      </td>
                    </tr>
                  ))}
                </tbody>
                <tfoot>
                  <tr className="border-t border-stone-200">
                    <td colSpan={3} className="pt-3 pr-4 font-bold text-[#1A2421]">
                      {t('sales.totalRow')}
                    </td>
                    <td className="pt-3 text-right font-bold text-base text-[#1A2421]">
                      {formatCurrency(selectedSale.total_amount)}
                    </td>
                  </tr>
                </tfoot>
              </table>
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-6xl mx-auto space-y-5">
      {/* Filter Pills + Record Sale */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="inline-flex flex-wrap items-center gap-1.5 bg-white p-1.5 rounded-xl border border-stone-200/70 shadow-2xs">
          {(['all', 'today', 'week', 'month'] as const).map((id) => (
            <button
              key={id}
              type="button"
              onClick={() => setTab(id)}
              className={`px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-colors ${
                tab === id
                  ? 'bg-[#15803D] text-white shadow-2xs'
                  : 'text-stone-600 hover:bg-stone-100'
              }`}
            >
              {t(`sales.tabs.${id}`)}
            </button>
          ))}
        </div>

        <div className="flex items-center gap-2.5 flex-wrap">
          <div className="relative">
            <Search className="w-4 h-4 text-stone-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder={t('sales.searchPlaceholder')}
              className="bg-white border border-stone-200/80 rounded-xl pl-9 pr-3.5 py-2 text-xs text-[#1A2421] outline-none focus:ring-2 focus:ring-[#15803D] w-56 sm:w-64"
            />
          </div>
          {filteredSales.length > 0 && (
            <button
              type="button"
              onClick={handleExportCsv}
              className="inline-flex items-center gap-1.5 bg-white hover:bg-stone-50 border border-stone-200/80 text-stone-700 px-3.5 py-2 rounded-xl text-xs font-semibold shadow-2xs transition-colors"
            >
              <Download className="w-3.5 h-3.5 text-[#15803D]" />
              {t('sales.exportCsv')}
            </button>
          )}
          <Link
            to="/voice"
            className="inline-flex items-center gap-1.5 bg-[#15803D] hover:bg-[#166534] text-white px-4 py-2 rounded-xl text-sm font-semibold shadow-xs transition-colors"
          >
            <Plus className="w-4 h-4" />
            {t('sales.recordSale')}
          </Link>
        </div>
      </div>

      {loading && <LoadingSpinner />}

      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 rounded-2xl p-4 text-sm">
          {t('sales.loadError', { error })}
        </div>
      )}

      {!loading && sales && (
        <div className="bg-white rounded-2xl border border-stone-200/70 shadow-2xs overflow-hidden">
          {filteredSales.length === 0 ? (
            <p className="text-stone-400 text-sm py-12 text-center">{t('sales.empty')}</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead className="bg-[#F8F7F2]/80 border-b border-stone-100 text-xs font-semibold text-stone-500">
                  <tr>
                    <th className="text-left py-3.5 px-4">{t('sales.table.id')}</th>
                    <th className="text-left py-3.5 px-4">{t('sales.table.customer')}</th>
                    <th className="text-left py-3.5 px-4">{t('sales.table.items')}</th>
                    <th className="text-right py-3.5 px-4">{t('sales.table.amount')}</th>
                    <th className="text-left py-3.5 px-4">{t('sales.table.payment')}</th>
                    <th className="text-left py-3.5 px-4">{t('sales.table.dateTime')}</th>
                    <th className="text-right py-3.5 px-4">{t('sales.table.actions')}</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredSales.map((sale) => {
                    const itemsText =
                      sale.items
                        .map(
                          (i) =>
                            `${
                              i.product_name
                                ? getLocalizedProductName(i.product_name, t)
                                : `#${i.product_id}`
                            } (${formatQuantity(toNumber(i.quantity))})`,
                        )
                        .join(', ') || '—';

                    return (
                      <tr
                        key={sale.id}
                        onClick={() => setSelectedSale(sale)}
                        className="border-b border-stone-50 last:border-b-0 hover:bg-stone-50/70 cursor-pointer transition-colors"
                      >
                        <td className="py-3.5 px-4 text-xs font-medium text-stone-500 whitespace-nowrap">
                          #S{1000 + sale.id}
                        </td>
                        <td className="py-3.5 px-4 font-semibold text-[#1A2421] whitespace-nowrap">
                          {sale.customer_name || t('sales.walkIn')}
                        </td>
                        <td className="py-3.5 px-4 text-stone-600 max-w-xs truncate">
                          {itemsText}
                        </td>
                        <td className="py-3.5 px-4 text-right font-bold text-[#1A2421] whitespace-nowrap">
                          {formatCurrency(sale.total_amount)}
                        </td>
                        <td className="py-3.5 px-4">
                          <span className="px-2.5 py-0.5 bg-stone-100 text-stone-700 rounded-md text-xs font-medium">
                            {t(`paymentMethods.${sale.payment_method}`, {
                              defaultValue: sale.payment_method,
                            })}
                          </span>
                        </td>
                        <td className="py-3.5 px-4 text-stone-500 text-xs whitespace-nowrap">
                          {formatDate(sale.created_at, locale)}
                        </td>
                        <td className="py-3.5 px-4 text-right text-stone-400">
                          <button
                            type="button"
                            onClick={(e) => {
                              e.stopPropagation();
                              setSelectedSale(sale);
                            }}
                            className="p-1 rounded-lg hover:bg-stone-100 hover:text-[#15803D]"
                            title={t('sales.viewDetails')}
                          >
                            <MoreHorizontal className="w-4 h-4" />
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
    </div>
  );
}
