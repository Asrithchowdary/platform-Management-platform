const API_BASE = import.meta.env.VITE_API_URL ?? '/api/v1'
const TOKEN_KEY = 'pm_access_token'

export class ApiError extends Error {
  status: number
  code: string
  details?: unknown

  constructor(message: string, status: number, code: string, details?: unknown) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.details = details
  }
}

export const tokenStore = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (token: string) => localStorage.setItem(TOKEN_KEY, token),
  clear: () => localStorage.removeItem(TOKEN_KEY),
}

export async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers)
  const token = tokenStore.get()
  if (token) {
    headers.set('Authorization', 'Bearer ' + token)
  }
  if (options.body !== undefined && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }

  let response: Response
  try {
    response = await fetch(API_BASE + path, { ...options, headers })
  } catch {
    throw new ApiError(
      'Unable to reach the server. Please check your connection.',
      0,
      'network_error',
    )
  }

  if (response.status === 204) {
    return undefined as T
  }

  const text = await response.text()
  let data: unknown = null
  if (text) {
    try {
      data = JSON.parse(text)
    } catch {
      data = null
    }
  }

  if (!response.ok) {
    const body = data as { error?: { message?: string; code?: string; details?: unknown } } | null
    const error = body?.error
    const fallback =
      response.status >= 500
        ? 'The API server is not reachable. Make sure the backend is running on port 8000.'
        : 'Something went wrong. Please try again.'
    throw new ApiError(
      error?.message ?? fallback,
      response.status,
      error?.code ?? 'error',
      error?.details,
    )
  }

  return data as T
}

export function toQuery(params: Record<string, string | number | undefined | null>): string {
  const search = new URLSearchParams()
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== '') {
      search.set(key, String(value))
    }
  })
  const query = search.toString()
  return query ? '?' + query : ''
}
