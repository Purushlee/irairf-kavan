import React, { useState } from 'react';
import { Outlet, Link, useNavigate, useLocation } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import {
  LayoutDashboard, Building2, Users, ShieldCheck, ShieldAlert,
  FileText, Settings, LogOut, ChevronLeft, ChevronRight,
  Bell, Cpu, Lock, ClipboardList, Menu, Package,
  Store, CreditCard, Key,
} from 'lucide-react';
import { useAppSelector, useAppDispatch } from '@/hooks/redux';
import { selectCurrentUser, logout } from '@/store/authSlice';
import { Button } from '@/components/ui/button';

interface NavItem {
  to: string;
  label: string;
  icon: React.ReactNode;
  roles?: string[];
  exact?: boolean;
}

interface NavSection {
  title: string;
  items: NavItem[];
}

const NAV_SECTIONS: NavSection[] = [
  {
    title: 'OVERVIEW',
    items: [
      { to: '/dashboard', label: 'Overview', icon: <LayoutDashboard className="h-4 w-4" /> },
    ],
  },
  {
    title: 'SECURITY',
    items: [
      { to: '/security/incidents', label: 'Incidents',      icon: <ShieldAlert className="h-4 w-4" />, exact: true },
      { to: '/security',           label: 'Security Events', icon: <ShieldCheck className="h-4 w-4" />, exact: true },
      { to: '/security/policies',  label: 'Policies',        icon: <FileText className="h-4 w-4" />,    exact: true },
    ],
  },
  {
    title: 'INFRASTRUCTURE',
    items: [
      { to: '/devices',  label: 'Devices & Agents', icon: <Cpu className="h-4 w-4" /> },
      { to: '/products', label: 'Products',          icon: <Package className="h-4 w-4" />, roles: ['SUPER_ADMIN'] },
    ],
  },
  {
    title: 'MARKETPLACE',
    items: [
      { to: '/marketplace', label: 'Marketplace', icon: <Store className="h-4 w-4" /> },
      { to: '/subscriptions', label: 'Subscriptions', icon: <CreditCard className="h-4 w-4" /> },
      { to: '/licenses', label: 'Licenses', icon: <Key className="h-4 w-4" /> },
    ],
  },
  {
    title: 'IDENTITY',
    items: [
      { to: '/tenants', label: 'Tenants', icon: <Building2 className="h-4 w-4" />, roles: ['SUPER_ADMIN'] },
      { to: '/users', label: 'Users', icon: <Users className="h-4 w-4" />, roles: ['SUPER_ADMIN', 'TENANT_ADMIN'] },
      { to: '/roles', label: 'Roles', icon: <Lock className="h-4 w-4" />, roles: ['SUPER_ADMIN', 'TENANT_ADMIN'] },
    ],
  },
  {
    title: 'SYSTEM',
    items: [
      { to: '/audit', label: 'Audit Logs', icon: <ClipboardList className="h-4 w-4" />, roles: ['SUPER_ADMIN', 'TENANT_ADMIN', 'SECURITY_ANALYST'] },
      { to: '/settings', label: 'Settings', icon: <Settings className="h-4 w-4" /> },
    ],
  },
];

const SideNavLink: React.FC<NavItem & { collapsed: boolean }> = ({ to, label, icon, collapsed, exact }) => {
  const location = useLocation();
  const active = exact
    ? location.pathname === to
    : location.pathname === to || location.pathname.startsWith(to + '/');

  return (
    <Link to={to}>
      <motion.div
        whileHover={{ y: -1 }}
        className={`flex items-center gap-3 rounded-xl px-3 py-2 text-sm font-medium transition-all duration-200 ${
          active
            ? 'bg-[#0B0F14] text-amber-500 border border-amber-500/20 shadow-neu-inset'
            : 'text-slate-500 hover:text-slate-200 hover:bg-[#0d1117] border border-transparent'
        }`}
        title={collapsed ? label : undefined}
      >
        <span className="flex-shrink-0">{icon}</span>
        <AnimatePresence>
          {!collapsed && (
            <motion.span
              initial={{ opacity: 0, width: 0 }}
              animate={{ opacity: 1, width: 'auto' }}
              exit={{ opacity: 0, width: 0 }}
              className="whitespace-nowrap overflow-hidden"
            >
              {label}
            </motion.span>
          )}
        </AnimatePresence>
        {active && !collapsed && (
          <motion.div
            layoutId="active-pill"
            className="ml-auto w-1.5 h-1.5 rounded-full bg-amber-500 shadow-[0_0_8px_rgba(245,158,11,0.6)]"
          />
        )}
      </motion.div>
    </Link>
  );
};

export const KavanLayout: React.FC = () => {
  const user = useAppSelector(selectCurrentUser);
  const dispatch = useAppDispatch();
  const navigate = useNavigate();
  const location = useLocation();
  const [collapsed, setCollapsed] = useState(false);

  const handleLogout = () => {
    dispatch(logout());
    navigate('/login');
  };

  const initials = user
    ? `${user.first_name?.[0] ?? ''}${user.last_name?.[0] ?? ''}`.toUpperCase() || user.email[0].toUpperCase()
    : 'K';

  const roleColor: Record<string, string> = {
    SUPER_ADMIN:      'text-amber-400 bg-amber-400/10',
    TENANT_ADMIN:     'text-blue-400 bg-blue-400/10',
    SECURITY_ANALYST: 'text-emerald-400 bg-emerald-400/10',
    DEVELOPER:        'text-purple-400 bg-purple-400/10',
    END_USER:         'text-slate-400 bg-slate-400/10',
  };

  return (
    <div className="min-h-screen bg-[#0B0F14] text-slate-100 flex flex-col">
      {/* Top Header */}
      <header className="sticky top-0 z-40 border-b border-slate-900/40 bg-[#111821] shadow-neu-raised h-14 flex items-center px-4 gap-4">
        <button
          onClick={() => setCollapsed(c => !c)}
          className="p-1.5 rounded-md text-slate-400 hover:text-slate-100 hover:bg-slate-800 transition-colors md:hidden"
        >
          <Menu className="h-5 w-5" />
        </button>

        {/* Brand */}
        <Link to="/dashboard" className="flex items-center gap-2 select-none">
          <div className="kavan-sidebar-logo rounded-md border border-slate-900/60 shadow-neu-raised bg-[#111821]">
            <span className="kavan-sidebar-k">K</span>
          </div>
          <AnimatePresence>
            {!collapsed && (
              <motion.span
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                className="kavan-sidebar-name"
              >
                <span className="kavan-sidebar-white">KAV</span>
                <span className="kavan-sidebar-orange">AN</span>
              </motion.span>
            )}
          </AnimatePresence>
        </Link>

        <div className="ml-auto flex items-center gap-3">
          {/* Notification Bell */}
          <button className="relative p-1.5 rounded-lg text-slate-400 hover:text-slate-100 bg-[#0B0F14] hover:bg-[#111821] shadow-neu-inset hover:shadow-neu-button border border-transparent hover:border-slate-800/40 transition-colors">
            <Bell className="h-4 w-4" />
          </button>

          {/* User avatar */}
          <div className="flex items-center gap-2 bg-[#0B0F14] rounded-xl px-3 py-1 border border-slate-900/40 shadow-neu-inset">
            <div className="h-6 w-6 rounded-full bg-amber-500/20 border border-amber-500/30 flex items-center justify-center text-[10px] font-bold text-amber-500">
              {initials}
            </div>
            <div className="hidden sm:block">
              <p className="text-[11px] font-medium text-slate-200 leading-none">
                {user?.first_name || user?.email?.split('@')[0]}
              </p>
              <span className={`text-[9px] font-semibold px-1.5 py-0.5 rounded mt-0.5 inline-block ${roleColor[user?.role ?? ''] ?? 'text-slate-400 bg-slate-800'}`}>
                {user?.role?.replace('_', ' ')}
              </span>
            </div>
          </div>

          <Button variant="ghost" size="icon" onClick={handleLogout} title="Log out" className="text-slate-400 hover:text-slate-100 bg-[#0B0F14] hover:bg-[#111821] shadow-neu-inset hover:shadow-neu-button border border-transparent hover:border-slate-800/40 transition-colors h-8 w-8">
            <LogOut className="h-4 w-4" />
          </Button>
        </div>
      </header>

      <div className="flex flex-1 overflow-hidden">
        {/* Sidebar */}
        <motion.aside
          animate={{ width: collapsed ? 64 : 220 }}
          transition={{ duration: 0.2, ease: 'easeInOut' }}
          className="hidden md:flex flex-col border-r border-slate-900/40 bg-[#0B0F14] shadow-neu-inset overflow-hidden flex-shrink-0"
        >
          <nav className="flex-1 overflow-y-auto py-4 px-2 space-y-1">
            {NAV_SECTIONS.map((section, si) => {
              const visibleItems = section.items.filter(item => 
                !item.roles || (user?.role && item.roles.includes(user.role))
              );
              if (visibleItems.length === 0) return null;

              return (
                <div key={si} className="mb-3">
                  {section.title && !collapsed && (
                    <p className="px-3 mb-1 text-[10px] font-semibold tracking-widest text-slate-600 uppercase">
                      {section.title}
                    </p>
                  )}
                  {visibleItems.map((item) => (
                    <SideNavLink key={item.to} {...item} collapsed={collapsed} />
                  ))}
                </div>
              );
            })}
          </nav>

          {/* Collapse toggle */}
          <div className="p-2 border-t border-slate-900/40">
            <button
              onClick={() => setCollapsed(c => !c)}
              className="w-full flex items-center justify-center p-2 rounded-lg text-slate-500 hover:text-slate-300 hover:bg-slate-800 transition-colors"
            >
              {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
            </button>
          </div>
        </motion.aside>

        {/* Main content */}
        <main className="flex-1 overflow-y-auto bg-[#0B0F14]">
          <AnimatePresence mode="wait">
            <motion.div
              key={location.pathname}
              initial={{ opacity: 0, y: 6 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -6 }}
              transition={{ duration: 0.15 }}
              className="min-h-full p-6"
            >
              <Outlet />
            </motion.div>
          </AnimatePresence>
        </main>
      </div>
    </div>
  );
};
