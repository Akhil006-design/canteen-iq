import React, { useEffect, useState } from 'react';
import { Plus, Search, Trash2, CheckCircle2, XCircle } from 'lucide-react';
import { apiFetch, formatINR } from '../services/api';

export default function MenuPage() {
  const [items, setItems] = useState<any[]>([]);
  const [categories, setCategories] = useState<any[]>([]);
  const [search, setSearch] = useState('');
  const [showAdd, setShowAdd] = useState(false);
  const [form, setForm] = useState({ name: '', description: '', category_id: 1, selling_price: 50, cost_price: 20, prep_time_mins: 10 });
  const [msg, setMsg] = useState('');

  const load = () => {
    apiFetch(`/menu${search ? `?search=${encodeURIComponent(search)}` : ''}`).then(setItems);
  };

  useEffect(() => {
    apiFetch('/categories').then((c) => {
      setCategories(c);
      if (c.length) setForm((f) => ({ ...f, category_id: c[0].id }));
    });
  }, []);

  useEffect(() => {
    load();
  }, [search]);

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch('/menu', { method: 'POST', body: JSON.stringify(form) });
      setShowAdd(false);
      setForm({ ...form, name: '', description: '' });
      setMsg('Menu item added.');
      load();
    } catch (err: any) {
      setMsg(err.message);
    }
  };

  const handleDelete = async (id: number) => {
    if (!confirm('Delete this menu item?')) return;
    await apiFetch(`/menu/${id}`, { method: 'DELETE' });
    load();
  };

  const toggleAvail = async (item: any) => {
    await apiFetch(`/menu/${item.id}`, {
      method: 'PUT',
      body: JSON.stringify({ is_available: !item.is_available }),
    });
    load();
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold text-forest">Menu Management</h1>
          <p className="text-sm text-muted">Manage dishes, pricing, availability, and 30-day performance.</p>
        </div>
        <button onClick={() => setShowAdd(!showAdd)} className="btn-primary">
          <Plus className="h-4 w-4" /> Add Menu Item
        </button>
      </div>

      {msg && <div className="rounded-lg bg-mint px-4 py-2 text-sm text-forest">{msg}</div>}

      {showAdd && (
        <form onSubmit={handleAdd} className="card-surface p-5 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          <input required placeholder="Item name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className="rounded-lg border border-border px-3 py-2 text-sm" />
          <select value={form.category_id} onChange={(e) => setForm({ ...form, category_id: Number(e.target.value) })} className="rounded-lg border border-border px-3 py-2 text-sm">
            {categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>
          <input type="number" required placeholder="Selling price (INR)" value={form.selling_price} onChange={(e) => setForm({ ...form, selling_price: Number(e.target.value) })} className="rounded-lg border border-border px-3 py-2 text-sm" />
          <input type="number" required placeholder="Cost price (INR)" value={form.cost_price} onChange={(e) => setForm({ ...form, cost_price: Number(e.target.value) })} className="rounded-lg border border-border px-3 py-2 text-sm" />
          <input placeholder="Description" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} className="rounded-lg border border-border px-3 py-2 text-sm sm:col-span-2" />
          <div className="flex gap-2">
            <button type="submit" className="btn-primary">Save Item</button>
            <button type="button" onClick={() => setShowAdd(false)} className="btn-secondary">Cancel</button>
          </div>
        </form>
      )}

      <div className="relative max-w-sm">
        <Search className="absolute left-3 top-2.5 h-4 w-4 text-muted" />
        <input
          placeholder="Search menu items..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="w-full rounded-lg border border-border bg-white py-2 pl-9 pr-3 text-sm focus:border-primary focus:outline-none"
        />
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {items.map((item) => (
          <div key={item.id} className="card-surface p-5 flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between gap-2">
                <span className="rounded-md bg-mint px-2 py-0.5 text-[11px] font-medium text-primary">{item.category_name}</span>
                <button onClick={() => toggleAvail(item)} className={`inline-flex items-center gap-1 text-xs font-medium ${item.is_available ? 'text-primary' : 'text-red-600'}`}>
                  {item.is_available ? <CheckCircle2 className="h-3.5 w-3.5" /> : <XCircle className="h-3.5 w-3.5" />}
                  {item.is_available ? 'Available' : 'Unavailable'}
                </button>
              </div>
              <h3 className="mt-3 font-display text-base font-bold text-forest">{item.name}</h3>
              <p className="mt-1 text-xs text-muted line-clamp-2">{item.description}</p>
            </div>
            <div className="mt-4 flex items-end justify-between border-t border-border pt-3">
              <div>
                <p className="font-display text-lg font-bold text-forest">{formatINR(item.selling_price)}</p>
                <p className="text-[11px] text-muted">Cost {formatINR(item.cost_price)} • {item.total_sold_30d} sold / 30d</p>
              </div>
              <button onClick={() => handleDelete(item.id)} className="rounded-lg p-1.5 text-muted hover:bg-red-50 hover:text-red-600" title="Delete">
                <Trash2 className="h-4 w-4" />
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
