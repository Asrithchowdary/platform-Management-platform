export type TaskStatus = 'todo' | 'in_progress' | 'completed'
export type TaskPriority = 'low' | 'medium' | 'high'

export interface User {
  id: number
  username: string
  email: string
  created_at: string
}

export interface ProjectMember {
  user: User
  joined_at: string
}

export interface Project {
  id: number
  name: string
  description: string | null
  owner: User
  member_count: number
  total_tasks: number
  completed_tasks: number
  created_at: string
  updated_at: string
}

export interface ProjectDetail extends Project {
  members: ProjectMember[]
}

export interface Task {
  id: number
  project_id: number
  title: string
  description: string | null
  status: TaskStatus
  priority: TaskPriority
  assignee: User | null
  creator: User
  due_date: string | null
  completed_at: string | null
  created_at: string
  updated_at: string
}

export interface PaginationMeta {
  page: number
  page_size: number
  total: number
  total_pages: number
}

export interface TaskList {
  items: Task[]
  meta: PaginationMeta
}

export interface DashboardStats {
  total_projects: number
  active_projects: number
  total_tasks: number
  completed_tasks: number
  pending_tasks: number
  in_progress_tasks: number
  todo_tasks: number
  overdue_tasks: number
  assigned_to_me: number
  recent_tasks: Task[]
}

export interface AuthResponse {
  access_token: string
  token_type: string
  expires_in: number
  user: User
}

export interface TaskCreateInput {
  title: string
  description?: string | null
  priority: TaskPriority
  assignee_id?: number | null
  due_date?: string | null
}

export interface TaskUpdateInput {
  title?: string
  description?: string | null
  priority?: TaskPriority
  status?: TaskStatus
  assignee_id?: number | null
  due_date?: string | null
}

export interface TaskQuery {
  page?: number
  page_size?: number
  search?: string
  status?: TaskStatus
  priority?: TaskPriority
  assignee_id?: number
  sort_by?: string
  order?: 'asc' | 'desc'
}
