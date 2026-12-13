import { useEffect, useState } from 'react';
import { getHealth, type HealthResponse } from './lib/api';

export default function App() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    getHealth().then((value) => {
      if (active) setHealth(value);
    }).catch((reason: unknown) => {
      if (active) setError(reason instanceof Error ? reason.message : 'Unable to reach the API.');
    });
    return () => { active = false; };
  }, []);

  return (
    <main className="mx-auto max-w-3xl px-6 py-12">
      <p className="text-sm font-semibold uppercase tracking-widest text-indigo-700">InvestiGaze</p>
      <h1 className="mt-2 text-3xl font-bold">Foundation API status</h1>
      <p className="mt-2 text-slate-600">This page verifies the local API connection. Analysis and result interfaces are not part of this foundation.</p>
      {error && <p role="alert" className="mt-6 rounded border border-red-300 bg-red-50 p-4 text-red-800">{error}</p>}
      {health && (
        <section className="mt-8 rounded-lg border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 className="text-xl font-semibold">API health</h2>
            <span className="rounded-full bg-amber-100 px-3 py-1 text-sm font-medium text-amber-900">{health.status}</span>
          </div>
          <p className="mt-3 text-sm text-slate-600">Contract version: <strong>{health.contract_version}</strong></p>
          <h3 className="mt-6 font-semibold">Remaining stubs ({health.stubs.length})</h3>
          <ul className="mt-2 list-inside list-disc space-y-1 text-sm text-slate-700">
            {health.stubs.map((stub) => <li key={stub}><code>{stub}</code></li>)}
          </ul>
        </section>
      )}
      {!health && !error && <p className="mt-8 text-slate-600">Connecting to http://127.0.0.1:8000…</p>}
    </main>
  );
}
