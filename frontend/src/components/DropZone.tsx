import Papa from 'papaparse'
import { useRef, useState } from 'react'
import './DropZone.css'

interface Props {
  onFile: (file: File, headers: string[]) => void
}

export const DropZone = ({ onFile }: Props) => {
  const [dragCount, setDragCount] = useState(0)
  const [error, setError] = useState<string | null>(null)
  const inputRef = useRef<HTMLInputElement>(null)
  const dragging = dragCount > 0

  const handleFile = (file: File) => {
    if (!file.name.toLowerCase().endsWith('.csv')) {
      setError('Please upload a .csv file')
      return
    }
    setError(null)
    Papa.parse(file, {
      preview: 1,
      header: true,
      complete: result => {
        const h = result.meta.fields ?? []
        if (h.length === 0) {
          setError('Could not detect columns. Is this a valid CSV?')
          return
        }
        onFile(file, h)
      },
    })
  }

  return (
    <div
      className={`landing${dragging ? ' dragging' : ''}`}
      onDragEnter={e => { e.preventDefault(); setDragCount(c => c + 1) }}
      onDragLeave={() => setDragCount(c => c - 1)}
      onDragOver={e => e.preventDefault()}
      onDrop={e => {
        e.preventDefault()
        setDragCount(0)
        const file = e.dataTransfer.files[0]
        if (file) handleFile(file)
      }}
    >
      <span className="landing-brand">CSV Translator</span>
      <h1 className="landing-title">
        Translate your<br />product catalog
      </h1>
      <p className="landing-subtitle">Drop a CSV and get it back fully translated</p>

      <div
        className={`dropzone-card${dragging ? ' dragging' : ''}`}
        onClick={() => inputRef.current?.click()}
        role="button"
        tabIndex={0}
        onKeyDown={e => e.key === 'Enter' && inputRef.current?.click()}
      >
        <div className="dropzone-icon">
          <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="#6366f1" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
            <path d="M12 15V3m0 0L8 7m4-4 4 4" />
            <path d="M2 17l.621 2.485A2 2 0 0 0 4.561 21H19.44a2 2 0 0 0 1.94-1.515L22 17" />
          </svg>
        </div>
        <p className="dropzone-main">Drop your CSV here</p>
        <p className="dropzone-sub">
          or <span className="browse-link">click to browse</span>
        </p>
        <p className="dropzone-hint">Works with Shopify, WooCommerce, and most shop exports</p>
      </div>

      {error && <p className="dropzone-error">{error}</p>}

      <input
        ref={inputRef}
        type="file"
        accept=".csv"
        style={{ display: 'none' }}
        onChange={e => {
          const f = e.target.files?.[0]
          if (f) handleFile(f)
          e.target.value = ''
        }}
      />
    </div>
  )
}
