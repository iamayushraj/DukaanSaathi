import type { ReactNode } from 'react';

export type CardAccent = 'green' | 'purple' | 'blue' | 'amber';

interface SummaryCardProps {
  icon: ReactNode;
  value: string;
  label: string;
  sublabel?: string;
  accent?: CardAccent;
}

const ACCENT_MAP: Record<CardAccent, { box: string; sub: string }> = {
  green: {
    box: 'bg-emerald-50 text-[#15803D]',
    sub: 'text-[#15803D]',
  },
  purple: {
    box: 'bg-violet-50 text-violet-600',
    sub: 'text-violet-600',
  },
  blue: {
    box: 'bg-sky-50 text-sky-600',
    sub: 'text-stone-500',
  },
  amber: {
    box: 'bg-amber-50 text-amber-600',
    sub: 'text-red-500',
  },
};

export default function SummaryCard({
  icon,
  value,
  label,
  sublabel,
  accent = 'green',
}: SummaryCardProps) {
  const styles = ACCENT_MAP[accent];

  return (
    <div className="bg-white rounded-2xl border border-stone-200/70 shadow-2xs p-4 flex flex-col justify-between gap-2">
      <div className="flex items-start gap-3">
        <div className={`p-2.5 rounded-xl shrink-0 ${styles.box}`}>{icon}</div>
        <div className="min-w-0">
          <p className="text-xs font-medium text-stone-500 truncate">{label}</p>
          <p className="text-2xl font-bold text-[#1A2421] mt-0.5 leading-tight">{value}</p>
        </div>
      </div>
      {sublabel && (
        <p className={`text-[11px] font-medium ${styles.sub} pl-0.5`}>{sublabel}</p>
      )}
    </div>
  );
}
