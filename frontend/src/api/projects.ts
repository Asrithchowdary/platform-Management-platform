import { request } from './client'
import type { Project, ProjectDetail } from '../types'

export const projectsApi = {
  list: async () => {
    const response = await request<{ items: Project[] }>('/projects')
    return response.items
  },

  get: (projectId: number) => request<ProjectDetail>('/projects/' + projectId),

  create: (data: { name: string; description?: string | null }) =>
    request<ProjectDetail>('/projects', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  update: (projectId: number, data: { name?: string; description?: string | null }) =>
    request<Project>('/projects/' + projectId, {
      method: 'PATCH',
      body: JSON.stringify(data),
    }),

  remove: (projectId: number) =>
    request<void>('/projects/' + projectId, { method: 'DELETE' }),

  addMember: (projectId: number, email: string) =>
    request<{ user: { id: number; username: string; email: string }; joined_at: string }>(
      '/projects/' + projectId + '/members',
      { method: 'POST', body: JSON.stringify({ email }) },
    ),

  removeMember: (projectId: number, userId: number) =>
    request<void>('/projects/' + projectId + '/members/' + userId, {
      method: 'DELETE',
    }),
}
