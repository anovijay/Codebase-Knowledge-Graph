import React from 'react'

interface Props { status: string }

export default function StatusBadge({ status }: Props) {
  const cls = status === 'ACTIVE'
    ? 'bg-emerald-900 text-emerald-300'
    : status === 'RETIRED'
    ? 'bg-slate-700 text-slate-400'
    : 'bg-yellow-900 text-yellow-300'
  return (
    <span className={`text-xs px-2 py-0.5 rounded font-mono ${cls}`}>{status}</span>
  )
}
