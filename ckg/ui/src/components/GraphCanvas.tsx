import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import {
  ReactFlow,
  Node,
  Edge,
  Background,
  Controls,
  MiniMap,
  useNodesState,
  useEdgesState,
  Connection,
  OnConnect,
} from '@xyflow/react'
import '@xyflow/react/dist/style.css'
import dagre from '@dagrejs/dagre'

interface GraphNode {
  key: string
  label: string | null
  type: string
  status: string
}

interface GraphEdge {
  from: string
  to: string
  type: string
}

interface EditState {
  key: string
  label: string
  x: number
  y: number
}

interface AddState {
  type: string
  label: string
}

interface Props {
  nodes: GraphNode[]
  edges: GraphEdge[]
  onNodeClick?: (key: string) => void
  editMode?: boolean
  onCreateNode?: (type: string, label: string) => Promise<void>
  onUpdateNode?: (key: string, label: string) => Promise<void>
  onDeleteNode?: (key: string) => Promise<void>
  onCreateEdge?: (from: string, to: string, edgeType: string) => Promise<void>
  onDeleteEdge?: (from: string, to: string, edgeType: string) => Promise<void>
}

const NODE_WIDTH = 180
const NODE_HEIGHT = 60

const TYPE_STYLE: Record<string, { bg: string; border: string; color: string }> = {
  system:           { bg: '#1e3a5f', border: '#3b82f6', color: '#e2e8f0' },
  actor:            { bg: '#3b2a1a', border: '#f59e0b', color: '#fde68a' },
  external_service: { bg: '#1f2937', border: '#6b7280', color: '#d1d5db' },
  container:        { bg: '#14432a', border: '#22c55e', color: '#bbf7d0' },
  component:        { bg: '#2d1b4e', border: '#a855f7', color: '#e9d5ff' },
  function:         { bg: '#1e293b', border: '#6366f1', color: '#c7d2fe' },
  class:            { bg: '#1e293b', border: '#6366f1', color: '#c7d2fe' },
  endpoint:         { bg: '#1a2e1a', border: '#4ade80', color: '#bbf7d0' },
  table:            { bg: '#1c1917', border: '#a16207', color: '#fef08a' },
}
const DEFAULT_STYLE = { bg: '#1e293b', border: '#475569', color: '#cbd5e1' }
const RETIRED_STYLE = { bg: '#374151', border: '#6b7280', color: '#9ca3af' }

function nodeStyle(type: string, status: string) {
  if (status === 'RETIRED') return RETIRED_STYLE
  return TYPE_STYLE[type] ?? DEFAULT_STYLE
}

const ARCH_TYPES = ['system', 'actor', 'external_service', 'container']
const ARCH_TYPE_LABELS: Record<string, string> = {
  system: 'System',
  actor: 'Actor',
  external_service: 'External Service',
  container: 'Container',
}

function inferEdgeType(fromType: string, toType: string): string {
  if (fromType === 'actor') return 'USES'
  if (fromType === 'system' && toType === 'external_service') return 'DEPENDS_ON'
  if (fromType === 'system' && toType === 'container') return 'CONTAINS'
  if (fromType === 'container' && toType === 'container') return 'COMMUNICATES_WITH'
  if (fromType === 'container' && toType === 'external_service') return 'COMMUNICATES_WITH'
  return 'USES'
}

function layoutGraph(nodes: GraphNode[], edges: GraphEdge[]) {
  const g = new dagre.graphlib.Graph()
  g.setDefaultEdgeLabel(() => ({}))
  g.setGraph({ rankdir: 'LR', nodesep: 50, ranksep: 80 })

  nodes.forEach(n => g.setNode(n.key, { width: NODE_WIDTH, height: NODE_HEIGHT }))
  edges.forEach(e => {
    if (e.from !== e.to) g.setEdge(e.from, e.to)
  })

  dagre.layout(g)

  const rfNodes: Node[] = nodes.map(n => {
    const pos = g.node(n.key)
    const s = nodeStyle(n.type, n.status)
    return {
      id: n.key,
      position: { x: pos?.x ?? 0, y: pos?.y ?? 0 },
      data: { label: n.label || n.key.split('|').pop() || n.key },
      style: {
        background: s.bg,
        color: s.color,
        border: `1px ${n.status === 'RETIRED' ? 'dashed' : 'solid'} ${s.border}`,
        borderRadius: 6,
        fontSize: 12,
        width: NODE_WIDTH,
      },
    }
  })

  const rfEdges: Edge[] = edges
    .filter(e => e.from !== e.to)
    .map((e, i) => ({
      id: `${e.from}-${e.to}-${i}`,
      source: e.from,
      target: e.to,
      label: e.type,
      style: { stroke: '#475569' },
      labelStyle: { fill: '#94a3b8', fontSize: 10 },
    }))

  return { rfNodes, rfEdges }
}

export default function GraphCanvas({
  nodes,
  edges,
  onNodeClick,
  editMode,
  onCreateNode,
  onUpdateNode,
  onDeleteNode,
  onCreateEdge,
  onDeleteEdge,
}: Props) {
  const { rfNodes, rfEdges } = useMemo(() => layoutGraph(nodes, edges), [nodes, edges])
  const [rfN, setRfN, onNodesChange] = useNodesState(rfNodes)
  const [rfE, setRfE, onEdgesChange] = useEdgesState(rfEdges)

  useEffect(() => { setRfN(rfNodes) }, [rfNodes])
  useEffect(() => { setRfE(rfEdges) }, [rfEdges])

  const [editingNode, setEditingNode] = useState<EditState | null>(null)
  const [addState, setAddState] = useState<AddState | null>(null)
  const [busy, setBusy] = useState(false)
  const containerRef = useRef<HTMLDivElement>(null)

  const handleNodeClick = useCallback((e: React.MouseEvent, node: Node) => {
    if (editMode) {
      const rect = containerRef.current?.getBoundingClientRect()
      setEditingNode({
        key: node.id,
        label: String(node.data.label ?? ''),
        x: e.clientX - (rect?.left ?? 0),
        y: e.clientY - (rect?.top ?? 0),
      })
    } else {
      onNodeClick?.(node.id)
    }
  }, [editMode, onNodeClick])

  const handleEdgeClick = useCallback((_e: React.MouseEvent, edge: Edge & { label?: unknown }) => {
    if (!editMode || !onDeleteEdge) return
    const parts = edge.id.split('-')
    // edge.id = `${from}-${to}-${i}` but from/to may contain '-'
    // Use source/target from the edge object instead
    const label = String(edge.label ?? '')
    if (confirm(`Delete edge "${label}" from "${edge.source}" to "${edge.target}"?`)) {
      setBusy(true)
      onDeleteEdge(edge.source, edge.target, label).finally(() => setBusy(false))
    }
  }, [editMode, onDeleteEdge])

  const handleConnect: OnConnect = useCallback((connection: Connection) => {
    if (!onCreateEdge) return
    const fromNode = nodes.find(n => n.key === connection.source)
    const toNode = nodes.find(n => n.key === connection.target)
    if (!fromNode || !toNode) return
    const edgeType = inferEdgeType(fromNode.type, toNode.type)
    setBusy(true)
    onCreateEdge(connection.source!, connection.target!, edgeType).finally(() => setBusy(false))
  }, [nodes, onCreateEdge])

  async function submitAdd() {
    if (!addState || !addState.label.trim() || !onCreateNode) return
    setBusy(true)
    try {
      await onCreateNode(addState.type, addState.label.trim())
      setAddState(null)
    } finally {
      setBusy(false)
    }
  }

  async function submitEdit() {
    if (!editingNode || !onUpdateNode) return
    setBusy(true)
    try {
      await onUpdateNode(editingNode.key, editingNode.label)
      setEditingNode(null)
    } finally {
      setBusy(false)
    }
  }

  async function deleteNode() {
    if (!editingNode || !onDeleteNode) return
    setBusy(true)
    try {
      await onDeleteNode(editingNode.key)
      setEditingNode(null)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div ref={containerRef} style={{ width: '100%', height: '100%', position: 'relative' }}>

      {/* Add node toolbar */}
      {editMode && (
        <div className="absolute top-2 left-2 z-10 flex gap-1 flex-wrap">
          {ARCH_TYPES.map(t => (
            <button
              key={t}
              onClick={() => setAddState({ type: t, label: '' })}
              className="px-2 py-1 text-xs rounded bg-slate-700 text-slate-200 hover:bg-slate-600 border border-slate-500"
            >
              + {ARCH_TYPE_LABELS[t]}
            </button>
          ))}
        </div>
      )}

      {/* Add node form */}
      {addState && (
        <div className="absolute top-10 left-2 z-20 bg-slate-800 border border-slate-600 rounded-lg shadow-xl p-3 w-64">
          <div className="text-xs text-slate-400 mb-2">Add {ARCH_TYPE_LABELS[addState.type]}</div>
          <input
            autoFocus
            className="w-full bg-slate-700 text-slate-100 text-sm px-2 py-1 rounded border border-slate-500 outline-none focus:border-blue-400"
            placeholder="Label"
            value={addState.label}
            onChange={e => setAddState(s => s ? { ...s, label: e.target.value } : null)}
            onKeyDown={e => { if (e.key === 'Enter') submitAdd(); if (e.key === 'Escape') setAddState(null) }}
          />
          <div className="flex gap-2 mt-2">
            <button
              onClick={submitAdd}
              disabled={busy || !addState.label.trim()}
              className="flex-1 px-2 py-1 text-xs rounded bg-blue-600 text-white hover:bg-blue-500 disabled:opacity-50"
            >
              Add
            </button>
            <button
              onClick={() => setAddState(null)}
              className="flex-1 px-2 py-1 text-xs rounded bg-slate-600 text-slate-300 hover:bg-slate-500"
            >
              Cancel
            </button>
          </div>
        </div>
      )}

      {/* Edit node popover */}
      {editingNode && (
        <div
          className="absolute z-20 bg-slate-800 border border-slate-600 rounded-lg shadow-xl p-3 w-56"
          style={{ left: Math.min(editingNode.x, (containerRef.current?.clientWidth ?? 400) - 230), top: editingNode.y + 10 }}
        >
          <div className="text-xs text-slate-400 mb-2 truncate" title={editingNode.key}>
            {editingNode.key.split('||')[1] ?? editingNode.key}
          </div>
          <input
            autoFocus
            className="w-full bg-slate-700 text-slate-100 text-sm px-2 py-1 rounded border border-slate-500 outline-none focus:border-blue-400"
            value={editingNode.label}
            onChange={e => setEditingNode(s => s ? { ...s, label: e.target.value } : null)}
            onKeyDown={e => { if (e.key === 'Enter') submitEdit(); if (e.key === 'Escape') setEditingNode(null) }}
          />
          <div className="flex gap-2 mt-2">
            <button
              onClick={submitEdit}
              disabled={busy}
              className="flex-1 px-2 py-1 text-xs rounded bg-blue-600 text-white hover:bg-blue-500 disabled:opacity-50"
            >
              Save
            </button>
            <button
              onClick={deleteNode}
              disabled={busy}
              className="flex-1 px-2 py-1 text-xs rounded bg-red-700 text-white hover:bg-red-600 disabled:opacity-50"
            >
              Delete
            </button>
            <button
              onClick={() => setEditingNode(null)}
              className="px-2 py-1 text-xs rounded bg-slate-600 text-slate-300 hover:bg-slate-500"
            >
              ✕
            </button>
          </div>
        </div>
      )}

      <ReactFlow
        nodes={rfN}
        edges={rfE}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        onNodeClick={handleNodeClick}
        onEdgeClick={handleEdgeClick}
        onConnect={handleConnect}
        onPaneClick={() => { setEditingNode(null); setAddState(null) }}
        fitView
      >
        <Background color="#1e293b" />
        <Controls />
        <MiniMap nodeColor="#1e3a5f" maskColor="rgba(0,0,0,0.6)" />
      </ReactFlow>
    </div>
  )
}
