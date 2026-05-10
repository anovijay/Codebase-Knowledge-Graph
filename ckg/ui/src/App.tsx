import React, { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { api } from './api'
import C4View from './views/C4View'
import DecisionsView from './views/DecisionsView'
import StructureView from './views/StructureView'
import DatabaseView from './views/DatabaseView'
import DomainView from './views/DomainView'
import ReleasesView from './views/ReleasesView'

type View = 'c4' | 'decisions' | 'structure' | 'database' | 'domain' | 'releases'

const NAV: Array<{ id: View; label: string }> = [
  { id: 'c4', label: 'C4' },
  { id: 'decisions', label: 'Decisions' },
  { id: 'structure', label: 'Structure' },
  { id: 'database', label: 'Database' },
  { id: 'domain', label: 'Domain' },
  { id: 'releases', label: 'Releases' },
]

export default function App() {
  const [active, setActive] = useState<View>('c4')
  const { data: ctx } = useQuery({ queryKey: ['context'], queryFn: api.context })

  return (
    <div className="flex h-screen overflow-hidden">
      <aside className="w-48 bg-slate-900 border-r border-slate-700 flex flex-col">
        <div className="px-4 py-3 border-b border-slate-700">
          <div className="text-sm font-bold text-white">CKG</div>
          <div className="text-xs text-slate-400 truncate">{ctx?.system_name ?? '…'}</div>
          {ctx?.latest_release && (
            <div className="text-xs text-slate-500">v{ctx.latest_release}</div>
          )}
        </div>
        <nav className="flex-1 py-2">
          {NAV.map(n => (
            <button
              key={n.id}
              onClick={() => setActive(n.id)}
              className={`w-full text-left px-4 py-2 text-sm transition-colors ${
                active === n.id
                  ? 'bg-slate-700 text-white'
                  : 'text-slate-400 hover:bg-slate-800 hover:text-white'
              }`}
            >
              {n.label}
            </button>
          ))}
        </nav>
        <div className="px-4 py-2 border-t border-slate-700 text-xs text-slate-500">
          {ctx?.active_dr_count != null && `${ctx.active_dr_count} active DRs`}
        </div>
      </aside>

      <main className="flex-1 overflow-auto">
        {active === 'c4' && <C4View />}
        {active === 'decisions' && <DecisionsView />}
        {active === 'structure' && <StructureView />}
        {active === 'database' && <DatabaseView />}
        {active === 'domain' && <DomainView />}
        {active === 'releases' && <ReleasesView />}
      </main>
    </div>
  )
}
