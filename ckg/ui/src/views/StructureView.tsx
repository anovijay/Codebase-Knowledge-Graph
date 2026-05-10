import React, { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { api } from '../api'
import StatusBadge from '../components/StatusBadge'
import NodePanel from '../components/NodePanel'

export default function StructureView() {
  const [selected, setSelected] = useState<string | null>(null)
  const { data: tree = [], isLoading } = useQuery({ queryKey: ['structure'], queryFn: api.structure })

  return (
    <div className="flex h-full">
      <div className="flex-1 overflow-y-auto p-4">
        <h2 className="text-sm font-medium text-slate-400 mb-3">Code Structure</h2>
        {isLoading && <div className="text-slate-400 text-sm">Loading…</div>}
        {tree.map((container: any) => (
          <div key={container.key} className="mb-4">
            <div
              className="flex items-center gap-2 px-3 py-2 bg-slate-800 rounded-t cursor-pointer hover:bg-slate-700"
              onClick={() => setSelected(container.key)}
            >
              <span className="text-xs bg-blue-900 text-blue-300 px-2 py-0.5 rounded">{container.type}</span>
              <span className="text-sm text-white">{container.label || container.key}</span>
              <StatusBadge status={container.status} />
            </div>
            {container.children?.length > 0 && (
              <div className="border border-t-0 border-slate-700 rounded-b">
                {container.children.map((child: any) => (
                  <div
                    key={child.key}
                    className="flex items-center gap-2 px-4 py-2 border-b border-slate-800 last:border-b-0 cursor-pointer hover:bg-slate-800"
                    onClick={() => setSelected(child.key)}
                  >
                    <span className="text-xs text-slate-500 w-20 shrink-0">{child.type}</span>
                    <span className="text-xs font-mono text-slate-300 truncate">{child.label || child.key}</span>
                    <StatusBadge status={child.status} />
                  </div>
                ))}
              </div>
            )}
          </div>
        ))}
        {!isLoading && tree.length === 0 && (
          <div className="text-slate-500 text-sm">No structure data. Run ckg sync first.</div>
        )}
      </div>
      {selected && <NodePanel nodeKey={selected} onClose={() => setSelected(null)} />}
    </div>
  )
}
