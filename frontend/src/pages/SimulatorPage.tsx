import React, { useEffect, useState } from 'react';
import { Sliders, Info } from 'lucide-react';
import {
  ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid, Legend
} from 'recharts';
import { apiFetch, formatINR } from '../services/api';

export default function SimulatorPage() {
  const [params, setParams] = useState({
    demand_change_pct: 10,
    prep_change_pct: 0,
    price_change_pct: 5,
    ingredient_cost_change_pct: 0,
    safety_buffer_pct: 10,
  });
  const [result, setResult] = useState<any>(null);

  useEffect(() => {
    const t = setTimeout(() => {
      apiFetch('/simulator/what-if', {
        method: 'POST',
        body: JSON.stringify(params),
      }).then(setResult);
    }, 180);
    return () => clearTimeout(t);
  }, [params]);

  const chartData = result
    ? [
        { metric: 'Revenue', Baseline: result.baseline.revenue, Simulated: result.simulated.revenue },
        { metric: 'Prep Cost', Baseline: result.baseline.prep_cost, Simulated: result.simulated.prep_cost },
        { metric: 'Waste Cost', Baseline: result.baseline.waste_cost, Simulated: result.simulated.waste_cost },
        { metric: 'Daily Profit', Baseline: result.baseline.profit, Simulated: result.simulated.profit },
      ]
    : [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-bold text-forest">What-If Scenario Simulator</h1>
        <p className="text-sm text-muted">Safely model hypothetical demand, pricing, and buffer changes without altering live data.</p>
      </div>

      <div className="flex items-center gap-2 rounded-lg border border-gold/40 bg-gold/10 px-4 py-2.5 text-xs font-medium text-forest">
        <Info className="h-4 w-4 text-gold shrink-0" />
        Hypothetical simulation only — no sales, inventory, or preparation records are modified.
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="card-surface p-6 space-y-5">
          <div className="flex items-center gap-2 font-display text-base font-bold text-forest">
            <Sliders className="h-4 w-4 text-primary" /> Scenario Controls
          </div>

          {[
            { key: 'demand_change_pct', label: 'Expected Demand Change', min: -40, max: 60 },
            { key: 'prep_change_pct', label: 'Preparation Adjustment', min: -30, max: 40 },
            { key: 'price_change_pct', label: 'Selling Price Change', min: -20, max: 30 },
            { key: 'ingredient_cost_change_pct', label: 'Ingredient Cost Change', min: -20, max: 40 },
            { key: 'safety_buffer_pct', label: 'Safety Buffer', min: 0, max: 30 },
          ].map((ctrl) => (
            <div key={ctrl.key}>
              <div className="flex justify-between text-xs mb-1">
                <span className="font-medium text-charcoal">{ctrl.label}</span>
                <span className="font-semibold text-primary">
                  {(params as any)[ctrl.key] > 0 ? '+' : ''}{(params as any)[ctrl.key]}%
                </span>
              </div>
              <input
                type="range"
                min={ctrl.min}
                max={ctrl.max}
                value={(params as any)[ctrl.key]}
                onChange={(e) => setParams({ ...params, [ctrl.key]: Number(e.target.value) })}
                className="w-full accent-forest"
              />
            </div>
          ))}
        </div>

        <div className="card-surface p-6 lg:col-span-2">
          <h2 className="font-display text-base font-bold text-forest mb-4">Baseline vs. Simulated Daily Impact (INR)</h2>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5E9E5" />
                <XAxis dataKey="metric" tick={{ fontSize: 12, fill: '#252C29' }} />
                <YAxis tick={{ fontSize: 11, fill: '#77817A' }} />
                <Tooltip formatter={(val: any) => formatINR(Number(val))} />
                <Legend />
                <Bar dataKey="Baseline" fill="#77817A" radius={[4, 4, 0, 0]} />
                <Bar dataKey="Simulated" fill="#247A59" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          {result && (
            <div className="mt-5 grid grid-cols-2 sm:grid-cols-4 gap-3">
              {[
                { label: 'Revenue Δ', val: result.delta.revenue },
                { label: 'Prep Cost Δ', val: result.delta.prep_cost },
                { label: 'Waste Cost Δ', val: result.delta.waste_cost },
                { label: 'Profit Δ', val: result.delta.profit },
              ].map((d) => (
                <div key={d.label} className="rounded-lg border border-border bg-ivory p-3">
                  <p className="text-[11px] text-muted">{d.label}</p>
                  <p className={`mt-0.5 font-display text-base font-bold ${d.val >= 0 ? 'text-primary' : 'text-red-700'}`}>
                    {d.val >= 0 ? '+' : ''}{formatINR(d.val)}
                  </p>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
