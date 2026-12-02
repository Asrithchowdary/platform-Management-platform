import { request } from './client'
import type { DashboardStats } from '../types'

export const dashboardApi = {
  stats: () => request<DashboardStats>('/dashboard/stats'),
}
