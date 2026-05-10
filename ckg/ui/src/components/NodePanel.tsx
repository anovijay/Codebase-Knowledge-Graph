import React from 'react'
import { useQuery } from '@tanstack/react-query'
import { api, NodeData } from '../api'
import StatusBadge from './StatusBadge'

interface Props {
  nodeKey: string
  onClose: () => void
}

export default function NodePanel({ nodeKey, onClose }: Props) {
  const { data: node, isLoading } = useQuery<NodeData>({
    queryKey: ['structure-node', nodeKey],
    queryFn: () => api.structureNode(nodeKey),
  })

  return (
    <div className="w-80 bg-slate-900 border-l border-slate-700 flex flex-col h-full overflow-y-auto">
      <div className="flex items-center justify-between px-4 py-3 border-b border-slate-700">
        <span className="text-sm font-medium text-white">Node Detail</span>
        <button onClick={onClose} className="text-slate-400 hover:text-white text-lg leading-none">×</button>
      </div>

      {isLoading && <div className="px-4 py-3 text-slate-400 text-sm">Loading…</div>}
      {node && (
        <div className="px-4 py-3 space-y-3 text-sm">
          <div>
            <div className="text-xs text-slate-500 mb-1">Key</div>
            <div className="font-mono text-xs text-slate-300 break-all">{node.key}</div>
          </div>
          <div className="flex gap-2 items-center flex-wrap">
            <span className="bg-blue-900 text-blue-300 text-xs px-2 py-0.5 rounded">{node.type}</span>
            <StatusBadge status={node.status} />
          </div>
          {node.label && (
            <div>
              <div className="text-xs text-slate-500 mb-1">Label</div>
              <div className="text-slate-200">{node.label}</div>
            </div>
          )}
          {node.description && (
            <div>
              <div className="text-xs text-slate-500 mb-1">Description</div>
              <div className="text-slate-400 text-xs">{node.description}</div>
            </div>
          )}
          {node.callers && node.callers.length > 0 && (
            <div>
              <div className="text-xs text-slate-500 mb-1">Callers</div>
              <ul className="space-y-1">
                {node.callers.map(k => (
                  <li key={k} className="text-xs font-mono text-blue-400 truncate">{k}</li>
                ))}
              </ul>
            </div>
          )}
          {node.callees && node.callees.length > 0 && (
            <div>
              <div className="text-xs text-slate-500 mb-1">Callees</div>
              <ul className="space-y-1">
                {node.callees.map(k => (
                  <li key={k} className="text-xs font-mono text-blue-400 truncate">{k}</li>
                ))}
              </ul>
            </div>
          )}
          {node.decisions?.direct && node.decisions.direct.length > 0 && (
            <div>
              <div className="text-xs text-slate-500 mb-1">Direct DRs</div>
              <ul className="space-y-1">
                {node.decisions.direct.map(k => (
                  <li key={k} className="text-xs font-mono text-amber-400">{k}</li>
                ))}
              </ul>
            </div>
          )}
          {node.decisions?.inherited && node.decisions.inherited.length > 0 && (
            <div>
              <div className="text-xs text-slate-500 mb-1">Inherited DRs</div>
              <ul className="space-y-1">
                {node.decisions.inherited.map(d => (
                  <li key={d.dr_key} className="text-xs">
                    <span className="font-mono text-amber-400">{d.dr_key}</span>
                    <span className="text-slate-500 ml-1">from {d.inherited_from}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
