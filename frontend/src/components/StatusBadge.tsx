import { Check, AlertTriangle, XCircle } from 'lucide-react';
import { useTranslation } from 'react-i18next';

interface StatusBadgeProps {
  status: 'in_stock' | 'low' | 'low_stock' | 'out_of_stock' | string | null | undefined;
}

const styles: Record<string, string> = {
  in_stock: 'bg-emerald-50 text-[#15803D] border border-emerald-200/70',
  low: 'bg-amber-50 text-amber-700 border border-amber-200/70',
  low_stock: 'bg-amber-50 text-amber-700 border border-amber-200/70',
  out_of_stock: 'bg-red-50 text-red-700 border border-red-200/70',
};

export default function StatusBadge({ status }: StatusBadgeProps) {
  const { t } = useTranslation();
  const key = status ?? 'in_stock';
  const Icon =
    key === 'out_of_stock' ? XCircle : key === 'low' || key === 'low_stock' ? AlertTriangle : Check;

  const label = t(`inventory.status.${key}`, { defaultValue: key });

  return (
    <span
      className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-medium whitespace-nowrap ${
        styles[key] ?? styles.in_stock
      }`}
    >
      <Icon className="w-3 h-3" />
      {label}
    </span>
  );
}
