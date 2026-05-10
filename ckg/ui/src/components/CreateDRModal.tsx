import React, { useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from '../api'

interface Props {
  onClose: () => void
}

export default function CreateDRModal({ onClose }: Props) {
  const qc = useQueryClient()
  const [form, setForm] = useState({
    title: '',
    type: 'Architecture',
    context: '',
    decision: '',
    consequences: '',
    affects: '',
  })

  const mutation = useMutation({
    mutationFn: () => api.createDecision({
      ...form,
      affects: form.affects.split('\n').map(s => s.trim()).filter(Boolean),
    }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['decisions'] })
      onClose()
    },
  })

  const set = (k: string) => (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>) =>
    setForm(f => ({ ...f, [k]: e.target.value }))

  return (
    <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50">
      <div className="bg-slate-800 rounded-lg shadow-xl w-full max-w-lg mx-4">
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-700">
          <h2 className="text-white font-semibold">Create Decision Record</h2>
          <button onClick={onClose} className="text-slate-400 hover:text-white text-xl">×</button>
        </div>
        <div className="px-6 py-4 space-y-4 max-h-[70vh] overflow-y-auto">
          <Field label="Title">
            <input className={input} value={form.title} onChange={set('title')} placeholder="Decision title" />
          </Field>
          <Field label="Type">
            <select className={input} value={form.type} onChange={set('type')}>
              <option>Architecture</option>
              <option>Process</option>
              <option>Technology</option>
            </select>
          </Field>
          <Field label="Context">
            <textarea className={`${input} h-20`} value={form.context} onChange={set('context')} placeholder="Why this decision was needed…" />
          </Field>
          <Field label="Decision">
            <textarea className={`${input} h-20`} value={form.decision} onChange={set('decision')} placeholder="What was decided…" />
          </Field>
          <Field label="Consequences">
            <textarea className={`${input} h-16`} value={form.consequences} onChange={set('consequences')} placeholder="Trade-offs…" />
          </Field>
          <Field label="Affects (one node key per line)">
            <textarea className={`${input} h-20 font-mono text-xs`} value={form.affects} onChange={set('affects')} placeholder="function|src/api.py|create_order" />
          </Field>
        </div>
        <div className="px-6 py-4 border-t border-slate-700 flex justify-end gap-3">
          <button onClick={onClose} className="px-4 py-2 text-sm text-slate-400 hover:text-white">Cancel</button>
          <button
            onClick={() => mutation.mutate()}
            disabled={!form.title || mutation.isPending}
            className="px-4 py-2 text-sm bg-blue-600 text-white rounded hover:bg-blue-500 disabled:opacity-50"
          >
            {mutation.isPending ? 'Creating…' : 'Create DR'}
          </button>
        </div>
        {mutation.isError && (
          <div className="px-6 pb-4 text-sm text-red-400">Error: {String(mutation.error)}</div>
        )}
      </div>
    </div>
  )
}

const input = 'w-full bg-slate-900 border border-slate-600 rounded px-3 py-2 text-sm text-slate-200 focus:outline-none focus:border-blue-500'

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div>
      <label className="block text-xs text-slate-400 mb-1">{label}</label>
      {children}
    </div>
  )
}
