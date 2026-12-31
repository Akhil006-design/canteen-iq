import React from 'react';
import { FileDown, FileSpreadsheet } from 'lucide-react';
import { getToken } from '../services/api';

const downloadFile = async (url: string, filename: string) => {
  const token = getToken();
  const res = await fetch(url, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  const blob = await res.blob();
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = filename;
  a.click();
  URL.revokeObjectURL(a.href);
};

const reports = [
  { key: 'sales', title: 'Sales & Revenue Report', desc: 'Recent transaction ledger with amounts, payment methods, and status.' },
  { key: 'waste', title: 'Food Waste Report', desc: 'Prepared, sold, leftover, discarded servings, and estimated monetary loss.' },
  { key: 'inventory', title: 'Inventory Stock Report', desc: 'Current ingredient levels, minimum thresholds, suppliers, and alerts.' },
  { key: 'forecast', title: 'Demand Forecast Report', desc: '7-day predicted demand, historical averages, and recommended prep quantities.' },
];

export default function ReportsPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-bold text-forest">Reports & Exports</h1>
        <p className="text-sm text-muted">Download live database reports in CSV or branded PDF format.</p>
      </div>

      <div className="grid gap-5 md:grid-cols-2">
        {reports.map((r) => (
          <div key={r.key} className="card-surface p-6 flex flex-col justify-between">
            <div>
              <h2 className="font-display text-lg font-bold text-forest">{r.title}</h2>
              <p className="mt-1.5 text-sm text-muted">{r.desc}</p>
            </div>
            <div className="mt-5 flex flex-wrap gap-3">
              <button
                onClick={() => downloadFile(`/api/reports/csv?report_type=${r.key}`, `canteeniq_${r.key}_report.csv`)}
                className="btn-secondary text-xs"
              >
                <FileSpreadsheet className="h-4 w-4 text-primary" /> Export CSV
              </button>
              <button
                onClick={() => downloadFile(`/api/reports/pdf?report_type=${r.key}`, `canteeniq_${r.key}_report.pdf`)}
                className="btn-primary text-xs"
              >
                <FileDown className="h-4 w-4" /> Export PDF
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
