import { useCallback, useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { ApiError } from '../api/client'
import { projectsApi } from '../api/projects'
import { tasksApi } from '../api/tasks'
import { Avatar } from '../components/Avatar'
import { PriorityBadge, StatusBadge } from '../components/Badges'
import { ErrorState } from '../components/ErrorState'
import { ConfirmDialog } from '../components/Modal'
import { Spinner } from '../components/Spinner'
import { TaskForm } from '../components/TaskForm'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import type {
  ProjectDetail,
  Task,
  TaskCreateInput,
  TaskUpdateInput,
} from '../types'
import { formatDate, formatDateTime, isOverdue } from '../utils/format'

function errorMessage(error: unknown, fallback: string): string {
  return error instanceof ApiError ? error.message : fallback
}

export function TaskDetailPage() {
  const { projectId, taskId } = useParams()
  const id = Number(taskId)
  const navigate = useNavigate()
  const { user } = useAuth()
  const { notify } = useToast()

  const [task, setTask] = useState<Task | null>(null)
  const [project, setProject] = useState<ProjectDetail | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)
  const [formError, setFormError] = useState('')
  const [confirmDelete, setConfirmDelete] = useState(false)
  const [deleting, setDeleting] = useState(false)

  const load = useCallback(async () => {
    if (!Number.isFinite(id)) return
    setLoading(true)
    setError('')
    try {
      const loadedTask = await tasksApi.get(id)
      const loadedProject = await projectsApi.get(loadedTask.project_id)
      setTask(loadedTask)
      setProject(loadedProject)
    } catch (err) {
      setError(errorMessage(err, 'Unable to load this task.'))
    } finally {
      setLoading(false)
    }
  }, [id])

  useEffect(() => {
    void load()
  }, [load])

  const handleUpdate = async (data: TaskCreateInput | TaskUpdateInput) => {
    if (!task) return
    setSaving(true)
    setFormError('')
    try {
      const updated = await tasksApi.update(task.id, data as TaskUpdateInput)
      setTask(updated)
      notify('Task updated')
    } catch (err) {
      setFormError(errorMessage(err, 'Unable to update the task.'))
      notify(errorMessage(err, 'Unable to update the task.'), 'error')
    } finally {
      setSaving(false)
    }
  }

  const handleDelete = async () => {
    if (!task) return
    setDeleting(true)
    try {
      await tasksApi.remove(task.id)
      notify('Task deleted')
      navigate('/projects/' + task.project_id)
    } catch (err) {
      notify(errorMessage(err, 'Unable to delete the task.'), 'error')
      setDeleting(false)
    }
  }

  if (loading) {
    return (
      <div className="page-loader">
        <Spinner label="Loading task" />
      </div>
    )
  }

  if (error || !task || !project) {
    return <ErrorState message={error || 'Task not found.'} onRetry={load} />
  }

  const isOwner = user?.id === project.owner.id
  const canDelete = isOwner && task.status === 'todo'

  return (
    <div className="stack">
      <div className="breadcrumb">
        <Link to="/projects">Projects</Link>
        <span>/</span>
        <Link to={'/projects/' + (projectId ?? task.project_id)}>{project.name}</Link>
        <span>/</span>
        <span>{task.title}</span>
      </div>

      <section className="task-hero">
        <div>
          <div className="task-hero-badges">
            <StatusBadge status={task.status} />
            <PriorityBadge priority={task.priority} />
            {isOverdue(task.due_date, task.status) ? (
              <span className="badge overdue-badge">Overdue</span>
            ) : null}
          </div>
          <h1>{task.title}</h1>
          <p className="muted">
            Created by {task.creator.username} on {formatDate(task.created_at)}
          </p>
        </div>
      </section>

      <div className="task-layout">
        <section className="panel">
          <div className="panel-header">
            <h2>Edit task</h2>
          </div>
          <TaskForm
            key={task.updated_at}
            members={project.members}
            initial={task}
            includeStatus
            submitLabel="Save changes"
            busy={saving}
            error={formError}
            onSubmit={handleUpdate}
          />
        </section>

        <aside className="stack">
          <section className="panel">
            <div className="panel-header">
              <h2>Details</h2>
            </div>
            <dl className="detail-list">
              <div>
                <dt>Status</dt>
                <dd>
                  <StatusBadge status={task.status} />
                </dd>
              </div>
              <div>
                <dt>Priority</dt>
                <dd>
                  <PriorityBadge priority={task.priority} />
                </dd>
              </div>
              <div>
                <dt>Assignee</dt>
                <dd>
                  {task.assignee ? (
                    <span className="assignee-chip">
                      <Avatar name={task.assignee.username} size="sm" />
                      {task.assignee.username}
                    </span>
                  ) : (
                    <span className="muted">Unassigned</span>
                  )}
                </dd>
              </div>
              <div>
                <dt>Due date</dt>
                <dd className={isOverdue(task.due_date, task.status) ? 'overdue' : ''}>
                  {formatDate(task.due_date)}
                </dd>
              </div>
              <div>
                <dt>Created</dt>
                <dd>{formatDateTime(task.created_at)}</dd>
              </div>
              <div>
                <dt>Last updated</dt>
                <dd>{formatDateTime(task.updated_at)}</dd>
              </div>
              {task.completed_at ? (
                <div>
                  <dt>Completed</dt>
                  <dd>{formatDateTime(task.completed_at)}</dd>
                </div>
              ) : null}
            </dl>
          </section>

          {canDelete ? (
            <section className="panel danger-panel">
              <h2>Delete task</h2>
              <p className="muted small">
                Only todo tasks can be deleted, and only by the project owner.
              </p>
              <button
                type="button"
                className="btn btn-danger btn-block"
                onClick={() => setConfirmDelete(true)}
              >
                Delete this task
              </button>
            </section>
          ) : null}
        </aside>
      </div>

      <ConfirmDialog
        open={confirmDelete}
        title="Delete task"
        message="This permanently deletes the task. This action cannot be undone."
        confirmLabel="Delete task"
        busy={deleting}
        onCancel={() => setConfirmDelete(false)}
        onConfirm={handleDelete}
      />
    </div>
  )
}
