import type { TaskPriority, TaskStatus } from '../types'

const STATUS_LABELS: Record<TaskStatus, string> = {
  todo: 'Todo',
  in_progress: 'In progress',
  completed: 'Completed',
}

const PRIORITY_LABELS: Record<TaskPriority, string> = {
  low: 'Low',
  medium: 'Medium',
  high: 'High',
}

export function StatusBadge({ status }: { status: TaskStatus }) {
  return (
    <span className={'badge status-' + status}>
      <span className="badge-dot" />
      {STATUS_LABELS[status]}
    </span>
  )
}

export function PriorityBadge({ priority }: { priority: TaskPriority }) {
  return <span className={'badge priority-' + priority}>{PRIORITY_LABELS[priority]}</span>
}
