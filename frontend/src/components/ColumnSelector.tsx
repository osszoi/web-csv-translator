import { useMemo, useState } from 'react'
import { getColumnInfo } from '../columns.ts'
import { ColumnCard } from './ColumnCard.tsx'
import './ColumnSelector.css'

interface Props {
  file: File
  headers: string[]
  onBack: () => void
  onConfirm: (selectedColumns: string[]) => void
}

const formatSize = (bytes: number): string => {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

export const ColumnSelector = ({ file, headers, onBack, onConfirm }: Props) => {
  const columns = useMemo(() => headers.map(h => getColumnInfo(h)), [headers])

  const [selected, setSelected] = useState<Set<string>>(() => {
    const s = new Set<string>()
    columns.forEach(col => { if (col.autoSelect) s.add(col.originalKey) })
    return s
  })

  const toggle = (key: string) => {
    setSelected(prev => {
      const next = new Set(prev)
      if (next.has(key)) next.delete(key)
      else next.add(key)
      return next
    })
  }

  const selectAll = () => setSelected(new Set(headers))

  const selectedCount = selected.size
  const excludedCount = columns.filter(c => c.autoSelect && !selected.has(c.originalKey)).length

  return (
    <div className="cs-page">
      <div className="cs-card">
        <header className="step-header">
          <button className="back-btn" onClick={onBack} aria-label="Back">
            <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
              <path d="M10 12L6 8l4-4" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          </button>
          <div>
            <span className="step-filename">{file.name}</span>
            <span className="step-meta">{formatSize(file.size)} · {headers.length} columns detected</span>
          </div>
        </header>

        <div className="cs-title-row">
          <div>
            <h2>Select columns to translate</h2>
            <p>We pre-selected the columns most likely to need translation. Toggle to customise.</p>
          </div>
          <button className="select-all-btn" onClick={selectAll}>Select all</button>
        </div>

        <div className="cs-list">
          {columns.map(col => (
            <ColumnCard
              key={col.originalKey}
              column={col}
              selected={selected.has(col.originalKey)}
              onToggle={() => toggle(col.originalKey)}
            />
          ))}
        </div>

        <footer className="cs-footer">
          <span className="cs-count">
            {selectedCount} of {headers.length} selected
            {excludedCount > 0 && (
              <span className="cs-excluded"> · {excludedCount} excluded</span>
            )}
          </span>
          <button
            className="primary-btn"
            disabled={selectedCount === 0}
            onClick={() => onConfirm(Array.from(selected))}
          >
            Translate →
          </button>
        </footer>
      </div>
    </div>
  )
}
