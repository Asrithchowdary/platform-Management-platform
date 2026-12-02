export function ProgressBar({ completed, total }: { completed: number; total: number }) {
  const percent = total === 0 ? 0 : Math.round((completed / total) * 100)
  return (
    <div className="progress">
      <div className="progress-track">
        <div className="progress-fill" style={{ width: percent + '%' }} />
      </div>
      <span className="progress-label">{percent}%</span>
    </div>
  )
}
