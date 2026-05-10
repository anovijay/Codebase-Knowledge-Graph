import React, { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { api, DR } from '../api'
import StatusBadge from '../components/StatusBadge'
import CreateDRModal from '../components/CreateDRModal'

export default function DecisionsView() {
  const [showCreate, setShowCreate] = useState(false)
  const [selected, setSelected] = useState<DR | null>(null)
  const [statusFilter, setStatusFilter] = useState('')

  const { data: drs = [], isLoading } = useQuery({ queryKey: ['decisions'], queryFn: api.decisions })

  const filtered = statusFilter
    ? drs.filter(d => d.status === statusFilter)
    : drs

  return (
    <div className="flex h-full">
      <div className="flex-1 flex flex-col">
        <div className="flex items-center gap-3 px-4 py-3 border-b border-slate-700 bg-slate-900">
          <span className="text-sm font-medium text-white">Decision Records</span>
          <select
            className="ml-auto bg-slate-700 border border-slate-600 text-sm text-slate-300 rounded px-2 py-1"
            value={statusFilter}
            onChange={e => setStatusFilter(e.target.value)}
          >
            <option value="">All statuses</option>
            <option>Proposed</option>
            <option>Accepted</option>
            <option>Deprecated</option>
            <option>Superseded</option>
          </select>
          <button
            onClick={() => setShowCreate(true)}
            className="px-3 py-1 text-sm bg-blue-600 text-white rounded hover:bg-blue-500"
          >
            + Create DR
          </button>
        </div>
        {isLoading && <div className="px-4 py-3 text-slate-400 text-sm">Loading…</div>}
        <div className="flex-1 overflow-y-auto">
          {filtered.map(dr => (
            <div
              key={dr.id}
              onClick={() => setSelected(dr)}
              className={`px-4 py-3 border-b border-slate-800 cursor-pointer hover:bg-slate-800 ${selected?.id === dr.id ? 'bg-slate-800' : ''}`}
            >
              <div className="flex items-center gap-2">
                <span className="text-xs font-mono text-slate-500">{dr.id}</span>
                <StatusBadge status={dr.status} />
                {dr.type && <span className="text-xs text-slate-500">{dr.type}</span>}
              </div>
              <div className="text-sm text-slate-200 mt-1">{dr.title}</div>
            </div>
          ))}
          {!isLoading && filtered.length === 0 && (
            <div className="px-4 py-8 text-center text-slate-500 text-sm">No decision records.</div>
          )}
        </div>
      </div>
      {selected && (
        <div className="w-96 bg-slate-900 border-l border-slate-700 flex flex-col overflow-y-auto">
          <div className="flex items-center justify-between px-4 py-3 border-b border-slate-700">
            <span className="text-sm font-medium text-white">{selected.id}</span>
            <button onClick={() => setSelected(null)} className="text-slate-400 hover:text-white text-lg">×</button>
          </div>
          <div className="px-4 py-3 space-y-3 text-sm">
            <div className="flex gap-2 flex-wrap">
              <StatusBadge status={selected.status} />
              {selected.type && <span className="text-xs bg-indigo-900 text-indigo-300 px-2 py-0.5 rounded">{selected.type}</span>}
            </div>
            <h3 className="text-white font-medium">{selected.title}</h3>
            {selected.context && (
              <div>
                <div className="text-xs text-slate-500 mb-1">Context</div>
                <p className="text-slate-400 text-xs">{selected.context}</p>
              </div>
            )}
            {selected.affects && selected.affects.length > 0 && (
              <div>
                <div className="text-xs text-slate-500 mb-1">Affects</div>
                <ul>
                  {selected.affects.map(k => (
                    <li key={k} className="text-xs font-mono text-blue-400">{k}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        </div>
      )}
      {showCreate && <CreateDRModal onClose={() => setShowCreate(false)} />}
    </div>
  )
}
