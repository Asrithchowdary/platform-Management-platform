import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { dashboardApi } from '../api/dashboard'
import { ApiError } from '../api/client'
import { Avatar } from '../components/Avatar'
import { PriorityBadge, StatusBadge } from '../components/Badges'
import { EmptyState } from '../components/EmptyState'
import { ErrorState } from '../components/ErrorState'
import { Spinner } from '../components/Spinner'
import { useAuth } from '../context/AuthContext'
import type { DashboardStats } from '../types'
import { formatDate, isOverdue } from '../utils/format'

export function DashboardPage() {
  const { user } = useAuth()
  const [stats, setStats] = useState<DashboardStats | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      setStats(await dashboardApi.stats())
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Unable to load your dashboard.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void load()
  }, [load])

  if (loading) {
    return (
      <div className="page-loader">
        <Spinner label="Loading dashboard" />
      </div>
    )
  }

  if (error || !stats) {
    return <ErrorState message={error || 'Dashboard unavailable.'} onRetry={load} />
  }

  const cards = [
    { label: 'Total projects', value: stats.total_projects, tone: 'indigo' },
    { label: 'Active projects', value: stats.active_projects, tone: 'blue' },
    { label: 'Total tasks', value: stats.total_tasks, tone: 'slate' },
    { label: 'Completed tasks', value: stats.completed_tasks, tone: 'green' },
    { label: 'Pending tasks', value: stats.pending_tasks, tone: 'amber' },
    { label: 'Overdue tasks', value: stats.overdue_tasks, tone: 'red' },
  ]

  return (
    <div className="stack">
      <section className="hero">
        <div>
          <p className="eyebrow">Dashboard</p>
          <h1>Good to see you, {user?.username}.</h1>
          <p className="muted">
            Here is the latest across every project you belong to.
          </p>
        </div>
        <Link to="/projects" className="btn btn-primary">
          View projects
        </Link>
      </section>

      <section className="stat-grid">
        {cards.map((card) => (
          <article key={card.label} className={'stat-card tone-' + card.tone}>
            <span className="stat-value">{card.value}</span>
            <span className="stat-label">{card.label}</span>
          </article>
        ))}
      </section>

      <section className="two-column">
        <div className="panel">
          <div className="panel-header">
            <h2>Recent activity</h2>
            <span className="pill">{stats.assigned_to_me} assigned to you</span>
          </div>

          {stats.recent_tasks.length === 0 ? (
            <EmptyState
              title="No tasks yet"
              description="Create a project and add your first task to see it here."
              action={
                <Link to="/projects" className="btn btn-primary btn-sm">
                  Go to projects
                </Link>
              }
            />
          ) : (
            <ul className="activity-list">
              {stats.recent_tasks.map((task) => (
                <li key={task.id} className="activity-item">
                  <div className="activity-main">
                    <Link
                      to={'/projects/' + task.project_id + '/tasks/' + task.id}
                      className="activity-title"
                    >
                      {task.title}
                    </Link>
                    <div className="activity-meta">
                      <StatusBadge status={task.status} />
                      <PriorityBadge priority={task.priority} />
                      <span className={isOverdue(task.due_date, task.status) ? 'due overdue' : 'due'}>
                        Due {formatDate(task.due_date)}
                      </span>
                    </div>
                  </div>
                  {task.assignee ? (
                    <span className="assignee-chip">
                      <Avatar name={task.assignee.username} size="sm" />
                      {task.assignee.username}
                    </span>
                  ) : (
                    <span className="muted small">Unassigned</span>
                  )}
                </li>
              ))}
            </ul>
          )}
        </div>

        <aside className="panel breakdown-panel">
          <h2>Workload</h2>
          <p className="muted small">Task distribution across your projects.</p>
          <div className="breakdown">
            <BreakdownRow label="Todo" value={stats.todo_tasks} total={stats.total_tasks} tone="slate" />
            <BreakdownRow
              label="In progress"
              value={stats.in_progress_tasks}
              total={stats.total_tasks}
              tone="blue"
            />
            <BreakdownRow
              label="Completed"
              value={stats.completed_tasks}
              total={stats.total_tasks}
              tone="green"
            />
          </div>
          <div className="tip-card">
            <strong>Policy-based access</strong>
            <p>
              Project owners manage membership, while tasks stay editable by their creator
              or assignee.
            </p>
          </div>
        </aside>
      </section>
    </div>
  )
}

function BreakdownRow({
  label,
  value,
  total,
  tone,
}: {
  label: string
  value: number
  total: number
  tone: string
}) {
  const percent = total === 0 ? 0 : Math.round((value / total) * 100)
  return (
    <div className="breakdown-row">
      <div className="breakdown-head">
        <span>{label}</span>
        <span className="muted small">{value}</span>
      </div>
      <div className="progress-track">
        <div className={'progress-fill tone-' + tone} style={{ width: percent + '%' }} />
      </div>
    </div>
  )
}
