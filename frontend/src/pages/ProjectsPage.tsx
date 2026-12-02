import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ApiError } from '../api/client'
import { projectsApi } from '../api/projects'
import { Avatar } from '../components/Avatar'
import { EmptyState } from '../components/EmptyState'
import { ErrorState } from '../components/ErrorState'
import { Modal } from '../components/Modal'
import { ProgressBar } from '../components/ProgressBar'
import { Spinner } from '../components/Spinner'
import { useToast } from '../context/ToastContext'
import type { Project } from '../types'

export function ProjectsPage() {
  const navigate = useNavigate()
  const { notify } = useToast()
  const [projects, setProjects] = useState<Project[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [search, setSearch] = useState('')
  const [showCreate, setShowCreate] = useState(false)
  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  const [formError, setFormError] = useState('')
  const [busy, setBusy] = useState(false)

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      setProjects(await projectsApi.list())
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Unable to load projects.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void load()
  }, [load])

  const openCreate = () => {
    setName('')
    setDescription('')
    setFormError('')
    setShowCreate(true)
  }

  const handleCreate = async (event: FormEvent) => {
    event.preventDefault()
    if (!name.trim()) {
      setFormError('Give your project a name.')
      return
    }
    setBusy(true)
    setFormError('')
    try {
      const project = await projectsApi.create({
        name: name.trim(),
        description: description.trim() || null,
      })
      notify('Project created')
      setShowCreate(false)
      navigate('/projects/' + project.id)
    } catch (err) {
      setFormError(err instanceof ApiError ? err.message : 'Unable to create the project.')
    } finally {
      setBusy(false)
    }
  }

  const visible = projects.filter((project) => {
    const term = search.trim().toLowerCase()
    if (!term) return true
    return (
      project.name.toLowerCase().includes(term) ||
      (project.description ?? '').toLowerCase().includes(term)
    )
  })

  if (loading) {
    return (
      <div className="page-loader">
        <Spinner label="Loading projects" />
      </div>
    )
  }

  if (error) {
    return <ErrorState message={error} onRetry={load} />
  }

  return (
    <div className="stack">
      <section className="hero compact">
        <div>
          <p className="eyebrow">Workspace</p>
          <h1>Projects</h1>
          <p className="muted">Every project you are a member of, in one place.</p>
        </div>
        <button type="button" className="btn btn-primary" onClick={openCreate}>
          New project
        </button>
      </section>

      <div className="toolbar">
        <input
          className="search-input"
          value={search}
          onChange={(event) => setSearch(event.target.value)}
          placeholder="Search projects…"
          aria-label="Search projects"
        />
        <span className="muted small">
          {visible.length} of {projects.length} projects
        </span>
      </div>

      {projects.length === 0 ? (
        <div className="panel">
          <EmptyState
            title="No projects yet"
            description="Create your first project to start organizing work."
            action={
              <button type="button" className="btn btn-primary btn-sm" onClick={openCreate}>
                Create a project
              </button>
            }
          />
        </div>
      ) : visible.length === 0 ? (
        <div className="panel">
          <EmptyState
            title="No matching projects"
            description="Try a different search term."
            action={
              <button type="button" className="btn btn-secondary btn-sm" onClick={() => setSearch('')}>
                Clear search
              </button>
            }
          />
        </div>
      ) : (
        <div className="project-grid">
          {visible.map((project) => (
            <Link key={project.id} to={'/projects/' + project.id} className="project-card">
              <div className="project-card-top">
                <span className="project-initial">{project.name.charAt(0).toUpperCase()}</span>
                <span className="pill">{project.member_count} members</span>
              </div>
              <h2>{project.name}</h2>
              <p className="project-description">
                {project.description || 'No description yet.'}
              </p>
              <ProgressBar completed={project.completed_tasks} total={project.total_tasks} />
              <div className="project-card-footer">
                <span className="assignee-chip">
                  <Avatar name={project.owner.username} size="sm" />
                  {project.owner.username}
                </span>
                <span className="muted small">
                  {project.completed_tasks}/{project.total_tasks} tasks done
                </span>
              </div>
            </Link>
          ))}
        </div>
      )}

      <Modal open={showCreate} title="New project" onClose={() => setShowCreate(false)}>
        <form className="form" onSubmit={handleCreate}>
          {formError ? <div className="form-alert">{formError}</div> : null}
          <label className="field">
            <span>Project name</span>
            <input
              value={name}
              onChange={(event) => setName(event.target.value)}
              placeholder="Website redesign"
              autoFocus
            />
          </label>
          <label className="field">
            <span>Description (optional)</span>
            <textarea
              rows={4}
              value={description}
              onChange={(event) => setDescription(event.target.value)}
              placeholder="What is this project about?"
            />
          </label>
          <div className="modal-actions">
            <button type="button" className="btn btn-ghost" onClick={() => setShowCreate(false)}>
              Cancel
            </button>
            <button type="submit" className="btn btn-primary" disabled={busy}>
              {busy ? 'Creating…' : 'Create project'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  )
}
