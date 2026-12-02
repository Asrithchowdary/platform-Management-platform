import { useState, type FormEvent } from 'react'
import type {
  ProjectMember,
  Task,
  TaskCreateInput,
  TaskPriority,
  TaskStatus,
  TaskUpdateInput,
} from '../types'
import { toDateInputValue, toIsoDate } from '../utils/format'

interface TaskFormProps {
  members: ProjectMember[]
  initial?: Task
  includeStatus?: boolean
  submitLabel: string
  busy: boolean
  error?: string
  onSubmit: (data: TaskCreateInput | TaskUpdateInput) => void
  onCancel?: () => void
}

export function TaskForm({
  members,
  initial,
  includeStatus = false,
  submitLabel,
  busy,
  error,
  onSubmit,
  onCancel,
}: TaskFormProps) {
  const [title, setTitle] = useState(initial?.title ?? '')
  const [description, setDescription] = useState(initial?.description ?? '')
  const [priority, setPriority] = useState<TaskPriority>(initial?.priority ?? 'medium')
  const [status, setStatus] = useState<TaskStatus>(initial?.status ?? 'todo')
  const [assigneeId, setAssigneeId] = useState(initial?.assignee?.id ? String(initial.assignee.id) : '')
  const [dueDate, setDueDate] = useState(toDateInputValue(initial?.due_date))
  const [validation, setValidation] = useState('')

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault()
    if (!title.trim()) {
      setValidation('A task title is required.')
      return
    }
    setValidation('')

    const payload: TaskUpdateInput = {
      title: title.trim(),
      description: description.trim() || null,
      priority,
      assignee_id: assigneeId ? Number(assigneeId) : null,
      due_date: toIsoDate(dueDate),
    }
    if (includeStatus) {
      payload.status = status
    }
    onSubmit(payload)
  }

  return (
    <form className="form" onSubmit={handleSubmit}>
      {error ? <div className="form-alert">{error}</div> : null}
      {validation ? <div className="form-alert">{validation}</div> : null}

      <label className="field">
        <span>Title</span>
        <input
          value={title}
          onChange={(event) => setTitle(event.target.value)}
          placeholder="What needs to be done?"
          autoFocus
        />
      </label>

      <label className="field">
        <span>Description</span>
        <textarea
          rows={4}
          value={description}
          onChange={(event) => setDescription(event.target.value)}
          placeholder="Add context, acceptance criteria or notes."
        />
      </label>

      <div className="field-row">
        <label className="field">
          <span>Priority</span>
          <select value={priority} onChange={(event) => setPriority(event.target.value as TaskPriority)}>
            <option value="low">Low</option>
            <option value="medium">Medium</option>
            <option value="high">High</option>
          </select>
        </label>

        {includeStatus ? (
          <label className="field">
            <span>Status</span>
            <select value={status} onChange={(event) => setStatus(event.target.value as TaskStatus)}>
              <option value="todo">Todo</option>
              <option value="in_progress">In progress</option>
              <option value="completed">Completed</option>
            </select>
          </label>
        ) : null}
      </div>

      <div className="field-row">
        <label className="field">
          <span>Assignee</span>
          <select value={assigneeId} onChange={(event) => setAssigneeId(event.target.value)}>
            <option value="">Unassigned</option>
            {members.map((member) => (
              <option key={member.user.id} value={member.user.id}>
                {member.user.username}
              </option>
            ))}
          </select>
        </label>

        <label className="field">
          <span>Due date</span>
          <input
            type="date"
            value={dueDate}
            onChange={(event) => setDueDate(event.target.value)}
          />
        </label>
      </div>

      <div className="modal-actions">
        {onCancel ? (
          <button type="button" className="btn btn-ghost" onClick={onCancel} disabled={busy}>
            Cancel
          </button>
        ) : null}
        <button type="submit" className="btn btn-primary" disabled={busy}>
          {busy ? 'Saving…' : submitLabel}
        </button>
      </div>
    </form>
  )
}
