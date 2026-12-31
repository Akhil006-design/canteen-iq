import React, { useState } from 'react';
import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom';
import {
  Leaf, LayoutDashboard, TrendingUp, UtensilsCrossed, Boxes,
  Trash2, IndianRupee, Sliders, FileText, Settings, LogOut, Menu, X
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

const navItems = [
  { to: '/app/overview', label: 'Overview', icon: LayoutDashboard },
  { to: '/app/forecasting', label: 'Forecasting', icon: TrendingUp },
  { to: '/app/menu', label: 'Menu', icon: UtensilsCrossed },
  { to: '/app/inventory', label: 'Inventory', icon: Boxes },
  { to: '/app/waste', label: 'Food Waste', icon: Trash2 },
  { to: '/app/sales', label: 'Sales', icon: IndianRupee },
  { to: '/app/simulator', label: 'What-If', icon: Sliders },
  { to: '/app/reports', label: 'Reports', icon: FileText },
  { to: '/app/settings', label: 'Settings', icon: Settings },
];

export default function AppLayout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);

  const handleLogout = () => {
    logout();
    navigate('/');
  };

  return (
    <div className="min-h-screen bg-ivory">
      {/* Top Navigation Bar */}
      <header className="sticky top-0 z-40 border-b border-border bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-[1440px] items-center justify-between px-4 py-3 sm:px-6">
          <div className="flex items-center gap-6">
            <Link to="/app/overview" className="flex items-center gap-2 shrink-0">
              <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-forest text-white">
                <Leaf className="h-4 w-4" />
              </div>
              <span className="font-display text-lg font-bold text-forest">CanteenIQ</span>
            </Link>

            <nav className="hidden items-center gap-1 lg:flex">
              {navItems.map((item) => {
                const Icon = item.icon;
                return (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    className={({ isActive }) =>
                      `inline-flex items-center gap-1.5 rounded-lg px-3 py-2 text-xs font-medium transition ${
                        isActive
                          ? 'bg-mint text-forest font-semibold'
                          : 'text-muted hover:bg-ivory hover:text-charcoal'
                      }`
                    }
                  >
                    <Icon className="h-3.5 w-3.5" />
                    {item.label}
                  </NavLink>
                );
              })}
            </nav>
          </div>

          <div className="flex items-center gap-3">
            <span className="hidden sm:inline-flex rounded-md bg-gold/15 px-2 py-1 text-[10px] font-semibold uppercase tracking-wider text-forest">
              DEMO DATA
            </span>
            <div className="hidden md:block text-right">
              <p className="text-xs font-semibold text-charcoal leading-tight">{user?.full_name}</p>
              <p className="text-[10px] capitalize text-muted">{user?.role?.replace('_', ' ')}</p>
            </div>
            <button
              onClick={handleLogout}
              title="Sign Out"
              className="rounded-lg border border-border p-2 text-muted hover:bg-ivory hover:text-charcoal transition"
            >
              <LogOut className="h-4 w-4" />
            </button>
            <button
              onClick={() => setMobileOpen(!mobileOpen)}
              className="rounded-lg border border-border p-2 text-charcoal lg:hidden"
            >
              {mobileOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
            </button>
          </div>
        </div>

        {/* Mobile Nav */}
        {mobileOpen && (
          <nav className="border-t border-border bg-white px-4 py-3 grid grid-cols-3 gap-2 lg:hidden">
            {navItems.map((item) => {
              const Icon = item.icon;
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  onClick={() => setMobileOpen(false)}
                  className={({ isActive }) =>
                    `flex flex-col items-center gap-1 rounded-lg p-2 text-[11px] font-medium ${
                      isActive ? 'bg-mint text-forest' : 'text-muted'
                    }`
                  }
                >
                  <Icon className="h-4 w-4" />
                  {item.label}
                </NavLink>
              );
            })}
          </nav>
        )}
      </header>

      {/* Main Content */}
      <main className="mx-auto max-w-[1440px] px-4 py-6 sm:px-6 lg:py-8">
        <Outlet />
      </main>
    </div>
  );
}
