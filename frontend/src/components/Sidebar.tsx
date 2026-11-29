import { NavLink, Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import {
  LayoutDashboard,
  Mic,
  ShoppingCart,
  Package,
  BarChart3,
  Users,
  Settings,
} from 'lucide-react';

const links = [
  { to: '/', labelKey: 'nav.dashboard', icon: LayoutDashboard },
  { to: '/voice', labelKey: 'nav.voice', shortKey: 'nav.voiceShort', icon: Mic },
  { to: '/sales', labelKey: 'nav.sales', icon: ShoppingCart },
  { to: '/inventory', labelKey: 'nav.inventory', icon: Package },
  { to: '/customers', labelKey: 'nav.customers', icon: Users },
  { to: '/reports', labelKey: 'nav.reports', icon: BarChart3 },
  { to: '/settings', labelKey: 'nav.settings', icon: Settings },
];

export default function Sidebar() {
  const { t } = useTranslation();

  return (
    <>
      {/* Desktop sidebar */}
      <aside className="hidden md:flex flex-col w-60 bg-[#0B3B2C] text-white h-screen sticky top-0 shrink-0 select-none">
        <div className="p-5">
          <Link to="/" className="flex items-center gap-3 focus:outline-none group">
            <img
              src="/logo-icon.png"
              alt={t('brand.name')}
              className="w-10 h-10 object-contain shrink-0 drop-shadow-[0_1px_2px_rgba(0,0,0,0.28)]"
            />
            <span className="text-[19px] font-bold tracking-tight leading-none whitespace-nowrap">
              <span className="text-white">{t('brand.part1')}</span>
              <span className="text-[#FF8A1E]">{t('brand.part2')}</span>
            </span>
          </Link>
        </div>

        <nav className="flex-1 pt-1 pb-2 px-3 space-y-1 overflow-y-auto">
          {links.map(({ to, labelKey, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-colors ${
                  isActive
                    ? 'bg-[#176045] text-white shadow-sm'
                    : 'text-emerald-100/80 hover:bg-white/10 hover:text-white'
                }`
              }
            >
              <Icon className="w-[18px] h-[18px] shrink-0" />
              <span>{t(labelKey)}</span>
            </NavLink>
          ))}
        </nav>

        {/* Bottom CTA Card */}
        <div className="p-3.5">
          <Link
            to="/voice"
            className="flex items-center gap-2.5 bg-[#F6EFE0] hover:bg-[#EFE4CE] text-[#1A2421] rounded-xl p-3 transition-colors shadow-sm"
          >
            <span className="w-8 h-8 rounded-full bg-white flex items-center justify-center shadow-xs shrink-0">
              <Mic className="w-4 h-4 text-[#15803D]" />
            </span>
            <span className="text-xs font-semibold leading-snug">{t('nav.speakCta')}</span>
          </Link>
        </div>
      </aside>

      {/* Mobile bottom nav */}
      <nav className="md:hidden fixed bottom-0 left-0 right-0 bg-[#0B3B2C] text-white border-t border-emerald-900 flex justify-around py-1.5 px-1 z-40 overflow-x-auto">
        {links.map(({ to, labelKey, shortKey, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/'}
            className={({ isActive }) =>
              `flex flex-col items-center gap-0.5 text-[10px] px-2 py-1 rounded-lg transition-colors shrink-0 ${
                isActive ? 'text-white bg-[#176045] font-semibold' : 'text-emerald-200/70'
              }`
            }
          >
            <Icon className="w-4 h-4" />
            <span>{t(shortKey ?? labelKey)}</span>
          </NavLink>
        ))}
      </nav>
    </>
  );
}
