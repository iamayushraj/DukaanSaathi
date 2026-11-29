import { useEffect } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import {
  TrendingUp,
  Receipt,
  Package,
  AlertTriangle,
  BarChart3,
  Mic,
  ArrowRight,
  RefreshCw,
} from 'lucide-react';
import { api } from '../services/api';
import { useApi } from '../hooks/useApi';
import type { DashboardData } from '../types';
import { formatCurrency, formatQuantity, getLocaleForAppLanguage, toNumber } from '../utils';
import { getLocalizedProductName, getLocalizedUnit } from '../utils/productDisplay';
import SummaryCard from '../components/SummaryCard';
import TransactionTable from '../components/TransactionTable';
import LoadingSpinner from '../components/LoadingSpinner';

export default function Dashboard() {
  const { t, i18n } = useTranslation();
  const { data, loading, error, execute } = useApi<DashboardData>();

  const loadDashboard = () => execute(() => api.getDashboard());

  useEffect(() => {
    loadDashboard();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [execute]);

  const dateLocale = getLocaleForAppLanguage(i18n.language);
  const today = new Date().toLocaleDateString(dateLocale, {
    weekday: 'short',
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  });

  const salesNum = data ? toNumber(data.today_sales) : 0;
  const profitNum = data ? toNumber(data.estimated_profit) : 0;
  const marginPct = salesNum > 0 ? Math.round((profitNum / salesNum) * 1000) / 10 : 0;

  return (
    <div className="max-w-6xl mx-auto space-y-5">
      {/* Welcome Banner */}
      <div className="bg-white rounded-2xl border border-stone-200/70 shadow-2xs p-5 md:p-6 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-xl md:text-2xl font-bold text-[#1A2421]">{t('dashboard.welcome')}</h1>
          <p className="text-sm text-stone-500 mt-1">{t('dashboard.subtitle')}</p>
        </div>
        <div className="flex items-center gap-2 shrink-0">
          <span className="text-xs md:text-sm font-medium text-stone-600 bg-[#F8F7F2] border border-stone-200/80 px-3.5 py-2 rounded-xl">
            {today}
          </span>
          <button
            onClick={loadDashboard}
            disabled={loading}
            className="p-2 bg-[#F8F7F2] border border-stone-200/80 rounded-xl text-stone-600 hover:text-[#15803D] transition-colors"
            title={t('dashboard.refreshTooltip')}
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </div>
      </div>

      {loading && !data && <LoadingSpinner />}

      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 rounded-2xl p-4 flex items-center justify-between gap-3">
          <span className="text-sm">{t('dashboard.loadError', { error })}</span>
          <button
            onClick={loadDashboard}
            className="text-sm font-semibold underline hover:text-red-900 shrink-0"
          >
            {t('dashboard.retry')}
          </button>
        </div>
      )}

      {data && (
        <>
          {/* 5 Business Summary Cards */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
            <SummaryCard
              icon={<TrendingUp className="w-5 h-5" />}
              value={formatCurrency(data.today_sales)}
              label={t('dashboard.cards.todaySales')}
              sublabel={t('dashboard.cards.todaySalesSub')}
              accent="green"
            />
            <SummaryCard
              icon={<Receipt className="w-5 h-5" />}
              value={String(data.total_transactions)}
              label={t('dashboard.cards.totalTransactions')}
              sublabel={t('dashboard.cards.totalTransactionsSub')}
              accent="purple"
            />
            <SummaryCard
              icon={<Package className="w-5 h-5" />}
              value={String(data.total_products)}
              label={t('dashboard.cards.totalProducts')}
              sublabel={t('dashboard.cards.totalProductsSub')}
              accent="blue"
            />
            <SummaryCard
              icon={<AlertTriangle className="w-5 h-5" />}
              value={String(data.low_stock_products)}
              label={t('dashboard.cards.lowStock')}
              sublabel={
                data.low_stock_products > 0
                  ? t('dashboard.cards.lowStockNeedRestock')
                  : t('dashboard.cards.lowStockAllGood')
              }
              accent="amber"
            />
            <SummaryCard
              icon={<BarChart3 className="w-5 h-5" />}
              value={formatCurrency(data.estimated_profit)}
              label={t('dashboard.cards.estProfit')}
              sublabel={
                salesNum > 0
                  ? t('dashboard.cards.marginPct', { pct: marginPct })
                  : t('dashboard.cards.fromTodaySales')
              }
              accent="green"
            />
          </div>

          {/* Middle 2-Column Section */}
          <div className="grid grid-cols-1 lg:grid-cols-5 gap-5">
            {/* Recent Transactions */}
            <div className="lg:col-span-3 bg-white rounded-2xl border border-stone-200/70 shadow-2xs p-5">
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-base font-bold text-[#1A2421]">
                  {t('dashboard.recentTransactions')}
                </h2>
                <Link
                  to="/sales"
                  className="inline-flex items-center gap-1 text-xs font-semibold text-sky-600 hover:text-sky-700"
                >
                  {t('dashboard.viewAll')} <ArrowRight className="w-3.5 h-3.5" />
                </Link>
              </div>
              <TransactionTable transactions={data.recent_transactions.slice(0, 5)} compact />
            </div>

            {/* Low Stock Alert */}
            <div className="lg:col-span-2 bg-white rounded-2xl border border-stone-200/70 shadow-2xs p-5">
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-base font-bold text-[#1A2421]">
                  {t('dashboard.lowStockAlert')}
                </h2>
                <Link
                  to="/inventory"
                  className="inline-flex items-center gap-1 text-xs font-semibold text-sky-600 hover:text-sky-700"
                >
                  {t('dashboard.viewInventory')} <ArrowRight className="w-3.5 h-3.5" />
                </Link>
              </div>

              {data.low_stock_items.length === 0 ? (
                <div className="bg-emerald-50/70 border border-emerald-100 rounded-xl p-6 text-center">
                  <p className="text-sm font-medium text-[#15803D]">
                    {t('dashboard.allStockedTitle')}
                  </p>
                  <p className="text-xs text-stone-500 mt-1">{t('dashboard.allStockedSubtitle')}</p>
                </div>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="text-left text-xs font-medium text-stone-400 border-b border-stone-100">
                        <th className="pb-2.5 pr-3">{t('dashboard.table.product')}</th>
                        <th className="pb-2.5 pr-3 text-right">{t('dashboard.table.available')}</th>
                        <th className="pb-2.5 text-right">{t('dashboard.table.minStock')}</th>
                      </tr>
                    </thead>
                    <tbody>
                      {data.low_stock_items.map((item) => {
                        const unitLabel = getLocalizedUnit(item.unit, t);
                        return (
                          <tr key={item.id} className="border-b border-stone-50 last:border-b-0">
                            <td className="py-3 pr-3 font-medium text-[#1A2421]">
                              {getLocalizedProductName(item.name, t)}
                            </td>
                            <td className="py-3 pr-3 text-right font-semibold text-[#1A2421]">
                              {formatQuantity(item.quantity)} {unitLabel}
                            </td>
                            <td className="py-3 text-right font-semibold text-red-500">
                              {formatQuantity(item.minimum_stock)} {unitLabel}
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </div>

          {/* Quick Actions */}
          <div className="bg-white rounded-2xl border border-stone-200/70 shadow-2xs p-5">
            <h2 className="text-base font-bold text-[#1A2421] mb-3.5">
              {t('dashboard.quickActions')}
            </h2>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <Link
                to="/voice"
                className="flex items-center justify-between p-4 rounded-xl bg-emerald-50/80 hover:bg-emerald-100/70 border border-emerald-200/60 transition-colors group"
              >
                <div className="flex items-center gap-3">
                  <div className="p-2.5 rounded-xl bg-white text-[#15803D] shadow-2xs">
                    <Mic className="w-5 h-5" />
                  </div>
                  <div>
                    <p className="text-sm font-bold text-[#1A2421]">
                      {t('dashboard.actions.recordSale')}
                    </p>
                    <p className="text-xs text-stone-500">{t('dashboard.actions.recordSaleSub')}</p>
                  </div>
                </div>
                <ArrowRight className="w-4 h-4 text-stone-400 group-hover:text-[#15803D] group-hover:translate-x-0.5 transition-all" />
              </Link>

              <Link
                to="/inventory"
                className="flex items-center justify-between p-4 rounded-xl bg-violet-50/70 hover:bg-violet-100/60 border border-violet-200/60 transition-colors group"
              >
                <div className="flex items-center gap-3">
                  <div className="p-2.5 rounded-xl bg-white text-violet-600 shadow-2xs">
                    <Package className="w-5 h-5" />
                  </div>
                  <div>
                    <p className="text-sm font-bold text-[#1A2421]">
                      {t('dashboard.actions.checkInventory')}
                    </p>
                    <p className="text-xs text-stone-500">
                      {t('dashboard.actions.checkInventorySub')}
                    </p>
                  </div>
                </div>
                <ArrowRight className="w-4 h-4 text-stone-400 group-hover:text-violet-600 group-hover:translate-x-0.5 transition-all" />
              </Link>

              <Link
                to="/voice"
                className="flex items-center justify-between p-4 rounded-xl bg-amber-50/80 hover:bg-amber-100/70 border border-amber-200/60 transition-colors group"
              >
                <div className="flex items-center gap-3">
                  <div className="p-2.5 rounded-xl bg-white text-amber-600 shadow-2xs">
                    <BarChart3 className="w-5 h-5" />
                  </div>
                  <div>
                    <p className="text-sm font-bold text-[#1A2421]">
                      {t('dashboard.actions.askAssistant')}
                    </p>
                    <p className="text-xs text-stone-500">
                      {t('dashboard.actions.askAssistantSub')}
                    </p>
                  </div>
                </div>
                <ArrowRight className="w-4 h-4 text-stone-400 group-hover:text-amber-600 group-hover:translate-x-0.5 transition-all" />
              </Link>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
