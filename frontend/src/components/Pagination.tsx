import type { PaginationMeta } from '../types'

interface PaginationProps {
  meta: PaginationMeta
  onPageChange: (page: number) => void
}

export function Pagination({ meta, onPageChange }: PaginationProps) {
  if (meta.total_pages <= 1) return null

  return (
    <div className="pagination">
      <button
        type="button"
        className="btn btn-secondary btn-sm"
        onClick={() => onPageChange(meta.page - 1)}
        disabled={meta.page <= 1}
      >
        Previous
      </button>
      <span className="pagination-label">
        Page {meta.page} of {meta.total_pages} · {meta.total} tasks
      </span>
      <button
        type="button"
        className="btn btn-secondary btn-sm"
        onClick={() => onPageChange(meta.page + 1)}
        disabled={meta.page >= meta.total_pages}
      >
        Next
      </button>
    </div>
  )
}
