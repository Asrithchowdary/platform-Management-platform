import { request, toQuery } from './client'
import type { Task, TaskCreateInput, TaskList, TaskQuery, TaskUpdateInput } from '../types'

export const tasksApi = {
  list: (projectId: number, query: TaskQuery = {}) =>
    request<TaskList>(
      '/projects/' + projectId + '/tasks' + toQuery(query as Record<string, string | number | undefined | null>),
    ),

  get: (taskId: number) => request<Task>('/tasks/' + taskId),

  create: (projectId: number, data: TaskCreateInput) =>
    request<Task>('/projects/' + projectId + '/tasks', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  update: (taskId: number, data: TaskUpdateInput) =>
    request<Task>('/tasks/' + taskId, {
      method: 'PATCH',
      body: JSON.stringify(data),
    }),

  remove: (taskId: number) =>
    request<void>('/tasks/' + taskId, { method: 'DELETE' }),
}
