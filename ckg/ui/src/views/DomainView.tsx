import React, { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { api } from '../api'
import GraphCanvas from '../components/GraphCanvas'
import NodePanel from '../components/NodePanel'

export default function DomainView() {
  const [selected, setSelected] = useState<string | null>(null)
  const { data: domain = [], isLoading } = useQuery({ queryKey: ['domain'], queryFn: api.domain })

  const nodes = domain.map((n: any) => ({ key: n.key, label: n.label, type: n.type, status: n.status }))
  const edges = domain.flatMap((n: any) =>
    (n.related || []).map((r: string) => ({ from: n.key, to: r, type: 'RELATED' }))
  )

  return (
    <div className="flex h-full">
      <div className="flex-1">
        {isLoading && <div className="flex items-center justify-center h-full text-slate-400">Loading…</div>}
        {!isLoading && nodes.length === 0 && (
          <div className="flex items-center justify-center h-full text-slate-500">No business objects.</div>
        )}
        {nodes.length > 0 && (
          <GraphCanvas nodes={nodes} edges={edges} onNodeClick={setSelected} />
        )}
      </div>
      {selected && <NodePanel nodeKey={selected} onClose={() => setSelected(null)} />}
    </div>
  )
}
