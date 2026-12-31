import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Leaf, Clock, CheckCircle2, XCircle, ArrowLeft } from 'lucide-react';
import { apiFetch, formatINR } from '../services/api';

interface StudentItem {
  id: number;
  name: string;
  description: string;
  category_name: string;
  selling_price: number;
  is_available: boolean;
  is_vegetarian: boolean;
  prep_time_mins: number;
}

export default function StudentMenuPage() {
  const [items, setItems] = useState<StudentItem[]>([]);
  const [cat, setCat] = useState('All');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiFetch<StudentItem[]>('/student/menu')
      .then(setItems)
      .finally(() => setLoading(false));
  }, []);

  const categories = ['All', ...Array.from(new Set(items.map((i) => i.category_name)))];
  const filtered = cat === 'All' ? items : items.filter((i) => i.category_name === cat);

  return (
    <div className="min-h-screen bg-ivory">
      <header className="border-b border-border bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-forest text-white">
              <Leaf className="h-5 w-5" />
            </div>
            <div>
              <h1 className="font-display text-lg font-bold text-forest leading-tight">CanteenIQ</h1>
              <p className="text-[11px] text-muted">Today's Student Menu</p>
            </div>
          </div>
          <Link to="/" className="btn-secondary text-xs">
            <ArrowLeft className="h-3.5 w-3.5" /> Back to Home
          </Link>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-6 py-10">
        <div className="mb-8 flex flex-wrap items-center justify-between gap-4">
          <div>
            <h2 className="font-display text-2xl font-bold text-forest">Freshly Prepared Today</h2>
            <p className="text-sm text-muted">Live menu availability and prices. Read-only student view.</p>
          </div>
          <div className="flex flex-wrap gap-2">
            {categories.map((c) => (
              <button
                key={c}
                onClick={() => setCat(c)}
                className={`rounded-lg px-3.5 py-1.5 text-xs font-medium transition ${
                  cat === c ? 'bg-forest text-white' : 'bg-white border border-border text-charcoal hover:bg-mint/60'
                }`}
              >
                {c}
              </button>
            ))}
          </div>
        </div>

        {loading ? (
          <p className="text-sm text-muted">Loading today's menu...</p>
        ) : (
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {filtered.map((item) => (
              <div key={item.id} className="card-surface p-5 flex flex-col justify-between">
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <span className="rounded-md bg-mint px-2 py-0.5 text-[11px] font-medium text-primary">
                      {item.category_name}
                    </span>
                    {item.is_available ? (
                      <span className="inline-flex items-center gap-1 text-[11px] font-medium text-primary">
                        <CheckCircle2 className="h-3.5 w-3.5" /> Available
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1 text-[11px] font-medium text-red-600">
                        <XCircle className="h-3.5 w-3.5" /> Sold Out
                      </span>
                    )}
                  </div>
                  <h3 className="mt-3 font-display text-lg font-bold text-forest">{item.name}</h3>
                  <p className="mt-1 text-sm text-muted">{item.description}</p>
                </div>
                <div className="mt-5 flex items-center justify-between border-t border-border pt-3">
                  <span className="font-display text-lg font-bold text-forest">{formatINR(item.selling_price)}</span>
                  <span className="inline-flex items-center gap-1 text-xs text-muted">
                    <Clock className="h-3.5 w-3.5" /> ~{item.prep_time_mins} mins
                  </span>
                </div>
              </div>
            ))}
          </div>
        )}
      </main>
    </div>
  );
}
