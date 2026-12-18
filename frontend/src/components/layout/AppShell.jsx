import { useState } from 'react';
import { NavLink } from 'react-router-dom';
import {
  ClipboardCheck,
  Database,
  LayoutDashboard,
  Menu,
  Package,
  ShieldCheck,
  Sprout,
  TrendingUp,
  Users,
  X,
} from 'lucide-react';
import { ROLE_NAV_ITEMS, ROLES } from '../../config/navigation';

const ICONS = {
  LayoutDashboard,
  Package,
  Users,
  ClipboardCheck,
  TrendingUp,
};

export default function AppShell({
  activeRole,
  onRoleChange,
  health,
  children,
}) {
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  const roleMeta = ROLES[activeRole] || ROLES.admin;
  const navItems = ROLE_NAV_ITEMS[activeRole] || ROLE_NAV_ITEMS.admin;

  const isHealthy = health?.status === 'healthy';
  const dataSourceLabel =
    health?.data_source === 'dynamodb' ? 'DynamoDB Connected' : 'Stage 1 Mock Store';

  const SidebarContent = () => (
    <div className="flex h-full flex-col justify-between bg-[#16221F] text-[#E7ECE9]">
      <div>
        {/* Brand Header */}
        <div className="flex items-center justify-between border-b border-white/10 px-5 py-5">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-[#C26D3A] text-white">
              <Sprout className="h-5 w-5" strokeWidth={2} />
            </div>
            <div>
              <p className="text-base font-semibold tracking-tight text-white">
                UDAAN
              </p>
              <p className="text-[11px] tracking-wide text-[#9EB0AA]">
                Asset-to-Income Bank
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={() => setMobileNavOpen(false)}
            className="rounded-md p-1 text-[#9EB0AA] hover:bg-white/10 lg:hidden"
            aria-label="Close navigation"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Role Switcher (Stage 1 Demo Switcher) */}
        <div className="border-b border-white/10 px-4 py-4">
          <p className="px-1 text-[10px] font-semibold tracking-wider text-[#8DA099] uppercase">
            Active Role View
          </p>
          <div className="mt-2 grid grid-cols-3 gap-1 rounded-lg bg-black/25 p-1">
            {Object.values(ROLES).map((role) => {
              const selected = role.id === activeRole;
              return (
                <button
                  key={role.id}
                  type="button"
                  onClick={() => {
                    onRoleChange(role.id);
                    setMobileNavOpen(false);
                  }}
                  className={`rounded-md px-2 py-1.5 text-xs font-medium transition-colors ${
                    selected
                      ? 'bg-[#0F4C45] text-white shadow-sm'
                      : 'text-[#B2C0BB] hover:text-white'
                  }`}
                >
                  {role.id === 'ngo' ? 'NGO' : role.label.split(' ')[0]}
                </button>
              );
            })}
          </div>
          <div className="mt-3 rounded-lg bg-white/5 px-3 py-2.5">
            <p className="text-xs font-medium text-white">{roleMeta.label}</p>
            <p className="mt-0.5 text-[11px] leading-snug text-[#9EB0AA]">
              {roleMeta.activePersonaName}
            </p>
          </div>
        </div>

        {/* Role-Based Navigation */}
        <nav className="space-y-1 px-3 py-4" aria-label="Role navigation">
          <p className="px-3 pb-1 text-[10px] font-semibold tracking-wider text-[#8DA099] uppercase">
            Workspace
          </p>
          {navItems.map((item) => {
            const Icon = ICONS[item.icon] || LayoutDashboard;
            return (
              <NavLink
                key={item.path}
                to={item.path}
                onClick={() => setMobileNavOpen(false)}
                className={({ isActive }) =>
                  `flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors ${
                    isActive
                      ? 'bg-[#0F4C45] text-white'
                      : 'text-[#C2CECA] hover:bg-white/8 hover:text-white'
                  }`
                }
              >
                <Icon className="h-4 w-4 shrink-0" strokeWidth={1.8} />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
        </nav>
      </div>

      {/* Stage 1 Architecture Footnote */}
      <div className="border-t border-white/10 px-4 py-4">
        <div className="rounded-lg border border-white/10 bg-white/5 p-3">
          <div className="flex items-center gap-2 text-xs font-medium text-white">
            <ShieldCheck className="h-4 w-4 text-[#E09B6B]" />
            <span>Stage 1 Foundation</span>
          </div>
          <p className="mt-1.5 text-[11px] leading-relaxed text-[#9EB0AA]">
            DynamoDB models active. S3 asset imagery &amp; Bedrock matching join in
            Stages 2–3.
          </p>
        </div>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-[#F7F6F2] text-[#1C1E1B]">
      {/* Desktop Sidebar */}
      <aside className="hidden w-68 shrink-0 lg:block">
        <div className="sticky top-0 h-screen">
          <SidebarContent />
        </div>
      </aside>

      {/* Mobile Drawer */}
      {mobileNavOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-black/40 backdrop-blur-xs"
            onClick={() => setMobileNavOpen(false)}
          />
          <div className="relative z-10 w-72 max-w-full">
            <SidebarContent />
          </div>
        </div>
      )}

      {/* Main Content Area */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex items-center justify-between border-b border-[#E6E4DD] bg-[#F7F6F2]/90 px-4 py-3 backdrop-blur-md sm:px-8">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileNavOpen(true)}
              className="rounded-lg border border-[#DAD7CE] bg-white p-2 text-[#2A2D28] lg:hidden"
              aria-label="Open navigation"
            >
              <Menu className="h-4 w-4" />
            </button>
            <div className="hidden sm:block">
              <span className="text-xs font-medium text-[#6B7069]">
                {roleMeta.subtitle} ·{' '}
              </span>
              <span className="text-xs font-semibold text-[#1C1E1B]">
                {roleMeta.description}
              </span>
            </div>
          </div>

          {/* Live Backend Connection Indicator */}
          <div className="flex items-center gap-2 rounded-full border border-[#E2DFD7] bg-white px-3 py-1.5 text-xs">
            <Database className="h-3.5 w-3.5 text-[#0F4C45]" />
            <span
              className={`h-2 w-2 rounded-full ${
                isHealthy ? 'bg-emerald-500' : 'bg-amber-500'
              }`}
            />
            <span className="font-medium text-[#2A2D28]">
              {isHealthy ? dataSourceLabel : 'API Connecting / Offline'}
            </span>
          </div>
        </header>

        <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-7 sm:px-8">
          {children}
        </main>
      </div>
    </div>
  );
}

