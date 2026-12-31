import { useState } from 'react'
import './EmailStep.css'

interface Props {
  file: File
  onBack: () => void
  onConfirm: (email: string) => Promise<void>
}

export const EmailStep = ({ file, onBack, onConfirm }: Props) => {
  const [email, setEmail] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!email.trim()) return
    setSubmitting(true)
    setError(null)
    try {
      await onConfirm(email.trim())
    } catch {
      setError('Something went wrong. Please try again.')
      setSubmitting(false)
    }
  }

  return (
    <div className="step-page">
      <div className="step-card">
        <header className="step-header">
          <button className="back-btn" onClick={onBack} aria-label="Back" disabled={submitting}>
            <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
              <path d="M10 12L6 8l4-4" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          </button>
          <div>
            <span className="step-filename">{file.name}</span>
          </div>
        </header>

        <form className="step-body email-body" onSubmit={handleSubmit}>
          <h2>Where should we send<br />the translated file?</h2>
          <p>We'll email you as soon as translation is complete.</p>

          <input
            type="email"
            className="email-input"
            placeholder="your@email.com"
            value={email}
            onChange={e => setEmail(e.target.value)}
            disabled={submitting}
            autoFocus
            required
          />

          {error && <p className="email-error">{error}</p>}

          <div className="step-footer email-footer">
            <button
              type="submit"
              className="primary-btn"
              disabled={!email.trim() || submitting}
            >
              {submitting ? 'Sending…' : 'Send →'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
