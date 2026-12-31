import './DoneStep.css'

interface Props {
  email: string
  onReset: () => void
}

export const DoneStep = ({ email, onReset }: Props) => (
  <div className="step-page">
    <div className="step-card done-card">
      <div className="done-check">
        <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
          <polyline points="20 6 9 17 4 12" />
        </svg>
      </div>
      <h2>Check your inbox</h2>
      <p>
        We're translating your file and will send the result to<br />
        <strong>{email}</strong>
      </p>
      <button className="secondary-btn" onClick={onReset}>
        Translate another file
      </button>
    </div>
  </div>
)
