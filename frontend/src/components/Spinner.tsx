export function Spinner({ label = 'Loading' }: { label?: string }) {
  return (
    <span className="spinner-wrap">
      <span className="spinner" role="status" aria-label={label} />
      <span className="spinner-label">{label}</span>
    </span>
  )
}

export function FullPageLoader({ label = 'Loading workspace' }: { label?: string }) {
  return (
    <div className="full-page">
      <Spinner label={label} />
    </div>
  )
}
