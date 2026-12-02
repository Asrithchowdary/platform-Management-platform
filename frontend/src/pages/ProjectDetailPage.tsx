import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { ApiError } from '../api/client'
import { projectsApi } from '../api/projects'
import { tasksApi } from '../api/tasks'
import { Avatar } from '../components/Avatar'
import { PriorityBadge } from '../components/Badges'
import { EmptyState } from '../components/EmptyState'
import { ErrorState } from '../components/ErrorState'
import { ConfirmDialog, Modal } from '../components/Modal'
import { Pagination } from '../components/Pagination'
import { ProgressBar } from '../components/ProgressBar'
import { Spinner } from '../components/Spinner'
import { TaskForm } from '../components/TaskForm'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import type {
  ProjectDetail,
  Task,
  TaskCreateInput,
  TaskList,
  TaskPriority,
  TaskStatus,
  TaskUpdateInput,
} from '../types'
import { formatDate, isOverdue } from '../utils/format'

const PAGE_SIZE = 8

function errorMessage(error: unknown, fallback: string): string {
  return error instanceof ApiError ? error.message : fallback
}

export function ProjectDetailPage() {
  const { projectId } = useParams()
  const id = Number(projectId)
  const navigate = useNavigate()
  const { user } = useAuth()
  const { notify } = useToast()

  const [project, setProject] = useState<ProjectDetail | null>(null)
  const [projectLoading, setProjectLoading] = useState(true)
  const [projectError, setProjectError] = useState('')

  const [tasks, setTasks] = useState<TaskList | null>(null)
  const [tasksLoading, setTasksLoading] = useState(true)
  const [tasksError, setTasksError] = useState('')

  const [searchInput, setSearchInput] = useState('')
  const [search, setSearch] = useState('')
  const [status, setStatus] = useState<'' | TaskStatus>('')
  const [priority, setPriority] = useState<'' | TaskPriority>('')
  const [page, setPage] = useState(1)

  const [showCreateTask, setShowCreateTask] = useState(false)
  const [taskBusy, setTaskBusy] = useState(false)
  const [taskError, setTaskError] = useState('')

  const [showEditProject, setShowEditProject] = useState(false)
  const [editName, setEditName] = useState('')
  const [editDescription, setEditDescription] = useState('')
  const [projectFormError, setProjectFormError] = useState('')
  const [projectSaving, setProjectSaving] = useState(false)

  const [showAddMember, setShowAddMember] = useState(false)
  const [memberEmail, setMemberEmail] = useState('')
  const [memberError, setMemberError] = useState('')
  const [memberBusy, setMemberBusy] = useState(false)

  const [confirmDelete, setConfirmDelete] = useState(false)
  const [deleting, setDeleting] = useState(false)

  const loadProject = useCallback(async () => {
    if (!Number.isFinite(id)) return
    try {
      setProject(await projectsApi.get(id))
      setProjectError('')
    } catch (error) {
      setProjectError(errorMessage(error, 'Unable to load this project.'))
    } finally {
      setProjectLoading(false)
    }
  }, [id])

  const loadTasks = useCallback(async () => {
    if (!Number.isFinite(id)) return
    setTasksLoading(true)
    setTasksError('')
    try {
      setTasks(
        await tasksApi.list(id, {
          page,
          page_size: PAGE_SIZE,
          search: search || undefined,
          status: status || undefined,
          priority: priority || undefined,
        }),
      )
    } catch (error) {
      setTasksError(errorMessage(error, 'Unable to load tasks.'))
    } finally {
      setTasksLoading(false)
    }
  }, [id, page, search, status, priority])

  useEffect(() => {
    void loadProject()
  }, [loadProject])

  useEffect(() => {
    void loadTasks()
  }, [loadTasks])

  const refresh = () => {
    void loadProject()
    void loadTasks()
  }

  const applySearch = (event: FormEvent) => {
    event.preventDefault()
    setPage(1)
    setSearch(searchInput.trim())
  }

  const handleCreateTask = async (data: TaskCreateInput | TaskUpdateInput) => {
    setTaskBusy(true)
    setTaskError('')
    try {
      await tasksApi.create(id, data as TaskCreateInput)
      notify('Task created')
      setShowCreateTask(false)
      setPage(1)
      refresh()
    } catch (error) {
      setTaskError(errorMessage(error, 'Unable to create the task.'))
    } finally {
      setTaskBusy(false)
    }
  }

  const handleStatusChange = async (task: Task, nextStatus: TaskStatus) => {
    try {
      await tasksApi.update(task.id, { status: nextStatus })
      notify('Task status updated')
      refresh()
    } catch (error) {
      notify(errorMessage(error, 'Unable to update the task.'), 'error')
    }
  }

  const openEditProject = () => {
    if (!project) return
    setEditName(project.name)
    setEditDescription(project.description ?? '')
    setProjectFormError('')
    setShowEditProject(true)
  }

  const handleEditProject = async (event: FormEvent) => {
    event.preventDefault()
    if (!project) return
    if (!editName.trim()) {
      setProjectFormError('A project name is required.')
      return
    }
    setProjectSaving(true)
    setProjectFormError('')
    try {
      const updated = await projectsApi.update(project.id, {
        name: editName.trim(),
        description: editDescription.trim() || null,
      })
      setProject({ ...project, ...updated })
      setShowEditProject(false)
      notify('Project updated')
    } catch (error) {
      setProjectFormError(errorMessage(error, 'Unable to update the project.'))
    } finally {
      setProjectSaving(false)
    }
  }

  const handleDeleteProject = async () => {
    if (!project) return
    setDeleting(true)
    try {
      await projectsApi.remove(project.id)
      notify('Project deleted')
      navigate('/projects')
    } catch (error) {
      notify(errorMessage(error, 'Unable to delete the project.'), 'error')
      setDeleting(false)
    }
  }

  const handleAddMember = async (event: FormEvent) => {
    event.preventDefault()
    if (!project) return
    if (!memberEmail.trim()) {
      setMemberError('Enter the email address of a registered user.')
      return
    }
    setMemberBusy(true)
    setMemberError('')
    try {
      await projectsApi.addMember(project.id, memberEmail.trim())
      setMemberEmail('')
      setShowAddMember(false)
      notify('Member added')
      void loadProject()
    } catch (error) {
      setMemberError(errorMessage(error, 'Unable to add this member.'))
    } finally {
      setMemberBusy(false)
    }
  }

  const handleRemoveMember = async (userId: number, username: string) => {
    if (!project) return
    try {
      await projectsApi.removeMember(project.id, userId)
      notify(username + ' was removed from the project')
      void loadProject()
    } catch (error) {
      notify(errorMessage(error, 'Unable to remove this member.'), 'error')
    }
  }

  if (projectLoading) {
    return (
      <div className="page-loader">
        <Spinner label="Loading project" />
      </div>
    )
  }

  if (projectError || !project) {
    return <ErrorState message={projectError || 'Project not found.'} onRetry={loadProject} />
  }

  const isOwner = user?.id === project.owner.id

  return (
    <div className="stack">
      <div className="breadcrumb">
        <Link to="/projects">Projects</Link>
        <span>/</span>
        <span>{project.name}</span>
      </div>

      <section className="project-hero">
        <div className="project-hero-main">
          <div className="project-hero-title">
            <span className="project-initial large">{project.name.charAt(0).toUpperCase()}</span>
            <div>
              <h1>{project.name}</h1>
              <p className="muted">{project.description || 'No description yet.'}</p>
            </div>
          </div>
          <div className="project-hero-meta">
            <span className="assignee-chip">
              <Avatar name={project.owner.username} size="sm" />
              {project.owner.username} · Owner
            </span>
            <span className="muted small">Created {formatDate(project.created_at)}</span>
          </div>
        </div>

        {isOwner ? (
          <div className="project-hero-actions">
            <button type="button" className="btn btn-secondary btn-sm" onClick={openEditProject}>
              Edit
            </button>
            <button
              type="button"
              className="btn btn-danger-ghost btn-sm"
              onClick={() => setConfirmDelete(true)}
            >
              Delete
            </button>
          </div>
        ) : null}
      </section>

      <section className="project-stats">
        <div className="mini-stat">
          <span className="mini-stat-value">{project.member_count}</span>
          <span className="mini-stat-label">Members</span>
        </div>
        <div className="mini-stat">
          <span className="mini-stat-value">{project.total_tasks}</span>
          <span className="mini-stat-label">Tasks</span>
        </div>
        <div className="mini-stat">
          <span className="mini-stat-value">{project.completed_tasks}</span>
          <span className="mini-stat-label">Completed</span>
        </div>
        <div className="mini-stat progress-stat">
          <ProgressBar completed={project.completed_tasks} total={project.total_tasks} />
          <span className="mini-stat-label">Overall progress</span>
        </div>
      </section>

      <div className="project-layout">
        <section className="panel">
          <div className="panel-header">
            <h2>Tasks</h2>
            <button type="button" className="btn btn-primary btn-sm" onClick={() => setShowCreateTask(true)}>
              New task
            </button>
          </div>

          <div className="toolbar wrap">
            <form className="search-form" onSubmit={applySearch}>
              <input
                className="search-input"
                value={searchInput}
                onChange={(event) => setSearchInput(event.target.value)}
                placeholder="Search tasks…"
                aria-label="Search tasks"
              />
              <button type="submit" className="btn btn-secondary btn-sm">
                Search
              </button>
            </form>

            <select
              className="filter-select"
              value={status}
              onChange={(event) => {
                setStatus(event.target.value as '' | TaskStatus)
                setPage(1)
              }}
              aria-label="Filter by status"
            >
              <option value="">All statuses</option>
              <option value="todo">Todo</option>
              <option value="in_progress">In progress</option>
              <option value="completed">Completed</option>
            </select>

            <select
              className="filter-select"
              value={priority}
              onChange={(event) => {
                setPriority(event.target.value as '' | TaskPriority)
                setPage(1)
              }}
              aria-label="Filter by priority"
            >
              <option value="">All priorities</option>
              <option value="low">Low</option>
              <option value="medium">Medium</option>
              <option value="high">High</option>
            </select>
          </div>

          {tasksLoading ? (
            <div className="page-loader compact">
              <Spinner label="Loading tasks" />
            </div>
          ) : tasksError ? (
            <ErrorState message={tasksError} onRetry={loadTasks} />
          ) : !tasks || tasks.items.length === 0 ? (
            <EmptyState
              title={search || status || priority ? 'No matching tasks' : 'No tasks yet'}
              description={
                search || status || priority
                  ? 'Adjust your filters or search for something else.'
                  : 'Create the first task for this project.'
              }
              action={
                <button type="button" className="btn btn-primary btn-sm" onClick={() => setShowCreateTask(true)}>
                  Create a task
                </button>
              }
            />
          ) : (
            <>
              <ul className="task-list">
                {tasks.items.map((task) => {
                  const canEdit =
                    user?.id === task.creator.id || user?.id === task.assignee?.id
                  return (
                    <li key={task.id} className="task-row">
                      <div className="task-row-main">
                        <Link
                          to={'/projects/' + project.id + '/tasks/' + task.id}
                          className="task-title"
                        >
                          {task.title}
                        </Link>
                        <div className="task-meta">
                          <PriorityBadge priority={task.priority} />
                          {task.assignee ? (
                            <span className="assignee-chip">
                              <Avatar name={task.assignee.username} size="sm" />
                              {task.assignee.username}
                            </span>
                          ) : (
                            <span className="muted small">Unassigned</span>
                          )}
                          <span
                            className={
                              isOverdue(task.due_date, task.status) ? 'due overdue' : 'due'
                            }
                          >
                            Due {formatDate(task.due_date)}
                          </span>
                        </div>
                      </div>
                      <div className="task-row-actions">
                        <select
                          className={'status-select status-' + task.status}
                          value={task.status}
                          onChange={(event) =>
                            handleStatusChange(task, event.target.value as TaskStatus)
                          }
                          disabled={!canEdit}
                          title={
                            canEdit
                              ? 'Update status'
                              : 'Only the task creator or assignee can update it'
                          }
                        >
                          <option value="todo">Todo</option>
                          <option value="in_progress">In progress</option>
                          <option value="completed">Completed</option>
                        </select>
                        <Link
                          to={'/projects/' + project.id + '/tasks/' + task.id}
                          className="btn btn-secondary btn-sm"
                        >
                          Open
                        </Link>
                      </div>
                    </li>
                  )
                })}
              </ul>
              {tasks.meta ? (
                <Pagination meta={tasks.meta} onPageChange={setPage} />
              ) : null}
            </>
          )}
        </section>

        <aside className="panel members-panel">
          <div className="panel-header">
            <h2>Members</h2>
            {isOwner ? (
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() => {
                  setMemberEmail('')
                  setMemberError('')
                  setShowAddMember(true)
                }}
              >
                Add
              </button>
            ) : null}
          </div>

          <ul className="member-list">
            {project.members.map((member) => (
              <li key={member.user.id} className="member-item">
                <Avatar name={member.user.username} />
                <div className="member-info">
                  <span className="member-name">
                    {member.user.username}
                    {member.user.id === project.owner.id ? (
                      <span className="pill tiny">Owner</span>
                    ) : null}
                  </span>
                  <span className="muted small">{member.user.email}</span>
                </div>
                {isOwner && member.user.id !== project.owner.id ? (
                  <button
                    type="button"
                    className="icon-btn subtle"
                    title={'Remove ' + member.user.username}
                    onClick={() => handleRemoveMember(member.user.id, member.user.username)}
                  >
                    ×
                  </button>
                ) : null}
              </li>
            ))}
          </ul>
        </aside>
      </div>

      <Modal
        open={showCreateTask}
        title="New task"
        onClose={() => setShowCreateTask(false)}
      >
        <TaskForm
          members={project.members}
          submitLabel="Create task"
          busy={taskBusy}
          error={taskError}
          onSubmit={handleCreateTask}
          onCancel={() => setShowCreateTask(false)}
        />
      </Modal>

      <Modal
        open={showEditProject}
        title="Edit project"
        onClose={() => setShowEditProject(false)}
      >
        <form className="form" onSubmit={handleEditProject}>
          {projectFormError ? <div className="form-alert">{projectFormError}</div> : null}
          <label className="field">
            <span>Project name</span>
            <input value={editName} onChange={(event) => setEditName(event.target.value)} autoFocus />
          </label>
          <label className="field">
            <span>Description</span>
            <textarea
              rows={4}
              value={editDescription}
              onChange={(event) => setEditDescription(event.target.value)}
            />
          </label>
          <div className="modal-actions">
            <button type="button" className="btn btn-ghost" onClick={() => setShowEditProject(false)}>
              Cancel
            </button>
            <button type="submit" className="btn btn-primary" disabled={projectSaving}>
              {projectSaving ? 'Saving…' : 'Save changes'}
            </button>
          </div>
        </form>
      </Modal>

      <Modal
        open={showAddMember}
        title="Add member"
        onClose={() => setShowAddMember(false)}
      >
        <form className="form" onSubmit={handleAddMember}>
          {memberError ? <div className="form-alert">{memberError}</div> : null}
          <label className="field">
            <span>Member email</span>
            <input
              type="email"
              value={memberEmail}
              onChange={(event) => setMemberEmail(event.target.value)}
              placeholder="teammate@example.com"
              autoFocus
            />
            <span className="field-hint">The user must already have an account.</span>
          </label>
          <div className="modal-actions">
            <button type="button" className="btn btn-ghost" onClick={() => setShowAddMember(false)}>
              Cancel
            </button>
            <button type="submit" className="btn btn-primary" disabled={memberBusy}>
              {memberBusy ? 'Adding…' : 'Add member'}
            </button>
          </div>
        </form>
      </Modal>

      <ConfirmDialog
        open={confirmDelete}
        title="Delete project"
        message="This permanently deletes the project, its tasks and memberships. This action cannot be undone."
        confirmLabel="Delete project"
        busy={deleting}
        onCancel={() => setConfirmDelete(false)}
        onConfirm={handleDeleteProject}
      />
    </div>
  )
}
