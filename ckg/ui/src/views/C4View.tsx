import React, { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api, C4View as C4ViewData } from '../api'
import GraphCanvas from '../components/GraphCanvas'
import NodePanel from '../components/NodePanel'

const LEVELS = [1, 2, 3, 4]

export default function C4View() {
  const [level, setLevel] = useState(2)
  const [selected, setSelected] = useState<string | null>(null)
  const [drillKey, setDrillKey] = useState<string | null>(null)
  const [editMode, setEditMode] = useState(false)

  const isL4 = level === 4
  const canEdit = level === 1 || level === 2

  const queryClient = useQueryClient()
  const invalidate = () => queryClient.invalidateQueries({ queryKey: ['c4'] })

  const { data, isLoading } = useQuery<C4ViewData>({
    queryKey: ['c4', level, isL4 ? drillKey : null],
    queryFn: () => {
      if (isL4 && drillKey) return api.c4Node(drillKey, 4)
      if (isL4) return Promise.resolve({ level: 4, nodes: [], edges: [] } as C4ViewData)
      return api.c4(level)
    },
  })

  const createNode = useMutation({
    mutationFn: ({ type, label }: { type: string; label: string }) =>
      api.createArchNode(type, label),
    onSuccess: invalidate,
  })

  const updateNode = useMutation({
    mutationFn: ({ key, label }: { key: string; label: string }) =>
      api.updateArchNode(key, label),
    onSuccess: invalidate,
  })

  const deleteNode = useMutation({
    mutationFn: (key: string) => api.deleteArchNode(key),
    onSuccess: invalidate,
  })

  const createEdge = useMutation({
    mutationFn: ({ from, to, type }: { from: string; to: string; type: string }) =>
      api.createArchEdge(from, to, type),
    onSuccess: invalidate,
  })

  const deleteEdge = useMutation({
    mutationFn: ({ from, to, type }: { from: string; to: string; type: string }) =>
      api.deleteArchEdge(from, to, type),
    onSuccess: invalidate,
  })

  function handleNodeClick(key: string) {
    setSelected(key)
    if (level === 3) {
      const node = data?.nodes.find(n => n.key === key)
      if (node?.type === 'component') {
        setDrillKey(key)
        setLevel(4)
      }
    }
  }

  function handleLevelChange(l: number) {
    setLevel(l)
    setSelected(null)
    if (l !== 1 && l !== 2) setEditMode(false)
  }

  return (
    <div className="flex h-full">
      <div className="flex-1 flex flex-col">
        <div className="flex items-center gap-3 px-4 py-3 border-b border-slate-700 bg-slate-900">
          <span className="text-sm text-slate-400">Level</span>
          {LEVELS.map(l => (
            <button
              key={l}
              onClick={() => handleLevelChange(l)}
              className={`px-3 py-1 text-sm rounded ${level === l ? 'bg-blue-600 text-white' : 'bg-slate-700 text-slate-300 hover:bg-slate-600'}`}
            >
              L{l}
            </button>
          ))}
          {isL4 && drillKey && (
            <span className="text-xs text-slate-400 truncate max-w-xs" title={drillKey}>
              {drillKey.split('||')[1] ?? drillKey}
            </span>
          )}
          {canEdit && (
            <button
              onClick={() => setEditMode(e => !e)}
              className={`ml-2 px-3 py-1 text-sm rounded ${editMode ? 'bg-amber-600 text-white' : 'bg-slate-700 text-slate-300 hover:bg-slate-600'}`}
            >
              {editMode ? 'Editing' : 'Edit'}
            </button>
          )}
          {data && (
            <span className="ml-auto text-xs text-slate-500">
              {data.nodes.length} nodes · {data.edges.length} edges
            </span>
          )}
        </div>

        <div className="flex-1">
          {isLoading && (
            <div className="flex items-center justify-center h-full text-slate-400">Loading…</div>
          )}
          {isL4 && !drillKey && (
            <div className="flex items-center justify-center h-full text-slate-500 text-sm">
              Click a component in L3 to drill down into its internals.
            </div>
          )}
          {data && data.nodes.length > 0 && (
            <GraphCanvas
              nodes={data.nodes}
              edges={data.edges}
              onNodeClick={handleNodeClick}
              editMode={editMode}
              onCreateNode={async (type, label) => { await createNode.mutateAsync({ type, label }) }}
              onUpdateNode={async (key, label) => { await updateNode.mutateAsync({ key, label }) }}
              onDeleteNode={async (key) => { await deleteNode.mutateAsync(key) }}
              onCreateEdge={async (from, to, type) => { await createEdge.mutateAsync({ from, to, type }) }}
              onDeleteEdge={async (from, to, type) => { await deleteEdge.mutateAsync({ from, to, type }) }}
            />
          )}
          {data && data.nodes.length === 0 && (!isL4 || drillKey) && (
            <div className="flex flex-col items-center justify-center h-full gap-3 text-slate-500">
              <span>No nodes at this level.</span>
              {canEdit && !editMode && (
                <button
                  onClick={() => setEditMode(true)}
                  className="px-4 py-2 text-sm rounded bg-blue-600 text-white hover:bg-blue-500"
                >
                  Start building your architecture
                </button>
              )}
              {canEdit && editMode && (
                <span className="text-xs text-slate-400">Use the + buttons above to add nodes.</span>
              )}
            </div>
          )}
        </div>
      </div>

      {selected && !editMode && (
        <NodePanel nodeKey={selected} onClose={() => setSelected(null)} />
      )}
    </div>
  )
}
