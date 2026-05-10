import React, { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { api, Release } from '../api'

export default function ReleasesView() {
  const [selected, setSelected] = useState<Release | null>(null)
  const { data: releases = [], isLoading } = useQuery({ queryKey: ['releases'], queryFn: api.releases })

  return (
    <div className="flex h-full">
      <div className="flex-1 overflow-y-auto p-4">
        <h2 className="text-sm font-medium text-slate-400 mb-3">Releases</h2>
        {isLoading && <div className="text-slate-400 text-sm">Loading…</div>}
        <div className="space-y-2">
          {releases.map(r => (
            <div
              key={r.version}
              onClick={() => setSelected(r)}
              className={`px-4 py-3 rounded cursor-pointer border transition-colors ${
                selected?.version === r.version
                  ? 'bg-slate-700 border-blue-500'
                  : 'bg-slate-800 border-slate-700 hover:border-slate-500'
              }`}
            >
              <div className="flex items-center gap-3">
                <span className="text-white font-mono font-medium">v{r.version}</span>
                {r.type && (
                  <span className="text-xs bg-slate-700 text-slate-300 px-2 py-0.5 rounded">{r.type}</span>
                )}
                {r.breaking && (
                  <span className="text-xs bg-red-900 text-red-300 px-2 py-0.5 rounded">BREAKING</span>
                )}
                <span className="ml-auto text-xs text-slate-500">{r.released_at?.slice(0, 10)}</span>
              </div>
              {r.summary && <p className="text-sm text-slate-400 mt-1">{r.summary}</p>}
            </div>
          ))}
          {!isLoading && releases.length === 0 && (
            <div className="text-slate-500 text-sm">No releases yet.</div>
          )}
        </div>
      </div>
      {selected && (
        <div className="w-80 bg-slate-900 border-l border-slate-700 flex flex-col overflow-y-auto">
          <div className="flex items-center justify-between px-4 py-3 border-b border-slate-700">
            <span className="font-mono text-white">v{selected.version}</span>
            <button onClick={() => setSelected(null)} className="text-slate-400 hover:text-white text-lg">×</button>
          </div>
          <div className="px-4 py-3 space-y-3 text-sm">
            {selected.summary && <p className="text-slate-400">{selected.summary}</p>}
            <div className="text-xs text-slate-500">{selected.released_at}</div>
            {selected.drs_closed.length > 0 && (
              <div>
                <div className="text-xs text-slate-500 mb-1">DRs Closed</div>
                {selected.drs_closed.map(d => (
                  <div key={d} className="text-xs font-mono text-amber-400">{d}</div>
                ))}
              </div>
            )}
            {selected.drs_opened.length > 0 && (
              <div>
                <div className="text-xs text-slate-500 mb-1">DRs Opened</div>
                {selected.drs_opened.map(d => (
                  <div key={d} className="text-xs font-mono text-amber-400">{d}</div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
