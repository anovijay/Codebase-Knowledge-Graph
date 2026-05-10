import React from 'react'
import { useQuery } from '@tanstack/react-query'
import { api } from '../api'
import StatusBadge from '../components/StatusBadge'

export default function DatabaseView() {
  const { data: tables = [], isLoading } = useQuery({ queryKey: ['database'], queryFn: api.database })
  const { data: migrations = [] } = useQuery({ queryKey: ['migrations'], queryFn: () =>
    fetch('/api/database/migrations').then(r => r.json())
  })

  return (
    <div className="p-4 space-y-6">
      <section>
        <h2 className="text-sm font-medium text-slate-400 mb-3">Tables &amp; Views</h2>
        {isLoading && <div className="text-slate-400 text-sm">Loading…</div>}
        <div className="space-y-2">
          {tables.map((t: any) => (
            <div key={t.key} className="bg-slate-800 rounded px-4 py-3">
              <div className="flex items-center gap-2 mb-1">
                <span className="text-xs bg-purple-900 text-purple-300 px-2 py-0.5 rounded">{t.type}</span>
                <span className="text-sm text-white">{t.label || t.key}</span>
                <StatusBadge status={t.status} />
              </div>
              {t.references?.length > 0 && (
                <div className="text-xs text-slate-500 mt-1">
                  References: {t.references.join(', ')}
                </div>
              )}
            </div>
          ))}
          {!isLoading && tables.length === 0 && (
            <div className="text-slate-500 text-sm">No tables or views.</div>
          )}
        </div>
      </section>

      {migrations.length > 0 && (
        <section>
          <h2 className="text-sm font-medium text-slate-400 mb-3">Migrations</h2>
          <div className="space-y-1">
            {migrations.map((m: any) => (
              <div key={m.key} className="flex items-center gap-3 px-3 py-2 bg-slate-800 rounded text-sm">
                <span className="font-mono text-xs text-slate-500">{m.first_seen_commit?.slice(0, 8)}</span>
                <span className="text-slate-300">{m.label || m.key}</span>
                <StatusBadge status={m.status} />
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  )
}
