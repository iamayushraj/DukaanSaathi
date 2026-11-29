import { useEffect } from 'react';
import { Phone, Sparkles, User } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { api } from '../services/api';
import { useApi } from '../hooks/useApi';
import type { Customer } from '../types';
import { formatCurrency, formatDate, getLocaleForAppLanguage, toNumber } from '../utils';
import LoadingSpinner from '../components/LoadingSpinner';

export default function Customers() {
  const { t, i18n } = useTranslation();
  const locale = getLocaleForAppLanguage(i18n.language);
  const { data: customers, loading, error, execute } = useApi<Customer[]>();

  useEffect(() => {
    execute(() => api.getCustomers());
  }, [execute]);

  return (
    <div className="max-w-5xl mx-auto space-y-5">
      {loading && <LoadingSpinner />}

      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 rounded-2xl p-4 text-sm">
          {t('customers.loadError', { error })}
        </div>
      )}

      {customers && (
        <div className="bg-white rounded-2xl border border-stone-200/70 shadow-2xs overflow-hidden">
          {customers.length === 0 ? (
            <p className="text-stone-400 text-sm py-10 text-center">{t('customers.empty')}</p>
          ) : (
            <div className="divide-y divide-stone-100">
              {customers.map((c) => {
                const orders = c.total_orders ?? 0;
                const spent = toNumber(c.total_spent);
                return (
                  <div
                    key={c.id}
                    className="p-4 flex flex-wrap items-center justify-between hover:bg-stone-50/70 transition-colors gap-3"
                  >
                    <div className="flex items-center gap-3 min-w-0">
                      <div className="w-9 h-9 rounded-full bg-emerald-50 text-[#15803D] flex items-center justify-center shrink-0">
                        <User className="w-4 h-4" />
                      </div>
                      <div className="min-w-0">
                        <p className="font-semibold text-sm text-[#1A2421] truncate">{c.name}</p>
                        <p className="text-xs text-stone-500 flex items-center gap-1 mt-0.5">
                          <Phone className="w-3 h-3 shrink-0" />
                          <span>{c.phone_number || t('customers.phoneNotAdded')}</span>
                        </p>
                      </div>
                    </div>

                    <div className="flex items-center gap-3 sm:gap-5 shrink-0">
                      <div className="text-right">
                        <p className="text-sm font-bold text-[#1A2421]">{formatCurrency(spent)}</p>
                        <p className="text-[11px] text-stone-500">
                          {t('customers.ordersCount', { count: orders })}
                        </p>
                      </div>
                      <span className="text-xs text-stone-400 hidden sm:inline">
                        {c.last_purchase_at
                          ? t('customers.lastOrder', {
                              date: formatDate(c.last_purchase_at, locale),
                            })
                          : t('customers.addedOn', { date: formatDate(c.created_at, locale) })}
                      </span>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}

      <div className="bg-emerald-50/60 border border-emerald-200/70 rounded-2xl p-5 flex items-start gap-3">
        <Sparkles className="w-5 h-5 text-[#15803D] shrink-0 mt-0.5" />
        <div className="text-sm">
          <p className="font-bold text-[#1A2421]">{t('customers.comingSoonTitle')}</p>
          <p className="text-stone-600 mt-0.5 text-xs">{t('customers.comingSoonDesc')}</p>
        </div>
      </div>
    </div>
  );
}
