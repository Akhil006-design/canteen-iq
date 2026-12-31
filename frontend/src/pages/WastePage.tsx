import React, { useEffect, useState } from 'react';
import {
  ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid, AreaChart, Area
} from 'recharts';
import { apiFetch, formatINR } from '../services/api';

export default function WastePage() {
  const [days, setDays] = useState(30);
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    apiFetch(`/waste?days=${days}`).then(setData);
  }, [days]);

  if (!data) return <div className="py-12 text-center text-sm text-muted">Loading food waste analytics...</div>;
  const { summary, by_item, trend, records } = data;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold text-forest">Food Waste Analytics</h1>
          <p className="text-sm text-muted">Distinguishing leftover surplus from actually discarded food.</p>
        </div>
        <div className="flex items-center gap-1 rounded-lg border border-border bg-white p-1">
          {[7, 30, 90].map((d) => (
            <button key={d} onClick={() => setDays(d)} className={`rounded-md px-3 py-1.5 text-xs font-medium ${days === d ? 'bg-forest text-white' : 'text-muted'}`}>
              {d} Days
            </button>
          ))}
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="card-surface p-4"><p className="text-xs text-muted">Total Prepared</p><p className="mt-1 font-display text-2xl font-bold text-forest">{summary.total_prepared.toLocaleString()}</p></div>
        <div className="card-surface p-4"><p className="text-xs text-muted">Leftover Surplus</p><p className="mt-1 font-display text-2xl font-bold text-gold">{summary.total_leftover.toLocaleString()}</p></div>
        <div className="card-surface p-4"><p className="text-xs text-muted">Actually Discarded</p><p className="mt-1 font-display text-2xl font-bold text-red-700">{summary.total_discarded.toLocaleString()}</p><p className="text-xs text-muted">{summary.waste_pct}% of prepared</p></div>
        <div className="card-surface p-4"><p className="text-xs text-muted">Estimated Waste Cost</p><p className="mt-1 font-display text-2xl font-bold text-forest">{formatINR(summary.total_cost)}</p></div>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="card-surface p-5">
          <h2 className="font-display text-base font-bold text-forest mb-4">Waste Trend (Discarded Servings)</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={trend}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5E9E5" />
                <XAxis dataKey="date" tick={{ fontSize: 11, fill: '#77817A' }} tickFormatter={(v) => v.slice(5)} />
                <YAxis tick={{ fontSize: 11, fill: '#77817A' }} />
                <Tooltip />
                <Area type="monotone" dataKey="discarded" stroke="#D6A84B" fill="#D6A84B" fillOpacity={0.25} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>
        <div className="card-surface p-5">
          <h2 className="font-display text-base font-bold text-forest mb-4">Highest-Waste Menu Items</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={by_item.slice(0, 8)} layout="vertical" margin={{ left: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5E9E5" />
                <XAxis type="number" tick={{ fontSize: 11, fill: '#77817A' }} />
                <YAxis type="category" dataKey="name" width={120} tick={{ fontSize: 11, fill: '#252C29' }} />
                <Tooltip />
                <Bar dataKey="discarded" fill="#173C32" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="card-surface p-5 overflow-x-auto">
        <h2 className="font-display text-base font-bold text-forest mb-3">Recent Waste Records</h2>
        <table className="w-full text-left text-sm">
          <thead>
            <tr className="border-b border-border text-xs uppercase text-muted">
              <th className="py-2 pr-4">Date</th>
              <th className="py-2 pr-4">Item</th>
              <th className="py-2 pr-4">Prepared</th>
              <th className="py-2 pr-4">Sold</th>
              <th className="py-2 pr-4">Leftover</th>
              <th className="py-2 pr-4">Discarded</th>
              <th className="py-2 pr-4">Waste %</th>
              <th className="py-2">Est. Cost</th>
            </tr>
          </thead>
          <tbody>
            {records.slice(0, 20).map((r: any) => (
              <tr key={r.id} className="border-b border-border/60 last:border-0">
                <td className="py-2.5 pr-4 text-muted">{r.waste_date}</td>
                <td className="py-2.5 pr-4 font-medium text-forest">{r.menu_item_name}</td>
                <td className="py-2.5 pr-4">{r.prepared_qty}</td>
                <td className="py-2.5 pr-4">{r.sold_qty}</td>
                <td className="py-2.5 pr-4 text-gold font-medium">{r.leftover_qty}</td>
                <td className="py-2.5 pr-4 text-red-700 font-medium">{r.discarded_qty}</td>
                <td className="py-2.5 pr-4">{r.waste_pct}%</td>
                <td className="py-2.5">{formatINR(r.estimated_cost)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
