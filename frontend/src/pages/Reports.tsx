import { useEffect, useMemo } from 'react';
import { TrendingUp, Receipt, BarChart3, Percent, Wallet } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { api } from '../services/api';
import { useApi } from '../hooks/useApi';
import type { DailyReport, Sale } from '../types';
import {
  formatCurrency,
  formatQuantity,
  getLocaleForAppLanguage,
  toNumber,
} from '../utils';
import { getLocalizedProductName, getLocalizedUnit } from '../utils/productDisplay';
import SummaryCard from '../components/SummaryCard';
import LoadingSpinner from '../components/LoadingSpinner';

export default function Reports() {
  const { t, i18n } = useTranslation();
  const locale = getLocaleForAppLanguage(i18n.language);
  const { data: report, loading, error, execute } = useApi<DailyReport>();
  const { data: allSales, execute: loadSales } = useApi<Sale[]>();

  useEffect(() => {
    execute(() => api.getDailyReport());
    loadSales(() => api.getSales('all'));
  }, [execute, loadSales]);

  const salesNum = report ? toNumber(report.today_sales) : 0;
  const profitNum = report ? toNumber(report.estimated_gross_profit) : 0;
  const marginPct = salesNum > 0 ? Math.round((profitNum / salesNum) * 1000) / 10 : 0;

  const trendDays = useMemo(() => {
    const days: { label: string; key: string; total: number }[] = [];
    const now = new Date();
    for (let i = 6; i >= 0; i--) {
      const d = new Date(now);
      d.setDate(now.getDate() - i);
      const key = d.toLocaleDateString('en-CA'); // Local calendar YYYY-MM-DD (IST-accurate)
      const label = d.toLocaleDateString(locale, { day: 'numeric', month: 'short' });
      days.push({ label, key, total: 0 });
    }
    if (allSales) {
      const map = new Map(days.map((d) => [d.key, d]));
      for (const s of allSales) {
        if (!s.created_at) continue;
        const normalized =
          s.created_at.endsWith('Z') || s.created_at.includes('+')
            ? s.created_at
            : `${s.created_at}Z`;
        const dt = new Date(normalized);
        if (Number.isNaN(dt.getTime())) continue;
        const key = dt.toLocaleDateString('en-CA');
        const bucket = map.get(key);
        if (bucket) bucket.total += toNumber(s.total_amount);
      }
    }
    return days;
  }, [allSales, locale]);

  const maxTrend = Math.max(...trendDays.map((d) => d.total), 100);
  const maxProductQty = useMemo(() => {
    if (!report || report.products_sold.length === 0) return 1;
    return Math.max(...report.products_sold.map((p) => toNumber(p.quantity_sold)), 1);
  }, [report]);

  const chartW = 420;
  const chartH = 150;
  const padX = 24;
  const padY = 18;
  const points = trendDays.map((d, idx) => {
    const x = padX + (idx / Math.max(trendDays.length - 1, 1)) * (chartW - padX * 2);
    const y = chartH - padY - (d.total / maxTrend) * (chartH - padY * 2);
    return { x, y, ...d };
  });
  const polylinePoints = points.map((p) => `${p.x},${p.y}`).join(' ');
  const areaPath = `M ${points[0].x},${chartH - padY} L ${points
    .map((p) => `${p.x},${p.y}`)
    .join(' L ')} L ${points[points.length - 1].x},${chartH - padY} Z`;

  return (
    <div className="max-w-6xl mx-auto space-y-5">
      {loading && <LoadingSpinner />}

      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 rounded-2xl p-4 text-sm">
          {t('reports.loadError', { error })}
        </div>
      )}

      {report && (
        <>
          {/* 4 Summary Cards */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <SummaryCard
              icon={<TrendingUp className="w-5 h-5" />}
              value={formatCurrency(report.today_sales)}
              label={t('reports.cards.totalSales')}
              sublabel={t('reports.cards.totalSalesSub')}
              accent="green"
            />
            <SummaryCard
              icon={<Receipt className="w-5 h-5" />}
              value={String(report.transaction_count)}
              label={t('reports.cards.transactions')}
              sublabel={t('reports.cards.transactionsSub')}
              accent="purple"
            />
            <SummaryCard
              icon={<BarChart3 className="w-5 h-5" />}
              value={formatCurrency(report.estimated_gross_profit)}
              label={t('reports.cards.estGrossProfit')}
              sublabel={t('reports.cards.estGrossProfitSub')}
              accent="amber"
            />
            <SummaryCard
              icon={<Percent className="w-5 h-5" />}
              value={`${marginPct}%`}
              label={t('reports.cards.profitMargin')}
              sublabel={t('reports.cards.profitMarginSub')}
              accent="blue"
            />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            {/* 7-Day Sales Trend (Real DB Data) */}
            <div className="bg-white rounded-2xl border border-stone-200/70 shadow-2xs p-5">
              <div className="flex items-center justify-between mb-3">
                <h2 className="text-base font-bold text-[#1A2421]">{t('reports.salesTrend')}</h2>
                <span className="text-xs text-stone-400">{t('reports.last7Days')}</span>
              </div>

              <div className="w-full overflow-x-auto">
                <svg viewBox={`0 0 ${chartW} ${chartH + 26}`} className="w-full h-52">
                  <defs>
                    <linearGradient id="salesAreaGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor="#16A34A" stopOpacity="0.22" />
                      <stop offset="100%" stopColor="#16A34A" stopOpacity="0.02" />
                    </linearGradient>
                  </defs>
                  {[0.25, 0.5, 0.75, 1].map((frac) => {
                    const y = chartH - padY - frac * (chartH - padY * 2);
                    return (
                      <line
                        key={frac}
                        x1={padX}
                        x2={chartW - padX}
                        y1={y}
                        y2={y}
                        stroke="#F1F0EA"
                        strokeWidth="1"
                      />
                    );
                  })}
                  <path d={areaPath} fill="url(#salesAreaGrad)" />
                  <polyline
                    fill="none"
                    stroke="#15803D"
                    strokeWidth="2.5"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    points={polylinePoints}
                  />
                  {points.map((p) => (
                    <g key={p.key}>
                      <circle
                        cx={p.x}
                        cy={p.y}
                        r="4"
                        fill="#15803D"
                        stroke="#FFFFFF"
                        strokeWidth="2"
                      />
                      <text
                        x={p.x}
                        y={chartH + 12}
                        textAnchor="middle"
                        className="fill-stone-400 text-[10px]"
                      >
                        {p.label}
                      </text>
                    </g>
                  ))}
                </svg>
              </div>
            </div>

            {/* Top Products Sold Today */}
            <div className="bg-white rounded-2xl border border-stone-200/70 shadow-2xs p-5">
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-base font-bold text-[#1A2421]">
                  {t('reports.topProducts')}{' '}
                  <span className="text-xs font-normal text-stone-400">
                    {t('reports.byQuantityToday')}
                  </span>
                </h2>
              </div>

              {report.products_sold.length === 0 ? (
                <div className="bg-[#F8F7F2] rounded-xl p-8 text-center">
                  <p className="text-sm text-stone-500">{t('reports.noProductsToday')}</p>
                  <p className="text-xs text-stone-400 mt-1">{t('reports.noProductsHint')}</p>
                </div>
              ) : (
                <div className="space-y-3.5">
                  {report.products_sold.map((item, idx) => {
                    const pct = Math.max(
                      8,
                      Math.round((toNumber(item.quantity_sold) / maxProductQty) * 100),
                    );
                    return (
                      <div key={idx} className="flex items-center gap-3">
                        <span className="w-28 text-sm font-medium text-[#1A2421] truncate">
                          {getLocalizedProductName(item.product_name, t)}
                        </span>
                        <div className="flex-1 h-2.5 bg-stone-100 rounded-full overflow-hidden">
                          <div
                            className="h-full bg-[#15803D] rounded-full transition-all"
                            style={{ width: `${pct}%` }}
                          />
                        </div>
                        <span className="w-20 text-right text-xs font-semibold text-stone-600">
                          {formatQuantity(item.quantity_sold)} {getLocalizedUnit(item.unit, t)}
                        </span>
                      </div>
                    );
                  })}
                </div>
              )}

              <p className="text-[11px] text-stone-400 mt-5 pt-3 border-t border-stone-100">
                {t('reports.disclaimer')}
              </p>
            </div>
          </div>

          {/* Payment Method Breakdown Today */}
          <div className="bg-white rounded-2xl border border-stone-200/70 shadow-2xs p-5">
            <div className="flex items-center gap-2 mb-4">
              <Wallet className="w-4 h-4 text-[#15803D]" />
              <h2 className="text-base font-bold text-[#1A2421]">{t('reports.paymentBreakdown')}</h2>
            </div>

            {!report.payment_breakdown || report.payment_breakdown.length === 0 ? (
              <p className="text-sm text-stone-500">{t('reports.noPaymentsToday')}</p>
            ) : (
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
                {report.payment_breakdown.map((pm) => (
                  <div
                    key={pm.payment_method}
                    className="bg-[#F8F7F2] border border-stone-200/70 rounded-xl p-3.5 flex items-center justify-between gap-3"
                  >
                    <div>
                      <p className="text-xs font-semibold text-stone-600">
                        {t(`paymentMethods.${pm.payment_method}`, {
                          defaultValue: pm.payment_method,
                        })}
                      </p>
                      <p className="text-[11px] text-stone-400 mt-0.5">
                        {t('reports.txCountLabel', { count: pm.count })}
                      </p>
                    </div>
                    <span className="text-base font-bold text-[#1A2421]">
                      {formatCurrency(pm.total_amount)}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
}
