import React, { useEffect, useState } from 'react';
import { apiFetch, formatINR } from '../services/api';

export default function SalesPage() {
  const [days, setDays] = useState(30);
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    apiFetch(`/sales?days=${days}&limit=50`).then(setData);
  }, [days]);

  if (!data) return <div className="py-12 text-center text-sm text-muted">Loading sales transactions...</div>;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold text-forest">Sales & Revenue</h1>
          <p className="text-sm text-muted">Database-backed transaction history and payment breakdown.</p>
        </div>
        <div className="flex items-center gap-1 rounded-lg border border-border bg-white p-1">
          {[7, 30, 90].map((d) => (
            <button key={d} onClick={() => setDays(d)} className={`rounded-md px-3 py-1.5 text-xs font-medium ${days === d ? 'bg-forest text-white' : 'text-muted'}`}>
              {d} Days
            </button>
          ))}
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        <div className="card-surface p-4"><p className="text-xs text-muted">Total Revenue</p><p className="mt-1 font-display text-2xl font-bold text-forest">{formatINR(data.summary.total_revenue)}</p></div>
        <div className="card-surface p-4"><p className="text-xs text-muted">Total Orders</p><p className="mt-1 font-display text-2xl font-bold text-forest">{data.summary.total_orders.toLocaleString()}</p></div>
        <div className="card-surface p-4"><p className="text-xs text-muted">Average Order Value</p><p className="mt-1 font-display text-2xl font-bold text-forest">{formatINR(data.summary.avg_order_value)}</p></div>
      </div>

      <div className="card-surface p-5">
        <h2 className="font-display text-base font-bold text-forest mb-3">Payment Method Breakdown</h2>
        <div className="grid gap-3 sm:grid-cols-4">
          {data.payments.map((p: any) => (
            <div key={p.method} className="rounded-lg border border-border bg-ivory p-3.5">
              <p className="text-xs font-semibold text-muted">{p.method}</p>
              <p className="mt-1 font-display text-lg font-bold text-forest">{formatINR(p.revenue)}</p>
              <p className="text-[11px] text-muted">{p.orders} orders</p>
            </div>
          ))}
        </div>
      </div>

      <div className="card-surface p-5 overflow-x-auto">
        <h2 className="font-display text-base font-bold text-forest mb-3">Recent Transactions</h2>
        <table className="w-full text-left text-sm">
          <thead>
            <tr className="border-b border-border text-xs uppercase text-muted">
              <th className="py-2 pr-4">Reference</th>
              <th className="py-2 pr-4">Date & Time</th>
              <th className="py-2 pr-4">Items</th>
              <th className="py-2 pr-4">Payment</th>
              <th className="py-2 text-right">Amount</th>
            </tr>
          </thead>
          <tbody>
            {data.transactions.map((t: any) => (
              <tr key={t.id} className="border-b border-border/60 last:border-0">
                <td className="py-2.5 pr-4 font-mono text-xs text-forest">{t.transaction_ref}</td>
                <td className="py-2.5 pr-4 text-xs text-muted">{new Date(t.sold_at).toLocaleString()}</td>
                <td className="py-2.5 pr-4 text-xs">{t.items.map((i: any) => `${i.quantity}× ${i.menu_item_name}`).join(', ')}</td>
                <td className="py-2.5 pr-4"><span className="rounded bg-mint px-2 py-0.5 text-[11px] font-medium text-primary">{t.payment_method}</span></td>
                <td className="py-2.5 text-right font-semibold text-forest">{formatINR(t.total_amount)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
