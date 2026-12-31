import React, { useEffect, useState } from 'react';
import { AlertTriangle, Plus, CheckCircle2 } from 'lucide-react';
import { apiFetch, formatINR } from '../services/api';

export default function InventoryPage() {
  const [items, setItems] = useState<any[]>([]);
  const [txs, setTxs] = useState<any[]>([]);
  const [adjusting, setAdjusting] = useState<any>(null);
  const [qty, setQty] = useState(10);
  const [txType, setTxType] = useState('purchase');
  const [msg, setMsg] = useState('');

  const load = () => {
    apiFetch('/inventory').then(setItems);
    apiFetch('/inventory/transactions').then(setTxs);
  };

  useEffect(() => {
    load();
  }, []);

  const handleAdjust = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!adjusting) return;
    await apiFetch(`/inventory/${adjusting.id}/adjust`, {
      method: 'POST',
      body: JSON.stringify({ tx_type: txType, quantity: Number(qty), notes: `Manual ${txType}` }),
    });
    setMsg(`Updated stock for ${adjusting.name}.`);
    setAdjusting(null);
    load();
  };

  const lowCount = items.filter((i) => i.status === 'Low Stock' || i.status === 'Out of Stock').length;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold text-forest">Inventory Intelligence</h1>
          <p className="text-sm text-muted">Monitor ingredient stock levels, thresholds, and movement history.</p>
        </div>
        {lowCount > 0 && (
          <div className="inline-flex items-center gap-2 rounded-lg border border-amber-200 bg-amber-50 px-3.5 py-2 text-xs font-semibold text-amber-800">
            <AlertTriangle className="h-4 w-4" /> {lowCount} ingredient(s) need replenishment
          </div>
        )}
      </div>

      {msg && <div className="flex items-center gap-2 rounded-lg bg-mint px-4 py-2 text-sm text-forest"><CheckCircle2 className="h-4 w-4" />{msg}</div>}

      {adjusting && (
        <form onSubmit={handleAdjust} className="card-surface p-5 flex flex-wrap items-end gap-4 border-primary/40">
          <div>
            <p className="text-xs text-muted mb-1">Adjusting</p>
            <p className="font-display text-sm font-bold text-forest">{adjusting.name} ({adjusting.unit})</p>
          </div>
          <select value={txType} onChange={(e) => setTxType(e.target.value)} className="rounded-lg border border-border px-3 py-2 text-sm">
            <option value="purchase">Purchase (+)</option>
            <option value="consumption">Consumption (-)</option>
            <option value="waste">Waste (-)</option>
            <option value="adjustment">Set Exact Stock</option>
          </select>
          <input type="number" step="0.1" min="0.1" required value={qty} onChange={(e) => setQty(Number(e.target.value))} className="w-28 rounded-lg border border-border px-3 py-2 text-sm" />
          <button type="submit" className="btn-primary">Update Stock</button>
          <button type="button" onClick={() => setAdjusting(null)} className="btn-secondary">Cancel</button>
        </form>
      )}

      <div className="card-surface p-5 overflow-x-auto">
        <table className="w-full text-left text-sm">
          <thead>
            <tr className="border-b border-border text-xs uppercase text-muted">
              <th className="py-2.5 pr-4">Ingredient</th>
              <th className="py-2.5 pr-4">Stock</th>
              <th className="py-2.5 pr-4">Min Threshold</th>
              <th className="py-2.5 pr-4">Cost / Unit</th>
              <th className="py-2.5 pr-4">Supplier</th>
              <th className="py-2.5 pr-4">Status</th>
              <th className="py-2.5 text-right">Action</th>
            </tr>
          </thead>
          <tbody>
            {items.map((ing) => (
              <tr key={ing.id} className="border-b border-border/60 last:border-0 hover:bg-ivory/60">
                <td className="py-3 pr-4 font-semibold text-forest">{ing.name}</td>
                <td className="py-3 pr-4 font-medium">{ing.current_stock} {ing.unit}</td>
                <td className="py-3 pr-4 text-muted">{ing.min_threshold} {ing.unit}</td>
                <td className="py-3 pr-4">{formatINR(ing.cost_per_unit)}</td>
                <td className="py-3 pr-4 text-muted">{ing.supplier}</td>
                <td className="py-3 pr-4">
                  <span className={`rounded-md px-2 py-0.5 text-xs font-semibold ${
                    ing.status === 'Healthy' ? 'bg-mint text-primary'
                    : ing.status === 'Low Stock' ? 'bg-amber-100 text-amber-800'
                    : 'bg-red-100 text-red-700'
                  }`}>
                    {ing.status}
                  </span>
                </td>
                <td className="py-3 text-right">
                  <button onClick={() => { setAdjusting(ing); setQty(10); }} className="inline-flex items-center gap-1 rounded-md border border-border px-2.5 py-1 text-xs font-medium hover:bg-mint/60">
                    <Plus className="h-3 w-3" /> Update
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="card-surface p-5">
        <h2 className="font-display text-base font-bold text-forest mb-3">Recent Stock Movements</h2>
        <div className="overflow-x-auto max-h-64">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-border uppercase text-muted">
                <th className="py-2 pr-4">Ingredient</th>
                <th className="py-2 pr-4">Type</th>
                <th className="py-2 pr-4">Quantity</th>
                <th className="py-2 pr-4">Notes</th>
                <th className="py-2">Date</th>
              </tr>
            </thead>
            <tbody>
              {txs.map((t) => (
                <tr key={t.id} className="border-b border-border/50 last:border-0">
                  <td className="py-2 pr-4 font-medium text-forest">{t.ingredient_name}</td>
                  <td className="py-2 pr-4 capitalize">{t.tx_type}</td>
                  <td className="py-2 pr-4">{t.quantity}</td>
                  <td className="py-2 pr-4 text-muted">{t.notes}</td>
                  <td className="py-2 text-muted">{new Date(t.created_at).toLocaleDateString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
