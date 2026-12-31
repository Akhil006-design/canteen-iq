import React, { useEffect, useState } from 'react';
import { RefreshCw, Sparkles, CheckCircle2 } from 'lucide-react';
import {
  ResponsiveContainer, LineChart, Line, XAxis, YAxis, Tooltip, CartesianGrid, Legend
} from 'recharts';
import { apiFetch } from '../services/api';

export default function ForecastingPage() {
  const [data, setData] = useState<any>(null);
  const [selectedItem, setSelectedItem] = useState('All');
  const [loading, setLoading] = useState(true);
  const [training, setTraining] = useState(false);
  const [msg, setMsg] = useState('');

  const loadForecasts = () => {
    setLoading(true);
    apiFetch('/forecasts?horizon=7')
      .then(setData)
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadForecasts();
  }, []);

  const handleRetrain = async () => {
    setTraining(true);
    setMsg('');
    try {
      const res = await apiFetch('/forecasts/train?horizon=7', { method: 'POST' });
      setMsg(`Model trained (${res.evaluation.best_model}). Generated ${res.forecasts_generated} forecast entries.`);
      loadForecasts();
    } catch (e: any) {
      setMsg(e.message);
    } finally {
      setTraining(false);
    }
  };

  if (loading && !data) return <div className="py-12 text-center text-sm text-muted">Loading demand forecasts...</div>;
  if (!data) return null;

  const items = ['All', ...Array.from(new Set((data.forecasts || []).map((f: any) => f.menu_item_name))) as string[]];
  const filtered = selectedItem === 'All'
    ? data.forecasts
    : data.forecasts.filter((f: any) => f.menu_item_name === selectedItem);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold text-forest">AI Demand Forecasting</h1>
          <p className="text-sm text-muted">
            Best Model: <span className="font-semibold text-primary">{data.best_model}</span>
            {data.trained_at && ` • Evaluated on ${data.test_days}-day held-out test split (trained ${data.trained_at})`}
          </p>
        </div>
        <button onClick={handleRetrain} disabled={training} className="btn-primary">
          <RefreshCw className={`h-4 w-4 ${training ? 'animate-spin' : ''}`} />
          {training ? 'Training Models...' : 'Retrain & Forecast'}
        </button>
      </div>

      {msg && (
        <div className="flex items-center gap-2 rounded-lg border border-primary/30 bg-mint px-4 py-2.5 text-sm text-forest">
          <CheckCircle2 className="h-4 w-4 text-primary" /> {msg}
        </div>
      )}

      {/* Model Evaluation Metrics */}
      {data.metrics?.length > 0 && (
        <div className="card-surface p-5">
          <h2 className="font-display text-base font-bold text-forest mb-1">Model Comparison (Chronological Test Split)</h2>
          <p className="text-xs text-muted mb-4">Evaluated strictly on held-out dates — never training accuracy.</p>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-border text-xs uppercase text-muted">
                  <th className="py-2.5 pr-4">Model</th>
                  <th className="py-2.5 pr-4">Type</th>
                  <th className="py-2.5 pr-4">MAE (servings)</th>
                  <th className="py-2.5 pr-4">RMSE</th>
                  <th className="py-2.5 pr-4">MAPE (%)</th>
                </tr>
              </thead>
              <tbody>
                {data.metrics.map((m: any) => (
                  <tr key={m.model} className="border-b border-border/60 last:border-0">
                    <td className="py-3 pr-4 font-semibold text-forest flex items-center gap-2">
                      {m.model}
                      {m.model === data.best_model && (
                        <span className="rounded bg-mint px-2 py-0.5 text-[10px] font-semibold text-primary">BEST</span>
                      )}
                    </td>
                    <td className="py-3 pr-4 capitalize text-muted">{m.type}</td>
                    <td className="py-3 pr-4 font-medium">{m.mae}</td>
                    <td className="py-3 pr-4">{m.rmse}</td>
                    <td className="py-3 pr-4">{m.mape !== null ? `${m.mape}%` : 'N/A'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Actual vs Predicted Chart */}
      {data.actual_vs_predicted?.length > 0 && (
        <div className="card-surface p-5">
          <h2 className="font-display text-base font-bold text-forest mb-1">Recent Actual vs. Predicted Total Demand</h2>
          <p className="text-xs text-muted mb-4">Last 14 recorded days across all menu items</p>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data.actual_vs_predicted}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5E9E5" />
                <XAxis dataKey="date" tick={{ fontSize: 11, fill: '#77817A' }} tickFormatter={(v) => v.slice(5)} />
                <YAxis tick={{ fontSize: 11, fill: '#77817A' }} />
                <Tooltip />
                <Legend />
                <Line type="monotone" dataKey="actual" stroke="#173C32" strokeWidth={2.5} name="Actual Sold" dot={{ r: 3 }} />
                <Line type="monotone" dataKey="predicted" stroke="#D6A84B" strokeWidth={2} strokeDasharray="5 5" name="Predicted Demand" dot={{ r: 3 }} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {/* Forecast Table */}
      <div className="card-surface p-5">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
          <div className="flex items-center gap-2">
            <Sparkles className="h-4 w-4 text-primary" />
            <h2 className="font-display text-base font-bold text-forest">7-Day Item Forecasts & Prep Recommendations</h2>
          </div>
          <select
            value={selectedItem}
            onChange={(e) => setSelectedItem(e.target.value)}
            className="rounded-lg border border-border bg-white px-3 py-1.5 text-xs focus:border-primary focus:outline-none"
          >
            {items.map((it) => (
              <option key={it} value={it}>{it}</option>
            ))}
          </select>
        </div>
        <div className="overflow-x-auto max-h-[420px]">
          <table className="w-full text-left text-sm">
            <thead className="sticky top-0 bg-white">
              <tr className="border-b border-border text-xs uppercase text-muted">
                <th className="py-2.5 pr-4">Date</th>
                <th className="py-2.5 pr-4">Menu Item</th>
                <th className="py-2.5 pr-4">Predicted</th>
                <th className="py-2.5 pr-4">Range (80%)</th>
                <th className="py-2.5 pr-4">Hist. Avg</th>
                <th className="py-2.5 pr-4">Recommended Prep</th>
              </tr>
            </thead>
            <tbody>
              {filtered.slice(0, 60).map((f: any, idx: number) => (
                <tr key={idx} className="border-b border-border/60 last:border-0 hover:bg-ivory/60">
                  <td className="py-2.5 pr-4 text-muted">{f.forecast_date}</td>
                  <td className="py-2.5 pr-4 font-medium text-forest">{f.menu_item_name}</td>
                  <td className="py-2.5 pr-4 font-semibold">{f.predicted_demand}</td>
                  <td className="py-2.5 pr-4 text-xs text-muted">{f.lower_bound} – {f.upper_bound}</td>
                  <td className="py-2.5 pr-4 text-muted">{f.historical_avg}</td>
                  <td className="py-2.5 pr-4">
                    <span className="rounded-md bg-mint px-2.5 py-1 text-xs font-semibold text-forest">
                      {f.recommended_prep} servings
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
