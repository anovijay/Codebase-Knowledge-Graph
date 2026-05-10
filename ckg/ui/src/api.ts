import axios from 'axios'

const client = axios.create({ baseURL: '/api' })

export interface ContextData {
  system_name: string
  last_sync_at: string | null
  active_dr_count: number
  latest_release: string | null
}

export interface NodeData {
  key: string
  type: string
  label: string | null
  status: string
  description?: string | null
  decisions?: { direct: string[]; inherited: Array<{ dr_key: string; inherited_from: string }> }
  callers?: string[]
  callees?: string[]
}

export interface C4View {
  level: number
  nodes: NodeData[]
  edges: Array<{ from: string; to: string; type: string }>
}

export interface DR {
  key: string
  id: string
  title: string | null
  status: string
  type: string | null
  context?: string | null
  affects?: string[]
}

export interface Release {
  version: string
  type: string | null
  summary: string | null
  breaking: boolean
  released_at: string | null
  drs_closed: string[]
  drs_opened: string[]
}

export interface SyncRun {
  id: number
  status: string
  started_at: string | null
  commits_processed: number
  nodes_added: number
  error_message?: string | null
}

export const api = {
  context: () => client.get<ContextData>('/context').then(r => r.data),
  c4: (level = 2) => client.get<C4View>(`/c4?level=${level}`).then(r => r.data),
  c4Node: (key: string, level = 3) =>
    client.get<C4View>(`/c4/node/${encodeURIComponent(key)}?level=${level}`).then(r => r.data),
  structure: () => client.get<NodeData[]>('/structure').then(r => r.data),
  structureNode: (key: string) =>
    client.get<NodeData>(`/structure/${encodeURIComponent(key)}`).then(r => r.data),
  database: () => client.get<NodeData[]>('/database').then(r => r.data),
  domain: () => client.get<NodeData[]>('/domain').then(r => r.data),
  decisions: () => client.get<DR[]>('/decisions').then(r => r.data),
  decision: (id: string) => client.get<DR>(`/decisions/${id}`).then(r => r.data),
  createDecision: (payload: object) => client.post<DR>('/decisions', payload).then(r => r.data),
  updateDecisionStatus: (id: string, status: string) =>
    client.patch<DR>(`/decisions/${id}`, { status }).then(r => r.data),
  releases: () => client.get<Release[]>('/releases').then(r => r.data),
  release: (version: string) => client.get<Release>(`/releases/${version}`).then(r => r.data),
  syncHistory: () => client.get<SyncRun[]>('/sync/history').then(r => r.data),

  // Architecture editing
  createArchNode: (type: string, label: string, description?: string) =>
    client.post<{ key: string }>('/architecture/nodes', { type, label, description }).then(r => r.data),
  updateArchNode: (key: string, label?: string, description?: string) =>
    client.patch(`/architecture/nodes/${encodeURIComponent(key)}`, { label, description }),
  deleteArchNode: (key: string) =>
    client.delete(`/architecture/nodes/${encodeURIComponent(key)}`),
  createArchEdge: (from_node: string, to_node: string, type: string) =>
    client.post('/architecture/edges', { from_node, to_node, type }),
  deleteArchEdge: (from_node: string, to_node: string, type: string) =>
    client.delete('/architecture/edges', { data: { from_node, to_node, type } }),
}
