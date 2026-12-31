import { useState } from 'react'
import { LANGUAGES } from '../languages.ts'
import './LanguageStep.css'

interface Props {
  file: File
  sourceLang: string
  targetLang: string
  onBack: () => void
  onConfirm: (source: string, target: string) => void
}

export const LanguageStep = ({ file, sourceLang, targetLang, onBack, onConfirm }: Props) => {
  const [source, setSource] = useState(sourceLang)
  const [target, setTarget] = useState(targetLang)

  const invalid = source === target

  return (
    <div className="step-page">
      <div className="step-card">
        <header className="step-header">
          <button className="back-btn" onClick={onBack} aria-label="Back">
            <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
              <path d="M10 12L6 8l4-4" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          </button>
          <div>
            <span className="step-filename">{file.name}</span>
          </div>
        </header>

        <div className="step-body">
          <h2>Pick your languages</h2>
          <p>We'll route through English when a direct translation isn't available.</p>

          <div className="lang-row">
            <div className="lang-field">
              <label htmlFor="source-lang">From</label>
              <div className="select-wrap">
                <select
                  id="source-lang"
                  value={source}
                  onChange={e => setSource(e.target.value)}
                >
                  {LANGUAGES.map(l => (
                    <option key={l.code} value={l.code}>{l.name}</option>
                  ))}
                </select>
              </div>
            </div>

            <div className="lang-arrow">
              <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
                <path d="M4 10h12M12 6l4 4-4 4" stroke="#9ca3af" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
            </div>

            <div className="lang-field">
              <label htmlFor="target-lang">To</label>
              <div className="select-wrap">
                <select
                  id="target-lang"
                  value={target}
                  onChange={e => setTarget(e.target.value)}
                >
                  {LANGUAGES.map(l => (
                    <option key={l.code} value={l.code}>{l.name}</option>
                  ))}
                </select>
              </div>
            </div>
          </div>

          {invalid && (
            <p className="lang-error">Source and target must be different</p>
          )}
        </div>

        <div className="step-footer">
          <button
            className="primary-btn"
            disabled={invalid}
            onClick={() => onConfirm(source, target)}
          >
            Continue →
          </button>
        </div>
      </div>
    </div>
  )
}
