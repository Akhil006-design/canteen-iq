import React, { useEffect, useState } from 'react';
import { CheckCircle2 } from 'lucide-react';
import { apiFetch } from '../services/api';

export default function SettingsPage() {
  const [name, setName] = useState('');
  const [buffer, setBuffer] = useState(10);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    apiFetch('/settings').then((s) => {
      setName(s.institution_name);
      setBuffer(s.safety_buffer_pct);
    });
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaved(false);
    await apiFetch('/settings', {
      method: 'PUT',
      body: JSON.stringify({ institution_name: name, safety_buffer_pct: Number(buffer) }),
    });
    setSaved(true);
  };

  return (
    <div className="max-w-xl space-y-6">
      <div>
        <h1 className="font-display text-2xl font-bold text-forest">Operational Settings</h1>
        <p className="text-sm text-muted">Configure your institution profile and demand forecasting safety buffer.</p>
      </div>

      <form onSubmit={handleSave} className="card-surface p-6 space-y-4">
        <div>
          <label className="mb-1 block text-xs font-medium text-charcoal">Institution Name</label>
          <input value={name} onChange={(e) => setName(e.target.value)} className="w-full rounded-lg border border-border px-3 py-2 text-sm focus:border-primary focus:outline-none" />
        </div>
        <div>
          <label className="mb-1 block text-xs font-medium text-charcoal">Default Preparation Safety Buffer (%)</label>
          <input type="number" min={0} max={50} value={buffer} onChange={(e) => setBuffer(Number(e.target.value))} className="w-full rounded-lg border border-border px-3 py-2 text-sm focus:border-primary focus:outline-none" />
          <p className="mt-1 text-xs text-muted">Applied on top of predicted demand to calculate recommended preparation quantity.</p>
        </div>
        <button type="submit" className="btn-primary">Save Settings</button>
        {saved && (
          <p className="flex items-center gap-1.5 text-sm text-primary">
            <CheckCircle2 className="h-4 w-4" /> Settings saved successfully.
          </p>
        )}
      </form>
    </div>
  );
}
