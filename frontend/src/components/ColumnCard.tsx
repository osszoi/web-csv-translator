import { ColumnInfo } from '../columns.ts'
import './ColumnCard.css'

interface Props {
  column: ColumnInfo
  selected: boolean
  onToggle: () => void
}

export const ColumnCard = ({ column, selected, onToggle }: Props) => {
  const excluded = column.autoSelect && !selected

  return (
    <div
      className={`col-card${selected ? ' col-card--on' : ''}${excluded ? ' col-card--excluded' : ''}`}
      onClick={onToggle}
      role="button"
      tabIndex={0}
      onKeyDown={e => e.key === 'Enter' && onToggle()}
    >
      <div className="col-card-info">
        <div className="col-card-tags">
          <span className="col-key-tag">{column.originalKey}</span>
          {column.autoSelect && (
            <span className={`col-badge${excluded ? ' col-badge--excluded' : ' col-badge--suggested'}`}>
              {excluded ? 'EXCLUDED' : 'SUGGESTED'}
            </span>
          )}
        </div>
        <h3 className="col-title">{column.title}</h3>
        <p className="col-desc">{column.description}</p>
      </div>

      <button
        className={`toggle-btn${selected ? ' toggle-btn--on' : ' toggle-btn--off'}`}
        onClick={e => { e.stopPropagation(); onToggle() }}
        aria-label={selected ? 'Deselect' : 'Select'}
        tabIndex={-1}
      />
    </div>
  )
}
