import { useTranslation } from 'react-i18next';
import type { DashboardTransaction, Sale } from '../types';
import { formatCurrency, formatDate, formatTimeOnly, getLocaleForAppLanguage } from '../utils';
import {
  getLocalizedProductName,
  localizeProductSummary,
} from '../utils/productDisplay';

interface TransactionTableProps {
  transactions: (Sale | DashboardTransaction)[];
  compact?: boolean;
}

function isSale(tx: Sale | DashboardTransaction): tx is Sale {
  return 'total_amount' in tx;
}

export default function TransactionTable({ transactions, compact = false }: TransactionTableProps) {
  const { t, i18n } = useTranslation();
  const locale = getLocaleForAppLanguage(i18n.language);

  if (transactions.length === 0) {
    return <p className="text-stone-400 text-sm py-8 text-center">{t('transactions.empty')}</p>;
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="text-left text-xs font-medium text-stone-400 border-b border-stone-100">
            <th className="pb-2.5 pr-4">{compact ? t('transactions.time') : t('transactions.id')}</th>
            <th className="pb-2.5 pr-4">{t('transactions.customer')}</th>
            <th className="pb-2.5 pr-4">{t('transactions.items')}</th>
            <th className="pb-2.5 pr-4 text-right">{t('transactions.amount')}</th>
            {!compact && <th className="pb-2.5 pr-4">{t('transactions.payment')}</th>}
            {!compact && <th className="pb-2.5">{t('transactions.date')}</th>}
          </tr>
        </thead>
        <tbody>
          {transactions.map((tx) => {
            const productsText = isSale(tx)
              ? tx.items
                  ?.map(
                    (i) =>
                      `${
                        i.product_name
                          ? getLocalizedProductName(i.product_name, t)
                          : t('transactions.productFallback', { id: i.product_id })
                      } (${i.quantity})`,
                  )
                  .join(', ') || '—'
              : localizeProductSummary(tx.products, t);
            const amount = isSale(tx) ? tx.total_amount : tx.amount;
            const dateStr = isSale(tx) ? tx.created_at : tx.date;

            return (
              <tr
                key={tx.id}
                className="border-b border-stone-50 last:border-b-0 hover:bg-stone-50/70 transition-colors"
              >
                <td className="py-3 pr-4 text-xs text-stone-500 whitespace-nowrap">
                  {compact ? formatTimeOnly(dateStr, locale) : `#S${1000 + tx.id}`}
                </td>
                <td className="py-3 pr-4 font-semibold text-[#1A2421] whitespace-nowrap">
                  {tx.customer_name || t('transactions.walkIn')}
                </td>
                <td className="py-3 pr-4 text-stone-600 max-w-xs truncate">{productsText}</td>
                <td className="py-3 pr-4 text-right font-bold text-[#1A2421] whitespace-nowrap">
                  {formatCurrency(amount)}
                </td>
                {!compact && (
                  <td className="py-3 pr-4">
                    <span className="px-2 py-0.5 bg-stone-100 text-stone-700 rounded text-xs capitalize">
                      {t(`paymentMethods.${tx.payment_method}`, {
                        defaultValue: tx.payment_method,
                      })}
                    </span>
                  </td>
                )}
                {!compact && (
                  <td className="py-3 text-stone-500 text-xs whitespace-nowrap">
                    {formatDate(dateStr, locale)}
                  </td>
                )}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
