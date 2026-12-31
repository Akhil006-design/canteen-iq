import React, { useEffect, useState } from 'react';
import {
  IndianRupee, ShoppingBag, TrendingUp, Trash2, Boxes, Sparkles, AlertTriangle, CheckCircle2, Info
} from 'lucide-react';
import {
  ResponsiveContainer, AreaChart, Area, XAxis, YAxis, Tooltip, CartesianGrid,
  BarChart, Bar, PieChart, Pie, Cell, Legend
} from 'recharts';
import { apiFetch, formatINR } from '../services/api';

const PIE_COLORS = ['#173C32', '#247A59', '#D6A84B', '#77817A'];

export default function OverviewPage() {
  const [days, setDays] = useState(30);
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    setLoading(true);
    setError('');
    apiFetch(`/dashboard/overview?days=${days}`)
      .then(setData)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [days]);

  if (loading && !data) {
    return <div className="py-12 text-center text-sm text-muted">Loading executive overview...</div>;
  }
  if (error) {
    return <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">{error}</div>;
  }
  if (!data) return null;

  const { kpis, charts, insights } = data;

  const kpiCards = [
    { label: "Today's Revenue", value: formatINR(kpis.today_revenue), sub: `${kpis.today_orders} orders`, icon: IndianRupee },
    { label: `${days}d Period Revenue`, value: formatINR(kpis.period_revenue), sub: kpis.rev_change_pct !== null ? `${kpis.rev_change_pct > 0 ? '+' : ''}${kpis.rev_change_pct}% vs prior` : 'Baseline window', icon: TrendingUp },
    { label: 'Total Orders', value: kpis.total_orders.toLocaleString('en-IN'), sub: `Avg ${formatINR(kpis.avg_order_value)} / order`, icon: ShoppingBag },
    { label: 'Next-Day Demand', value: kpis.predicted_demand_next_day > 0 ? `${kpis.predicted_demand_next_day} srv` : 'Run Forecast', sub: 'ML predicted servings', icon: Sparkles },
    { label: 'Food Waste %', value: `${kpis.waste_pct}%`, sub: `Est. ${formatINR(kpis.waste_cost)} discarded`, icon: Trash2 },
    { label: 'Inventory Health', value: `${kpis.inventory_health_pct}%`, sub: `${kpis.low_stock_count} low-stock alert(s)`, icon: Boxes },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold text-forest">Executive Overview</h1>
          <p className="text-sm text-muted">
            Window: {data.period_start} to {data.period_end}
            {data.is_demo && ' • Showing synthetic DEMO DATA'}
          </p>
        </div>
        <div className="flex items-center gap-1 rounded-lg border border-border bg-white p-1">
          {[7, 30, 90].map((d) => (
            <button
              key={d}
              onClick={() => setDays(d)}
              className={`rounded-md px-3 py-1.5 text-xs font-medium transition ${
                days === d ? 'bg-forest text-white' : 'text-muted hover:text-charcoal'
              }`}
            >
              {d} Days
            </button>
          ))}
        </div>
      </div>

      {/* KPI Grid */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
        {kpiCards.map((k) => {
          const Icon = k.icon;
          return (
            <div key={k.label} className="card-surface p-4">
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-muted">{k.label}</span>
                <div className="flex h-7 w-7 items-center justify-center rounded-md bg-mint text-primary">
                  <Icon className="h-3.5 w-3.5" />
                </div>
              </div>
              <p className="mt-2 font-display text-xl font-bold text-forest">{k.value}</p>
              <p className="mt-0.5 text-[11px] text-muted">{k.sub}</p>
            </div>
          );
        })}
      </div>

      {/* Charts Row 1 */}
      <div className="grid gap-6 lg:grid-cols-3">
        <div className="card-surface p-5 lg:col-span-2">
          <h2 className="font-display text-base font-bold text-forest mb-1">Revenue Trend</h2>
          <p className="text-xs text-muted mb-4">Daily sales revenue (INR)</p>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={charts.revenue_trend}>
                <defs>
                  <linearGradient id="revGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#247A59" stopOpacity={0.28} />
                    <stop offset="95%" stopColor="#247A59" stopOpacity={0.02} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5E9E5" />
                <XAxis dataKey="date" tick={{ fontSize: 11, fill: '#77817A' }} tickFormatter={(v) => v.slice(5)} />
                <YAxis tick={{ fontSize: 11, fill: '#77817A' }} />
                <Tooltip formatter={(val: any) => formatINR(Number(val))} />
                <Area type="monotone" dataKey="revenue" stroke="#173C32" strokeWidth={2} fill="url(#revGrad)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card-surface p-5">
          <h2 className="font-display text-base font-bold text-forest mb-1">Revenue by Category</h2>
          <p className="text-xs text-muted mb-4">Contribution share</p>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={charts.category_revenue} dataKey="value" nameKey="name" innerRadius={55} outerRadius={85} paddingAngle={3}>
                  {charts.category_revenue.map((_: any, i: number) => (
                    <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip formatter={(val: any) => formatINR(Number(val))} />
                <Legend wrapperStyle={{ fontSize: '12px' }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Charts Row 2 */}
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="card-surface p-5">
          <h2 className="font-display text-base font-bold text-forest mb-1">Top-Selling Menu Items</h2>
          <p className="text-xs text-muted mb-4">By total revenue generated</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={charts.top_items} layout="vertical" margin={{ left: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5E9E5" />
                <XAxis type="number" tick={{ fontSize: 11, fill: '#77817A' }} />
                <YAxis type="category" dataKey="name" width={120} tick={{ fontSize: 11, fill: '#252C29' }} />
                <Tooltip formatter={(val: any) => formatINR(Number(val))} />
                <Bar dataKey="revenue" fill="#247A59" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card-surface p-5">
          <h2 className="font-display text-base font-bold text-forest mb-1">Peak-Hour Demand Distribution</h2>
          <p className="text-xs text-muted mb-4">Servings sold by hour of day</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={charts.peak_hours}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5E9E5" />
                <XAxis dataKey="hour" tick={{ fontSize: 11, fill: '#77817A' }} />
                <YAxis tick={{ fontSize: 11, fill: '#77817A' }} />
                <Tooltip />
                <Bar dataKey="orders" fill="#D6A84B" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Operational Insights */}
      <div className="card-surface p-5">
        <h2 className="font-display text-base font-bold text-forest mb-4">Today's Operational Insights</h2>
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
          {insights.map((ins: any, idx: number) => {
            const Icon = ins.type === 'warning' ? AlertTriangle : ins.type === 'positive' ? CheckCircle2 : Info;
            const badgeColor =
              ins.type === 'warning' ? 'bg-amber-50 text-amber-700 border-amber-200'
              : ins.type === 'positive' ? 'bg-mint text-forest border-primary/20'
              : 'bg-ivory text-charcoal border-border';
            return (
              <div key={idx} className={`rounded-xl border p-4 ${badgeColor}`}>
                <div className="flex items-center gap-2 font-display text-sm font-bold mb-1.5">
                  <Icon className="h-4 w-4 shrink-0" />
                  {ins.title}
                </div>
                <p className="text-xs leading-relaxed opacity-90">{ins.message}</p>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
